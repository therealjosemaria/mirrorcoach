"""Fixed development-only positive-transfer diagnosis; no threshold selection."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics as stats
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mirrorcoach.positive_reference import extract_cycle
from mirrorcoach.positive_transfer import METRICS, TransferReferenceMemory


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args(); root=args.root; started=time.perf_counter()
    import numpy as np  # Existing research environment, no install or inference.
    baseline=root/'benchmarks/offline-results/DC-032/pilot'
    manifest=json.loads((baseline/'input-manifest.json').read_text())
    receipt=json.loads((baseline/'pilot-summary.json').read_text())
    for name,sha in receipt['output_hashes'].items():
        if digest(baseline/name)!=sha:raise ValueError('DC032 baseline hash mismatch')
    bank=json.loads((baseline/'positive-exemplar-memory.json').read_text())['samples']
    inputs=[]; audit={}; queries=[]
    replay_names={'marine-bodyweight':'marine','mmfit-w16':'mmfit16','mmfit-w20':'mmfit20'}
    for source in manifest['sources']:
        feature=Path(source['features']); metadata=feature.with_name('world-cache-metadata.json')
        replay=root/'benchmarks/private/offline/dc019'/f"{replay_names[source['id']]}-components.json"
        review=root/source['review_path']
        for path,key in [(feature,'feature_sha256'),(metadata,'metadata_sha256'),(replay,'replay_sha256'),(review,'review_sha256')]:
            if digest(path)!=source[key]:raise ValueError('Cached input identity changed')
        meta=json.loads(metadata.read_text()); cache=feature.with_name('world-cache.npz')
        if digest(cache)!=meta['cache_sha256']:raise ValueError('World landmark cache hash mismatch')
        if meta['contract']['video_sha256']!=source['source_video_sha256']:raise ValueError('Source identity mismatch')
        if {k:meta['contract'][k] for k in ('mediapipe','configuration','model_assets')}!=manifest['extractor_contract']:raise ValueError('Extractor mismatch')
        rows=json.loads(feature.read_text()); rep=json.loads(replay.read_text())
        cycles=[extract_cycle(rows,r['refined_boundaries'],generated_at=r['generated_at']) for r in rep['records'] if r['fully_bounded_cycle']]
        if source['id']=='mmfit-w20':
            template=json.loads(json.dumps(bank[0]))
            for i,c in enumerate(cycles):
                item={**template,**c,'id':f'mmfit-w20-diagnostic-{i}','source_id':'mmfit-w20','video_sha256':source['source_video_sha256'],
                      'role':'diagnostic_development_query_not_bank_fit','quality_provenance':source,
                      'view_group':'mmfit-w20_reviewed_view_projection_unvalidated'}
                queries.append(item)
        with np.load(cache,allow_pickle=False) as data:
            world=data['world']; image=data['image']; times=data['seconds']
            if world.shape!=(len(times),33,4) or image.shape!=world.shape or not np.isfinite(world).all() or not np.isfinite(image).all():raise ValueError('Invalid landmark cache')
            frames=[]
            for c in cycles:
                frames.extend(np.where((times>=c['anchor_times_seconds'][0])&(times<=c['anchor_times_seconds'][-1]))[0].tolist())
            frames=sorted(set(frames)); w=world[frames,:,:3]; p=image[frames]
            required=[11,12,23,24,25,26,27,28]
            visible=np.minimum(world[frames][:,required,3],p[:,required,3])
            lengths=np.stack([np.linalg.norm(w[:,a]-w[:,b],axis=1) for a,b in [(23,25),(25,27),(24,26),(26,28)]],axis=1)
            cvs=lengths.std(axis=0)/lengths.mean(axis=0)
            ratios=lengths[:,[0,2]]/lengths[:,[1,3]]
            hipspan=np.linalg.norm(w[:,23]-w[:,24],axis=1)
            leglength=(lengths[:,0]+lengths[:,1]+lengths[:,2]+lengths[:,3])/2
            audit[source['id']]={
                'complete_cycles':len(cycles),'unique_cycle_frames':len(frames),
                'minimum_required_landmark_visibility':float(visible.min()),
                'fraction_required_visibility_below_point6':float((visible<.6).mean()),
                'estimated_segment_length_cv_left_thigh_shin_right_thigh_shin':cvs.tolist(),
                'estimated_thigh_shin_ratio_median_left_right':np.median(ratios,axis=0).tolist(),
                'estimated_hip_width_over_leg_length_median':float(np.median(hipspan/leglength)),
                'median_anchor_poses':[[stats.median(c['poses'][a][j] for c in cycles) for j in range(4)] for a in range(11)],
                'median_absolute_side_difference_knee_hip':[stats.median(abs(c['poses'][a][j]-c['poses'][a][j+1]) for c in cycles for a in range(11)) for j in (0,2)],
                'median_durations_seconds':{k:stats.median(c['durations_seconds'][k] for c in cycles) for k in cycles[0]['durations_seconds']},
                'limits':'Estimated segment ratios/CV are detector diagnostics, not measured body proportions or tracking identity truth; cropped feet remain unresolved.'}
        inputs.append({**source,'world_cache_sha256':digest(cache),'diagnostic_role':'development_inspected_no_fresh_holdout'})
    memory=TransferReferenceMemory(bank); results={}; parity=0
    for metric in METRICS:
        rows=[]
        for samples,label,disjoint in [(bank,'same_recording_LOCO_baseline',False),(bank,'recording_disjoint_development',True),(queries,'w20_diagnostic_query_no_bank_fit',True)]:
            for sample in samples:
                result=memory.describe(sample,metric,exclude_query_recording=disjoint)
                restored=TransferReferenceMemory(json.loads(json.dumps(bank)))
                if result!=restored.describe(sample,metric,exclude_query_recording=disjoint):raise ValueError('Reload mismatch')
                parity+=1
                rows.append({'id':sample['id'],'source_id':sample['source_id'],'protocol':label,'result':result})
        def summary(label):
            selected=[r for r in rows if r['protocol']==label]
            return {source:{'cycles':len(rr),'median':stats.median(r['result']['nearest']['distance_degrees'] for r in rr),
                            'min':min(r['result']['nearest']['distance_degrees'] for r in rr),
                            'max':max(r['result']['nearest']['distance_degrees'] for r in rr)}
                    for source in sorted({r['source_id'] for r in selected})
                    for rr in [[r for r in selected if r['source_id']==source]]}
        results[metric]={'summary':{p:summary(p) for p in sorted({r['protocol'] for r in rows})},'comparisons':rows}
    output=args.output_dir
    if output.exists():raise FileExistsError('Preserve prior run')
    output.mkdir(parents=True)
    exports={'input-manifest.json':{'sources':inputs,'baseline_summary_sha256':digest(baseline/'pilot-summary.json'),
                                   'split':'All inspected sources development; w20 never bank fit; person mapping Marine/MMFit unknown, w16/w20 author-disjoint'},
             'landmark-audit.json':audit,'ablation-results.json':results}
    for name,value in exports.items():(output/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
    summary={'source_recordings':3,'bank_cycles':14,'diagnostic_query_cycles':10,'metrics':list(METRICS),
             'reload_comparisons_passed':parity,'new_extractions':0,'optimizer_runs':0,'elapsed_seconds':time.perf_counter()-started,
             'threshold_selected':False,'calibrated_correctness':False,'deployment_changed':False,
             'summary':{k:v['summary'] for k,v in results.items()},'output_hashes':{n:digest(output/n) for n in exports}}
    (output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
