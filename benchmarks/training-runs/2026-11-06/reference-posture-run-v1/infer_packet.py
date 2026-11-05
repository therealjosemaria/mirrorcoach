"""Root-owned bounded pose pass; source labels frozen before inference."""
import datetime
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def exact_caches(root):
    """Reuse only a verified prior packet/image and raw-ledger identity."""
    cache={}
    for report in Path(root).glob('*-FEATURES.json'):
        old=json.loads(report.read_text())
        if sha(old['packet'])!=old['packet_sha256'] or sha(old['raw_ledger_path'])!=old['raw_ledger_sha256']:
            raise ValueError('Prior packet/pose ledger changed')
        images={r['id']:r for r in json.loads(Path(old['packet']).read_text())['rows']}
        for line in Path(old['raw_ledger_path']).read_text().splitlines():
            raw=json.loads(line);row=images[raw['id']]
            cache[(row['id'],row['image_sha256'],tuple(row['size']))]=raw['image_points']
    return cache


def validate_roles(rows, split):
    official={r['source_id']:r for r in split['roles']}
    for row in rows:
        source=official.get(row['source_id'])
        if source is None or source['assigned_role']=='final_test':
            raise ValueError('Unknown or sealed-final source')
        if row['source_role']!=source['assigned_role'] or row['family']!=source['source_family_id']:
            raise ValueError('Official source role/family mismatch')
        expected='evaluation' if source['assigned_role']!='training_pool' else row['fit_role']
        if row['fit_role']!=expected or expected not in ('fit','calibration','evaluation'):
            raise ValueError('Invalid packet allocation')


def run(packet_path,tag,stage='A'):
    from features import extract,select_static_side
    from mirrorcoach.locked_hip_leg import LockedHipLeg
    lock=json.loads((HERE/'EXECUTION_LOCK.json').read_text())
    if stage not in ('A','B'):raise ValueError('Invalid inference stage')
    clock=lock if stage=='A' else json.loads((HERE/'STAGE_B_LOCK.json').read_text())
    deadline=datetime.datetime.fromisoformat(clock['started_at_utc'])+datetime.timedelta(minutes=lock[stage+'_wall_minutes'])
    if datetime.datetime.now(datetime.timezone.utc)>deadline:raise ValueError('Stage deadline exceeded')
    packet=json.loads(Path(packet_path).read_text());rows=packet['rows']
    validate_roles(rows,json.loads((REPO/'benchmarks/training-runs/2026-11-03/family-split-v4.json').read_text()))
    if stage=='A' and any(r['source_role']!='training_pool' for r in rows):raise ValueError('StageA training pool only')
    if stage=='B' and any(r['fit_role']!='evaluation' for r in rows):raise ValueError('StageB evaluation only')
    if tag=='early2' and (len(rows)>36 or len({r['source_id'] for r in rows})!=2):raise ValueError('Early cap')
    c=json.loads((REPO/'benchmarks/training-runs/2026-11-04/four-component-measurement-v2/CONTRACT.json').read_text())
    configuration_lock=json.loads((HERE/'POSE_CONFIGURATION_LOCK.json').read_text())
    if any(c[k]!=v for k,v in configuration_lock.items()):
        raise ValueError('Frozen pose/model/measurement settings changed')
    preflight=json.loads((HERE/'RUNTIME_PREFLIGHT.json').read_text())
    if not preflight['passed'] or preflight['configuration']!=c['configuration']:
        raise ValueError('Runtime configuration differs from preflight')
    for name,h in json.loads((HERE/'PROTECTED.json').read_text()).items():
        if sha(REPO/name)!=h:raise ValueError('Protected file changed')
    for row in rows:
        if sha(row['image_path'])!=row['image_sha256']:raise ValueError('Frozen image changed')
    private=REPO/'benchmarks/private/reference-posture-run-v1/inference';private.mkdir(parents=True,exist_ok=True)
    ledger=private/(tag+'-poses.jsonl')
    if ledger.exists() or (HERE/(tag+'-FEATURES.json')).exists():raise FileExistsError('No repeated packet')
    import mediapipe as mp
    from PIL import Image
    import numpy as np
    assert mp.__version__==c['mediapipe']
    for name,h in c['model_assets'].items():
        if sha(Path(mp.__file__).parent/name)!=h:raise ValueError('Model hash changed')
    results=[];legs={};cache=exact_caches(HERE);new_calls=0
    ordered=sorted(rows,key=lambda r:(r['source_id'],r['position']!='standing',r['source_seconds']))
    rules=c['hip_measure_rules']
    with ledger.open('x') as log,mp.solutions.pose.Pose(**c['configuration']) as pose:
        for row in ordered:
            count=json.loads((HERE/'CALLS.json').read_text())
            if datetime.datetime.now(datetime.timezone.utc)>deadline:raise ValueError('Deadline')
            im=Image.open(row['image_path']).convert('RGB');assert list(im.size)==row['size']
            if row.get('rgb_sha256') and hashlib.sha256(im.tobytes()).hexdigest()!=row['rgb_sha256']:raise ValueError('RGB mismatch')
            key=(row['id'],row['image_sha256'],tuple(row['size']))
            if key in cache:
                points=cache[key];origin='exact_prior_packet_cache'
            else:
                if count['new_pose_calls']>=500:raise ValueError('StageAB call cap')
                count['new_pose_calls']+=1;(HERE/'CALLS.json').write_text(json.dumps(count,indent=2)+'\n');new_calls+=1
                value=pose.process(np.asarray(im));points=None if value.pose_landmarks is None else [[v.x,v.y,v.z,v.visibility] for v in value.pose_landmarks.landmark];origin='new_static_pose'
            log.write(json.dumps(dict(id=row['id'],image_points=points,size=row['size'],origin=origin))+'\n');log.flush()
            result={k:row[k] for k in ('id','source_id','family','source_role','fit_role','position','context','facing','source_seconds')}
            try:
                view_key=(row['source_id'],row['facing'])
                if view_key not in legs:
                    legs[view_key]=select_static_side(points,row['size'],facing=row['facing'])
                result.update(extract(points,row['size'],facing=row['facing'],side=legs[view_key]),usable=True)
            except ValueError as error:result.update(usable=False,reason=str(error))
            results.append(result)
    out=dict(packet_sha256=sha(packet_path),packet=packet_path,rows=results,usable=sum(r['usable'] for r in results),images=len(rows),raw_ledger_path=str(ledger),raw_ledger_sha256=sha(ledger),new_calls=new_calls)
    with (HERE/(tag+'-FEATURES.json')).open('x') as f:json.dump(out,f,indent=2)
    print(json.dumps({'tag':tag,'images':len(rows),'usable':out['usable'],'unusable':[{k:r.get(k) for k in ('id','position','reason')} for r in results if not r['usable']]}))


if __name__=='__main__':run(sys.argv[1],sys.argv[2],sys.argv[3] if len(sys.argv)>3 else 'A')
