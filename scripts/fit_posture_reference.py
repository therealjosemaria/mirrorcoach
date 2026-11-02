"""Fit a small accepted-only posture distribution on the reviewed Marine source."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mirrorcoach.posture import PostureReference
from mirrorcoach.reference import ReferenceTracker,KEYS,WEIGHTS
from align_squat_reference import align,normalize,vector


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('features','alignment','world-report','output'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    import numpy as np
    import sklearn
    from sklearn.covariance import LedoitWolf
    rows=json.loads(args.features.read_text());alignment=json.loads(args.alignment.read_text());world=json.loads(args.world_report.read_text())
    if alignment['video_sha256']!=world['contract']['video_sha256']:raise ValueError('Training source identity mismatch')
    reference=alignment['reference'];groups=[[] for _ in reference['poses']];cycles=[];began=time.perf_counter()
    for proposal in alignment['proposals']:
        if not proposal['fully_bounded_cycle']:continue
        start,end=proposal['window_seconds'];window=[row for row in rows if start<=row['seconds']<=end]
        if any(vector(r) is None for r in window):raise ValueError('Masked training interval')
        path,_=align(reference['poses'],[normalize(vector(r),reference) for r in window])
        for index in range(len(groups)):
            matches=[vector(window[j]) for i,j in path if i==index]
            if not matches:raise ValueError('Unmatched template point')
            groups[index].append(np.asarray(matches).mean(axis=0))
        cycles.append(proposal['boundaries'])
    if len(cycles)<2:raise ValueError('Multiple accepted example cycles required')
    phase_model=ReferenceTracker(reference);banks=[];minimum_eigenvalue=float('inf')
    for i,samples in enumerate(groups):
        estimator=LedoitWolf().fit(np.asarray(samples))
        covariance=estimator.covariance_+np.eye(4)*1.
        precision=np.linalg.inv(covariance);minimum_eigenvalue=min(minimum_eigenvalue,float(np.linalg.eigvalsh(covariance).min()))
        banks.append({'phase':phase_model.phase(i),'reference_seconds':reference['times'][i],
                      'mean':estimator.location_.tolist(),'covariance':covariance.tolist(),'precision':precision.tolist(),
                      'example_cycles':len(samples),'shrinkage':float(estimator.shrinkage_)})
    model={'schema_version':1,'model_type':'accepted_only_phase_conditioned_gaussian_reference',
           'feature_keys':list(KEYS),'feature_contract':world['contract'],'allow_left_right_swap':True,
           'lower_body_distance_weights':list(WEIGHTS),'banks':banks,
           'training':{'source_video_sha256':alignment['video_sha256'],'accepted_complete_cycles':cycles,
                       'source_recordings':1,'phase_labels':'First reviewed, remaining offline aligned proposals; not extra expert labels',
                       'estimator':'LedoitWolf','scikit_learn_version':sklearn.__version__,'covariance_noise_floor_degrees_squared':1.,
                       'selection':'One analytic fit, no optimizer/epochs/sweep or validation split within recording'},
           'limits':'One accepted recording only. Continuous distance, no good/bad cutoff or correctness probability. Cross-person/view generalization and cue accuracy unvalidated.'}
    runtime=PostureReference(model);errors=[]
    for bank,samples in zip(banks,groups):
        for query in samples:
            row={**dict(zip(KEYS,query.tolist())),**{k.replace('_degrees','_visibility'):1. for k in KEYS}}
            got=runtime.score(row,bank['phase'])['distance'];expected=[]
            for other in banks:
                if other['phase']!=bank['phase']:continue
                for q in (query,query[[1,0,3,2]]):
                    delta=(q-np.asarray(other['mean']))*np.sqrt(WEIGHTS)
                    expected.append(float(np.sqrt(max(0.,delta@np.asarray(other['precision'])@delta/sum(WEIGHTS)))))
            errors.append(abs(got-min(expected)))
    if max(errors)>1e-8:raise AssertionError('Export/runtime score mismatch')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(model,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n')
    report={'fit_wall_seconds':time.perf_counter()-began,'accepted_cycles':len(cycles),'banks':len(banks),
            'minimum_covariance_eigenvalue':minimum_eigenvalue,'maximum_export_runtime_error':max(errors),
            'model_bytes':args.output.stat().st_size,'model_sha256':hashlib.sha256(args.output.read_bytes()).hexdigest(),
            'limits':'Fit/serialization mechanism checks, not independent posture accuracy.'}
    args.output.with_suffix('.report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':main()
