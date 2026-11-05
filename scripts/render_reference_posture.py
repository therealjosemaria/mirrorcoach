"""Render a fitted-reference trace, never compute perception or coaching.

Trace JSON: label, source_sha256, model_sha256, voice, trace, scheduled.
Each trace row has timestamp, image_points, size, facing and prediction. Optional
transform maps delivered points back to native geometry. Prediction may be the
model's {position,posture} pair or its direct supplied-bottom posture output.
"""
import argparse
import bisect
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import textwrap

VOICE = 'Reed (English (US))'


def finite(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_trace(rows):
    previous = None
    for row in rows:
        t = row['timestamp']
        if not finite(t) or t < 0 or previous is not None and t <= previous:
            raise ValueError('Finite increasing source timestamps required')
        previous = t
    return [r['timestamp'] for r in rows]


def latest_past(rows, timestamp, maximum_age=.25):
    """No future interpolation; missing/stale evidence is not carried forward."""
    if not finite(timestamp) or not finite(maximum_age) or maximum_age < 0:
        raise ValueError('Finite clock and nonnegative maximum age required')
    times = validate_trace(rows)
    index = bisect.bisect_right(times, timestamp+1e-9)-1
    if index < 0 or timestamp-times[index] > maximum_age+1e-9:
        return None
    return rows[index]


def validate_schedule(events, duration, minimum_pause=2.):
    if not finite(duration) or duration <= 0 or not finite(minimum_pause) or minimum_pause < 0:
        raise ValueError('Positive duration and nonnegative pause required')
    previous = None
    for event in events:
        start,end = event['start'],event['end']
        if not all(map(finite,(start,end))) or not 0 <= start < end <= duration:
            raise ValueError('Finite source-bounded speech required')
        if previous is not None and start < previous+minimum_pause-1e-9:
            raise ValueError('Speech overlap or insufficient quiet gap')
        if not isinstance(event.get('message'), str) or not event['message'].strip():
            raise ValueError('Actual spoken words required')
        if 'evidence_time' in event and (not finite(event['evidence_time']) or event['evidence_time'] > start):
            raise ValueError('Cannot speak before evidence')
        previous = end


def active_cue(events, timestamp):
    active = [e for e in events if e['start'] <= timestamp < e['end']]
    if len(active) > 1:
        raise ValueError('Overlapping actual speech')
    return active[0] if active else None


def native_point(point, image_size, transform=None):
    if len(image_size) != 2 or not all(finite(v) and v > 0 for v in image_size):
        raise ValueError('Positive finite image dimensions required')
    if point is None or len(point) < 2 or not all(finite(v) for v in point[:2]):
        return None
    if not all(0 <= v <= 1 for v in point[:2]):
        return None
    x,y = point[0]*image_size[0],point[1]*image_size[1]
    if transform:
        sx,sy=transform['scale_xy'];px,py=transform['pad_left_top']
        cx,cy=transform['crop_xywh_native'][:2]
        if not all(map(finite,(sx,sy,px,py,cx,cy))) or min(sx,sy) <= 0:
            raise ValueError('Finite positive inverse transform required')
        x,y=(x-px)/sx+cx,(y-py)/sy+cy
        native=transform['native_size_wh']
        if not 0<=x<=native[0] or not 0<=y<=native[1]:return None
    return x,y


def display_point(point, native_size, area=(640,360), origin=(0,70)):
    if point is None:return None
    if not all(finite(v) and v > 0 for v in (*native_size,*area)):
        raise ValueError('Positive display/native dimensions required')
    scale=min(area[0]/native_size[0],area[1]/native_size[1])
    return (origin[0]+(area[0]-native_size[0]*scale)/2+point[0]*scale,
            origin[1]+(area[1]-native_size[1]*scale)/2+point[1]*scale)


def reference_ray(origin, length, angle, facing):
    if facing not in ('image_left','image_right') or not all(map(finite,(*origin,length,angle))) or length <= 0:
        raise ValueError('Explicit facing and finite ray geometry required')
    radians=math.radians(angle);sign=-1 if facing=='image_left' else 1
    return origin[0]+sign*length*math.sin(radians),origin[1]-length*math.cos(radians)


def posture_prediction(row):
    prediction=row.get('prediction') or {}
    return prediction.get('posture') or {} if 'posture' in prediction else prediction


def band_details(prediction):
    intervals=prediction.get('accepted_intervals') or []
    for bounds in intervals:
        if len(bounds)!=2 or not all(map(finite,bounds)) or bounds[0]>bounds[1]:
            raise ValueError('Ordered finite fitted intervals required')
    angle=prediction.get('measured_degrees')
    if angle is not None and not finite(angle):raise ValueError('Finite current angle required')
    if not intervals or angle is None:
        return dict(intervals=intervals,current=angle,delta=None,nearest=None)
    inside=any(lo<=angle<=hi for lo,hi in intervals)
    target=angle if inside else min((v for bounds in intervals for v in bounds),key=lambda v:abs(v-angle))
    return dict(intervals=intervals,current=angle,delta=angle-target,nearest=target)


def component_title(row):
    if row and row.get('component_scope')=='stance':
        return 'STANCE WIDTH | preserved reference'
    return 'TORSO | fitted reference matching'


def cue_evidence_label(cue):
    time=cue.get('evidence_time',cue['start'])
    label=f"Cue evidence {time:.2f}s"
    evidence=cue.get('evidence',{})
    posture=evidence.get('prediction') or {}
    if posture.get('measured_degrees') is not None:
        label+=f" | {posture['measured_degrees']:.2f} deg | reference match"
    elif 'relative_ratio' in evidence:
        label+=f" | width/reference {evidence['relative_ratio']:.3f}"
    elif 'hip_back_change_pixels' in evidence:
        label+=f" | hips back {evidence['hip_back_change_pixels']:.1f} px"
    return label


def probe(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))


