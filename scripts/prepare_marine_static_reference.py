"""Prepare only the approved Marine first repetition on the Pi."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess

CLIP_SHA='e3f83730ba89ba5bcc3c9c73f72e060e98a61f7ab3e4288f8296af9b9bc0a086'


def first_reference_frames(times):
    selected=times[:45]
    if len(selected)!=45 or any(abs(t-i/16)>1e-5 for i,t in enumerate(selected)):
        raise ValueError('Expected45native16fpsframes from0to2.75s')
    return [dict(native_frame_index=i,source_pts_seconds=t,original_playback_seconds=17+t)
            for i,t in enumerate(selected)]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError('No packet overwrite')
    if hashlib.sha256(a.source.read_bytes()).hexdigest()!=CLIP_SHA:raise ValueError('Reviewed clip changed')
    raw=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',str(a.source)],text=True))
    rows=first_reference_frames([float(f['best_effort_timestamp_time']) for f in raw['frames']]);a.output.mkdir(parents=True)
    filters="select='lte(n,44)',scale=342:192:flags=bicubic,format=rgb24,pad=384:192:21:0:black,crop=344:192:20:0"
    subprocess.run(['ffmpeg','-v','error','-nostdin','-threads','2','-i',str(a.source),'-vf',filters,'-fps_mode','passthrough','-threads','2',str(a.output/'%03d.png')],check=True)
    files=sorted(a.output.glob('*.png'))
    if len(files)!=45:raise ValueError('Wrong packet size')
    for row,path in zip(rows,files):
        b=path.read_bytes()
        if b[:8]!=b'\x89PNG\r\n\x1a\n' or struct.unpack('>II',b[16:24])!=(344,192):raise ValueError('Wrong image raster')
        row.update(file=path.name,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))
    total=sum(r['bytes'] for r in rows)
    if total>8*1024**2:raise ValueError('Packet over8MiB')
    manifest=dict(source_path=str(a.source),source_sha256=CLIP_SHA,frames=rows,total_frame_bytes=total,ffmpeg_filter=filters,
                  geometry='Whole512x288frame fit to342x192,synthetic padding to384x192,crop20,0,364,192 removes padding only',
                  time_basis='Prepared reviewed clip native16fps clock; original public playback offset17s; not independently original-master timing')
    (a.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(dict(frames=45,bytes=total,output=str(a.output))))


if __name__=='__main__':main()
