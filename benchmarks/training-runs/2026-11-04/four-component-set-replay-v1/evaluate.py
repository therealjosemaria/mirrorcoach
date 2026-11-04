"""Run four unchanged policies on one source's admitted front/side evidence."""
import datetime
import hashlib
import importlib.util
import json
from pathlib import Path

from mirrorcoach.stance_reference import measure as stance_measure, compare
from mirrorcoach.stance_feedback import feedback_for as stance_feedback
from mirrorcoach.foot_practice import assess as foot_assess, REQUIRED
from mirrorcoach.hip_back_guidance import measure as hip_measure
from mirrorcoach.hip_practice import assess as hip_assess
from mirrorcoach.torso_inclination import feedback_for as torso_feedback


def main():
    root=Path(__file__).resolve().parent;repo=root.parents[3]
    c=json.loads((root/'CONTRACT.json').read_text())
    elapsed=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(c['started_at_utc'])).total_seconds()
    if elapsed>c['maximum_seconds']:raise RuntimeError('Original forty-minute cap reached')
    def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
    for name in ['PROTECTED.json','EVALUATION_CODE_LOCK.json']:
        for p,h in json.loads((root/name).read_text()).items():
            if sha(repo/p)!=h:raise ValueError('Frozen file changed: '+p)
    def write(name,value):
        with (root/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
    write('EVALUATION_ATTEMPT.json',dict(components=4,additional_model_calls=0))
    if json.loads((root/'DETECTION_SUMMARY.json').read_text())['new_pose_calls']!=2:raise ValueError('Exactly two detections required')
    front=[]
    for name in ['F1','F2']:
        receipt=json.loads((root/(name+'-DETECTION.json')).read_text())
        if sha(receipt['raw_path'])!=receipt['raw_sha256']:raise ValueError('Raw points changed')
        front.append(json.loads(Path(receipt['raw_path']).read_text()))
    rows=[]
    for component in ['feet','stance','hips','torso']:
        prediction=None;error=None;extra={}
        try:
            if component=='feet':
                ip=front[0]['image_points']
                if any(not(0<=ip[j][0]<=1 and 0<=ip[j][1]<=1 and ip[j][3]>=.6) for j in REQUIRED):raise ValueError('Required foot/body image points unavailable')
                prediction=foot_assess(front[0]['world_points'],exercise='bodyweight_squat',minimum_visibility=.6)
                extra['minimum_image_visibility']=min(ip[j][3] for j in REQUIRED)
            elif component=='stance':
                measurements=[stance_measure(item['image_points'],[640,360],c['stance_rules']) for item in front]
                relationship=compare(*measurements,c['stance_relative_tolerance'])
                prediction=stance_feedback(relationship['relationship'])
                extra.update(measurements=measurements,comparison=relationship)
            elif component=='hips':
                old=json.loads((repo/'benchmarks/training-runs/2026-11-04/hip-practice-baseline-v1/CONTRACT.json').read_text())
                records=[json.loads((repo/p).read_text()) for p in c['side_cache_paths'][:2]]
                measurements=[hip_measure(r['points'],r['image_size'],old['measure_rules']) for r in records]
                if any(m!=r['measurement'] for m,r in zip(measurements,records)):raise ValueError('Historical hip measurements changed')
                prediction=hip_assess(*measurements,exercise='bodyweight_squat',facing='image_left',minimum_bend=10)
            else:
                table=json.loads((repo/'benchmarks/training-runs/2026-11-04/torso-inclination-v1/measurement/MEASUREMENTS.json').read_text())['observations']
                record=next(r for r in table if r['id']=='Hfull2')
                raw=json.loads((repo/record['raw_path']).read_text())
                spec=importlib.util.spec_from_file_location('cached_torso',root.parent/'torso-inclination-v1/measurement/measure_cached.py')
                helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
                measured=helper.inspect_angle(raw['points'],record['image_size'],record['transform'],record['facing'],record['coordinate_space'])
                criterion=c['torso_criterion']
                prediction=torso_feedback(measured['native_forward_positive_degrees'],criterion,**{k:criterion[k] for k in ['exercise','view_context','position_context']})
        except ValueError as exc:error=str(exc)
        expected=c['expected'][component]
        passed=prediction is not None and prediction['outcome']==expected['outcome'] and prediction['message']==expected['message']
        row=dict(component=component,source_id=c['source']['id'],evidence_time=c['evidence_source_seconds'][component],prediction=prediction,error=error,expected=expected,passed=passed,**extra)
        rows.append(row);write(component+'-ACTUAL.json',row);print(json.dumps(row),flush=True)
    write('RAW_DECISIONS.json',dict(rows=rows,real_component_cases=4,passes=sum(r['passed'] for r in rows),additional_model_calls=0,training_updates=0))


if __name__=='__main__':main()
