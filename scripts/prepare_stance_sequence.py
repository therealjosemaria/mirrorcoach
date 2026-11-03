"""Pi-only extraction of a fixed short native-frame sequence; no inference."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess


def choose_samples(times, start, end, hz=10, maximum=81):
    if not times or not 0<=start<end or end-start>8 or hz!=10:
        raise ValueError('At most eight seconds at declared10Hz required')
    if any(not math.isfinite(t) for t in times) or any(a>=b for a,b in zip(times,times[1:])):
        raise ValueError('Distinct native source timestamps required')
    if start<times[0] or end>times[-1]:raise ValueError('Source range unavailable')
    targets=[start+i/hz for i in range(int((end-start)*hz)+1)]
    indices=[min(range(len(times)),key=lambda j:abs(times[j]-t)) for t in targets]
    if len(indices)>maximum or len(set(indices))!=len(indices):raise ValueError('Frame budget or distinctness violated')
    return [dict(index=i,source_pts_seconds=times[i],target_seconds=t) for i,t in zip(indices,targets)]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError('No overwriting a packet')
    expected='77206d215f014e23884da1bdf85157a8422aa86ec1b575386e8fc28295275bb7'
    if hashlib.sha256(a.source.read_bytes()).hexdigest()!=expected:raise ValueError('Source identity changed')
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',str(a.source)],text=True))
    rows=choose_samples([float(x['best_effort_timestamp_time']) for x in probe['frames']],11.512,19.486)
    a.output.mkdir(parents=True)
    filt='select='+ '+'.join('eq(n\\,%d)'%r['index'] for r in rows)
    subprocess.run(['ffmpeg','-v','error','-nostdin','-threads','2','-i',str(a.source),'-vf',filt,'-fps_mode','passthrough','-threads','2',str(a.output/'%03d.png')],check=True)
    files=sorted(a.output.glob('*.png'))
    if len(files)!=len(rows):raise ValueError('Wrong extraction count')
    for row,path in zip(rows,files):row.update(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size)
    if sum(x['bytes'] for x in rows)>64*1024**2:raise ValueError('Packet over64MiB')
    manifest=dict(source_sha256=expected,frames=rows,method='Nearest native PTS to10Hz targets;native RGB PNG,no crop or resize;actual PTS retained',review_window=[11.512,19.486])
    (a.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(dict(frames=len(rows),bytes=sum(x['bytes'] for x in rows))))


if __name__=='__main__':main()
