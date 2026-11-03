"""Source-bound transfer runner; the stance measurement/policy is unchanged."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import time

from mirrorcoach.stance_reference import REQUIRED, measure, compare


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def validate_card(card):
    if card['source']['assigned_role'] != 'training_pool':
        raise ValueError('Eligible existing training-pool source required')
    images=card['images']
    if set(images) != {'reference','narrower','matched'} or len({v['sha256'] for v in images.values()}) != 3:
        raise ValueError('Three nonidentical source images required')
    cases=card['cases']
    if [(v['id'],v['current']) for v in cases] != [('T1','narrower'),('T2','matched')]:
        raise ValueError('Preserve fixed transfer cases and order')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--stage',choices=['preflight','reference','T1','T2'],required=True)
    a=p.parse_args();repo=Path(__file__).resolve().parents[1];root=a.root
    card=json.loads((root/'CARD.json').read_text());validate_card(card)
    for name,h in json.loads((root/'FREEZE.json').read_text())['files'].items():
        path=root/name if name=='CARD.json' else repo/name
        if sha(path)!=h:raise ValueError('Frozen input or code changed')
    if sha(repo/'mirrorcoach/stance_reference.py')!=card['method_sha256']:raise ValueError('Method changed')
    elapsed=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(card['frozen_at_utc'])).total_seconds()
    if elapsed>card['caps']['max_minutes']*60:raise RuntimeError('Original budget exhausted')
    for v in card['images'].values():
        if sha(v['path'])!=v['sha256']:raise ValueError('Image changed')
    if (root/(a.stage+'-attempt.json')).exists():raise FileExistsError('No stage retries')
    if a.stage!='preflight' and not (root/'preflight.json').exists():raise ValueError('Constructor preflight required')
    if a.stage in ['T1','T2']:
        if json.loads((root/'reference-review.json').read_text()).get('plausible') is not True:raise ValueError('Reference not reviewed')
    if a.stage=='T2':
        if json.loads((root/'T1-review.json').read_text()).get('plausible') is not True:raise ValueError('T1 not reviewed')
        if not json.loads((root/'results.json').read_text())[0]['passed']:raise ValueError('Earlier case failed')
    import mediapipe as mp
    import numpy as np
    from PIL import Image,ImageDraw
    if mp.__version__!=card['mediapipe']:raise ValueError('Runtime version changed')
    for name,v in card['model_assets'].items():
        if sha(Path(mp.__file__).parent/name)!=v['sha256']:raise ValueError('Model asset changed')
    write=lambda n,v:(root/n).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
    write(a.stage+'-attempt.json',dict(process_calls=0 if a.stage=='preflight' else 1))
    if a.stage=='preflight':
        with mp.solutions.pose.Pose(**card['configuration']):pass
        write('preflight.json',dict(initialized_and_closed=True,process_calls=0,configuration=card['configuration']));return
    key='reference' if a.stage=='reference' else next(x['current'] for x in card['cases'] if x['id']==a.stage)
    info=card['images'][key];im=Image.open(info['path']).convert('RGB')
    if im.size!=(info['width'],info['height']):raise ValueError('Native geometry changed')
    start=time.monotonic()
    with mp.solutions.pose.Pose(**card['configuration']) as detector:result=detector.process(np.asarray(im))
    points=None if not result.pose_landmarks else [[float(v.x),float(v.y),float(v.z),float(v.visibility)] for v in result.pose_landmarks.landmark]
    m=measure(points,im.size,card['rules']);write(a.stage+'.json',dict(image_sha256=info['sha256'],image_size=im.size,points=points,measurement=m,seconds=time.monotonic()-start))
    overlay=im.copy();draw=ImageDraw.Draw(overlay)
    if points:
        for i in REQUIRED:
            x,y,_,v=points[i]
            if 0<=x<=1 and 0<=y<=1:
                x*=im.width;y*=im.height;draw.ellipse((x-3,y-3,x+3,y+3),fill='red');draw.text((x+4,y),str(i)+' '+str(round(v,2)),fill='yellow')
    private=Path(info['path']).parent;overlay.save(private/(a.stage+'-overlay.png'))
    if a.stage=='reference':
        print(json.dumps(m))
        if not m['observable']:raise RuntimeError('Reference unusable;stop')
        return
    ref=json.loads((root/'reference.json').read_text())['measurement']
    prediction=compare(ref,m,card['rules']['relative_match_tolerance'])
    expected=next(c for c in card['cases'] if c['id']==a.stage)
    good=all(prediction[k]==expected['expected_'+k] for k in ['relationship','action','cue'])
    rows=[] if a.stage=='T1' else json.loads((root/'results.json').read_text())
    rows.append(dict(id=a.stage,prediction=prediction,passed=good));write('results.json',rows);print(json.dumps(rows[-1]))
    if not good:raise RuntimeError('Frozen transfer case failed;stop')


if __name__=='__main__':main()
