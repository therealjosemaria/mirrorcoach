"""Single frozen crop inference; unchanged world-foot rule, no retries."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path

from mirrorcoach.foot_practice import REQUIRED, assess


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def map_box(box, size, crop):
    x0,y0,x1,y1=crop;w=x1-x0;h=y1-y0
    return [max(0,(box[0]*size[0]-x0)/w),max(0,(box[1]*size[1]-y0)/h),
            min(1,(box[2]*size[0]-x0)/w),min(1,(box[3]*size[1]-y0)/h)]


def write_once(root, name, value):
    with (root/name).open('x') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',choices=['preflight','run'],required=True)
    args=parser.parse_args();root=Path(__file__).resolve().parent
    repo=root.parents[3];c=json.loads((root/'CONTRACT.json').read_text())
    elapsed=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(c['started_at_utc'])).total_seconds()
    if elapsed>c['maximum_seconds']:raise RuntimeError('Original30minute budget reached')
    for name in ['PROTECTED.json','CODE_LOCK.json']:
        for path,h in json.loads((root/name).read_text()).items():
            if sha(repo/path)!=h:raise ValueError('Frozen file changed: '+path)
    mapping=c['actor_mapping'];box=map_box(mapping['original_normalized_hip_box'],c['source']['image_size'],c['crop']['rectangle_ltrb'])
    if box!=mapping['mapped_crop_normalized_hip_box']:raise ValueError('Mapped actor box changed')
    from PIL import Image,ImageDraw
    im=Image.open(c['crop']['path']).convert('RGB')
    source=Image.open(c['source']['path']).convert('RGB')
    if list(im.size)!=c['crop']['image_size'] or im.tobytes()!=source.crop(c['crop']['rectangle_ltrb']).tobytes():
        raise ValueError('Crop pixels or geometry differ')
    if hashlib.sha256(im.tobytes()).hexdigest()!=c['crop']['rgb_pixel_sha256']:raise ValueError('Crop pixel hash changed')
    if not json.loads((root/'CROP_REVIEW.json').read_text())['retains_intended_person']:raise ValueError('Crop review required')
    import mediapipe as mp
    if mp.__version__!=c['mediapipe']:raise ValueError('Runtime changed')
    for name,item in c['model_assets'].items():
        if sha(Path(mp.__file__).parent/name)!=item['sha256']:raise ValueError('Model changed')
    write_once(root,args.stage+'-attempt.json',dict(maximum_image_calls=0 if args.stage=='preflight' else 1))
    if args.stage=='preflight':
        with mp.solutions.pose.Pose(**c['configuration']):pass
        write_once(root,'PREFLIGHT.json',dict(initialized_and_closed=True,image_calls=0))
        print('Constructor-only preflight passed;zero images',flush=True);return
    if not json.loads((root/'PREFLIGHT.json').read_text())['initialized_and_closed']:raise ValueError('Constructor preflight required')
    import numpy as np
    write_once(root,'CALLS.json',dict(new_pose_calls=1,maximum=1))
    with mp.solutions.pose.Pose(**c['configuration']) as detector:
        result=detector.process(np.asarray(im))
    def points(item):
        return None if item is None else [[float(v.x),float(v.y),float(v.z),float(v.visibility)] for v in item.landmark]
    image_points=points(result.pose_landmarks);world_points=points(result.pose_world_landmarks)
    private=Path(c['crop']['path']).parent;raw=private/'runna-crop-raw.json'
    write_once(private,raw.name,dict(image_points=image_points,world_points=world_points,crop_sha256=c['crop']['sha256']))
    overlay=im.copy();draw=ImageDraw.Draw(overlay)
    if image_points:
        for i in REQUIRED:
            x,y,_,_=image_points[i];x*=im.width;y*=im.height
            draw.ellipse((x-2,y-2,x+2,y+2),fill='red');draw.text((x+2,y),str(i),fill='yellow')
        for a,b in [(29,31),(30,32)]:
            draw.line([(image_points[a][0]*im.width,image_points[a][1]*im.height),(image_points[b][0]*im.width,image_points[b][1]*im.height)],fill='lime',width=2)
    overlay.save(private/'runna-crop-overlay.png')
    prediction=None;error=None;hip=None
    try:
        if image_points is None:raise ValueError('No current person detected')
        for i in REQUIRED:
            x,y,_,visibility=image_points[i]
            if not (0<=x<=1 and 0<=y<=1 and visibility>=c['minimum_visibility']):raise ValueError('Required image points not visible')
        hip=[(image_points[23][j]+image_points[24][j])/2 for j in (0,1)]
        if not(box[0]<=hip[0]<=box[2] and box[1]<=hip[1]<=box[3]):raise ValueError('Wrong intended person')
        prediction=assess(world_points,exercise='bodyweight_squat',minimum_visibility=c['minimum_visibility'])
    except ValueError as exc:error=str(exc)
    passed=prediction is not None and prediction['outcome']==c['expected'] and prediction['message']==c['expected_message']
    row=dict(prediction=prediction,error=error,passed=passed,new_pose_calls=1,crop_hip_midpoint=hip,
             raw_sha256=sha(raw),overlay_sha256=sha(private/'runna-crop-overlay.png'),
             real_correction_accuracy='UNMEASURED',full_foot_milestone='NOT_ESTABLISHED')
    write_once(root,'ACTUAL.json',row);print(json.dumps(row),flush=True)
    if not passed:raise RuntimeError('Single frozen crop did not pass;no retry')


if __name__=='__main__':main()
