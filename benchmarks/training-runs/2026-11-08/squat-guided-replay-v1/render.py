"""Assemble movement-guided speech over an existing cached-observation replay."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import textwrap

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
PRIVATE=ROOT/'benchmarks/private/squat-guided-replay-v1'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def choose_schedule(old,prompts,motion,intro,origin):
    events=[dict(message=x['message'],start=x['start'],duration=x['duration'],path=x['path'],kind='existing') for x in old[:5]]
    by={x['event']:x for x in motion['events']}
    if set(by)!={'lowering','rising','standing'}:raise ValueError('Missing movement sequence')
    stance=motion['rising_stance_evidence'].get('retained_relationship')
    if stance=='matches':up=prompts[1]
    elif stance=='narrower':up=prompts[3]
    else:up=prompts[4]
    lower_start=events[-1]['start']+events[-1]['duration']+2
    up_start=intro+by['rising']['source_seconds']-origin
    six_start=max(intro+by['standing']['source_seconds']-origin,up_start+up['duration']+1.2)
    for prompt,start,kind in zip([prompts[0],up,prompts[2]],[lower_start,up_start,six_start],['lower_instruction','rising_'+str(stance),'standing_invitation']):events.append(dict(**prompt,start=start,kind=kind))
    for a,b in zip(events,events[1:]):
        if a['start']+a['duration']+1.2>b['start']+1e-6:raise ValueError('Cues overlap or are too close')
    return events


def render(output):
    contract=json.loads((HERE/'CONTRACT.json').read_text());source=ROOT/contract['source_video'];output=Path(output)
    if sha(source)!=contract['source_sha256'] or output.exists():raise ValueError('Source changed or output exists')
    old=json.loads((ROOT/'benchmarks/private/kokoro-michael-coaching-v1/events.json').read_text());prompts=json.loads((PRIVATE/'prompts.json').read_text());motion=json.loads((HERE/'MOTION.json').read_text());events=choose_schedule(old,prompts,motion,contract['intro_seconds'],contract['source_clock_origin'])
    cmd=['ffmpeg','-v','error','-n','-i',str(source)]
    for e in events:cmd+=['-i',e['path']]
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-of','json',str(source)]));duration=float(info['format']['duration']);cmd+=['-f','lavfi','-t',str(duration),'-i','anullsrc=r=48000:cl=mono']
    filters=[]
    for i,e in enumerate(events):filters.append(f'[{i+1}:a]aresample=48000,adelay={round(e["start"]*1000)}:all=1[a{i}]')
    filters.append('[9:a]'+''.join(f'[a{i}]' for i in range(len(events)))+'amix=inputs=9:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]')
    draw=["drawbox=x=0:y=430:w=640:h=210:color=0x172033:t=fill:enable='gte(t,22.733)'","drawtext=fontfile=/System/Library/Fonts/Menlo.ttc:text='PERSONAL TRAINER':fontsize=15:fontcolor=0xcbd5e1:x=12:y=447:enable='gte(t,22.733)'"]
    for i,e in enumerate(events[4:],4):
        lines=textwrap.wrap(e['message'],42);start=e['start'];end=start+e['duration']
        for j,line in enumerate(lines):
            f=PRIVATE/f'caption-{i}-{j}.txt';f.write_text(line)
            draw.append("drawtext=fontfile=/System/Library/Fonts/Menlo.ttc:textfile="+str(f)+":fontsize=22:fontcolor=white:x=12:y="+str(485+j*29)+":enable='between(t,"+str(start)+","+str(end)+")'")
    filters.append('[0:v]'+','.join(draw)+'[v]')
    cmd+=['-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-c:v','libx264','-preset','veryfast','-crf','25','-pix_fmt','yuv420p','-c:a','aac','-b:a','96k','-ar','48000','-ac','1','-t',str(duration),'-movflags','+faststart','-map_metadata','-1',str(output)];subprocess.run(cmd,check=True)
    d=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(output)]));streams={s['codec_type']:s for s in d['streams']};assert streams['video']['codec_name']=='h264' and streams['audio']['codec_name']=='aac';assert abs(float(d['format']['duration'])-duration)<.2
    result=subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(output),'-f','null','-'],capture_output=True,text=True);assert result.returncode==0 and not result.stderr.strip()
    public=[]
    for e in events:
        sample=subprocess.run(['ffmpeg','-hide_banner','-ss',str(e['start']),'-t','1.2','-i',str(output),'-vn','-af','volumedetect','-f','null','-'],capture_output=True,text=True,check=True);m=re.search(r'mean_volume: ([-0-9.]+) dB',sample.stderr);assert m and float(m[1])>-40
        public.append({k:e[k] for k in ('message','start','duration','kind')}|{'mean_db':float(m[1])})
    result=dict(video=str(output),sha256=sha(output),bytes=output.stat().st_size,duration=float(d['format']['duration']),embedded_voice='Kokoro Michael',events=public,strict_decode=True,new_pose_calls=0,new_training=0,scope='Exposed recording; known exercise and view supplied; experimental motion heuristic, no real-time validation.')
    (HERE/'MEDIA.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':render(sys.argv[1])
