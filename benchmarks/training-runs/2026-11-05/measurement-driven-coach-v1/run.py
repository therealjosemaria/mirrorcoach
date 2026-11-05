"""Use cached perception with supplied contexts; generate cue times from evidence."""
import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

from mirrorcoach.coaching_queue import schedule
from mirrorcoach.locked_hip_leg import LockedHipLeg
from mirrorcoach.offline_squat_coach import OfflineSquatCoach
from mirrorcoach.stance_reference import measure as stance_measure

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
OLD = HERE.parents[1] / '2026-11-04/four-component-measurement-v2'
PRIOR = HERE.parent / 'three-component-full-replay-v1'
PRIVATE = REPO / 'benchmarks/private/measurement-driven-coach-v1'


def load(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_inputs():
    card = load(HERE / 'CONTRACT.json')
    elapsed = (datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(card['started_at_utc'])).total_seconds()
    if not 0 <= elapsed < card['caps']['wall_minutes']*60:
        raise ValueError('Current execution budget expired')
    for path,digest in card['protected'].items():
        if sha(REPO/path) != digest:
            raise ValueError('Protected input changed: '+path)
    return card


def observations(samples=None):
    """No previous outcomes/messages enter the coach, only geometry/admission."""
    contract=load(OLD/'CONTRACT.json')
    if samples is None:
        samples=load(OLD/'MEASUREMENTS.json')['samples']
    poses={r['id']:r for r in load(REPO/'benchmarks/private/four-component-measurement-v2/POSE_TRACE.json')}
    source_labels=load(HERE.parent/'stance-continuity-v1/evaluation/SOURCE_LABELS.json')
    turn=next(r['source_seconds'][0] for r in source_labels['intervals'] if r['state']=='real_turn_repositioning')
    side_reps={r['id']:r for r in contract['rep_windows'] if r['view']!='front'}
    legs={}
    # Anchors and context labels are supplied, not inferred or scored as automation.
    for identity,rep in side_reps.items():
        setup=min((p for p in poses.values() if p['view']=='side' and rep['source_window'][0]<=p['source_pts_seconds']<=rep['source_window'][1]),key=lambda p:p['source_pts_seconds'])
        legs[identity]=LockedHipLeg(setup['image_points'],setup['image_size'],contract['hip_measure_rules'])
    for row in sorted(samples,key=lambda r:r['source_pts_seconds']):
        if not row['dense_rate_sample']:
            continue
        pose=poses[row['id']];t=row['source_pts_seconds'];stance=hip=torso=None
        context='transition'
        if row['view']=='front' and t<turn:
            context='reviewed-front-placement'
            measured=stance_measure(pose['image_points'],pose['image_size'],contract['stance_rules'])
            if measured['observable']:
                stance=measured['ratio']/contract['stance_reference_ratio']
        elif row['view']=='side' and row['rep_id'] in side_reps:
            context='reviewed-side-squat'
            leg=legs[row['rep_id']]
            if row['hips']['view_phase_expected']:
                hip=dict(bout_id=row['rep_id'],setup=leg.setup_measurement,
                         measurement=leg.measure(pose['image_points'],pose['image_size']),facing='image_left')
            if row['torso']['view_phase_expected']:
                torso=dict(angle=row['torso']['angle_degrees'],criterion=contract['torso_criterion'])
        yield dict(timestamp=t,context_id=context,stance=stance,hip=hip,torso=torso)


def generate(rows):
    coach=OfflineSquatCoach();events=[];trace=[]
    for row in rows:
        value=coach.observe(**row)
        events.extend(value['events'])
        trace.append(dict(timestamp=row['timestamp'],context_id=row['context_id'],**value))
    return events,trace


def run():
    check_inputs()
    events,trace=generate(observations())
    # This is a frozen behavioural gate, not event selection or a cue-time list.
    expected=[('stance','adjustment'),('stance','affirmation'),('hips','affirmation'),('torso','affirmation'),('hips','affirmation')]
    actual=[(e['component'],e['outcome']) for e in events]
    if actual != expected:
        with (HERE/'STOP.json').open('x') as f:json.dump(dict(actual=actual,expected=expected,events=events),f,indent=2)
        raise ValueError('Generated coaching failed frozen source expectations')
    prior=load(PRIOR/'DECISIONS.json')
    voice={r['message']:r for r in prior['scheduled']}
    contract=load(OLD/'CONTRACT.json')
    start,end=contract['voice_policy']['presentation_source_seconds']
    for e in events:
        audio=voice[e['message']]
        if sha(audio['audio_path'])!=audio['audio_sha256']:
            raise ValueError('Existing American male audio changed')
        e.update(duration_seconds=audio['duration_seconds'],audio_path=audio['audio_path'],audio_sha256=audio['audio_sha256'],valid_until=end)
    queued=schedule(events,start,end,pause_seconds=2.,max_age_seconds=12.)
    if len(queued['scheduled'])!=4 or any(r['reason']!='duplicate' for r in queued['discarded']):
        raise ValueError('Generated cue delivery failed; preserve trace and stop')
    hips=[dict(rep_id=e['evidence']['bout_id'],source_seconds=e['evidence_time'],message=e['message'],outcome=e['outcome'],evidence=e['evidence']) for e in events if e['component']=='hips']
    result=dict(**queued,hip_start_observations=hips,raw_per_rep=prior['raw_per_rep'],bands=prior['bands'],
                coverage=prior['coverage'],trace=trace,voice='Reed (English (US))',new_pose_calls=0,training_updates=0,
                comparison='Events selected causally from first admitted measurements, no manually chosen event timestamps. Context/admission metadata still supplied.')
    with (HERE/'DECISIONS.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps({'events':[{k:e[k] for k in ('component','outcome','evidence_time','message')} for e in events],
                      'scheduled':[{k:e[k] for k in ('message','start','end')} for e in queued['scheduled']],
                      'discarded':[{k:e[k] for k in ('message','reason')} for e in queued['discarded']]}))


def render():
    check_inputs();PRIVATE.mkdir(exist_ok=True)
    source=REPO/'benchmarks/private/three-component-full-replay-v1/healthfx-original.mp4'
    link=PRIVATE/'healthfx-original.mp4'
    if not link.exists():link.symlink_to(source)
    spec=importlib.util.spec_from_file_location('full_replay_renderer',HERE/'render.py')
    renderer=importlib.util.module_from_spec(spec);spec.loader.exec_module(renderer)
    renderer.HERE=HERE;renderer.PRIVATE=PRIVATE;renderer.check_inputs=check_inputs
    renderer.render()
    source=PRIVATE/'healthfx-full-three-component-american-male.mp4'
    output=REPO/'docs/review-videos/healthfx-measurement-driven-three-components.webm'
    subprocess.run(['ffmpeg','-v','error','-n','-i',str(source),'-c:v','libvpx-vp9','-crf','38','-b:v','0','-deadline','good','-cpu-used','4','-row-mt','1','-c:a','libvorbis','-ar','48000','-ac','1','-q:a','2',str(output)],check=True)
    subprocess.run(['ffmpeg','-v','error','-i',str(output),'-f','null','-'],check=True)
    print(str(output))


if __name__=='__main__':
    import sys
    {'run':run,'render':render}[sys.argv[1]]()
