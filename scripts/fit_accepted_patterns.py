"""Extend accepted posture banks and fit source-balanced descriptive tempo."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mirrorcoach.alignment import align
from mirrorcoach.posture import PostureReference
from mirrorcoach.reference import KEYS,ReferenceTracker,valid_feature_row
from mirrorcoach.tempo_reference import fit_tempo_profile


def admit_source(review,world,replay):
    sha=world['contract']['video_sha256']
    if review.get('role')!='accepted_reference_development' or review.get('posture')!='accepted_whole_clip' or review.get('tempo')!='suitable_whole_clip':
        raise ValueError('Accepted development source required; evaluation sources cannot fit')
    if sha!=review['sha256'] or sha!=replay['video_sha256']:raise ValueError('Review/replay/source mismatch')


def check_training_cycle_freshness(record):
    """Archived reports must meet the same motion-evidence age gate as new outputs."""
    t=record.get('generated_at');end=(record.get('refined_boundaries') or {}).get('standing_reached')
    if any(not isinstance(v,(int,float)) or isinstance(v,bool) or not math.isfinite(v) or v<0 for v in (t,end)) or end>t or t-end>.75:
        raise ValueError('Stale or invalid motion evidence cannot train accepted patterns')


def extend_model(baseline,banks,review):
    if review.get('role')!='accepted_reference_development':raise ValueError('Evaluation source cannot fit')
    result=copy.deepcopy(baseline)
    for bank in result['banks']:bank.setdefault('source_id','marine-bodyweight')
    for bank in banks:
        if bank.get('source_id')!=review['id']:raise ValueError('Bank source mismatch')
    result['banks'].extend(copy.deepcopy(banks))
    result['training'].update(source_recordings=2,source_video_sha256s=[baseline['training']['source_video_sha256'],review['sha256']],
                              selection='One fixed per-source-bank extension; existing Marine parameters retained, no pooled posture or evaluation tuning',
                              added_source_review=review)
    result['limits']='Two accepted training recordings; source-specific distributions, continuous distances only. No calibrated form verdict. Evaluation footage excluded from fit.'
    PostureReference(result)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('baseline','motion-model','features','world-report','replay','review','primary-replay','output-dir'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    import numpy as np
    import sklearn
    from sklearn.covariance import LedoitWolf
    load=lambda p:json.loads(p.read_text())
    baseline=load(args.baseline);motion=load(args.motion_model);rows=load(args.features);world=load(args.world_report)
    replay=load(args.replay);review=load(args.review);primary=load(args.primary_replay)
    admit_source(review,world,replay)
    if primary['video_sha256']!=baseline['training']['source_video_sha256']:raise ValueError('Primary replay mismatch')
    if len(rows)!=world['frames'] or len(rows)!=len(replay['outputs']):raise ValueError('Training frame contract mismatch')
    if any(row['seconds']!=output['seconds'] for row,output in zip(rows,replay['outputs'])):raise ValueError('Feature/replay clock mismatch')
    for report in (primary,replay):
        if report['motion_model_sha256']!=hashlib.sha256(args.motion_model.read_bytes()).hexdigest():raise ValueError('Motion model/replay mismatch')
        for record in report['records']:
            if record['fully_bounded_cycle']:check_training_cycle_freshness(record)
    for key in ('mediapipe','configuration','model_assets'):
        if baseline['feature_contract'][key]!=world['contract'][key]:raise ValueError('Extractor mismatch')
    reference=motion['reference'];groups=[[] for _ in reference['poses']];began=time.perf_counter()
    complete=[r for r in replay['records'] if r['fully_bounded_cycle']]
    for record in complete:
        marks=record['refined_boundaries'];window=[r for r in rows if marks['descent_start']<=r['seconds']<=marks['standing_reached']]
        if not window or any(not valid_feature_row(r) for r in window):raise ValueError('Masked training cycle')
        query=[tuple((reference['top'][i]-r[k])/reference['scales'][i] for i,k in enumerate(KEYS)) for r in window]
        path,_=align(reference['poses'],query)
        for i in range(len(groups)):
            matches=[[window[j][k] for k in KEYS] for ti,j in path if ti==i]
            if not matches:raise ValueError('Missing aligned point')
            groups[i].append(np.asarray(matches).mean(axis=0))
    if len(complete)<2:raise ValueError('Multiple complete cycles required')
    phase=ReferenceTracker(reference);banks=[]
    for i,samples in enumerate(groups):
        estimator=LedoitWolf().fit(np.asarray(samples));cov=estimator.covariance_+np.eye(4)
        banks.append({'source_id':review['id'],'phase':phase.phase(i),'reference_seconds':reference['times'][i],
                      'mean':estimator.location_.tolist(),'covariance':cov.tolist(),'precision':np.linalg.inv(cov).tolist(),
                      'example_cycles':len(samples),'shrinkage':float(estimator.shrinkage_)})
    model=extend_model(baseline,banks,review)
    model['training']['added_source_cycles']=[r['refined_boundaries'] for r in complete]
    model['training']['scikit_learn_version']=sklearn.__version__
    sources=[{'id':'marine-bodyweight','video_sha256':primary['video_sha256'],'review_record':'benchmarks/offline-results/DC-003/marine-bodyweight-jose-review.json',
              'cycles':[r['refined_durations_seconds'] for r in primary['records'] if r['fully_bounded_cycle']]},
             {'id':review['id'],'video_sha256':review['sha256'],'review_record':str(args.review),
              'cycles':[r['refined_durations_seconds'] for r in complete]}]
    tempo=fit_tempo_profile(sources)
    tempo['training_provenance']={'motion_model_sha256':hashlib.sha256(args.motion_model.read_bytes()).hexdigest(),
                                 'primary_replay_sha256':hashlib.sha256(args.primary_replay.read_bytes()).hexdigest(),
                                 'added_replay_sha256':hashlib.sha256(args.replay.read_bytes()).hexdigest(),
                                 'phase_labels':'Past-only automatically inferred durations, not new reviewed timestamps'}
    args.output_dir.mkdir(parents=True,exist_ok=True)
    exports={}
    for name,value in (('posture-model',model),('tempo-model',tempo)):
        p=args.output_dir/(name+'.json');p.write_text(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n')
        exports[name]={'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    if exports['posture-model']['bytes']>100000:raise ValueError('Model size budget exceeded')
    report={'artifacts':exports,'fit_wall_seconds':time.perf_counter()-began,'posture_banks':len(model['banks']),
            'training_sources':[s['id'] for s in sources],'added_cycles':len(complete),'source_reviews':'Whole-clip acceptance; aligned boundaries are generated, not new expert labels',
            'limits':'No evaluation footage used in fitting; no universal tempo or correct-form threshold.'}
    (args.output_dir/'fit-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':main()
