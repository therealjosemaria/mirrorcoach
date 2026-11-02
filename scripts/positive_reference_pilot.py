"""Bounded positive-only exemplar feasibility on existing accepted cached recordings."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mirrorcoach.positive_reference import PositiveReferenceMemory, extract_cycle
from mirrorcoach.tempo_reference import fit_tempo_profile, TempoReference, weighted_quantile


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(); root = args.root; began = time.perf_counter()
    specs = [
        ('marine-bodyweight', 'dc006/marine-bodyweight', 'marine',
         'benchmarks/offline-results/DC-003/marine-bodyweight-jose-review.json', 'accepted_reference_development'),
        ('mmfit-w16', 'dc010/mmfit-w16-world', 'mmfit16',
         'benchmarks/reviews/mmfit-w16-jose-review.json', 'accepted_reference_development'),
        ('mmfit-w20', 'dc015/mmfit-w20-world', 'mmfit20',
         'benchmarks/reviews/mmfit-w20-jose-review.json', 'known_accepted_validation_not_final_test')]
    inputs = []; samples = []; extractor = None; rejected = []
    motion_path = root/'benchmarks/offline-results/DC-019/motion-model.json'
    for source_id, folder, replay_name, review_path, role in specs:
        feature = root/'benchmarks/private/offline'/folder/'world-features.json'
        metadata = feature.with_name('world-cache-metadata.json')
        replay_path = root/f'benchmarks/private/offline/dc019/{replay_name}-components.json'
        review_file = root/review_path
        rows=json.loads(feature.read_text()); meta=json.loads(metadata.read_text())
        replay=json.loads(replay_path.read_text()); review=json.loads(review_file.read_text())
        source_sha=meta['contract']['video_sha256']
        if source_sha != review['sha256'] or source_sha != replay['video_sha256']:
            raise ValueError('Source/review/replay identity mismatch')
        if replay['query_feature_sha256'] != digest(feature) or replay['motion_model_sha256'] != digest(motion_path):
            raise ValueError('Feature or phase-model identity mismatch')
        contract={k:meta['contract'][k] for k in ('mediapipe','configuration','model_assets')}
        if extractor is not None and extractor != contract: raise ValueError('Incompatible extractor cache')
        extractor=contract
        accepted=(review.get('posture')=='accepted_whole_clip' and review.get('tempo')=='suitable_whole_clip')
        if source_id=='marine-bodyweight':
            accepted=review['form_review']['status']=='confirmed_whole_clip_judgement' and review['tempo_review']['status']=='approved_qualitatively'
        if not accepted: raise ValueError('Whole-clip accepted positive example required')
        provenance={'review_path':review_path,'review_sha256':digest(review_file),
                    'reviewer':'Jose','scope':'whole_clip_acceptance_only_phase_marks_generated',
                    'feature_sha256':digest(feature),'metadata_sha256':digest(metadata),
                    'replay_sha256':digest(replay_path),'motion_model_sha256':digest(motion_path)}
        count=0
        for index, record in enumerate(replay['records']):
            if not record['fully_bounded_cycle']: continue
            try:
                item=extract_cycle(rows,record['refined_boundaries'],generated_at=record['generated_at'])
            except ValueError as exc:
                rejected.append({'source_id':source_id,'record_index':index,'reason':str(exc)})
                continue
            item.update(id=f'{source_id}-cycle-{index}',source_id=source_id,video_sha256=source_sha,
                        context={'variation':'selected_accepted_bodyweight_squat','loading':'bodyweight',
                                 'range_mode':'continuous_full_cycle'},role=role,
                        rights_status='permitted_local_reference_analysis',
                        rights_provenance='THIRD_PARTY.md retained Marine public-domain / MM-Fit RGB CC BY4.0 notices',
                        view_status='reviewed_adequate_demo_view',
                        view_group=source_id+'_reviewed_view_projection_unvalidated',
                        body_proportion_status='not_estimated_or_normalized; standing angle offset only',
                        quality_provenance=provenance)
            samples.append(item);count+=1
        inputs.append({'id':source_id,'role':role,'features':str(feature),'source_video_sha256':source_sha,
                       'accepted_complete_cycles':count,**provenance})
    training=[s for s in samples if s['role']=='accepted_reference_development']
    queries=[s for s in samples if s['role']!='accepted_reference_development']
    if rejected or len(training)!=14 or len(queries)!=10:
        raise ValueError('Unexpected/missing cached positive cycles: '+json.dumps(rejected))
    memory=PositiveReferenceMemory(training)
    result_rows=[]; summaries={}
    for relative in (False,True):
        name='standing_start_relative' if relative else 'raw_angles'
        development=[]
        for sample in training:
            result=memory.describe(sample,relative=relative,exclude_ids=[sample['id']])
            development.append({'id':sample['id'],'source_id':sample['source_id'],
                                'distance':result['nearest']['distance_degrees']})
        source_ids=sorted({s['source_id'] for s in training})
        # Descriptive source-balanced empirical rank. Not a calibrated probability.
        def rank(value):
            return sum(sum(r['distance']<=value for r in development if r['source_id']==source)
                       /sum(r['source_id']==source for r in development) for source in source_ids)/len(source_ids)
        scored=[]
        for sample in queries:
            result=memory.describe(sample,relative=relative)
            result.update(query_id=sample['id'],query_source_id=sample['source_id'],
                          source_balanced_development_distance_rank_not_correctness=rank(result['nearest']['distance_degrees']))
            scored.append(result);result_rows.append(result)
        summaries[name]={'leave_one_cycle_out_development':development,
                         'development_source_balanced_median_distance':weighted_quantile([
                             (r['distance'],1/len(source_ids)/sum(x['source_id']==r['source_id'] for x in development))
                             for r in development],.5),
                         'development_distance_median':statistics.median(r['distance'] for r in development),
                         'known_positive_query_distance_median':statistics.median(r['nearest']['distance_degrees'] for r in scored),
                         'known_positive_query_distance_min':min(r['nearest']['distance_degrees'] for r in scored),
                         'known_positive_query_distance_max':max(r['nearest']['distance_degrees'] for r in scored),
                         'query_distances_by_reference_source':{source:[next(c['distance_degrees'] for c in r['comparisons'] if c['reference_source_id']==source) for r in scored] for source in source_ids}}
    tempo_sources=[{'id':source,'video_sha256':next(s['video_sha256'] for s in training if s['source_id']==source),
                    'review_record':next(s['quality_provenance']['review_path'] for s in training if s['source_id']==source),
                    'cycles':[s['durations_seconds'] for s in training if s['source_id']==source]} for source in source_ids]
    tempo=fit_tempo_profile(tempo_sources);tempo_runtime=TempoReference(tempo)
    output=args.output_dir;output.mkdir(parents=True,exist_ok=True)
    exports={'input-manifest.json':{'sources':inputs,'extractor_contract':extractor},
             'positive-exemplar-memory.json':{'schema_version':1,'kind':'positive_phase_exemplar_memory_no_gaussian',
                                             'samples':training,'scope':'offline_estimated_lower_body_angles_only'},
             'comparison-results.json':{'summaries':summaries,'query_results':result_rows},
             'tempo-descriptions.json':{'positive_profile':tempo,'known_positive_queries':[
                 {'id':q['id'],'description':tempo_runtime.describe(q['durations_seconds'])} for q in queries]}}
    for filename,value in exports.items():
        p=output/filename
        if p.exists():raise FileExistsError('Preserve prior run: '+str(p))
        p.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
    restored=PositiveReferenceMemory(json.loads((output/'positive-exemplar-memory.json').read_text())['samples'])
    for relative in (False,True):
        representation='standing_start_relative' if relative else 'raw_angles'
        for query in queries:
            expected=next(r for r in result_rows if r['query_id']==query['id'] and r['representation']==representation)
            assert restored.describe(query,relative=relative)['comparisons']==expected['comparisons']
    summary={'positive_reference_cycles':len(training),'reference_recordings':len(source_ids),
             'known_positive_query_cycles':len(queries),'new_pose_extractions':0,'optimizer_training_runs':0,
             'gaussian_assumption':False,'fault_examples_required':False,'correctness_threshold':None,
             'export_reload_comparison_checks_passed':20,
             'comparison_summary':{k:{kk:vv for kk,vv in v.items() if 'median' in kk or 'query_distance_' in kk} for k,v in summaries.items()},
             'pilot_seconds':time.perf_counter()-began,
             'limits':'Two accepted source recordings only, generated offline phase marks, lower-body pose estimates. '
                      'Known w20 validation has informed prior policy; no untouched-test or universal good/bad claim. '
                      'View/body-proportion confounds and missing upper-body/contact evidence remain.',
             'output_hashes':{name:digest(output/name) for name in exports}}
    (output/'pilot-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
