"""Full-source visual replay of the causal coach; adapted from preserved renderer.

Uses the same cached geometry/criteria but reads placement state from the new
engine trace. Rendering never supplies model or coaching inputs.
"""
import math
import subprocess
import textwrap
from run import HERE, REPO, OLD, PRIVATE, load, sha, check_inputs
from run import generate  # importing the runner does not execute it


def probe(path):
    import json
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))


def module(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value)
    return value

import json

def render():
    from PIL import Image, ImageDraw, ImageFont
    c = check_inputs()
    plan = load(HERE / 'DECISIONS.json')
    geom = module('old_render_geometry', OLD / 'render_overlay.py')
    contract = load(OLD / 'CONTRACT.json')
    samples = load(OLD / 'MEASUREMENTS.json')['samples']
    poses = {p['id']: p for p in load(REPO / 'benchmarks/private/four-component-measurement-v2/POSE_TRACE.json')}
    source = PRIVATE / 'healthfx-original.mp4'
    duration = float(probe(source)['format']['duration'])
    fps = 15
    total = math.ceil(duration * fps)
    silent = PRIVATE / 'healthfx-three-components-silent.mp4'
    decoder = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', str(source), '-vf', 'fps=15,scale=640:360', '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1'], stdout=subprocess.PIPE)
    encoder = subprocess.Popen(['ffmpeg', '-v', 'error', '-n', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', '1120x640', '-framerate', '15', '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-crf', '26', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(silent)], stdin=subprocess.PIPE)
    font = ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', 15)
    big = ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', 22)
    reviews = []
    try:
        index = 0
        while True:
            data = decoder.stdout.read(640 * 360 * 3)
            if not data:
                break
            if len(data) != 640 * 360 * 3:
                raise ValueError('Incomplete source frame')
            t = index / fps
            im = Image.new('RGB', (1120, 640), '#0f172a')
            im.paste(Image.frombytes('RGB', (640, 360), data), (0, 70))
            draw = ImageDraw.Draw(im)
            draw.text((12, 8), 'Healthfx - Body Squat, a physiotherapy perspective', font=font, fill='white')
            draw.text((12, 35), f'FULL ORIGINAL | {t:.2f}/{duration:.2f}s | normal speed', font=font, fill='#cbd5e1')
            sample = geom.latest_past(samples, t) if geom.valid_view_time(t) else None
            pose = poses[sample['id']] if sample else None
            def point(j):
                if not pose: return None
                p = geom.native_point(pose['image_points'][j], pose['view'], pose['image_size'])
                return (p[0], p[1] + 70) if p else None
            def line(a, b, color, dashed=False):
                if a is None or b is None: return
                for x, y in geom.dashed_segments(a, b) if dashed else [(a, b)]: draw.line((x, y), fill=color, width=3)
            if sample and sample['view'] == 'front':
                a, b, l, r = [point(j) for j in (11, 12, 27, 28)]
                if all(p is not None for p in (a,b,l,r)):
                    sy=(a[1]+b[1])/2; ay=(l[1]+r[1])/2; centre=(l[0]+r[0])/2
                    width=contract['stance_reference_ratio']*abs(a[0]-b[0])
                    line((a[0],sy),(b[0],sy),'#38bdf8');line((l[0],ay),(r[0],ay),'#fde047')
                    line((centre-width/2,ay+12),(centre+width/2,ay+12),'#4ade80',True)
            elif sample:
                a,b,l,r=[point(j) for j in (11,12,23,24)]
                if all(p is not None for p in (a,b,l,r)):
                    shoulder=((a[0]+b[0])/2,(a[1]+b[1])/2);hip=((l[0]+r[0])/2,(l[1]+r[1])/2)
                    length=math.dist(hip,shoulder)
                    line(hip,shoulder,'#fde047');line(hip,(hip[0],hip[1]-length),'#cbd5e1',True)
                    for angle in (contract['torso_criterion']['minimum_degrees'],contract['torso_criterion']['maximum_degrees']):
                        line(hip,geom.reference_ray(hip,length,angle),'#64748b',True)
                    line(hip,geom.reference_ray(hip,length,contract['torso_criterion']['target_degrees']),'#4ade80',True)
                for j,k in ((23,25),(25,27)):line(point(j),point(k),'#f472b6')
            y=18
            def panel(text, color='white'):
                nonlocal y
                for textline in textwrap.wrap(text,47):
                    draw.text((655,y),textline,font=font,fill=color);y+=22
                y+=8
            panel('MEASUREMENT-DRIVEN COACH','#93c5fd')
            panel('Selected reference bands, not a population bell curve.','#cbd5e1')
            if sample:
                panel(f"Latest past evidence: {sample['source_pts_seconds']:.2f}s")
                if sample['view']=='front':
                    v=sample['stance'];panel('STANCE: raw geometry')
                    panel(f"Ratio {v['ratio']:.3f}; target1.427; band1.284-1.570")
                    panel(f"Relative {v['relative_ratio']:.3f}; {'WITHIN' if v['match'] else 'OUTSIDE'} raw band",'#4ade80' if v['match'] else '#fbbf24')
                    policy_row=next((r for r in reversed(plan['trace']) if r['timestamp']<=t),None)
                    state=policy_row['raw'].get('stance',{}).get('retained_relationship') if policy_row else None
                    panel('Coach placement state: '+str(state or 'awaiting confirmation / reset'))
                else:
                    tr=sample['torso'];hp=sample['hips']
                    panel('TORSO: hip-to-shoulder inclination')
                    if tr['angle_degrees'] is not None:panel(f"Current {tr['angle_degrees']:.2f} degrees; reference27.02")
                    panel('Low-position band23.55-30.64 degrees')
                    panel('Raw low-core '+('WITHIN' if tr['match'] else 'OUTSIDE') if tr['eligible'] else 'Position not compared now', '#4ade80' if tr['match'] else '#cbd5e1')
                    panel('HIP START: first admitted bending sample')
                    observed=[h for h in plan['hip_start_observations'] if h['source_seconds']<=t and h['rep_id']==sample['rep_id']]
                    panel('Observed backward start' if observed else 'No start observation for this rep yet')
                    if hp['hip_back_pixels'] is not None:panel(f"Raw offset {hp['hip_back_pixels']:+.2f}px; bend {hp['knee_bend_change']:.1f}deg")
                    panel('Later offset is not a new hip-start verdict.','#cbd5e1')
            else:
                panel('No cached assessment at this time.','#94a3b8')
                panel('Intro / transition / later variation; original video remains visible.','#94a3b8')
            rep,complete=geom.current_rep(load(OLD/'PER_REP.json')['reps'],t)
            if rep and t<=72.8:
                panel(f"Rep {rep['rep_id']}: {'complete' if complete else 'rolling raw matches'}",'#93c5fd')
                for component in ('stance','torso'):
                    counts=geom.rolling_counts(samples,rep['rep_id'],t,component)
                    panel(f"{component}: {counts['accepted']}/{counts['eligible']} matches" if counts['expected'] else component+': different view/position')
            draw.rectangle((0,430,639,639),fill='#172033')
            cue=geom.active_cue(plan['scheduled'],t)
            draw.text((12,445),'PT SPEAKING' if cue else 'COACHING PAUSE',font=font,fill='#cbd5e1')
            if cue:
                for j,textline in enumerate(textwrap.wrap(cue['message'],40)):
                    draw.text((12,478+j*30),textline,font=big,fill='#fbbf24' if cue['outcome']=='adjustment' else '#86efac')
            draw.text((12,590),'American male: Reed | feet direction deferred',font=font,fill='#cbd5e1')
            draw.text((12,615),'Offline; supplied view/position context. Not a safety score.',font=font,fill='#94a3b8')
            if any(abs(t-v)<1/(2*fps) for v in (0,49,55.2,65.2,70.6,90)):
                path=PRIVATE/f'review-{t:.2f}.png';im.save(path);reviews.append(str(path))
            encoder.stdin.write(im.tobytes());index+=1
        encoder.stdin.close();decoder.stdout.close()
        if encoder.wait()!=0 or decoder.wait()!=0:raise ValueError('Encode/decode failed')
    finally:
        for proc in (decoder,encoder):
            if proc.poll() is None:proc.terminate();proc.wait()
    if abs(index/fps-duration)>.1:raise ValueError('Entire source duration not retained')
    output=PRIVATE/'healthfx-full-three-component-american-male.mp4'
    command=['ffmpeg','-v','error','-n','-i',str(silent),'-f','lavfi','-t',str(index/fps),'-i','anullsrc=r=44100:cl=mono']
    filters=[];inputs=['[1:a]']
    for i,e in enumerate(plan['scheduled'],2):
        if sha(e['audio_path'])!=e['audio_sha256']:raise ValueError('Speech changed')
        command+=['-i',e['audio_path']];filters.append(f'[{i}:a]adelay={round(e["start"]*1000)}:all=1[a{i}]');inputs.append(f'[a{i}]')
    filters.append(''.join(inputs)+f'amix=inputs={len(inputs)}:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]')
    command+=['-filter_complex',';'.join(filters),'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','96k','-t',str(index/fps),'-movflags','+faststart',str(output)]
    subprocess.run(command,check=True)
    subprocess.run(['ffmpeg','-v','error','-i',str(output),'-f','null','-'],check=True)
    check_inputs()
    with (HERE/'MEDIA.json').open('x') as f:
        json.dump(dict(output=str(output),sha256=sha(output),bytes=output.stat().st_size,source_sha256=sha(source),source_duration=duration,frames=index,fps=fps,probe=probe(output),reviews=reviews,source_audio='Muted so only requested American male coaching is heard',new_pose_calls=0,training_updates=0),f,indent=2)
    print(str(output))
