"""Exact cached behavior checks only; never loads new test images or models."""
from datetime import datetime, timezone
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

REPO=Path(__file__).resolve().parents[5]
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(REPO))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads((REPO/path).read_text())


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)


def same(actual,expected,label):
    if canonical(actual)!=canonical(expected):raise AssertionError('Protected output changed: '+label)


def verify_files(files):
    for path,expected in files.items():
        if sha(REPO/path)!=expected:raise AssertionError('Protected file changed: '+path)


def load_script(path,name):
    spec=importlib.util.spec_from_file_location(name,REPO/path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def healthfx():
    from mirrorcoach.hip_back_guidance import measure,describe
    from mirrorcoach.hip_practice import assess
    from mirrorcoach.locked_hip_leg import LockedHipLeg
    from mirrorcoach.stance_reference import measure as stance_measure,compare
    from mirrorcoach.stance_feedback import feedback_for
    from mirrorcoach.foot_practice import assess as foot_assess
    from mirrorcoach.torso_inclination import feedback_for as torso_feedback
    from mirrorcoach.coaching_queue import schedule
    base=read('benchmarks/training-runs/2026-11-05/visible-leg-lock-v1/preservation/HEALTHFX_BASELINE.json')
    hip_inputs=[read(p) for p in base['hip_input_paths']]
    rules=base['hip_measure_rules']
    lock=LockedHipLeg(hip_inputs[0]['points'],hip_inputs[0]['image_size'],rules)
    measured=[lock.measure(r['points'],r['image_size']) for r in hip_inputs]
    same(lock.side,'left','Healthfx selected leg')
    same(measured,[measure(r['points'],r['image_size'],rules) for r in hip_inputs],'Healthfx wrapper/original measurement')
    same(measured,base['hip_measurements'],'Healthfx exact measurements')
    same(assess(*measured,exercise='bodyweight_squat',facing=base['hip_facing']),base['hip_feedback'],'Healthfx hip feedback')
    same(describe(*measured,rules,facing=base['hip_facing']),base['historical_hip_back_describe'],'Healthfx original hip teaching')
    parent='benchmarks/training-runs/2026-11-04/four-component-measurement-v2/'
    config=read(parent+'CONTRACT.json')
    trace=read('benchmarks/private/four-component-measurement-v2/POSE_TRACE.json')
    def at(time):
        found=[r for r in trace if abs(r['source_pts_seconds']-time)<1e-6]
        if len(found)!=1:raise AssertionError('Exact Healthfx cached timestamp missing/duplicated')
        return found[0]
    refrow=at(base['stance_reference_source_seconds'])
    reference=stance_measure(refrow['image_points'],refrow['image_size'],config['stance_rules'])
    same(reference,base['stance_reference_measurement'],'Healthfx stance reference')
    checks=[]
    for expected in base['stance_checks']:
        row=at(expected['source_seconds'])
        current=stance_measure(row['image_points'],row['image_size'],config['stance_rules'])
        compared=compare(reference,current,config['stance_relative_tolerance'])
        checks.append(dict(source_seconds=row['source_pts_seconds'],measurement=current,comparison=compared,feedback=feedback_for(compared['relationship'])))
    same(checks,base['stance_checks'],'Healthfx four stance checks')
    same(foot_assess(at(base['foot_source_seconds'])['world_points'],exercise='bodyweight_squat'),base['foot_feedback'],'Healthfx foot affirmation')
    helper=load_script('benchmarks/training-runs/2026-11-04/torso-inclination-v1/measurement/measure_cached.py','protected_torso_helper')
    row=at(base['torso_source_seconds'])
    transform=dict(crop_xywh_native=[0,0,640,360],scale_xy=[341/640,192/360],pad_left_top=[21,0],native_size_wh=[640,360])
    angle=helper.inspect_angle(row['image_points'],row['image_size'],transform,'image_left','normalized_image_static2d')['native_forward_positive_degrees']
    same(angle,base['torso_angle_degrees'],'Healthfx torso angle')
    criterion=base['torso_criterion']
    same(torso_feedback(angle,criterion,exercise='bodyweight_squat',view_context=criterion['view_context'],position_context=criterion['position_context']),base['torso_feedback'],'Healthfx torso affirmation')
    oldschedule=read(parent+'SCHEDULE.json')
    same(oldschedule['raw_events'],base['historical_spoken_events'],'Healthfx five raw speech events')
    actualschedule=schedule(base['historical_spoken_events'],49.,72.8,pause_seconds=1.6,max_age_seconds=12.)
    for key in ('raw_events','scheduled','discarded'):same(actualschedule[key],oldschedule[key],'Healthfx speech '+key)
    return dict(passed=True,selected_side=lock.side,hip_measurements=measured,stance_checks=4,foot_affirmations=1,torso_affirmations=1,spoken_events=5)


def check():
    frozen=read(str(OUT.relative_to(REPO)/'PRESERVATION_LOCK.json'))
    verify_files(frozen['files'])
    if sha(REPO/'.git/index')!=frozen['staging_index_sha256']:raise AssertionError('Pre-existing staging index changed')
    h=healthfx()
    from scripts.run_visible_leg_lock import replay as locked_replay
    from scripts.run_stance_continuity import replay as continuity_replay
    locked=locked_replay();same(locked,read('benchmarks/training-runs/2026-11-05/visible-leg-lock-v1/REPLAY.json'),'PureGym whole locked replay')
    if not locked['passed'] or len(locked['predictions'])!=4:raise AssertionError('PureGym four endpoint regression')
    continuity=continuity_replay();same(continuity,read('benchmarks/training-runs/2026-11-05/stance-continuity-v1/REPLAY.json'),'Stance continuity whole replay')
    early=load_script('benchmarks/training-runs/2026-11-05/squat-reference-expansion-v1/evaluate_early.py','protected_early_evaluator').run()
    same(early,read('benchmarks/training-runs/2026-11-05/squat-reference-expansion-v1/EARLY_RESULTS.json'),'Original PureGym failure and FITTR output')
    puregym=next(r for r in early['cases'] if r['source_id']=='l83R5PblSMA')
    fittr=next(r for r in early['cases'] if r['source_id']=='Ul2idJKmpAc')
    if puregym['usable']!=0 or puregym['passed'] or fittr['supported']!=17 or not fittr['passed']:
        raise AssertionError('Historical score regression')
    verify_files(frozen['files'])
    return dict(passed=True,checked_at_utc=datetime.now(timezone.utc).isoformat(),healthfx=h,puregym_locked_supported=4,puregym_locked_samples=locked['post_setup_samples'],original_puregym_usable=0,fittr_supported=17,stance_continuity_flags=len(continuity['flag_checks']),stance_continuity_events=len(continuity['events']),protected_file_count=len(frozen['files']),staging_index_unchanged=True,new_model_calls=0,training_updates=0,new_test_source_contents_read=False,meaning='Exact cached capability retention; not accuracy on new recordings.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--stage',default='preflight');args=parser.parse_args()
    if not args.stage or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in args.stage):raise ValueError('Simple stage label required')
    output=OUT/(args.stage+'-VERIFICATION.json')
    if output.exists():raise FileExistsError('Keep previous verification; use a distinct stage label')
    result=check()
    output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
