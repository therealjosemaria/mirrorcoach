"""Frozen cached-window coaching replay and one bounded stance transfer."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import time

from mirrorcoach.stance_reference import REQUIRED, measure, compare
from mirrorcoach.stance_feedback import MESSAGES, feedback_for, StanceFeedbackGate


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--stage', choices=['cached','preflight','transfer'], required=True)
    args = parser.parse_args(); root = args.root
    repo = Path(__file__).resolve().parents[1]
    contract = json.loads((root/'CONTRACT.json').read_text())
    for name in ['EVIDENCE_FREEZE.json', 'CODE_LOCK.json']:
        for path, expected in json.loads((root/name).read_text()).items():
            if sha(repo/path) != expected:
                raise ValueError('Frozen evidence or code changed: '+path)
    if contract['messages'] != MESSAGES:
        raise ValueError('Frozen messages changed')
    def guard():
        elapsed = (datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(contract['started_at_utc'])).total_seconds()
        if elapsed > contract['maximum_elapsed_seconds']:
            raise RuntimeError('Original45minute cap reached')
    def write(name, value):
        with (root/name).open('x') as stream:
            json.dump(value, stream, indent=2, allow_nan=False); stream.write('\n')
    guard()
    write(args.stage+'-attempt.json', dict(maximum_new_pose_calls=1 if args.stage=='transfer' else 0))
    if args.stage == 'cached':
        trace = json.loads(Path(contract['trace_path']).read_text())
        raw = json.loads(Path(contract['raw_pose_path']).read_text())
        reference = json.loads(Path(contract['reference_measurement_path']).read_text())['measurement']
        results = []
        for window in contract['windows']:
            gate = StanceFeedbackGate(); rows = []; events = []
            for i in window['indices']:
                old = trace[i]
                current = measure(raw[i]['points'], (854,470), contract['rules'])
                if current != old['measurement']:
                    raise ValueError('Legacy cached measurement differs')
                pred = compare(reference, current, contract['rules']['relative_match_tolerance'])
                if pred != old['prediction']:
                    raise ValueError('Legacy comparison differs')
                event = gate.update(old['source_pts_seconds'], pred['relationship'])
                row = dict(index=i, source_pts_seconds=old['source_pts_seconds'], prediction=pred, feedback=event)
                rows.append(row)
                if event: events.append(event)
            expected = feedback_for(window['expected'])
            passed = all(r['prediction']['relationship']==window['expected'] for r in rows) and events == [expected]
            results.append(dict(id=window['id'],expected=expected,events=events,rows=rows,passed=passed))
        # One session across two separated known windows: adjustment then affirmation.
        gate = StanceFeedbackGate(); combined = []
        for w in (results[0], results[2]):
            for row in w['rows']:
                event = gate.update(row['source_pts_seconds'], row['prediction']['relationship'])
                if event: combined.append(dict(source_pts_seconds=row['source_pts_seconds'],**event))
        good = all(x['passed'] for x in results) and [x['outcome'] for x in combined] == ['adjustment','affirmation']
        write('CACHED_RESULTS.json',dict(passed=good,window_passes=sum(x['passed'] for x in results),required=4,
              windows=results,selected_window_session_events=combined,new_pose_calls=0,legacy_measurements_unchanged=True))
        print(json.dumps(dict(stage='cached',passed=good,window_passes=sum(x['passed'] for x in results),events=combined)),flush=True)
        if not good: raise RuntimeError('Frozen cached-window check failed')
        return
    if not json.loads((root/'CACHED_RESULTS.json').read_text())['passed']:
        raise ValueError('Cached behavioral check must pass first')
    import mediapipe as mp
    if mp.__version__ != contract['mediapipe']:
        raise ValueError('Runtime version differs')
    for path, item in contract['model_assets'].items():
        if sha(Path(mp.__file__).parent/path) != item['sha256']:
            raise ValueError('Model asset differs')
    if args.stage == 'preflight':
        with mp.solutions.pose.Pose(**contract['configuration']): pass
        write('PREFLIGHT.json',dict(initialized_and_closed=True,process_calls=0,mediapipe=mp.__version__))
        print('Constructor-only preflight passed;zero image calls',flush=True)
        return
    if not json.loads((root/'PREFLIGHT.json').read_text())['initialized_and_closed']:
        raise ValueError('Constructor preflight required')
    import numpy as np
    from PIL import Image, ImageDraw
    old = repo/'benchmarks/training-runs/2026-11-04/stance-reference-run-v2'
    reference = json.loads((old/'reference.json').read_text())
    narrow = json.loads((old/'S1.json').read_text())
    for record, name in [(reference,'reference'),(narrow,'narrower')]:
        if record['image_sha256'] != contract['transfer']['images'][name]['sha256']:
            raise ValueError('Cached transfer identity mismatch')
        if measure(record['points'], record['image_size'], contract['rules']) != record['measurement']:
            raise ValueError('Cached transfer measurement differs')
    first = compare(reference['measurement'], narrow['measurement'], contract['rules']['relative_match_tolerance'])
    if first['relationship'] != 'narrower':
        raise RuntimeError('Protected narrower transfer failed;stop before new call')
    info = contract['transfer']['images']['matched']
    im = Image.open(info['path']).convert('RGB')
    if im.size != (640,360): raise ValueError('Native transfer geometry changed')
    guard(); write('CALLS.json',dict(process_calls=1,maximum_allowed=3))
    start = time.monotonic()
    with mp.solutions.pose.Pose(**contract['configuration']) as detector:
        result = detector.process(np.asarray(im))
    points = None if not result.pose_landmarks else [[float(v.x),float(v.y),float(v.z),float(v.visibility)] for v in result.pose_landmarks.landmark]
    current = measure(points, im.size, contract['rules'])
    private = Path(info['path']).parent
    with (private/'navy-matched-pose.json').open('x') as stream:
        json.dump(dict(points=points,measurement=current,image_sha256=info['sha256']),stream)
    overlay = im.copy(); draw = ImageDraw.Draw(overlay)
    if points:
        for j in REQUIRED:
            x,y,_,v = points[j]; x*=im.width; y*=im.height
            draw.ellipse((x-3,y-3,x+3,y+3),fill='red')
            draw.text((x+4,y),str(j)+' '+str(round(v,2)),fill='yellow')
    overlay.save(private/'navy-matched-overlay.png')
    pred = compare(reference['measurement'], current, contract['rules']['relative_match_tolerance'])
    passed = pred['relationship'] == 'matches'
    results = [dict(id='N1',source_pts_seconds=13.2,prediction=first,feedback=feedback_for(first['relationship']),passed=True),
               dict(id='N2',source_pts_seconds=15.24,prediction=pred,feedback=feedback_for(pred['relationship']),passed=passed)]
    write('TRANSFER_RESULTS.json',dict(passed=passed,cases=results,new_pose_calls=1,cached_poses=2,
          seconds=time.monotonic()-start,current_measurement=current,selected_points={str(i):points[i] for i in REQUIRED} if points else None,
          raw_pose_sha256=sha(private/'navy-matched-pose.json'),overlay_sha256=sha(private/'navy-matched-overlay.png')))
    print(json.dumps(dict(stage='transfer',passed=passed,cases=results,new_pose_calls=1)),flush=True)
    if not passed: raise RuntimeError('Frozen transfer failed;no retry')


if __name__ == '__main__':
    main()
