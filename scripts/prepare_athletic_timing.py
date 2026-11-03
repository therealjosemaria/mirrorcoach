"""Pi-only native-frame packet preparation for one frozen Athletic section."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess

SOURCE_SHA = 'dfea87f91cce528a49347ec055e833de33eb1c03c341589d934f0b63f6cb35a5'


def select_native_times(times):
    if not times or any(b <= a for a,b in zip(times,times[1:])):
        raise ValueError('Increasing native timestamps required')
    selected=[]
    for i in range(31):
        target=22.8+i/10
        index=min(range(len(times)),key=lambda n:abs(times[n]-target))
        if abs(times[index]-target)>.02:
            raise ValueError('Native frame too far from target')
        selected.append(dict(native_frame_index=index,source_pts_seconds=times[index],target_seconds=target))
    if len({r['native_frame_index'] for r in selected})!=31:
        raise ValueError('Repeated native frame')
    return selected


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    a=parser.parse_args()
    if a.output.exists():raise FileExistsError('Do not overwrite a packet')
    if hashlib.sha256(a.source.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('Source changed')
    raw=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',str(a.source)],text=True))
    rows=select_native_times([float(f['best_effort_timestamp_time']) for f in raw['frames']])
    a.output.mkdir(parents=True)
    selection='+'.join(f"eq(n,{r['native_frame_index']})" for r in rows)
    filters=f"select='{selection}',scale=108:192:flags=bicubic,pad=384:192:138:0:black,crop=112:192:136:0"
    subprocess.run(['ffmpeg','-v','error','-nostdin','-threads','2','-i',str(a.source),'-vf',filters,'-fps_mode','passthrough','-threads','2',str(a.output/'%03d.png')],check=True)
    files=sorted(a.output.glob('*.png'))
    if len(files)!=31:raise ValueError('Wrong packet size')
    for row,p in zip(rows,files):
        b=p.read_bytes()
        if b[:8]!=b'\x89PNG\r\n\x1a\n' or struct.unpack('>II',b[16:24])!=(112,192):raise ValueError('Wrong frame raster')
        row.update(file=p.name,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))
    manifest=dict(source_path=str(a.source),source_sha256=SOURCE_SHA,frames=rows,ffmpeg_filter=filters,
                  geometry='480x854 source scaled whole to108x192, padded to384x192, same fixed crop136,0,248,192',
                  encoding='lossless PNG; regenerated from source, not byte-identical to historical JPEG frames',
                  native_timestamp_method='Nearest native decoded frame within0.02s; no interpolated or reset clock',
                  total_frame_bytes=sum(r['bytes'] for r in rows))
    if manifest['total_frame_bytes']>2*1024**2:raise ValueError('Packet exceeds2MiB')
    (a.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(dict(frames=len(rows),bytes=manifest['total_frame_bytes'],output=str(a.output))))


if __name__=='__main__':main()
