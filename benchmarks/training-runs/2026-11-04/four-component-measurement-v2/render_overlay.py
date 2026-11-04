"""Past-only mathematical review overlay. No detection,coaching or audio synthesis."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import textwrap
import time

COMPONENTS=('stance','feet','hips','torso')
WIDTH,HEIGHT=1120,640
VIDEO_TOP=60


def latest_past(rows,t,max_age=.25):
    eligible=[r for r in rows if r.get('dense_rate_sample') and r['source_pts_seconds']<=t+1e-9]
    if not eligible:return None
    row=max(eligible,key=lambda r:r['source_pts_seconds'])
    return row if t-row['source_pts_seconds']<=max_age+1e-9 else None


def valid_view_time(t):
    return not (63.3<=t<64.2 or t>72.0)


def native_point(point,view,image_size):
    if point is None or len(point)<2:return None
    x,y=point[:2]
    if not all(math.isfinite(v) for v in (x,y)):raise ValueError('Nonfinite image point')
    if not (0<=x<=1 and 0<=y<=1):return None
    if view=='front':
        if list(image_size)!=[640,360]:raise ValueError('Unexpected front geometry')
        return (x*640,y*360)
    if view=='side':
        if list(image_size)!=[384,192]:raise ValueError('Unexpected side geometry')
        return ((x*384-21)/(341/640),y*192/(192/360))
    raise ValueError('Unsupported view')


def reference_ray(origin,length,degrees):
    """Image-left-facing forward-positive inclination from image-up."""
    angle=math.radians(degrees)
    return (origin[0]-length*math.sin(angle),origin[1]-length*math.cos(angle))


def dashed_segments(start,end,dash=7,gap=5):
    if dash<=0 or gap<0:raise ValueError('Positive dash and nonnegative gap required')
    dx,dy=end[0]-start[0],end[1]-start[1];length=math.hypot(dx,dy)
    if not length:return []
    segments=[];at=0
    while at<length:
        finish=min(length,at+dash)
        segments.append(((start[0]+dx*at/length,start[1]+dy*at/length),(start[0]+dx*finish/length,start[1]+dy*finish/length)))
        at+=dash+gap
    return segments


def rolling_counts(samples,rep_id,t,component):
    rows=[r[component] for r in samples if r.get('dense_rate_sample') and r.get('rep_id')==rep_id and r['source_pts_seconds']<=t+1e-9]
    expected=[r for r in rows if r.get('view_phase_expected') and not r.get('precondition_excluded')]
    observed=[r for r in expected if r.get('eligible')]
    accepted=sum(r.get('match') is True for r in observed)
    return dict(expected=len(expected),eligible=len(observed),accepted=accepted,
                rejected=sum(r.get('match') is False for r in observed),unavailable=len(expected)-len(observed))


def current_rep(reps,t):
    active=[r for r in reps if r['source_window'][0]<=t<=r['source_window'][1]]
    if active:return max(active,key=lambda r:r['source_window'][0]),False
    past=[r for r in reps if r['source_window'][1]<t]
    return (max(past,key=lambda r:r['source_window'][1]),True) if past else (None,False)


def active_cue(scheduled,t):
    rows=[r for r in scheduled if r['start']<=t<r['end']]
    if len(rows)>1:raise ValueError('Overlapping actual cue schedule')
    return rows[0] if rows else None


def metric_status(value):
    if not value.get('eligible'):return 'N/A: '+str(value.get('reason') or 'not eligible'),'#94a3b8'
    if value.get('match') is True:return 'WITHIN selected criterion','#4ade80'
    if value.get('match') is False:return 'OUTSIDE selected criterion','#fbbf24'
    return 'N/A: no comparison','#94a3b8'


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def render(root):
    # Imports deliberately lazy:standard-library geometry tests need no imaging runtime.
    from PIL import Image,ImageDraw,ImageFont
    root=Path(root);repo=Path(__file__).resolve().parents[4]
    schedule_path=root/'SCHEDULE.json'
    if not schedule_path.exists():raise FileNotFoundError('Actual SCHEDULE.json required;no invented cue fallback')
    contract=json.loads((root/'CONTRACT.json').read_text())
    samples=json.loads((root/'MEASUREMENTS.json').read_text())['samples']
    reps=json.loads((root/'PER_REP.json').read_text())['reps']
    scheduled=json.loads(schedule_path.read_text())['scheduled']
    private=repo/'benchmarks/private/four-component-measurement-v2'
    trace=json.loads((private/'POSE_TRACE.json').read_text())
    pose_by_id={r['id']:r for r in trace}
    if any(r['id'] not in pose_by_id for r in samples):raise ValueError('Measurement/pose identity mismatch')
    start,end=contract['voice_policy']['presentation_source_seconds']
    if [start,end]!=[49.0,72.8]:raise ValueError('Frozen presentation changed')
    for row in scheduled:
        if not start<=row['start']<row['end']<=end:raise ValueError('Schedule must use absolute source clock within presentation')
    for a,b in zip(sorted(scheduled,key=lambda r:r['start']),sorted(scheduled,key=lambda r:r['start'])[1:]):
        if b['start']<a['end']:raise ValueError('Actual scheduled utterances overlap')
    source=repo/'benchmarks/private/four-component-set-replay-v1/healthfx-full-demonstrations-35-85.mp4'
    output=private/'healthfx-mathematical-overlay-silent.mp4'
    if output.exists():raise FileExistsError('Preserve existing rendered output')
    fps=15;frame_count=round((end-start)*fps)
    def font(size):
        try:return ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',size)
        except OSError:return ImageFont.load_default()
    small,normal,big=font(13),font(15),font(23)
    decoder=subprocess.Popen(['ffmpeg','-v','error','-ss',str(start-35),'-i',str(source),'-t',str(end-start),
        '-vf','fps=15,scale=640:360','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],stdout=subprocess.PIPE)
    encoder=subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pixel_format','rgb24',
        '-video_size',f'{WIDTH}x{HEIGHT}','-framerate',str(fps),'-i','pipe:0','-an','-c:v','libx264','-crf','26',
        '-pix_fmt','yuv420p','-movflags','+faststart',str(output)],stdin=subprocess.PIPE)
    started=time.monotonic();review_paths=[];review_times=[49.0,55.2,61.0,63.6,66.8,70.8,72.4]
    try:
        for index in range(frame_count):
            data=decoder.stdout.read(640*360*3)
            if len(data)!=640*360*3:raise RuntimeError('Source ended before frozen presentation')
            t=start+index/fps;im=Image.new('RGB',(WIDTH,HEIGHT),'#0f172a');im.paste(Image.frombytes('RGB',(640,360),data),(0,VIDEO_TOP));draw=ImageDraw.Draw(im)
            draw.text((12,8),'Healthfx - continuous unloaded squats',font=normal,fill='white')
            draw.text((12,31),f'Source {t:06.2f}s | normal speed | latest-past 5Hz evidence',font=small,fill='#cbd5e1')
            sample=latest_past(samples,t) if valid_view_time(t) else None
            pose=pose_by_id[sample['id']] if sample else None
            def point(j):
                if not pose or not pose.get('image_points'):return None
                q=native_point(pose['image_points'][j],pose['view'],pose['image_size'])
                return None if q is None else (q[0],q[1]+VIDEO_TOP)
            def line(a,b,color,width=2,dashed=False):
                if a is None or b is None:return
                for p,q in dashed_segments(a,b) if dashed else [(a,b)]:draw.line((p,q),fill=color,width=width)
            if sample and pose:
                if sample['view']=='front':
                    a,b=point(11),point(12);left,right=point(27),point(28)
                    if all(q is not None for q in [a,b,left,right]):
                        sy=(a[1]+b[1])/2;ay=(left[1]+right[1])/2
                        line((a[0],sy),(b[0],sy),'#38bdf8',3)
                        line((left[0],ay),(right[0],ay),'#fde047',3)
                        centre=(left[0]+right[0])/2;target=contract['stance_reference_ratio']*abs(a[0]-b[0])
                        line((centre-target/2,ay+13),(centre+target/2,ay+13),'#4ade80',3,True)
                    for heel,toe in [(29,31),(30,32)]:
                        p,q=point(heel),point(toe);line(p,q,'#f472b6',3)
                        if q:draw.ellipse((q[0]-3,q[1]-3,q[0]+3,q[1]+3),fill='#f472b6')
                else:
                    a,b,c,d=point(11),point(12),point(23),point(24)
                    if all(q is not None for q in [a,b,c,d]):
                        shoulder=((a[0]+b[0])/2,(a[1]+b[1])/2);hip=((c[0]+d[0])/2,(c[1]+d[1])/2)
                        length=max(55,math.dist(shoulder,hip));eligible=sample['torso'].get('eligible')
                        color='#fde047' if eligible else '#94a3b8'
                        line(hip,shoulder,color,3);line(hip,(hip[0],hip[1]-length),'#cbd5e1',1,True)
                        line(hip,reference_ray(hip,length,contract['torso_criterion']['target_degrees']),'#4ade80' if eligible else '#64748b',2,True)
                        current=sample['torso'].get('angle_degrees')
                        if current is not None:
                            endpoint=math.degrees(math.atan2(shoulder[1]-hip[1],shoulder[0]-hip[0]));draw.arc((hip[0]-28,hip[1]-28,hip[0]+28,hip[1]+28),min(-90,endpoint),max(-90,endpoint),fill=color,width=2)
                            draw.text((hip[0]+12,hip[1]-24),f'{current:.1f} deg',font=small,fill=color)
                    for j,k in [(23,25),(25,27)]:line(point(j),point(k),'#f472b6' if sample['hips'].get('eligible') else '#64748b',2)
            y=12
            def panel(text,color='white'):
                nonlocal y
                for row in textwrap.wrap(text,49) or ['']:
                    draw.text((655,y),row,font=normal,fill=color);y+=20
            panel('CURRENT MEASUREMENTS')
            if sample:panel(f"Evidence {sample['source_pts_seconds']:.3f}s | {sample['view']}",'#cbd5e1')
            else:panel('N/A - turn/reset/no current sample','#94a3b8')
            for component,title in [('stance','STANCE WIDTH'),('feet','FOOT DIRECTION'),('hips','HIP MOVEMENT'),('torso','TORSO INCLINATION')]:
                y+=9;panel(title,'#93c5fd');v=sample[component] if sample else {};status,color=metric_status(v);panel(status.replace('_',' '),color)
                data_color='white' if v.get('eligible') else '#94a3b8'
                if component=='stance' and v.get('ratio') is not None:
                    panel(f"current {v['ratio']:.3f} | target {contract['stance_reference_ratio']:.3f}",data_color)
                    ref=contract['stance_reference_ratio'];tol=contract['stance_relative_tolerance']
                    panel(f"band {ref*(1-tol):.3f}-{ref*(1+tol):.3f} | delta {(v['relative_ratio']-1)*100:+.1f}%",data_color)
                elif component=='feet' and v.get('left_outward') is not None:
                    panel(f"outward L {v['left_outward']:+.3f} R {v['right_outward']:+.3f}",data_color)
                    panel('Both >0; estimated body-plane components. Not yaw degrees.',data_color)
                elif component=='hips' and v.get('hip_back_pixels') is not None:
                    panel(f"hip back {v['hip_back_pixels']:+.2f} model px",data_color)
                    panel(f"prefix bend {v['knee_bend_change']:+.1f} deg; gate >=10; back >0",data_color)
                elif component=='torso' and v.get('angle_degrees') is not None:
                    panel(f"current {v['angle_degrees']:.2f} deg | ref 27.02",data_color)
                    panel('low-position band 23.55-30.64 deg; other phases unscored.',data_color)
            draw.text((655,606),'Criterion match, not safety/model accuracy.',font=small,fill='#94a3b8')
            draw.text((655,624),'Yellow=current; green dashed=reference.',font=small,fill='#cbd5e1')
            draw.rectangle((0,420,639,639),fill='#172033');cue=active_cue(scheduled,t)
            draw.text((12,430),'ACTUAL COACHING MESSAGE' if cue else 'COACHING PAUSE',font=small,fill='#cbd5e1')
            if cue:
                for j,row in enumerate(textwrap.wrap(cue['message'],43)):
                    draw.text((12,452+j*29),row,font=big,fill='#fbbf24' if cue.get('outcome')=='adjustment' else '#86efac')
            rep,complete=current_rep(reps,t);table_y=520
            if rep:
                draw.text((12,table_y),f"Rep {rep['rep_id']} | {'completed' if complete else 'rolling, past observations only'}",font=small,fill='white')
                for j,component in enumerate(COMPONENTS):
                    count=rolling_counts(samples,rep['rep_id'],t,component)
                    label=f"{component:6s}: {count['accepted']}/{count['eligible']} matched; coverage {count['eligible']}/{count['expected']}"
                    if not count['expected']:label=f'{component:6s}: N/A for this view/phase so far'
                    draw.text((12,table_y+20+j*18),label,font=small,fill='#cbd5e1')
            else:draw.text((12,table_y),'Setup / between reviewed repetition windows',font=small,fill='#cbd5e1')
            if any(abs(t-target)<1/(2*fps) for target in review_times):
                path=private/f'overlay-review-{t:.3f}.png';im.save(path);review_paths.append(str(path))
            encoder.stdin.write(im.tobytes())
        encoder.stdin.close();decoder.stdout.close()
        if encoder.wait()!=0 or decoder.wait()!=0:raise RuntimeError('Overlay encode/decode failed')
    finally:
        if encoder.poll() is None:encoder.terminate();encoder.wait()
        if decoder.poll() is None:decoder.terminate();decoder.wait()
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(output)],text=True))
    if len(probe['streams'])!=1 or probe['streams'][0]['codec_type']!='video' or int(probe['streams'][0]['nb_frames'])!=frame_count:raise RuntimeError('Unexpected rendered stream/frame count')
    receipt=dict(output=str(output),sha256=sha(output),bytes=output.stat().st_size,frames=frame_count,fps=fps,
        source_window=[start,end],source_clock_offset=35,normal_speed=True,audio_streams=0,
        temporal_policy='Latestpastdense5Hzsample<=currenttime,maxage0.25s;nointerpolation;turn/resetoverlaydisabled.',
        no_future_per_rep_counts=True,new_model_calls=0,render_seconds=time.monotonic()-started,
        reviews=review_paths,inputs={str(p):sha(p) for p in [root/'CONTRACT.json',root/'MEASUREMENTS.json',root/'PER_REP.json',schedule_path,private/'POSE_TRACE.json',source]})
    with (root/'RENDER_RECEIPT.json').open('x') as f:json.dump(receipt,f,indent=2)
    print(json.dumps(dict(rendered=True,output=str(output),frames=frame_count,audio=False)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,required=True);render(parser.parse_args().root)
