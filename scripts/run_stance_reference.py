"""Staged frozen stance task. Existing pose assets only; no optimization."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import time

from mirrorcoach.stance_reference import REQUIRED, measure, compare


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--stage',choices=['preflight','reference','S1','S3'],required=True)
    a=p.parse_args();repo=Path(__file__).resolve().parents[1]
    source=repo/'benchmarks/training-runs/2026-11-03/stance-reference-task-v1'
    plan=json.loads((a.root/'PLAN.json').read_text())
    write=lambda n,v:(a.root/n).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
    for name,h in json.loads((a.root/'CODE_LOCK.json').read_text()).items():
        if sha(repo/name)!=h:raise ValueError('Code/plan lock changed')
    if sha(source/'FREEZE.json')!=plan['parent_freeze_sha256']:raise ValueError('Parent freeze changed')
    for name,h in json.loads((source/'FREEZE.json').read_text())['files'].items():
        if sha(source/name)!=h:raise ValueError('Frozen task changed')
    task=json.loads((source/'TASK.json').read_text());e=json.loads((source/'SOURCE_EVIDENCE.json').read_text())
    images=e['frames'];private=repo/'benchmarks/private/stance-reference-run-v1';private.mkdir(parents=True,exist_ok=True)
    for im in images.values():
        if sha(im['local_review_path'])!=im['sha256']:raise ValueError('Image changed')
    elapsed=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(plan['started_at_utc'])).total_seconds()
    if elapsed>3600:raise RuntimeError('Original 60-minute budget exhausted')
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
    import mediapipe as mp
    import numpy as np
    from PIL import Image, ImageDraw
    contract=json.loads((repo/'benchmarks/offline-results/DC-006/world-cache-metadata.json').read_text())['contract']
    if mp.__version__!=contract['mediapipe']:raise ValueError('Pose runtime changed')
    for name,info in contract['model_assets'].items():
        if sha(Path(mp.__file__).parent/name)!=info['sha256']:raise ValueError('Existing model asset changed; no download')
    config=dict(static_image_mode=True,model_complexity=1,smooth_landmarks=False,enable_segmentation=False,min_detection_confidence=.5)
    destination=a.root/(a.stage+'.json')
    if destination.exists() or (a.root/(a.stage+'-attempt.json')).exists():raise FileExistsError('No repeated stage')
    if a.stage=='preflight':
        write('preflight-attempt.json',dict(process_calls=0))
        with mp.solutions.pose.Pose(**config):pass
        write('preflight.json',dict(initialized_and_closed=True,process_calls=0,configuration=config,assets=contract['model_assets']))
        return
    if not (a.root/'preflight.json').exists():raise ValueError('Constructor preflight required')
    if a.stage=='reference':key='selected_reference'
    else:
        review=json.loads((a.root/'reference-review.json').read_text())
        if review.get('plausible') is not True:raise ValueError('Reference visually rejected')
        if a.stage=='S3':
            review=json.loads((a.root/'S1-review.json').read_text())
            if review.get('plausible') is not True:raise ValueError('S1 visually rejected')
            if not all(x['passed'] for x in json.loads((a.root/'results.json').read_text())):raise ValueError('Earlier case failed')
        key='narrower_setup' if a.stage=='S1' else 'insufficient_view'
    info=images[key];im=Image.open(info['local_review_path']).convert('RGB')
    if im.size!=((384,192) if key=='insufficient_view' else (640,360)):raise ValueError('Native dimensions changed')
    write(a.stage+'-attempt.json',dict(image_sha256=info['sha256'],model_process_calls=1))
    started=time.monotonic()
    with mp.solutions.pose.Pose(**config) as detector:result=detector.process(np.asarray(im))
    points=None if not result.pose_landmarks else [[float(v.x),float(v.y),float(v.z),float(v.visibility)] for v in result.pose_landmarks.landmark]
    m=measure(points,im.size,plan['rules'])
    data=dict(image_sha256=info['sha256'],image_size=im.size,points=points,measurement=m,detection_seconds=time.monotonic()-started)
    write(a.stage+'.json',data)
    draw=ImageDraw.Draw(im)
    if points:
        for index in REQUIRED:
            x,y,_,v=points[index]
            if 0<=x<=1 and 0<=y<=1:
                px=x*im.width;py=y*im.height;draw.ellipse((px-3,py-3,px+3,py+3),fill='red');draw.text((px+4,py),str(index)+' '+str(round(v,2)),fill='yellow')
    im.save(private/(a.stage+'-overlay.png'))
    if a.stage=='reference':
        if not m['observable']:raise RuntimeError('Reference unusable; stop')
        print(json.dumps(dict(stage=a.stage,measurement=m,needs_visual_review=True)));return
    ref=json.loads((a.root/'reference.json').read_text())['measurement']
    emitted=compare(ref,m,plan['rules']['relative_match_tolerance'])
    # Expected case labels are used only here, after prediction, for evaluation.
    def scored(case,prediction):
        expected=next(c for c in task['cases'] if c['id']==case)
        good=all(prediction[k]==expected['expected_'+k] for k in ['relationship','action','cue'])
        return dict(id=case,prediction=prediction,passed=good)
    rows=[] if a.stage=='S1' else json.loads((a.root/'results.json').read_text())
    rows.append(scored(a.stage,emitted))
    if a.stage=='S1':rows.append(scored('S2',compare(ref,ref,plan['rules']['relative_match_tolerance'])))
    write('results.json',rows);print(json.dumps(rows))
    if not all(r['passed'] for r in rows):raise RuntimeError('Case failure; stop without retries')


if __name__=='__main__':main()
