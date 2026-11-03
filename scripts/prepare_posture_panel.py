"""Pi-only small review derivatives from ten existing hash-bound source ranges."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--spec',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    cases=json.loads(a.spec.read_text())['cases']
    if len(cases)!=10 or len({c['id'] for c in cases})!=10:raise ValueError('Exactly ten unique cases')
    if sum(c['end']-c['start'] for c in cases)>60:raise ValueError('Over60seconds')
    if a.output.exists():raise FileExistsError('No overwrite')
    for c in cases:
        source=Path(c['path'])
        if not 0<=c['start']<c['end'] or c['end']-c['start']>8.01:raise ValueError('Invalid range')
        if hashlib.sha256(source.read_bytes()).hexdigest()!=c['sha256']:raise ValueError('Changed source: '+c['id'])
        duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(source)],text=True))
        if c['end']>duration+.02:raise ValueError('Out of source bounds')
    a.output.mkdir(parents=True);receipts=[]
    for c in cases:
        target=a.output/(c['id']+'.mp4')
        filters="scale=w='min(640,iw)':h='min(640,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2,fps=10"
        subprocess.run(['ffmpeg','-v','error','-nostdin','-threads','2','-ss',str(c['start']),'-i',c['path'],'-t',str(c['end']-c['start']),'-vf',filters,'-an','-c:v','libx264','-preset','fast','-crf','28','-threads','2','-movflags','+faststart',str(target)],check=True)
        preview=a.output/(c['id']+'.jpg')
        subprocess.run(['ffmpeg','-v','error','-nostdin','-ss',str(min(.5,(c['end']-c['start'])/2)),'-i',str(target),'-frames:v','1',str(preview)],check=True)
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate:format=duration','-of','json',str(target)],text=True))
        if probe['streams'][0]['avg_frame_rate']!='10/1':raise ValueError('Wrong review frame rate')
        if abs(float(probe['format']['duration'])-(c['end']-c['start']))>.15:raise ValueError('Wrong derivative duration')
        receipts.append(dict(id=c['id'],file=target.name,sha256=hashlib.sha256(target.read_bytes()).hexdigest(),bytes=target.stat().st_size,source=c,probe=probe))
    total=sum(c['bytes'] for c in receipts)
    if total>20*1024**2:raise ValueError('Over20MiB')
    (a.output/'manifest.json').write_text(json.dumps(dict(cases=receipts,total_video_bytes=total,transform='Whole-frame fit<=640,no upscaling,no crop,H264CRF28,10fps,no audio; review derivative not precise phase-clock ground truth'),indent=2)+'\n')
    print(json.dumps(dict(cases=10,video_bytes=total)))


if __name__=='__main__':main()
