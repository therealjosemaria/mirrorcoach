"""Bounded current-image world-landmark foot-direction feasibility baseline."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path

from mirrorcoach.foot_practice import REQUIRED, assess


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True)
    p.add_argument('--stage',choices=['preflight','FD1','FD2','FD3'],required=True)
    args=p.parse_args();root=args.root;repo=Path(__file__).resolve().parents[1]
    c=json.loads((root/'CONTRACT.json').read_text())
    for name in ['FREEZE.json','CODE_LOCK.json']:
        for path,h in json.loads((root/name).read_text()).items():
            if sha(repo/path)!=h:raise ValueError('Frozen task/code/input changed: '+path)
    elapsed=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(c['started_at_utc'])).total_seconds()
    if elapsed>c['maximum_seconds']:raise RuntimeError('Original30minute cap reached')
    def write(name,value):
        with (root/name).open('x') as s:json.dump(value,s,indent=2,allow_nan=False);s.write('\n')
    if (root/(args.stage+'-attempt.json')).exists():raise FileExistsError('No stage retry')
    if args.stage!='preflight' and not (root/'PREFLIGHT.json').exists():raise ValueError('Constructor preflight required')
    if args.stage in ['FD2','FD3']:
        prior='FD1' if args.stage=='FD2' else 'FD2'
        if not json.loads((root/(prior+'.json')).read_text())['passed']:raise ValueError('Prior case failed')
        if not json.loads((root/(prior+'-review.json')).read_text())['plausible']:raise ValueError('Prior overlay review required')
    import mediapipe as mp
    if mp.__version__!=c['mediapipe']:raise ValueError('Runtime changed')
    for name,item in c['model_assets'].items():
        if sha(Path(mp.__file__).parent/name)!=item['sha256']:raise ValueError('Model changed')
    write(args.stage+'-attempt.json',dict(planned_image_calls=0 if args.stage=='preflight' else 1))
    if args.stage=='preflight':
        with mp.solutions.pose.Pose(**c['configuration']):pass
        write('PREFLIGHT.json',dict(initialized_and_closed=True,process_calls=0));print('Constructor preflight passed;zero images');return
    from PIL import Image,ImageDraw
    import numpy as np
    case=next(x for x in c['cases'] if x['id']==args.stage)
    im=Image.open(case['path']).convert('RGB')
    if list(im.size)!=case['image_size']:raise ValueError('Native geometry differs')
    count=json.loads((root/'CALLS.json').read_text())['new_pose_calls'] if (root/'CALLS.json').exists() else 0
    if count>=3:raise RuntimeError('Image-call budget reached')
    (root/'CALLS.json').write_text(json.dumps(dict(new_pose_calls=count+1,maximum=3))+'\n')
    with mp.solutions.pose.Pose(**c['configuration']) as detector:result=detector.process(np.asarray(im))
    def points(item):return None if item is None else [[float(v.x),float(v.y),float(v.z),float(v.visibility)] for v in item.landmark]
    image_points=points(result.pose_landmarks);world_points=points(result.pose_world_landmarks)
    private=repo/'benchmarks/private/foot-practice-baseline-v1'
    raw=private/(args.stage+'-raw.json')
    with raw.open('x') as stream:json.dump(dict(image_points=image_points,world_points=world_points,image_sha256=case['sha256']),stream)
    overlay=im.copy();draw=ImageDraw.Draw(overlay)
    if image_points:
        for i in REQUIRED:
            x,y,_,v=image_points[i];x*=im.width;y*=im.height
            draw.ellipse((x-3,y-3,x+3,y+3),fill='red');draw.text((x+3,y),str(i),fill='yellow')
        for a,b in [(29,31),(30,32)]:
            draw.line([(image_points[a][0]*im.width,image_points[a][1]*im.height),(image_points[b][0]*im.width,image_points[b][1]*im.height)],fill='lime',width=3)
    overlay.save(private/(args.stage+'-overlay.png'))
    error=None;prediction=None
    try:
        if image_points is None:raise ValueError('No current person detected')
        for i in REQUIRED:
            x,y,_,v=image_points[i]
            if not (0<=x<=1 and 0<=y<=1 and v>=c['minimum_visibility']):raise ValueError('Required image points not visible')
        hip=[(image_points[23][j]+image_points[24][j])/2 for j in (0,1)]
        x0,y0,x1,y1=case['intended_person_hip_box']
        if not (x0<=hip[0]<=x1 and y0<=hip[1]<=y1):raise ValueError('Wrong intended person')
        prediction=assess(world_points,exercise='bodyweight_squat',minimum_visibility=c['minimum_visibility'])
    except ValueError as exc:error=str(exc)
    passed=prediction is not None and prediction['outcome']==case['expected'] and prediction['message']==case['expected_message']
    row=dict(id=case['id'],source_id=case['source_id'],source_seconds=case['source_seconds'],prediction=prediction,
             error=error,passed=passed,new_pose_calls=count+1,raw_sha256=sha(raw),overlay_sha256=sha(private/(args.stage+'-overlay.png')),
             real_correction_accuracy='UNMEASURED')
    write(args.stage+'.json',row);print(json.dumps(row),flush=True)
    if not passed:raise RuntimeError('Frozen current-image case failed;stop without retries')


if __name__=='__main__':main()
