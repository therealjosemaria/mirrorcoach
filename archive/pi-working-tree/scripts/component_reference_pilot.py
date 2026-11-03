"""Build/replay a fixed positive component bank, or compare a saved query list."""
import argparse,copy,hashlib,json,platform,statistics,sys,time
from pathlib import Path
import numpy as np
from mirrorcoach.articulated_pose import SCHEMA_VERSION
from mirrorcoach.component_reference import ComponentReferenceMemory,COMPONENTS,align_components
from mirrorcoach.positive_transfer import ExploratoryTransferMemory
from scripts.articulated_pose_feasibility import validate_output_location


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def write(path,data):path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True);parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--model',type=Path);parser.add_argument('--queries',type=Path)
    a=parser.parse_args();validate_output_location(a.root,a.output_dir)
    if a.output_dir.exists():raise FileExistsError('Preserve previous run')
    if bool(a.model)!=bool(a.queries):parser.error('Provide both model and queries for saved-model comparison')
    a.output_dir.mkdir(parents=True);started=time.perf_counter()
    if a.model:
        memory=ComponentReferenceMemory.load(json.loads(a.model.read_text()));queries=json.loads(a.queries.read_text())['samples']
        rows=[{'query_id':q['id'],'source_id':q['source_id'],'description':memory.describe(q)} for q in queries]
        write(a.output_dir/'saved-model-comparisons.json',{'model_sha256':sha(a.model),'query_sha256':sha(a.queries),'rows':rows})
        print(json.dumps({'saved_model_queries':len(rows),'output_dir':str(a.output_dir)}));return
    baseline_path=a.root/'benchmarks/offline-results/DC-035/reproduced/expanded-provisional-memory.json'
    if sha(baseline_path)!='f60f9063cff2217455e2e072c2653240bcfc371cc309deb758f489c31842b2a4':raise ValueError('Frozen DC035 bank changed')
    feature_root=a.root/'runs/DC-038/feature-pilot';feature_summary=feature_root/'summary.json'
    feature=json.loads(feature_summary.read_text());events_path=a.root/'benchmarks/offline-results/DC-037/development-evidence.json'
    evidence=json.loads(events_path.read_text());events={e['cycle_id']:e for e in evidence['events']}
    original=json.loads(baseline_path.read_text())['samples'];samples=copy.deepcopy(original)
    if len(samples)!=25 or {s['source_id'] for s in samples}!={'marine-bodyweight','mmfit-w16','mmfit-w02','mmfit-w19'}:raise ValueError('Fixed development scope changed')
    lock={'bank_sha256':sha(baseline_path),'component_feature_summary_sha256':sha(feature_summary),'timing_evidence_sha256':sha(events_path),
          'code_sha256':{name:sha(a.root/name) for name in ['mirrorcoach/articulated_pose.py','mirrorcoach/component_reference.py','scripts/component_reference_pilot.py']},
          'protocol':'11fixed phase anchors, native-unit RMS per component, whole recording/source/hash excluded, camera axes need registration, no global score/correctness threshold','w12_used':False}
    write(a.output_dir/'policy-lock.json',lock)
    features={s['source']:s for s in feature['sources']};loaded={}
    for source,info in features.items():
        p=feature_root/info['output']
        if sha(p)!=info['output_sha256']:raise ValueError('Feature derivative changed')
        with np.load(p,allow_pickle=False) as data:loaded[source]={k:data[k] for k in data.files}
    for sample in samples:
        source=sample['source_id'];info=features[source];arrays=loaded[source];event=events[sample['id']]
        if event['source_video_sha256']!=sample['video_sha256'] or info['video_sha256']!=sample['video_sha256']:raise ValueError('Source identity mismatch')
        sample['recording_group']=source;sample['component_schema_version']=SCHEMA_VERSION
        sample['registered_coordinate_frame_id']=None  # No calibration or camera registration was established.
        sample['components']=align_components(arrays['seconds'],arrays,sample,generated_at=event['generated_at'])
        sample['component_feature_provenance']={'feature_npz_sha256':info['output_sha256'],'input_cache_sha256':info['input_cache_sha256'],'feature_schema':SCHEMA_VERSION,'generated_at':event['generated_at'],'quality_role_not_promoted':sample['role']}
    memory=ComponentReferenceMemory(samples);model=memory.export();write(a.output_dir/'component-reference-model.json',model)
    write(a.output_dir/'development-queries.json',{'samples':samples,'role':'inspected_development_only_not_holdout'})
    restored=ComponentReferenceMemory.load(json.loads((a.output_dir/'component-reference-model.json').read_text()))
    legacy=ExploratoryTransferMemory(original);rows=[];parity=0
    for query in samples:
        r=memory.describe(query)
        if restored.describe(query)!=r:raise ValueError('Save/load comparison mismatch')
        expected=legacy.describe(query,'bilateral_mean')
        if r['baseline_lower_body']!=expected:raise ValueError('DC035 diagnostic behavior changed')
        parity+=1
        for component in r['components'].values():
            if any(c['reference_recording_group']==query['recording_group'] for c in component['comparisons']):raise ValueError('Recording leakage')
        rows.append({'query_id':query['id'],'source_id':query['source_id'],'description':r})
    # Real-data guard probes are altered metadata controls, not new human examples.
    q=copy.deepcopy(samples[0]);q['source_id']='renamed';q['recording_group']='renamed';r=memory.describe(q)
    assert all(c['reference_recording_group']!=samples[0]['recording_group'] for g in r['components'].values() for c in g['comparisons'])
    q=copy.deepcopy(samples[0]);q['context']['range_mode']='pulses';r=memory.describe(q);assert all(not g['comparisons'] for g in r['components'].values())
    q=copy.deepcopy(samples[0]);q['components']['torso_thigh_coordination']['minimum_visibility']=.2;r=memory.describe(q);assert not r['components']['torso_thigh_coordination']['comparisons']
    summaries={}
    for name in COMPONENTS:
        values=[];by_source={};statuses={}
        for row in rows:
            r=row['description']['components'][name];statuses[r['status']]=statuses.get(r['status'],0)+1
            if r['comparisons']:
                d=r['nearest']['distance_native_units'];values.append(d);by_source.setdefault(row['source_id'],[]).append(d)
        summaries[name]={'units':COMPONENTS[name][1],'supported_bank_trajectories':sum(s['components'][name]['status']=='supported' for s in samples),
                         'compared_queries':len(values),'status_counts':statuses,
                         'development_median_distance_native_units':statistics.median(values) if values else None,
                         'per_source_median':{s:statistics.median(v) for s,v in by_source.items()},
                         'nearest_recording_changed_vs_DC035':sum(row['description']['components'][name]['nearest']['reference_recording_group']!=row['description']['baseline_lower_body']['nearest']['reference_source_id'] for row in rows if row['description']['components'][name]['comparisons'])}
    write(a.output_dir/'development-comparisons.json',{'rows':rows,'role':'source_excluded_development_resemblance_not_accuracy'})
    summary={'model_samples':len(samples),'source_recordings':4,'accepted_reference_cycles':14,'provisional_cycles':11,'phase_anchors_per_cycle':11,
             'components':summaries,'DC035_exact_parity_queries':parity,'DC035_changed_queries':0,'save_load_comparisons_passed':parity,
             'metadata_guard_probes_passed':['renamed_video_excludes_entire_recording','pulse_context_abstains','low_component_confidence_abstains'],
             'global_quality_score':None,'anatomical_corrective_accuracy':None,'w12_used':False,'optimizer_runs':0,'new_pose_inference':0,
             'seconds':time.perf_counter()-started,'python':platform.python_version(),'numpy':np.__version__,
             'artifact_hashes':{name:sha(a.output_dir/name) for name in ['policy-lock.json','component-reference-model.json','development-queries.json','development-comparisons.json']},
             'limits':'Different component units/dimensions cannot be treated as lower/higher accuracy than the four-angle baseline. View registration absent for camera offsets. Source-excluded development only, no new independent test or correct/unsafe verdict.'}
    write(a.output_dir/'summary.json',summary);print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
