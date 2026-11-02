"""One frozen provisional typical-motion coverage expansion; development only."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import statistics as stats
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mirrorcoach.positive_reference import extract_cycle
from mirrorcoach.positive_transfer import ExploratoryTransferMemory

METRIC='bilateral_mean'
CONTEXT={'variation':'observed_bodyweight_squat_like_lowering_rising','loading':'bodyweight',
         'range_mode':'continuous_cycle_depth_not_qualified_or_amplitude_normalized'}


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True);parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args();root=args.root;output=args.output_dir;started=time.perf_counter()
    if output.exists():raise FileExistsError('Preserve prior output')
    previous=root/'benchmarks/offline-results/DC-032/pilot'
    receipt=json.loads((previous/'pilot-summary.json').read_text())
    for name,digest in receipt['output_hashes'].items():
        if sha(previous/name)!=digest:raise ValueError('Baseline changed')
    baseline=copy.deepcopy(json.loads((previous/'positive-exemplar-memory.json').read_text())['samples'])
    candidates_file=root/'benchmarks/offline-results/DC-034/eligibility.json'
    eligibility=json.loads(candidates_file.read_text()); candidates={c['id']:c for c in eligibility['candidates']}
    input_manifest=json.loads((previous/'input-manifest.json').read_text())
    extractor=input_manifest['extractor_contract']; private=root/'benchmarks/private/offline'
    phase_model=root/'benchmarks/offline-results/DC-019/motion-model.json'
    phase_sha=sha(phase_model)
    if any(source['motion_model_sha256']!=phase_sha for source in input_manifest['sources']):raise ValueError('Original phase model changed')
    for sample in baseline:
        sample['original_context_before_exploratory_harmonization']=sample['context'];sample['context']=dict(CONTEXT)
        sample['participant_overlap_group']='unresolved_mmfit_overlap_no_person_split' if sample['source_id'].startswith('mmfit') else 'marine_identity_relation_unverified'
    additions=[]; queries=[];inputs=[]
    for sid,folder,replay,role in [('w02','dc030/w02-world','dc030/w02-components.json','provisional'),
                                   ('w19','dc030/w19-world','dc030/w19-components.json','provisional'),
                                   ('w20','dc015/mmfit-w20-world','dc019/mmfit20-components.json','query')]:
        feature=private/folder/'world-features.json';meta=feature.with_name('world-cache-metadata.json');cache=feature.with_name('world-cache.npz')
        metadata=json.loads(meta.read_text());rows=json.loads(feature.read_text());trace=json.loads((private/replay).read_text())
        if {k:metadata['contract'][k] for k in ('mediapipe','configuration','model_assets')}!=extractor:raise ValueError('Extractor mismatch')
        if sha(cache)!=metadata['cache_sha256'] or trace['query_feature_sha256']!=sha(feature):raise ValueError('Cache identity mismatch')
        if trace['video_sha256']!=metadata['contract']['video_sha256']:raise ValueError('Video identity mismatch')
        if trace['motion_model_sha256']!=phase_sha:raise ValueError('Incompatible phase model')
        if sid!='w20':
            candidate=candidates[sid]
            for actual,key in [(sha(feature),'feature_sha256'),(sha(cache),'cache_sha256'),(sha(meta),'metadata_sha256'),(sha(private/replay),'replay_sha256')]:
                if actual!=candidate[key]:raise ValueError('Candidate audit changed')
            if sha(Path(candidate['video']))!=candidate['video_sha256'] or candidate['video_sha256']!=trace['video_sha256']:raise ValueError('Candidate video changed')
            sheet=Path(candidate['evidence_sheet'])
            if sha(sheet)!=candidate['evidence_sheet_sha256']:raise ValueError('Visual evidence changed')
        else:
            original=next(s for s in input_manifest['sources'] if s['id']=='mmfit-w20')
            for actual,key in [(sha(feature),'feature_sha256'),(sha(meta),'metadata_sha256'),(sha(private/replay),'replay_sha256')]:
                if actual!=original[key]:raise ValueError('Known query changed')
        count=0
        for i,record in enumerate(trace['records']):
            if not record['fully_bounded_cycle']:continue
            cycle=extract_cycle(rows,record['refined_boundaries'],generated_at=record['generated_at'])
            cycle.update(id=f'mmfit-{sid}-cycle-{i}',source_id=f'mmfit-{sid}',video_sha256=trace['video_sha256'],context=dict(CONTEXT),
                         view_status='reviewed_adequate_demo_view',view_group='frontal_assistant_samples' if sid=='w02' else 'oblique_assistant_samples' if sid=='w19' else 'reviewed_query_projection_unvalidated',
                         participant_overlap_group='unresolved_mmfit_overlap_no_person_split',
                         rights_status='permitted_local_reference_analysis',
                         rights_provenance='MM-Fit RGB v2 CC BY4.0 retained original metadata and THIRD_PARTY.md',
                         quality_provenance={'source_feature_sha256':sha(feature),'phase_trace_sha256':sha(private/replay),'scope':'provisional demonstration, not validated best practice' if role=='provisional' else 'previous Jose whole-clip accepted query, now inspected development'})
            if role=='provisional':
                cycle.update(role='provisional_demonstration_development',use_scope='exploratory_typical_motion_only',
                             quality_status='exercise_label_and_visual_suitability_not_expert_validated',
                             exercise_label_provenance={'record':'dc030/source-manifest.json','sha256':sha(private/'dc030/source-manifest.json'),'label':'squat activity interval, not technique truth'},
                             visual_suitability_provenance={'record':str(candidates_file),'sha256':sha(candidates_file),'sheet_sha256':candidates[sid]['evidence_sheet_sha256'],'scope':'assistant six-frame review, not expert acceptance'})
                additions.append(cycle)
            else:
                cycle['role']='diagnostic_query_development_not_fit';queries.append(cycle)
            count+=1
        inputs.append({'id':sid,'role':role,'cycles':count,'feature_sha256':sha(feature),'cache_sha256':sha(cache),'metadata_sha256':sha(meta),'trace_sha256':sha(private/replay),'video_sha256':trace['video_sha256']})
    if len(baseline)!=14 or len(additions)!=11 or len(queries)!=10:raise ValueError('Unexpected cycle availability')
    expanded=baseline+additions;before=ExploratoryTransferMemory(baseline);after=ExploratoryTransferMemory(expanded)
    rows=[];reload_checks=0
    restored=ExploratoryTransferMemory(json.loads(json.dumps(expanded)))
    for query in baseline+additions+queries:
        a=before.describe(query,METRIC);b=after.describe(query,METRIC)
        if b!=restored.describe(query,METRIC):raise ValueError('Serialization mismatch')
        reload_checks+=1
        for result in (a,b):
            if any(c['reference_source_id']==query['source_id'] for c in result['comparisons']):raise ValueError('Recording leakage')
        da=a['nearest']['distance_degrees'];db=b['nearest']['distance_degrees']
        if db>da+1e-12:raise ValueError('Nearest-example distance increased after nested expansion')
        rows.append({'id':query['id'],'source_id':query['source_id'],'quality_role':query['role'],
                     'before':a,'after':b,'distance_reduction_degrees':da-db})
    controls=[]
    for name,change in [('dumbbell',('context','loading','dumbbell')),('pulses',('context','range_mode','pulses')),('visibility',('anchor_visibility',5,.1))]:
        q=copy.deepcopy(queries[0]);field,key,value=change;q[field][key]=value;r=after.describe(q,METRIC)
        if r['comparisons']:raise ValueError('Control must abstain')
        controls.append({'control':name,'status':r['status']})
    alias=copy.deepcopy(queries[0]);alias['source_id']='renamed-derivative';alias['video_sha256']=additions[0]['video_sha256']
    r=after.describe(alias,METRIC)
    if any(c['reference_source_id']==additions[0]['source_id'] for c in r['comparisons']):raise ValueError('Duplicate alias leakage')
    controls.append({'control':'renamed_same_video_derivative','excluded_original_recording':additions[0]['source_id']})
    summary={}
    for source in sorted({r['source_id'] for r in rows}):
        selected=[r for r in rows if r['source_id']==source]
        a=stats.median(r['before']['nearest']['distance_degrees'] for r in selected);b=stats.median(r['after']['nearest']['distance_degrees'] for r in selected)
        summary[source]={'cycles':len(selected),'before_median':a,'after_median':b,'median_reduction_percent':100*(a-b)/a,
                         'strictly_reduced_cycles':sum(r['distance_reduction_degrees']>1e-10 for r in selected),
                         'after_nearest_source_counts':{s:sum(r['after']['nearest']['reference_source_id']==s for r in selected) for s in sorted({r['after']['nearest']['reference_source_id'] for r in selected})}}
    output.mkdir(parents=True)
    exports={'baseline-exploratory-context.json':{'version':'DC035-v0','samples':baseline},
             'expanded-provisional-memory.json':{'version':'DC035-v1','samples':expanded,'scope':'development_typical_motion_only_no_best_practice_claim','metric':METRIC},
             'input-manifest.json':{'sources':inputs,'original_DC032_bank_sha256':sha(previous/'positive-exemplar-memory.json'),'candidate_audit_sha256':sha(candidates_file),'person_split':'none, unknown participants conservatively overlapping, source-disjoint only','context':CONTEXT},
             'paired-comparisons.json':rows}
    for name,v in exports.items():(output/name).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
    report={'baseline_cycles':len(baseline),'expanded_cycles':len(expanded),'added_provisional_cycles':len(additions),'query_cycles_not_fit':len(queries),
            'comparison_cycles':len(rows),'metric':METRIC,'summary':summary,'controls':controls,'reload_checks':reload_checks,
            'no_person_independence_or_accuracy_claim':True,'thresholds_selected':False,'optimizer_runs':0,'new_pose_extractions':0,
            'elapsed_seconds':time.perf_counter()-started,'output_hashes':{n:sha(output/n) for n in exports}}
    (output/'summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':main()
