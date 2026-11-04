"""Exactly two frozen native front frames; no retries or tuning."""
import datetime
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    root=Path(__file__).resolve().parent;repo=root.parents[3]
    c=json.loads((root/'CONTRACT.json').read_text())
    elapsed=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(c['started_at_utc'])).total_seconds()
    if elapsed>c['maximum_seconds']:raise RuntimeError('Original forty-minute cap reached')
    for name in ['PROTECTED.json','DETECTION_CODE_LOCK.json']:
        for p,h in json.loads((root/name).read_text()).items():
            if sha(repo/p)!=h:raise ValueError('Frozen file changed: '+p)
    def write(name,value):
        with (root/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
    if not c['model']['constructor_passed'] or c['model']['image_calls']!=0:raise ValueError('Zero-image preflight required')
    import mediapipe as mp
    import numpy as np
    from PIL import Image,ImageDraw
    if mp.__version__!=c['model']['mediapipe']:raise ValueError('Runtime changed')
    for name,h in c['model']['assets'].items():
        if sha(Path(mp.__file__).parent/name)!=h:raise ValueError('Model changed')
    write('INFERENCE_ATTEMPT.json',dict(maximum_new_pose_calls=2))
    private=repo/'benchmarks/private/four-component-set-replay-v1'
    with mp.solutions.pose.Pose(**c['model']['configuration']) as detector:
        for count,case in enumerate(c['front_images'],1):
            im=Image.open(repo/case['path']).convert('RGB')
            if list(im.size)!=case['image_size'] or sha(repo/case['path'])!=case['sha256']:raise ValueError('Image changed')
            write(f'call-{count}.json',dict(process_calls=count,maximum=2,id=case['id']))
            result=detector.process(np.asarray(im))
            def points(item):return None if item is None else [[float(v.x),float(v.y),float(v.z),float(v.visibility)] for v in item.landmark]
            ip=points(result.pose_landmarks);wp=points(result.pose_world_landmarks)
            raw=private/(case['id']+'-raw.json')
            with raw.open('x') as f:json.dump(dict(image_points=ip,world_points=wp,case=case),f)
            if ip is None or wp is None:raise RuntimeError('Missing pose;no retry')
            hip=[(ip[23][j]+ip[24][j])/2 for j in (0,1)];x0,y0,x1,y1=c['actor_hip_box']
            if not(x0<=hip[0]<=x1 and y0<=hip[1]<=y1):raise RuntimeError('Wrong intended person;stop')
            overlay=im.copy();d=ImageDraw.Draw(overlay)
            for j in [11,12,23,24,25,26,27,28,29,30,31,32]:
                x,y,_,v=ip[j];x*=im.width;y*=im.height
                d.ellipse((x-3,y-3,x+3,y+3),fill='red');d.text((x+3,y),str(j),fill='yellow')
            for a,b in [(29,31),(30,32)]:
                d.line([(ip[a][0]*im.width,ip[a][1]*im.height),(ip[b][0]*im.width,ip[b][1]*im.height)],fill='lime',width=2)
            path=private/(case['id']+'-overlay.png');overlay.save(path)
            write(case['id']+'-DETECTION.json',dict(raw_path=str(raw),raw_sha256=sha(raw),overlay_path=str(path),overlay_sha256=sha(path),intended_person_hip=hip,process_calls=count))
            print(json.dumps(dict(id=case['id'],process_calls=count,pose_found=True)),flush=True)
    write('DETECTION_SUMMARY.json',dict(new_pose_calls=2,retries=0,training_updates=0))


if __name__=='__main__':main()
