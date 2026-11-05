"""Stage-C root-executed cached replay builder; --self-test never loads a model."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
sys.path.insert(0,str(REPO))
from features import extract,select_static_side
from mirrorcoach.coaching_queue import schedule

TRANSFORM=dict(native_size_wh=[640,360],crop_xywh_native=[0,0,640,360],
               scale_xy=[341/640,192/360],pad_left_top=[21,0])
CONTEXT='unloaded-bodyweight-nearside-bottom-v1'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def native_points(points,size):
    if size!=[384,192]:raise ValueError('Frozen padded dimensions changed')
    return [[(p[0]*384-21)/341,p[1],p[2],p[3]] for p in points]


def preserved_events(decisions):
    return [deepcopy(e) for e in decisions['raw_events'] if e['component'] in ('stance','hips')]


def stable_events(trace,catalog):
    """Require two current, matching posture outcomes; rejection breaks stability."""
    events=[];previous=None;missing=[]
    for row in trace:
        posture=row['prediction'].get('posture') or {}
        key=(posture.get('outcome'),posture.get('message'))
        if key[0] not in ('affirmation','adjustment') or not key[1]:
            previous=None;continue
        now=row['timestamp']
        if previous and key==previous[0] and 0<now-previous[1]<=.25+1e-9:
            audio=catalog.get(key[1])
            if audio is None:
                missing.append(dict(timestamp=now,message=key[1]));previous=(key,now);continue
            events.append(dict(id='fitted-torso-'+str(len(events)+1),component='torso',
                outcome=key[0],message=key[1],evidence_time=now,
                context_id='known-healthfx-squat',valid_until=72.8,
                evidence=dict(consecutive_samples=2,previous_time=previous[1],prediction=deepcopy(posture)),
                **audio))
        previous=(key,now)
    return events,missing


def build_trace(rows,predictor,family):
    selected=None;trace=[];misses=[]
    dense=sorted((r for r in rows if r['view']=='side' and r.get('dense_rate_sample')),key=lambda r:r['source_pts_seconds'])
    if len(dense)!=40:raise ValueError('Expected exactly forty frozen dense side rows')
    for row in dense:
        t=row['source_pts_seconds']
        item=dict(timestamp=t,image_points=row['image_points'],size=row['image_size'],
                  transform=deepcopy(TRANSFORM),facing='image_left')
        try:
            points=native_points(row['image_points'],row['image_size'])
            if selected is None:selected=select_static_side(points,[640,360],facing='image_left')
            measured=extract(points,[640,360],facing='image_left',side=selected)
            # No true position/depth label enters position recognition.
            query=dict(context=CONTEXT,family=family,features=measured['features'],
                       torso_degrees=measured['torso_degrees'],sensitivity_degrees=measured['sensitivity_degrees'])
            prediction=predictor(query)
            if prediction.get('posture') is None:
                prediction=deepcopy(prediction)
                prediction['posture']=dict(outcome=None,message=None,current_degrees=measured['torso_degrees'],
                    reason='position_not_admitted_bottom',accepted_intervals=[])
            item.update(prediction=prediction,selected_side=selected,measurement=measured)
        except ValueError as error:
            misses.append(dict(timestamp=t,reason=str(error)))
            item.update(selected_side=selected,prediction=dict(position=dict(admitted=False,position=None,reason=str(error)),
                posture=dict(outcome=None,message=None,reason=str(error),accepted_intervals=[])))
        trace.append(item)
    return trace,misses


def build(args):
    if not args.stage_c_authorized:raise ValueError('Root Stage-C authorization required')
    from mirrorcoach.reference_posture import ReferencePostureModel
    model=ReferencePostureModel.load(args.model,expected_sha256=args.model_sha256)
    poses=json.loads(Path(args.poses).read_text());decisions=json.loads(Path(args.decisions).read_text())
    split=json.loads((REPO/'benchmarks/training-runs/2026-11-03/family-split-v4.json').read_text())
    official=next(r for r in split['roles'] if r['source_id']=='t_QsjDtqHN4')
    catalog={e['message']:{k:e[k] for k in ('audio_path','audio_sha256','duration_seconds')} for e in decisions['raw_events']}
    if args.audio_catalog:catalog.update(json.loads(Path(args.audio_catalog).read_text()))
    for audio in catalog.values():
        if sha(audio['audio_path'])!=audio['audio_sha256']:raise ValueError('Cached speech hash mismatch')
    trace,misses=build_trace(poses,model.predict,official['source_family_id'])
    events,missing=stable_events(trace,catalog)
    delivery=schedule(preserved_events(decisions)+events,49,72.8,pause_seconds=2,max_age_seconds=12)
    result=dict(label='Healthfx complete squat | fitted reference posture + preserved stance/hips',
        source_sha256=sha(args.video),model_sha256=args.model_sha256,voice='Reed (English (US))',
        source_duration_expected=109.691066,trace=trace,**delivery,visibility_misses=misses,
        missing_audio=missing,query_source_id=official['source_id'],query_family=official['source_family_id'],
        evaluation_scope='Exposed incumbent replay; own-family retrieval excluded; not held-out validation',
        inputs_sha256={str(p):sha(p) for p in (args.poses,args.decisions,args.model,Path(__file__))})
    if missing:raise ValueError('Missing exact-message audio; create privately before rebuilding: '+str(missing))
    with Path(args.output).open('x') as stream:json.dump(result,stream,indent=2)
    return result


def self_test():
    # Test inverse coordinates without pose/model calls.
    p=native_points([[21/384,0,0,1],[362/384,1,0,1]],[384,192])
    assert p[0][:2]==[0,0] and abs(p[1][0]-1)<1e-12 and p[1][1]==1
    event=dict(id='old',component='torso');assert preserved_events(dict(raw_events=[event]))==[]
    stance=dict(id='s',component='stance');assert preserved_events(dict(raw_events=[event,stance]))==[stance]
    message='Good. Keep your chest lifted.'
    def row(t,outcome='affirmation'):
        return dict(timestamp=t,prediction=dict(posture=dict(outcome=outcome,message=message)))
    audio=dict(audio_path='/private/example',audio_sha256='x',duration_seconds=1)
    events,missing=stable_events([row(1),row(1.2),row(1.6),row(1.8,None),row(2),row(2.2)],{message:audio})
    assert [e['evidence_time'] for e in events]==[1.2,2.2] and not missing
    assert not stable_events([row(1)],{message:audio})[0]
    assert stable_events([row(1),row(1.2)],{})[1]
    # Actual queue must neither speak before evidence nor beyond set expiry.
    events=[dict(id='a',component='torso',outcome='affirmation',message=message,evidence_time=50,duration_seconds=1,valid_until=72.8),
            dict(id='b',component='hips',outcome='affirmation',message='hips',evidence_time=72.5,duration_seconds=1,valid_until=72.8)]
    q=schedule(events,49,72.8,pause_seconds=2,max_age_seconds=12)
    assert all(e['start']>=e['evidence_time'] and e['end']<=72.8 for e in q['scheduled'])
    assert len(q['scheduled'])==1
    native=[[.5,.5,0,1] for _ in range(33)]
    for i,xy in {11:(.45,.2),12:(.55,.2),23:(.45,.5),24:(.55,.5),25:(.45,.7),26:(.55,.7),27:(.45,.9),28:(.55,.9),29:(.43,.9),30:(.53,.9),31:(.48,.9),32:(.58,.9)}.items():native[i][:2]=xy
    padded=[[(v[0]*341+21)/384,v[1],v[2],v[3]] for v in native]
    rows=[dict(view='side',dense_rate_sample=True,source_pts_seconds=64.2+i*.2,image_size=[384,192],image_points=deepcopy(padded)) for i in range(40)]
    rows[1]['image_points'][29][3]=.1
    calls=[]
    def fake_predict(query):
        assert 'position' not in query and query['family']=='test-family'
        calls.append(query)
        return dict(position=dict(position='standing',admitted=True),posture=None)
    trace,misses=build_trace(rows,fake_predict,'test-family')
    assert len(calls)==39 and len(misses)==1 and len(trace)==40
    assert trace[0]['selected_side']==trace[1]['selected_side']=='left'
    assert trace[1]['prediction']['position']['admitted'] is False
    print('PASS: native geometry, stability, old-torso removal, causal queue, no label leakage and locked-leg visibility; zero actual model calls')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test',action='store_true');p.add_argument('--stage-c-authorized',action='store_true')
    for name in ('model','model-sha256','poses','decisions','video','output','audio-catalog'):p.add_argument('--'+name)
    a=p.parse_args()
    if a.self_test:self_test()
    else:
        if any(getattr(a,k) is None for k in ('model','model_sha256','poses','decisions','video','output')):p.error('All input paths/model hash required')
        print(json.dumps(dict(output=a.output,scheduled=len(build(a)['scheduled']))))