def render(video, trace_path, output, work_dir, fps=15):
    from PIL import Image,ImageDraw,ImageFont
    video,trace_path,output,work_dir=map(Path,(video,trace_path,output,work_dir))
    data=json.loads(trace_path.read_text());rows=data['trace'];events=data['scheduled']
    if sha(video)!=data['source_sha256']:raise ValueError('Source hash mismatch')
    if not re.fullmatch('[0-9a-f]{64}',data.get('model_sha256','')):
        raise ValueError('Fitted candidate SHA256 required')
    if data.get('voice')!=VOICE:raise ValueError('Declared American male voice required')
    if not isinstance(fps,int) or isinstance(fps,bool) or not 1<=fps<=60:raise ValueError('Bounded integer render fps required')
    times=validate_trace(rows);info=probe(video);duration=float(info['format']['duration'])
    validate_schedule(events,duration)
    stream=next(s for s in info['streams'] if s['codec_type']=='video')
    native_size=[stream['width'],stream['height']]
    rotation=next((s.get('rotation',0) for s in stream.get('side_data_list',[]) if 'rotation' in s),0)
    if rotation%90:raise ValueError('Unresolved non-right-angle source orientation')
    if rotation%180:native_size.reverse()
    if times and times[-1]>duration+.1:raise ValueError('Trace extends beyond source')
    for row in rows:
        transform=row.get('transform')
        declared=transform['native_size_wh'] if transform else row.get('size',native_size)
        if list(declared)!=native_size:raise ValueError('Explicit trace-to-source geometry required')
        band_details(posture_prediction(row))
    for event in events:
        if sha(event['audio_path'])!=event['audio_sha256']:raise ValueError('Speech hash mismatch')
        speech_duration=float(probe(event['audio_path'])['format']['duration'])
        if abs(speech_duration-(event['end']-event['start']))>.12:raise ValueError('Actual speech duration/schedule mismatch')
    if output.exists():raise FileExistsError('Preserve existing output')
    work_dir.mkdir(parents=True,exist_ok=False);output.parent.mkdir(parents=True,exist_ok=True)
    silent=work_dir/'silent.webm'
    decoder=subprocess.Popen(['ffmpeg','-v','error','-i',str(video),'-vf',f'fps={fps},scale=640:360:force_original_aspect_ratio=decrease,pad=640:360:(ow-iw)/2:(oh-ih)/2','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],stdout=subprocess.PIPE)
    encoder=subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pixel_format','rgb24','-video_size','1120x640','-framerate',str(fps),'-i','pipe:0','-an','-c:v','libvpx-vp9','-crf','38','-b:v','0','-deadline','good','-cpu-used','4','-row-mt','1',str(silent)],stdin=subprocess.PIPE)
    try:
        try:font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',15);big=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',22)
        except OSError:font=big=ImageFont.load_default()
        index=0
        while True:
            pixels=decoder.stdout.read(640*360*3)
            if not pixels:break
            if len(pixels)!=640*360*3:raise ValueError('Incomplete source frame')
            t=index/fps;canvas=Image.new('RGB',(1120,640),'#0f172a');canvas.paste(Image.frombytes('RGB',(640,360),pixels),(0,70));draw=ImageDraw.Draw(canvas)
            draw.text((12,8),data.get('label','Fitted-reference posture replay')[:72],font=font,fill='white')
            draw.text((12,35),f'FULL SOURCE | {t:.2f}/{duration:.2f}s | normal speed',font=font,fill='#cbd5e1')
            at=bisect.bisect_right(times,t+1e-9)-1
            row=rows[at] if at>=0 and t-times[at]<=.25+1e-9 else None
            pred=posture_prediction(row) if row else {};bands=band_details(pred)
            def point(i):
                points=row.get('image_points') if row else None
                if not points or len(points)!=33:return None
                return display_point(native_point(points[i],row['size'],row.get('transform')),native_size)
            def line(a,b,color,width=2):
                if a is not None and b is not None:draw.line((a,b),fill=color,width=width)
            if row and row.get('component_scope')!='stance':
                points=[point(i) for i in (11,12,23,24)]
                if all(p is not None for p in points):
                    shoulder=tuple((points[0][j]+points[1][j])/2 for j in (0,1));hip=tuple((points[2][j]+points[3][j])/2 for j in (0,1));length=math.dist(shoulder,hip)
                    line(hip,shoulder,'#fde047',3);line(hip,(hip[0],hip[1]-length),'#cbd5e1')
                    if length>0:
                        for bounds in bands['intervals']:
                            for angle in bounds:line(hip,reference_ray(hip,length,angle,row['facing']),'#4ade80')
                        target=pred.get('target_degrees')
                        if target is not None:line(hip,reference_ray(hip,length,target,row['facing']),'#38bdf8',3)
                chain=(24,26,28) if row.get('selected_side')=='right' else (23,25,27)
                for a,b in zip(chain,chain[1:]):line(point(a),point(b),'#f472b6')
            if row and row.get('component_scope')=='stance':
                line(point(27),point(28),'#38bdf8',3)
            y=15
            def panel(text,color='white'):
                nonlocal y
                for part in textwrap.wrap(str(text),47):
                    if y>610:break
                    draw.text((655,y),part,font=font,fill=color);y+=21
                y+=6
            panel(component_title(row),'#93c5fd')
            panel('Blue=ankle width; known squat setup.' if row and row.get('component_scope')=='stance' else 'Yellow=current; green=reference regions; blue=target.','#cbd5e1')
            if row:
                panel(f"Evidence {row['timestamp']:.3f}s")
                if row.get('component_scope')=='stance':
                    panel('Known squat setup; stance-width guidance.')
                    panel(row.get('stance','No new stance judgement on this sample.'))
                else:
                    position=(row.get('prediction') or {}).get('position')
                    if isinstance(position,dict):
                        panel('Position: '+str(position.get('position') or 'rejected'))
                        panel('Position reason: '+str(position.get('reason','unspecified')))
                    if bands['current'] is not None:panel(f"Current inclination {bands['current']:.2f} deg")
                    panel('Accepted intervals: '+('; '.join(f'{lo:.2f} to {hi:.2f}' for lo,hi in bands['intervals']) or 'not available'))
                    if bands['delta'] is not None:panel(f"Deviation {bands['delta']:+.2f} deg from nearest accepted region")
                    if 'slack_degrees' in pred:panel(f"Calibration slack {pred['slack_degrees']:.2f} deg")
                    panel('Raw result: '+str(pred.get('outcome') or 'no decision'),'#4ade80' if pred.get('outcome')=='affirmation' else '#fbbf24')
                    panel('Reason: '+str(pred.get('reason','position not assessed')))
                    for n in pred.get('neighbours',[]):panel('Ref '+str(n.get('source_id','?'))+' / '+str(n.get('family','?')),'#cbd5e1')
                    for key in ('stance','hips'):
                        if row.get(key):panel(key+': '+str(row[key]))
            else:
                panel('Unassessed: no current trace evidence.','#94a3b8')
                panel('Original source remains visible; no stale state carried forward.','#94a3b8')
            draw.rectangle((0,430,639,639),fill='#172033');cue=active_cue(events,t)
            draw.text((12,445),'PT SPEAKING' if cue else 'COACHING PAUSE',font=font,fill='#cbd5e1')
            if cue:
                for j,part in enumerate(textwrap.wrap(cue['message'],40)):draw.text((12,477+j*30),part,font=big,fill='#fbbf24' if cue.get('outcome')=='adjustment' else '#86efac')
            if cue:
                draw.text((12,555),cue_evidence_label(cue),font=font,fill='#cbd5e1')
            draw.text((12,590),'American male English | naturally spaced coaching',font=font,fill='#cbd5e1')
            draw.text((12,615),'Assessed: stance width, hip-back start, torso inclination.',font=font,fill='#94a3b8')
            encoder.stdin.write(canvas.tobytes());index+=1
        encoder.stdin.close();decoder.stdout.close()
        if encoder.wait()!=0 or decoder.wait()!=0:raise ValueError('Full-source encode/decode failed')
    finally:
        for process in (decoder,encoder):
            if process.poll() is None:process.terminate();process.wait()
    output_duration=index/fps
    if abs(output_duration-duration)>.15:raise ValueError('Full source duration not retained')
    if any(event['end']>output_duration for event in events):
        raise ValueError('Rendered duration would truncate scheduled speech')
    command=['ffmpeg','-v','error','-n','-i',str(silent),'-f','lavfi','-t',str(output_duration),'-i','anullsrc=r=48000:cl=mono'];filters=[];mix=['[1:a]']
    for i,event in enumerate(events,2):
        command+=['-i',event['audio_path']];filters.append(f'[{i}:a]adelay={round(event["start"]*1000)}:all=1[a{i}]');mix.append(f'[a{i}]')
    filters.append(''.join(mix)+f'amix=inputs={len(mix)}:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]')
    command+=['-filter_complex',';'.join(filters),'-map','0:v','-map','[a]','-c:v','copy','-c:a','libvorbis','-q:a','2','-ar','48000','-ac','1','-t',str(output_duration),'-map_metadata','-1',str(output)]
    subprocess.run(command,check=True)
    decoded=subprocess.run(['ffmpeg','-v','error','-xerror','-err_detect','explode','-i',str(output),'-f','null','-'],capture_output=True,text=True)
    if decoded.returncode or decoded.stderr.strip():raise ValueError('Final strict decode failed: '+decoded.stderr)
    result=probe(output);audio=next(s for s in result['streams'] if s['codec_type']=='audio')
    if audio['codec_name']!='vorbis' or audio['sample_rate']!='48000':raise ValueError('Unexpected embedded audio')
    speech_windows=[]
    for event in events:
        measured=subprocess.run(['ffmpeg','-hide_banner','-ss',str(event['start']),'-t',str(min(2.,event['end']-event['start'])),'-i',str(output),'-vn','-af','volumedetect','-f','null','-'],capture_output=True,text=True,check=True)
        match=re.search(r'mean_volume: ([-\d.]+) dB',measured.stderr)
        if not match or float(match[1]) < -50:raise ValueError('Missing/inaudible exported speech window')
        speech_windows.append(dict(start=event['start'],end=event['end'],message=event['message'],mean_db=float(match[1])))
    receipt=dict(output=str(output.resolve()),sha256=sha(output),bytes=output.stat().st_size,
                 source_sha256=sha(video),trace_sha256=sha(trace_path),model_sha256=data.get('model_sha256'),
                 source_duration=duration,output_duration=float(result['format']['duration']),fps=fps,frames=index,
                 strict_decode_stderr=decoded.stderr,embedded_audio=True,voice=VOICE,standalone_audio_uploads=0,
                 input_trace_rows=len(rows),spoken_utterances=len(events),maximum_evidence_age=.25,
                 source_audio='Muted; supplied verified male coaching audio only',new_pose_calls=0)
    receipt['speech_windows']=speech_windows
    with (work_dir/'RENDER.json').open('x') as stream:json.dump(receipt,stream,indent=2)
    return receipt


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('video','trace','output','work-dir'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--fps',type=int,default=15);args=parser.parse_args()
    print(json.dumps(render(args.video,args.trace,args.output,args.work_dir,args.fps),indent=2))
