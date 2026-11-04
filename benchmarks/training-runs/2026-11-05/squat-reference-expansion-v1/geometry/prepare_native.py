"""Pi-only native reference-frame preparation; no model dependencies or calls."""
from pathlib import Path
import bisect
import hashlib
import json
import math
import subprocess
import sys
import tarfile


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def validate(plan):
    rows=plan['sources']
    if plan['image_inference_authorized'] is not False or plan['new_model_calls']!=0:
        raise ValueError('Preparation only; no inference authority')
    if len({r['source_id'] for r in rows})!=len(rows):raise ValueError('Duplicate source')
    count=0
    for row in rows:
        if row['batch_role']!='reference_development' or row['assigned_role']!='training_pool':
            raise ValueError('Only reference-development training-pool sources admitted')
        if row['source_id']=='IHApHfNA2Ag':raise ValueError('Separate Hinge variation excluded')
        times=row['times']
        if not 0<len(times)<=6 or len(set(times))!=len(times):raise ValueError('Unique bounded times required')
        if any(not isinstance(t,(int,float)) or isinstance(t,bool) or not math.isfinite(t) or t<0 for t in times):
            raise ValueError('Finite nonnegative timestamps required')
        if not set(times).issubset(set(row['frozen_review_times'])):raise ValueError('Unreviewed timestamp')
        count+=len(times)
    if count>plan['maximum_candidate_inputs'] or count>66:raise ValueError('Frame cap exceeded')
    return rows


def select_indices(pts,times):
    if not pts or any(not math.isfinite(t) for t in pts) or any(b<=a for a,b in zip(pts,pts[1:])):
        raise ValueError('Strictly increasing finite source timestamps required')
    indices=[bisect.bisect_left(pts,t-1e-6) for t in times]
    if any(i>=len(pts) for i in indices) or len(set(indices))!=len(indices):
        raise ValueError('Missing or duplicate selected frame')
    return indices


def prepare(plan,out):
    from PIL import Image
    out=Path(out)
    if out.exists():raise FileExistsError('No automatic rerun/overwrite')
    rows=validate(plan)
    out.mkdir(parents=True)
    result=[]
    for row in rows:
        source=Path(row['video_path'])
        if sha(source)!=row['sha256']:raise ValueError('Registered source hash mismatch')
        data=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',str(source)]))
        pts=[float(f['best_effort_timestamp_time']) for f in data['frames']]
        indices=select_indices(pts,row['times'])
        dest=out/row['source_id'];dest.mkdir()
        expression='+'.join('eq(n\\,%d)'%i for i in sorted(indices))
        subprocess.run(['ffmpeg','-v','error','-i',str(source),'-vf','select='+expression,'-fps_mode','passthrough','-frames:v',str(len(indices)),'-threads','1','-compression_level','6',str(dest/'%03d.png')],check=True)
        files=sorted(dest.glob('*.png'))
        if len(files)!=len(indices):raise ValueError('Decoded output count mismatch')
        source_order=dict(zip(sorted(indices),files))
        for requested,index in zip(row['times'],indices):
            path=source_order[index]
            with Image.open(path) as im:
                im.load();rgb=im.convert('RGB');size=list(rgb.size)
                pixelhash=hashlib.sha256(rgb.tobytes()).hexdigest()
            result.append(dict(source_id=row['source_id'],requested_seconds=requested,source_frame_index=index,source_pts_seconds=pts[index],path=str(path.relative_to(out)),image_size=size,encoded_sha256=sha(path),rgb_sha256=pixelhash,bytes=path.stat().st_size,transformation='Native displayed frame; ffmpeg standard autorotation, no crop/resize/padding.'))
    total=sum(r['bytes'] for r in result)
    if total>plan['maximum_transfer_bytes']:raise ValueError('Reference frame transfer cap exceeded; no archive transfer permitted')
    packet=dict(schema=1,frames=result,total_frame_bytes=total,frame_count=len(result),new_model_calls=0,training_updates=0,plan_sha256=hashlib.sha256(json.dumps(plan,sort_keys=True).encode()).hexdigest())
    (out/'PACKET.json').write_text(json.dumps(packet,indent=2)+'\n')
    archive=out.with_suffix('.tar')
    with tarfile.open(archive,'w') as tar:
        for path in sorted(out.rglob('*')):
            if path.is_file():tar.add(path,arcname=str(path.relative_to(out)))
    if archive.stat().st_size>plan['maximum_transfer_bytes']:raise ValueError('Archive exceeds transfer cap')
    return dict(packet=packet,archive=str(archive),archive_bytes=archive.stat().st_size,archive_sha256=sha(archive))


if __name__=='__main__':
    result=prepare(json.load(sys.stdin),sys.argv[1])
    Path(sys.argv[1]).with_suffix('.receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='packet'}))
