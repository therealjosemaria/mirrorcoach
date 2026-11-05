"""Known-exercise approximate reference replay. No new perception or fitting."""
import argparse
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
PARENT=HERE.with_name('reference-posture-run-v1')
sys.path.insert(0,str(REPO));sys.path.insert(0,str(PARENT))
spec=importlib.util.spec_from_file_location('frozen_replay_builder',PARENT/'build_replay.py')
legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
from mirrorcoach.coaching_queue import schedule


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def context_prediction(model,query):
    """Known exercise supports cue delivery; position diagnostics cannot veto it."""
    information=model.predict_position(query)
    try:
        posture=model.assess_bottom(query)
    except ValueError:
        angle=query.get('torso_degrees')
        if not isinstance(angle,(int,float)) or not -90<=angle<0:raise
        posture=dict(outcome=None,message=None,measured_degrees=angle,accepted_intervals=[],
            reason='Outside forward-inclination profile; no posture fault inferred')
    return dict(position=dict(position='known squat',admitted=True,
                reason='Exercise context supplied; exact phase is not a cue gate'),
                position_diagnostic=information,posture=posture)


def stance_summary(raw):
    if not raw:
        return 'Known squat setup; no new stance judgement on this sample.'
    return ('Width/reference '+str(round(raw['relative_ratio'],3))+'. Accepted band 0.90 to 1.10. '+
            'Observed '+str(raw['relationship'])+'; retained '+str(raw.get('retained_relationship')))


def hip_start_evidence(decisions,timestamp):
    return next((r['evidence'] for r in decisions['hip_start_observations']
                 if abs(r['source_seconds']-timestamp)<1e-8),None)


def compose(poses,decisions,model,family,catalog):
    side,misses=legacy.build_trace(poses,lambda query:context_prediction(model,query),family)
    side_by_time={round(r['timestamp'],6):r for r in side}
    old_by_time={round(r['timestamp'],6):r for r in decisions['trace']}
    trace=[]
    for row in sorted((r for r in poses if r.get('dense_rate_sample')),key=lambda r:r['source_pts_seconds']):
        t=row['source_pts_seconds'];key=round(t,6);old=old_by_time[key]
        if row['view']=='side':
            current=deepcopy(side_by_time[key]);current['component_scope']='torso'
            evidence=hip_start_evidence(decisions,t)
            if evidence:
                current['hips']=('Start evidence: hips back '+str(round(evidence.get('hip_back_change_pixels',0),1))+
                    ' px; knee bend change '+str(round(evidence.get('knee_bend_change_degrees',0),1))+' deg')
        else:
            current=dict(timestamp=t,image_points=row['image_points'],size=row['image_size'],facing='image_left',
                component_scope='stance',prediction=dict(position=dict(position='known squat setup',
                reason='Preserved stance component; no new torso assessment'),posture=None))
            raw=deepcopy(old['raw'].get('stance'));current['stance_evidence']=raw
            current['stance']=stance_summary(raw)
        trace.append(current)
    events,missing=legacy.stable_events(side,catalog)
    if missing:raise ValueError('Exact-message speech missing: '+str(missing))
    preserved=legacy.preserved_events(decisions)
    delivered=schedule(preserved+events,49,72.8,pause_seconds=2,max_age_seconds=12)
    return dict(trace=trace,side_trace=side,visibility_misses=misses,**delivered)


def run(output,catalog_path=None):
    from mirrorcoach.reference_posture import ReferencePostureModel
    contract=json.loads((HERE/'CONTRACT.json').read_text())
    import datetime
    if (datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(contract['started_at_utc'])).total_seconds()>5400:
        raise ValueError('Replay wall budget exceeded')
    for path,digest in contract['inputs_sha256'].items():
        if sha(REPO/path)!=digest:raise ValueError('Frozen replay input changed: '+path)
    protected=json.loads((PARENT/'PROTECTED.json').read_text())
    for path,digest in protected.items():
        if sha(REPO/path)!=digest:raise ValueError('Protected file changed: '+path)
    paths=dict(model=REPO/'benchmarks/private/reference-posture-run-v1/candidate/model.json',
        poses=REPO/'benchmarks/private/four-component-measurement-v2/POSE_TRACE.json',
        decisions=REPO/'benchmarks/training-runs/2026-11-05/measurement-driven-coach-v1/DECISIONS.json',
        video=REPO/'benchmarks/private/three-component-full-replay-v1/healthfx-original.mp4')
    model_sha=contract['scope']['reference_bank_sha256'];model=ReferencePostureModel.load(paths['model'],expected_sha256=model_sha)
    poses=json.loads(paths['poses'].read_text());decisions=json.loads(paths['decisions'].read_text())
    split=json.loads((REPO/'benchmarks/training-runs/2026-11-03/family-split-v4.json').read_text())
    family=next(r['source_family_id'] for r in split['roles'] if r['source_id']=='t_QsjDtqHN4')
    catalog={e['message']:{k:e[k] for k in ('audio_path','audio_sha256','duration_seconds')} for e in decisions['raw_events']}
    if catalog_path:catalog.update(json.loads(Path(catalog_path).read_text()))
    for audio in catalog.values():
        if sha(audio['audio_path'])!=audio['audio_sha256']:raise ValueError('Speech changed')
    result=compose(poses,decisions,model,family,catalog)
    result.update(label='Healthfx: COMPLETE squat | approximate reference coaching',mode='known_context',
        source_sha256=sha(paths['video']),model_sha256=model_sha,voice='Reed (English (US))',
        context='Known unloaded squat; torso side-view reference matching, stance/hip-start preserved',
        new_pose_calls=0,new_reference_fits=0,neural_updates=0,
        evaluation_scope='Exposed contextual replay; not independent validation or autonomous exercise identification',
        inputs_sha256={str(path):sha(path) for path in paths.values()})
    with Path(output).open('x') as stream:json.dump(result,stream,indent=2)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);p.add_argument('--audio-catalog')
    a=p.parse_args();r=run(a.output,a.audio_catalog)
    print(json.dumps(dict(trace_rows=len(r['trace']),side_rows=len(r['side_trace']),visibility_misses=r['visibility_misses'],scheduled=[{k:e[k] for k in ('component','message','evidence_time','start','end')} for e in r['scheduled']]),indent=2))
