"""Replay frozen current-person hip measurements; zero new model calls."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path

from mirrorcoach.hip_back_guidance import measure
from mirrorcoach.hip_practice import assess


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    root=parser.parse_args().root; repo=Path(__file__).resolve().parents[1]
    contract=json.loads((root/'CONTRACT.json').read_text())
    for name in ['FREEZE.json','CODE_LOCK.json']:
        for path,expected in json.loads((root/name).read_text()).items():
            if sha(repo/path)!=expected: raise ValueError('Frozen evidence/code changed: '+path)
    elapsed=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(contract['started_at_utc'])).total_seconds()
    if elapsed>contract['maximum_seconds']: raise RuntimeError('Original25minute cap reached')
    with (root/'RUN_LOCK.json').open('x') as stream:
        json.dump(dict(new_pose_calls=0,generative_calls=0,training_updates=0),stream)
    rows=[]
    for case in contract['cases']:
        records=[json.loads((repo/path).read_text()) for path in case['paths']]
        if records[0]['image_size']!=records[1]['image_size']:
            raise ValueError('Changing image geometry is outside this pilot')
        measurements=[]
        for record in records:
            current=measure(record['points'],record['image_size'],contract['measure_rules'])
            if current!=record['measurement']: raise ValueError('Cached measurement changed')
            measurements.append(current)
        prediction=assess(*measurements,exercise='bodyweight_squat',facing=contract['facing'],
                          minimum_bend=contract['criterion']['minimum_knee_bend_change_degrees'])
        good=prediction['outcome']==case['expected'] and prediction['message']==contract['messages'][case['expected']]
        rows.append(dict(id=case['id'],kind='real_cached_current_window',prediction=prediction,passed=good))
    synthetic=[]
    for control in contract['synthetic_controls']:
        first=dict(observable=True,hip_relative_ankle_x_pixels=5,knee_internal_degrees=160)
        second=dict(observable=True,hip_relative_ankle_x_pixels=5+control['hip_change_pixels'],knee_internal_degrees=100)
        prediction=assess(first,second,exercise='bodyweight_squat',facing='image_left')
        synthetic.append(dict(id=control['id'],kind='synthetic_policy_control_not_real_footage',prediction=prediction,
                              passed=prediction['outcome']==control['expected']))
    passed=all(row['passed'] for row in rows+synthetic)
    result=dict(real_following_passes=sum(r['passed'] for r in rows),real_following_cases=len(rows),
                real_not_following_accuracy='UNMEASURED',synthetic_branch_passes=sum(r['passed'] for r in synthetic),
                synthetic_branch_cases=len(synthetic),rows=rows,synthetic=synthetic,passed_partial_baseline=passed,
                new_pose_calls=0,generative_calls=0,training_updates=0,existing_measurements_unchanged=True)
    with (root/'SUMMARY.json').open('x') as stream:
        json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps(result),flush=True)
    if not passed: raise RuntimeError('Frozen partial baseline failed;no retry')


if __name__=='__main__': main()
