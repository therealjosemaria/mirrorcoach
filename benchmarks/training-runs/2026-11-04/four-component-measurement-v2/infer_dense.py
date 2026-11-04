"""Bounded canonical-input pose pass; exact caches reused, early stance gate."""
import datetime
import hashlib
import json
from pathlib import Path
import resource
import time


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    root=Path(__file__).resolve().parent;repo=root.parents[3]
    c=json.loads((root/'CONTRACT.json').read_text());inc=json.loads((root/'INCREMENT.json').read_text())
    def guard():
        elapsed=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(inc['started_at_utc'])).total_seconds()
        if elapsed>inc['maximum_seconds']:raise RuntimeError('Original forty-minute child budget reached')
        if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss>c['maximum_rss_bytes']:raise RuntimeError('TwoGiB process memory cap')
        return elapsed
    def write(name,value):
        with (root/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
    for name in ['PROTECTED.json','INFERENCE_CODE_LOCK.json']:
        for p,h in json.loads((root/name).read_text()).items():
            if sha(repo/p)!=h:raise ValueError('Frozen file changed: '+p)
    guard()
    import cv2
    import numpy as np
    from PIL import Image
    from mirrorcoach.stance_reference import measure,compare
    from mirrorcoach.stance_feedback import feedback_for
    packet=json.loads((repo/c['packet_path']).read_text());frames={};cached={}
    for view,item in packet['files'].items():
        cap=cv2.VideoCapture(str((repo/c['packet_path']).parent/item['name']))
        rows=sorted((v for v in packet['rows'] if v['view']==view),key=lambda v:v['packet_frame_index'])
        for row in rows:
            ok,bgr=cap.read()
            if not ok:raise ValueError('Missing packet frame')
            rgb=np.ascontiguousarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
            if list(rgb.shape[1::-1])!=row['image_size'] or hashlib.sha256(rgb.tobytes()).hexdigest()!=row['rgb_sha256']:raise ValueError('Decoded canonical pixels differ')
            frames[row['id']]=rgb
            if row['id'] in c['cache_map']:
                old=c['cache_map'][row['id']];im=Image.open(repo/old['image']).convert('RGB')
                if im.tobytes()!=rgb.tobytes():raise ValueError('Cached-input pixel mismatch')
                raw=json.loads((repo/old['raw']).read_text())
                cached[row['id']]=dict(image_points=raw['image_points'] if old['format']=='world_and_image' else raw['points'],world_points=raw.get('world_points'),origin='exact_cached_input')
        if cap.read()[0]:raise ValueError('Unexpected extra packet frame')
        cap.release()
    if len(frames)!=116 or len(cached)!=6:raise ValueError('Frozen frame/cache count differs')
    reference=measure(cached['front-1656']['image_points'],[640,360],c['stance_rules'])
    if reference['ratio']!=c['stance_reference_ratio']:raise ValueError('Protected reference ratio differs')
    current=measure(cached['front-1683']['image_points'],[640,360],c['stance_rules'])
    if feedback_for(compare(reference,current,c['stance_relative_tolerance'])['relationship'])['outcome']!='affirmation':raise ValueError('Protected positive stance changed')
    write('CANONICAL_PREFLIGHT.json',dict(passed=True,frames=116,exact_cached_pixels=6,new_pose_calls=0,reference_ratio=reference['ratio'],protected_stance_positive=True))
    import mediapipe as mp
    if mp.__version__!=c['mediapipe']:raise ValueError('MediaPipe version differs')
    for p,h in c['model_assets'].items():
        if sha(Path(mp.__file__).parent/p)!=h:raise ValueError('Model asset differs')
    private=(repo/c['packet_path']).parent
    write('INFERENCE_ATTEMPT.json',dict(maximum_new_pose_calls=110,reused_exact_caches=6))
    calls=0;outputs=dict(cached);early=[];times=[];began=time.monotonic()
    mapping={v['id']:v for v in packet['rows']}
    early_ids=[v['id'] for v in c['early_cases']]
    ordered=early_ids+[v['id'] for v in packet['rows'] if v['id'] not in cached and v['id'] not in early_ids]
    def points(item):return None if item is None else [[float(v.x),float(v.y),float(v.z),float(v.visibility)] for v in item.landmark]
    with (private/'new-inference.jsonl').open('x') as log:
        with mp.solutions.pose.Pose(**c['configuration']) as detector:
            for identity in ordered:
                guard()
                if calls>=c['max_new_pose_calls']:raise RuntimeError('110new-call cap')
                calls+=1
                (root/'CALLS.json').write_text(json.dumps(dict(new_pose_calls=calls,maximum=110))+'\n')
                tick=time.monotonic();result=detector.process(frames[identity]);times.append(time.monotonic()-tick)
                value=dict(image_points=points(result.pose_landmarks),world_points=points(result.pose_world_landmarks),origin='new_static_pose')
                row=mapping[identity]
                if value['image_points']:
                    hip=[sum(value['image_points'][j][k] for j in (23,24))/2 for k in (0,1)]
                    if not(.25<=hip[0]<=.75 and .15<=hip[1]<=.9):raise RuntimeError('Wrong intended person')
                outputs[identity]=value;log.write(json.dumps(dict(id=identity,**value))+'\n');log.flush()
                if identity in early_ids:
                    prediction=None;error=None
                    try:
                        measured=measure(value['image_points'],row['image_size'],c['stance_rules'])
                        compared=compare(reference,measured,c['stance_relative_tolerance'])
                        prediction=feedback_for(compared['relationship'])
                    except ValueError as exc:error=str(exc);compared=None;measured=None
                    expected=next(v for v in c['early_cases'] if v['id']==identity)
                    passed=prediction is not None and prediction['outcome']==expected['expected'] and prediction['message']==expected['message']
                    check=dict(id=identity,source_pts_seconds=row['source_pts_seconds'],measurement=measured,comparison=compared,prediction=prediction,error=error,passed=passed)
                    early.append(check);write(identity+'-EARLY.json',check);print(json.dumps(check),flush=True)
                    if not passed:
                        write('STOP.json',dict(failed_case=identity,new_pose_calls=calls,no_retry_or_retuning=True));raise RuntimeError('Early widening case failed')
    trace=[dict(**row,**outputs[row['id']]) for row in packet['rows']]
    with (private/'POSE_TRACE.json').open('x') as f:json.dump(trace,f)
    write('DENSE_SUMMARY.json',dict(canonical_frames=len(trace),dense_samples=sum(r['dense_rate_sample'] for r in trace),new_pose_calls=calls,reused_exact_caches=6,early_passes=sum(r['passed'] for r in early),early_required=2,missing_new_poses=sum(outputs[i]['image_points'] is None for i in ordered),elapsed_inference_seconds=time.monotonic()-began,mean_process_seconds=sum(times)/len(times),peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,raw_trace_path=str(private/'POSE_TRACE.json'),raw_trace_sha256=sha(private/'POSE_TRACE.json'),training_updates=0))
    print(json.dumps(dict(completed=True,new_pose_calls=calls,frames=len(trace),seconds=time.monotonic()-began)),flush=True)


if __name__=='__main__':main()
