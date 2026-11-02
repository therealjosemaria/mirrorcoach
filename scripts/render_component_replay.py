"""Render clearly labelled diagnostic video; never use overlays as model inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import textwrap


def visible_records(records,t):
    return [r for r in records if r['fully_bounded_cycle'] and r['generated_at']<=t]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('video','report','output'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--label',required=True)
    args=parser.parse_args()
    import cv2
    import numpy as np
    report=json.loads(args.report.read_text())
    if hashlib.sha256(args.video.read_bytes()).hexdigest()!=report['video_sha256']:raise ValueError('Overlay/report source mismatch')
    cap=cv2.VideoCapture(str(args.video));fps=cap.get(cv2.CAP_PROP_FPS);w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if not cap.isOpened() or abs(fps-16)>1e-6:raise ValueError('Prepared CFR16 input required')
    args.output.parent.mkdir(parents=True,exist_ok=True);height=max(360,h);panel=340
    temporary=args.output.with_name(args.output.stem+'-temporary.mp4')
    writer=cv2.VideoWriter(str(temporary),cv2.VideoWriter_fourcc(*'mp4v'),fps,(w+panel,height))
    if not writer.isOpened():raise ValueError('Diagnostic encoder unavailable')
    history=[]
    for index,output in enumerate(report['outputs']):
        ok,frame=cap.read()
        if not ok:raise ValueError('Overlay input shorter than feature trace')
        t=output['seconds']
        if abs(t-index/fps)>1e-6:raise ValueError('Frame/trace clock mismatch')
        if report.get('input_transform')=='horizontal_flip_before_inference':frame=frame[:,::-1].copy()
        canvas=np.full((height,w+panel,3),(29,23,19),dtype=np.uint8)
        y=(height-h)//2;canvas[y:y+h,:w]=frame
        def text(line,y,color=(235,235,235)):
            cv2.putText(canvas,line,(w+12,y),cv2.FONT_HERSHEY_SIMPLEX,.43,color,1,cv2.LINE_AA)
        for j,line in enumerate(textwrap.wrap(args.label,width=38)[:3]):text(line,20+j*17)
        text(f'Clip time: {t:.3f}s',77)
        names={'descent':'lowering','bottom_hold':'bottom pause','ascent':'rising','standing':'standing','unknown':'tracking unavailable'}
        text('Phase: '+names.get(output['phase'],output['phase'])+' (estimate)',101,(255,210,145))
        value=output['posture']['distance'];text('Distance from reference:',129)
        text('unknown' if value is None else f'{value:.2f} - not a form score',149)
        records=visible_records(report['records'],t);text(f'Observed full endpoints: {len(records)}',177)
        if records:
            last=records[-1];d=last['refined_durations_seconds'];text('Last post-rep timing estimate:',205)
            text(f"Down {d['descent']:.2f}s / hold {d['bottom_hold']:.2f}s",226)
            text(f"Up {d['ascent']:.2f}s / total {d['total']:.2f}s",246)
            text(f"Summary emitted at {last['generated_at']:.3f}s",266)
        else:text('Post-rep timing pending',205)
        history.append(value);recent=history[-48:];finite=[v for v in recent if v is not None]
        top=height-66;bottom=height-18
        text('Reference distance, past 3 seconds',height-78)
        ceiling=max(1.,max(finite)) if finite else 1.
        points=[]
        for j,v in enumerate(recent):
            p=None if v is None else (w+14+round(j*310/47),bottom-round((bottom-top)*v/ceiling))
            if points and points[-1] is not None and p is not None:cv2.line(canvas,points[-1],p,(235,180,95),1)
            points.append(p)
        writer.write(canvas)
    extra,_=cap.read();cap.release();writer.release()
    if extra:raise ValueError('Overlay input longer than feature trace')
    subprocess.run(['/opt/homebrew/bin/ffmpeg','-v','error','-y','-i',str(temporary),'-an','-c:v','libx264','-crf','20','-movflags','+faststart',str(args.output)],check=True)
    subprocess.run(['/opt/homebrew/bin/ffmpeg','-v','error','-i',str(args.output),'-f','null','-'],check=True,capture_output=True)
    probe=json.loads(subprocess.check_output(['/opt/homebrew/bin/ffprobe','-v','error','-show_entries','format=duration:stream=nb_frames,width,height','-of','json',str(args.output)]))
    if int(probe['streams'][0]['nb_frames'])!=len(report['outputs']):raise ValueError('Rendered frame count mismatch')
    temporary.unlink()
    metadata={'display_name':args.label,'role':'diagnostic_overlay_only_not_training_input','source_video_sha256':report['video_sha256'],
              'component_report_sha256':hashlib.sha256(args.report.read_bytes()).hexdigest(),'sha256':hashlib.sha256(args.output.read_bytes()).hexdigest(),
              'bytes':args.output.stat().st_size,'probe':probe,'limits':'Causal component estimates/retrospective summaries, no validated form verdict or audible-latency claim.'}
    args.output.with_suffix('.json').write_text(json.dumps(metadata,indent=2)+'\n');print(json.dumps(metadata,indent=2))


if __name__=='__main__':main()
