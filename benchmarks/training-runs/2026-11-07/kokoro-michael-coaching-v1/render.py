"""Replace only the spoken audio in a preserved coaching video."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate(events, original, duration):
    expected=original['intro_speech']+original['preserved_coaching']
    if len(events)!=8 or len(expected)!=8:raise ValueError('Eight exact cues are required')
    for i,(event,old) in enumerate(zip(events,expected)):
        if event['message']!=old['message'] or abs(event['start']-old['start'])>.0001:
            raise ValueError('Original cue text or timing changed')
        end=event['start']+event['duration']
        if end>duration or i+1<len(events) and end+1.2>events[i+1]['start']:
            raise ValueError('Spoken cue overlaps the next or video end')
        if i<4 and end>old['end']+.01:raise ValueError('Intro speech exceeds its existing caption')
    return True


def video_hash(path):
    out=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:v','-c','copy','-f','hash','-hash','sha256','-'],text=True)
    return out.strip()


def render(output):
    contract=json.loads((HERE/'CONTRACT.json').read_text());old=json.loads((ROOT/'benchmarks/training-runs/2026-11-07/squat-teaching-intro-v1/MEDIA.json').read_text());events=json.loads((ROOT/'benchmarks/private/kokoro-michael-coaching-v1/events.json').read_text());video=ROOT/contract['source_video'];output=Path(output)
    if digest(video)!=contract['source_sha256'] or output.exists():raise ValueError('Changed source or output already exists')
    validate(events,old,old['duration']);cmd=['ffmpeg','-v','error','-n','-i',str(video)]
    for row in events:cmd+=['-i',row['path']]
    cmd+=['-f','lavfi','-t',str(old['duration']),'-i','anullsrc=r=48000:cl=mono'];filters=[]
    for i,row in enumerate(events):filters.append(f'[{i+1}:a]aresample=48000,adelay={round(row["start"]*1000)}:all=1[a{i}]')
    filters.append('[9:a]'+''.join(f'[a{i}]' for i in range(8))+'amix=inputs=9:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]')
    cmd+=['-filter_complex',';'.join(filters),'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','96k','-ar','48000','-ac','1','-t',str(old['duration']),'-movflags','+faststart','-map_metadata','-1',str(output)];subprocess.run(cmd,check=True)
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(output)]));streams={x['codec_type']:x for x in info['streams']};assert streams['video']['codec_name']=='h264' and streams['audio']['codec_name']=='aac';assert abs(float(info['format']['duration'])-old['duration'])<.15
    before=video_hash(video);after=video_hash(output);assert before==after
    decoded=subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(output),'-f','null','-'],capture_output=True,text=True);assert decoded.returncode==0 and not decoded.stderr.strip()
    public=[]
    for row in events:
        sample=subprocess.run(['ffmpeg','-hide_banner','-ss',str(row['start']),'-t','1.2','-i',str(output),'-vn','-af','volumedetect','-f','null','-'],capture_output=True,text=True,check=True)
        m=re.search(r'mean_volume: ([-0-9.]+) dB',sample.stderr);assert m and float(m[1])>-40
        public.append({k:row[k] for k in ('message','start','duration','generation_seconds')}|{'mean_db':float(m[1])})
    result=dict(source_video=str(video),source_sha256=digest(video),video_stream_sha256=before,video_stream_exactly_preserved=True,output=str(output),output_sha256=digest(output),bytes=output.stat().st_size,duration=float(info['format']['duration']),voice='Kokoro-82M v1.0 ONNX, am_michael',embedded_audio=True,events=public,strict_decode=True,new_pose_calls=0,reference_refits=0,neural_updates=0)
    (HERE/'MEDIA.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':render(sys.argv[1])
