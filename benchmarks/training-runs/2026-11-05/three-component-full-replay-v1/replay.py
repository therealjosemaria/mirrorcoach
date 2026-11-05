"""Entire-source cached replay with scoped measurements and male narration."""
import datetime
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import textwrap

from mirrorcoach.coaching_queue import schedule
from mirrorcoach.locked_hip_leg import LockedHipLeg

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
OLD = HERE.parents[1] / '2026-11-04/four-component-measurement-v2'
PRIVATE = REPO / 'benchmarks/private/three-component-full-replay-v1'


def load(path):
    return json.loads(Path(path).read_text())


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def probe(path):
    return json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)]))


def check_inputs():
    c = load(HERE / 'CONTRACT.json')
    elapsed = (datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(c['started_at_utc'])).total_seconds()
    if not 0 <= elapsed < c['caps']['wall_minutes'] * 60:
        raise ValueError('Replay budget expired')
    for path, digest in c['protected'].items():
        if sha(REPO / path) != digest:
            raise ValueError('Protected input changed: ' + path)
    return c


def prepare():
    c = check_inputs()
    contract = load(OLD / 'CONTRACT.json')
    samples = load(OLD / 'MEASUREMENTS.json')['samples']
    poses = load(REPO / 'benchmarks/private/four-component-measurement-v2/POSE_TRACE.json')
    start = module('hip_start_full_replay', HERE.parent / 'hip-start-repair-v1/hip_start.py')
    hip_observations = []
    for rep in contract['rep_windows']:
        if rep['view'] == 'front':
            continue
        rows = sorted([r for r in poses if r['view'] == 'side' and rep['source_window'][0] <= r['source_pts_seconds'] <= rep['source_window'][1]], key=lambda r: r['source_pts_seconds'])
        leg = LockedHipLeg(rows[0]['image_points'], rows[0]['image_size'], contract['hip_measure_rules'])
        policy = start.HipStartGuidance(leg.setup_measurement, facing='image_left')
        for row in rows:
            if row['source_pts_seconds'] > rep['bottom_reached'][1]:
                break
            try:
                output = policy.update(leg.measure(row['image_points'], row['image_size']))
            except ValueError:
                continue
            if output:
                hip_observations.append(dict(rep_id=rep['id'], source_seconds=row['source_pts_seconds'], selected_side=leg.side, **output))
                break
    if len(hip_observations) != 2 or any(r['outcome'] != 'affirmation' for r in hip_observations):
        raise ValueError('Hip start does not support expected observed guidance; stop')
    torso = next(r for r in samples if r['dense_rate_sample'] and r['torso']['eligible'] and r['torso']['match'])
    candidates = [dict(id='stance-adjust', component='stance', outcome='adjustment', message=samples[0]['stance']['message'], evidence_time=49., valid_until=53.4),
                  dict(id='stance-affirm', component='stance', outcome='affirmation', message='Good. Keep your feet at that width.', evidence_time=54.4, valid_until=63.3),
                  dict(id='hip-start-short', component='hips', outcome='affirmation', message='Good. You moved your hips back.', evidence_message=hip_observations[0]['message'], evidence_time=hip_observations[0]['source_seconds'], valid_until=72.8),
                  dict(id='torso-affirm', component='torso', outcome='affirmation', message=torso['torso']['message'], evidence_time=torso['source_pts_seconds'], valid_until=72.8)]
    for event in candidates:
        audio = PRIVATE / (event['id'] + '.aiff')
        if audio.exists():
            reuse = load(HERE / 'INITIAL_AUDIO_SCHEDULE_LIMIT.json')['audio']
            if event['id'] not in reuse or sha(audio) != reuse[event['id']]['sha256']:
                raise ValueError('Existing audio is not verified for reuse')
        else:
            subprocess.run(['say', '-v', c['voice'], '-r', str(c['speech_rate_wpm']), '-o', str(audio), event['message']], check=True)
        event['duration_seconds'] = float(probe(audio)['format']['duration'])
        event['audio_path'] = str(audio)
        event['audio_sha256'] = sha(audio)
    queued = schedule(candidates, 49., 72.8, pause_seconds=c['pause_seconds'])
    if len(queued['scheduled']) != 4 or queued['discarded']:
        raise ValueError('All four grounded cues must fit; do not extend source')
    summary = load(OLD / 'PER_REP.json')
    reps = [{**r, 'components': {k: v for k, v in r['components'].items() if k in ('stance', 'torso')}} for r in summary['reps']]
    result = dict(**queued, hip_start_observations=hip_observations, raw_per_rep=reps,
                  bands=dict(stance_ratio=contract['stance_reference_ratio'], stance_relative_tolerance=.1, torso=contract['torso_criterion']),
                  rate_meaning='Raw criterion matches, not coaching accuracy or population bell curve. Hip start is one observation per side rep, not a per-frame band.',
                  coverage=dict(measurements_source_seconds=[49., 72.8], source_video_seconds=float(probe(PRIVATE / 'healthfx-original.mp4')['format']['duration'])),
                  voice=c['voice'], new_pose_calls=0, training_updates=0)
    with (HERE / 'DECISIONS.json').open('x') as f:
        json.dump(result, f, indent=2)
    print(json.dumps({'cue_schedule': [{k: e[k] for k in ('message', 'start', 'end')} for e in queued['scheduled']], 'hip_starts': hip_observations}))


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
            panel('THREE-COMPONENT EVIDENCE','#93c5fd')
            panel('Selected reference bands, not a population bell curve.','#cbd5e1')
            if sample:
                panel(f"Latest past evidence: {sample['source_pts_seconds']:.2f}s")
                if sample['view']=='front':
                    v=sample['stance'];panel('STANCE: raw geometry')
                    panel(f"Ratio {v['ratio']:.3f}; target1.427; band1.284-1.570")
                    panel(f"Relative {v['relative_ratio']:.3f}; {'WITHIN' if v['match'] else 'OUTSIDE'} raw band",'#4ade80' if v['match'] else '#fbbf24')
                    panel('Confirmed setup: '+('narrow - adjust' if t<54.4 else 'matching - retain until turn'))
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
            draw.text((12,615),'Offline replay; reference matches are not safety scores.',font=font,fill='#94a3b8')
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


if __name__=='__main__':
    import sys
    {'prepare':prepare,'render':render}[sys.argv[1]]()
