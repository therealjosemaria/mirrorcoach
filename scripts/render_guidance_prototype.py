"""Render offline posture-cue drafts with file-exported speech, never live audio."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import textwrap


def schedule_cues(cycles,minimum_interval=6.,repeat_interval=30.):
    schedule=[];last_time=None;last_text={};previous=-math.inf
    for cycle in cycles:
        t=cycle['generated_at'];measurement=cycle['measurement'];text=cycle['guidance']['candidate_text']
        if not math.isfinite(t) or t<previous:raise ValueError('Monotonic cue time required')
        previous=t
        if not measurement or not text:continue
        end=measurement['standing_reached']
        if not math.isfinite(end) or end>t or t-end>.75:continue
        if last_time is not None and t-last_time<minimum_interval:continue
        if text in last_text and t-last_text[text]<repeat_interval:continue
        schedule.append({'seconds':t,'text':text,'status':cycle['guidance']['status']})
        last_time=t;last_text[text]=t
    return schedule


def audio_duration(value):
    try:duration=float(value)
    except ValueError:raise RuntimeError('Speech export has no audio duration; check local speech-service access') from None
    if not math.isfinite(duration) or duration<=0:raise RuntimeError('Speech export must contain nonempty finite audio')
    return duration


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('video','guidance','output'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--label',required=True);args=parser.parse_args()
    import cv2
    import numpy as np
    report=json.loads(args.guidance.read_text())
    if hashlib.sha256(args.video.read_bytes()).hexdigest()!=report['video_sha256']:raise ValueError('Source/guidance identity mismatch')
    args.output.parent.mkdir(parents=True,exist_ok=True);work=args.output.with_suffix('');work.mkdir(exist_ok=True)
    cues=schedule_cues(report['cycles'])
    for i,cue in enumerate(cues):
        path=work/f'cue-{i}.aiff'
        subprocess.run(['/usr/bin/say','-r','185','-o',str(path),cue['text']],check=True,capture_output=True)
        cue['audio_seconds']=audio_duration(subprocess.check_output(['/opt/homebrew/bin/ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(path)]))
        cue['audio_file']=str(path)
    cap=cv2.VideoCapture(str(args.video));fps=cap.get(cv2.CAP_PROP_FPS);n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if not cap.isOpened() or abs(fps-16)>1e-6:raise ValueError('Prepared CFR16 video required')
    duration=max([n/fps]+[c['seconds']+c['audio_seconds']+.3 for c in cues]);frames=math.ceil(duration*fps);height=max(h,480);panel=390
    temporary=work/'silent-overlay.mp4';writer=cv2.VideoWriter(str(temporary),cv2.VideoWriter_fourcc(*'mp4v'),fps,(w+panel,height))
    if not writer.isOpened():raise ValueError('Video encoder unavailable')
    last=None
    for index in range(frames):
        if index<n:
            ok,last=cap.read()
            if not ok:raise ValueError('Input shorter than declared frame count')
        t=index/fps;canvas=np.full((height,w+panel,3),(30,25,20),np.uint8);y=(height-h)//2;canvas[y:y+h,:w]=last
        def text(line,y,color=(240,240,240)):
            cv2.putText(canvas,line,(w+12,y),cv2.FONT_HERSHEY_SIMPLEX,.45,color,1,cv2.LINE_AA)
        text('OFFLINE COACHING DRAFT',22,(135,220,255))
        for i,line in enumerate(textwrap.wrap(args.label,width=40)[:2]):text(line,47+i*19)
        text(f'Replay clock {t:.2f}s',95)
        if index>=n:text('CLIP ENDED - speech tail only',119,(150,200,255))
        available=[c for c in report['cycles'] if c['generated_at']<=t and c['measurement'] is not None]
        if available:
            current=available[-1];g=current['guidance'];m=current['measurement']
            for i,line in enumerate(textwrap.wrap(g['candidate_text'] or 'No supported cue for this cycle.',width=37)):text(line,157+i*23,(180,245,180))
            text('Scope: overall knee-bend range',285)
            text('Other form features unassessed',307)
            mean=(m['features_degrees']['left_knee_bend']+m['features_degrees']['right_knee_bend'])/2
            text(f'Measured range: {mean:.1f} estimated deg',339)
            d=current['tempo_seconds']
            if d:text(f"Down {d['descent']:.2f}s / up {d['ascent']:.2f}s",364)
            text('Reference: '+g.get('reference_source_id','unknown'),389)
        else:text('Awaiting fresh completed motion',157)
        text('Research suggestion, not expert-validated',height-38)
        text('Voice exported offline; no glasses test',height-17)
        writer.write(canvas)
    cap.release();writer.release()
    command=['/opt/homebrew/bin/ffmpeg','-v','error','-y','-i',str(temporary)]
    for c in cues:command+=['-i',c['audio_file']]
    if cues:
        filters=[f'[{i+1}:a]adelay={round(c["seconds"]*1000)}:all=1[a{i}]' for i,c in enumerate(cues)]
        filters.append(''.join(f'[a{i}]' for i in range(len(cues)))+f'amix=inputs={len(cues)}:duration=longest[audio]')
        command+=['-filter_complex',';'.join(filters),'-map','0:v','-map','[audio]','-c:a','aac']
    else:command+=['-an']
    command+=['-c:v','libx264','-crf','20','-t',str(frames/fps),'-movflags','+faststart',str(args.output)]
    subprocess.run(command,check=True,capture_output=True)
    subprocess.run(['/opt/homebrew/bin/ffmpeg','-v','error','-i',str(args.output),'-f','null','-'],check=True,capture_output=True)
    probe=json.loads(subprocess.check_output(['/opt/homebrew/bin/ffprobe','-v','error','-show_entries','stream=codec_type,nb_frames:format=duration','-of','json',str(args.output)]))
    assert int(next(s for s in probe['streams'] if s['codec_type']=='video')['nb_frames'])==frames
    if cues:assert any(s['codec_type']=='audio' for s in probe['streams'])
    metadata={'label':args.label,'role':'offline narrated posture-guidance research prototype; not training data',
              'source_video_sha256':report['video_sha256'],'guidance_report_sha256':hashlib.sha256(args.guidance.read_bytes()).hexdigest(),
              'sha256':hashlib.sha256(args.output.read_bytes()).hexdigest(),'bytes':args.output.stat().st_size,
              'original_duration_seconds':n/fps,'output_duration_seconds':frames/fps,'held_final_frame_for_speech_tail':frames>n,
              'speech_schedule':cues,'limits':'Text-to-speech rendered into saved video only. No capture-to-audible or trainer-validated correction-efficacy claim.'}
    args.output.with_suffix('.json').write_text(json.dumps(metadata,indent=2)+'\n');temporary.unlink();print(json.dumps(metadata,indent=2))


if __name__=='__main__':main()
