"""Standard bodyweight mode replay; no live pipeline or anatomy verdict."""
import argparse,copy,hashlib,json,os,platform,statistics,time
from pathlib import Path
import numpy as np
from mirrorcoach.articulated_pose import extract_articulated_features,SCHEMA_VERSION
from mirrorcoach.component_reference import ComponentReferenceMemory,align_components
from mirrorcoach.positive_reference import extract_cycle
from mirrorcoach.bodyweight_mode import BodyweightModeSession,OBSERVED_CONTEXT,fit_positive_support_policy
from scripts.articulated_pose_feasibility import validate_output_location


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')


def replay(bundle,events):
    model=ComponentReferenceMemory.load(bundle['component_model']);policy=bundle['mode_policy'];sessions={};rows=[]
    for event in sorted(events,key=lambda e:(e['source_video_sha256'],e['last_input_seconds'])):
        s=sessions.setdefault(event['source_video_sha256'],BodyweightModeSession(model,policy));r=s.update(event)
        r.update(source_id=event['source_id'],input_role=event['input_role']);rows.append(r)
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--bundle',type=Path);p.add_argument('--events',type=Path);a=p.parse_args();validate_output_location(a.root,a.output_dir)
    if a.output_dir.exists():raise FileExistsError('Preserve prior output')
    if bool(a.bundle)!=bool(a.events):p.error('Supply both bundle and events for saved-policy replay')
    a.output_dir.mkdir(parents=True);started=time.perf_counter()
    if a.bundle:
        bundle=json.loads(a.bundle.read_text());events=json.loads(a.events.read_text())['events'];rows=replay(bundle,events)
        write(a.output_dir/'saved-policy-results.json',{'bundle_sha256':sha(a.bundle),'events_sha256':sha(a.events),'rows':rows})
        print(json.dumps({'saved_policy_events':len(rows),'cue_events':sum(bool(x['session']['pt_cues']) for x in rows)}));return
    root=a.root;pilot=root/'runs/DC-039/component-pilot';model_path=pilot/'component-reference-model.json'
    if sha(model_path)!='e25baf4738706d14cd04d7cafdb709284cb2e25ffc111bcb0a1f029e004d1897':raise ValueError('Frozen component bank changed')
    model_data=json.loads(model_path.read_text());ComponentReferenceMemory.load(model_data)
    training_rows=json.loads((pilot/'development-comparisons.json').read_text())['rows']
    policy=fit_positive_support_policy(training_rows,model_sha256=sha(model_path))
    bundle={'schema_version':1,'mode':'standard_bodyweight_squat','component_model':model_data,'mode_policy':policy,'limits':'Selected context, no depth/tempo prescription. Anatomical action mapping unvalidated; framing assistance only when independently supported.'}
    private=root/'benchmarks/private/offline';positive=json.loads((pilot/'development-queries.json').read_text())['samples']
    previous_events={e['cycle_id']:e for e in json.loads((root/'benchmarks/offline-results/DC-037/development-evidence.json').read_text())['events']}
    events=[]
    for q in positive:
        old=previous_events[q['id']]
        events.append({'source_id':q['source_id'],'input_role':'reference_development','source_video_sha256':q['video_sha256'],'cycle_id':q['id'],
                       'last_input_seconds':old['last_input_seconds'],'generated_at':old['generated_at'],'evidence_end_seconds':old['evidence_end_seconds'],
                       'fully_bounded_cycle':True,'observed_context':dict(OBSERVED_CONTEXT),'query':q,'framing_evidence':None,
                       'context_provenance':'Existing supplied source activity/visual review, not automatic live recognition'})
    feature=private/'dc030/w01-world/world-features.json';metadata=feature.with_name('world-cache-metadata.json');m=json.loads(metadata.read_text());cache=feature.with_name('world-cache.npz')
    if sha(cache)!=m['cache_sha256']:raise ValueError('Control cache changed')
    trace_path=private/'dc030/w01-components.json';trace=json.loads(trace_path.read_text())
    if trace['video_sha256']!=m['contract']['video_sha256'] or trace['query_feature_sha256']!=sha(feature):raise ValueError('Control source/feature identity mismatch')
    lock={'model_sha256':sha(model_path),'comparison_calibration_sha256':sha(pilot/'development-comparisons.json'),'control_cache_sha256':sha(cache),
          'control_trace_sha256':sha(trace_path),'policy_sha256':hashlib.sha256(json.dumps(policy,sort_keys=True).encode()).hexdigest(),
          'current_visual_confirmation_frames':{'cycle0':[33,35],'cycle1':[57,59]},'confirmation_scope':'Assistant inspected only the specified current source frames; not future motion or anatomy labels',
          'code_sha256':{name:sha(root/name) for name in ['mirrorcoach/bodyweight_mode.py','scripts/bodyweight_coach_replay.py']},'w12_used':False}
    write(a.output_dir/'policy-lock.json',lock)
    rows=json.loads(feature.read_text())
    with np.load(cache,allow_pickle=False) as d:world=d['world'];image=d['image'];times=d['seconds']
    derived=extract_articulated_features(world,image);arrays={}
    for name,g in derived['groups'].items():
        arrays[name+'__values']=g['values'];arrays[name+'__valid']=g['valid'];arrays[name+'__visibility']=g['minimum_estimated_visibility']
    fps=16.;control=0
    for i,record in enumerate(trace['records']):
        if not record['fully_bounded_cycle']:continue
        q=extract_cycle(rows,record['refined_boundaries'],generated_at=record['generated_at'])
        q.update(id=f'mmfit-w01-cycle-{i}',source_id='mmfit-w01',recording_group='mmfit-w01',video_sha256=trace['video_sha256'],context=copy.deepcopy(positive[0]['context']),
                 role='development_framing_control_never_bank_fit',rights_status='permitted_local_reference_analysis',view_status='reviewed_adequate_demo_view',
                 quality_provenance='Dataset squat interval plus assistant visual review; lower-body joint evidence, shoes clipped; no technique acceptance',component_schema_version=SCHEMA_VERSION,registered_coordinate_frame_id=None)
        q['components']=align_components(times,arrays,q,generated_at=record['generated_at'])
        clock=record['generated_at'];end=record['refined_boundaries']['standing_reached'];boundary=None
        if i in (0,1):
            indices=[int(round(clock*fps))-2,int(round(clock*fps))]
            if indices!=([33,35] if i==0 else [57,59]):raise ValueError('Reviewed current-frame identity changed')
            foot=image[indices][:,[27,28,29,30,31,32]];visible=np.minimum(foot[:,:,3],world[indices][:,[27,28,29,30,31,32],3])
            outside=((foot[:,:,:2]<0)|(foot[:,:,:2]>1)).any(axis=(1,2))
            if outside.all():
                boundary={'kind':'confirmed_source_clipping_with_current_boundary_points','source_video_sha256':q['video_sha256'],
                          'source_visual_review_confirmed':True,'confirmation_provenance':'DC040 assistant visual review of current source frames '+str(indices)+'; both shoe regions cut by source boundary; no force/technique inference',
                          'frame_indices':indices,'times_seconds':[x/fps for x in indices],'source_fps':fps,'minimum_estimated_visibility':float(visible.min())}
        events.append({'source_id':'mmfit-w01','input_role':'previously_inspected_framing_development_control','source_video_sha256':q['video_sha256'],'cycle_id':q['id'],
                       'last_input_seconds':clock,'generated_at':clock,'evidence_end_seconds':end,'fully_bounded_cycle':True,'observed_context':dict(OBSERVED_CONTEXT),'query':q,'framing_evidence':boundary,
                       'context_provenance':'Existing dataset squat interval and source visual frames; not positive-technique approval or unseen test'})
        control+=1
    if len(positive)!=25 or control!=7 or len(events)!=32:raise ValueError('Fixed development scope changed')
    write(a.output_dir/'standard-bodyweight-bundle.json',bundle);write(a.output_dir/'development-events.json',{'events':events,'role':'32development_cycles_25reference_plus7framing_control_no_fresh_accuracy'})
    result=replay(bundle,events);restored=replay(json.loads((a.output_dir/'standard-bodyweight-bundle.json').read_text()),json.loads((a.output_dir/'development-events.json').read_text())['events'])
    if result!=restored:raise ValueError('Saved-policy replay mismatch')
    checks=1
    for source in sorted({e['source_video_sha256'] for e in events}):
        ordered=sorted([e for e in events if e['source_video_sha256']==source],key=lambda e:e['last_input_seconds'])
        for count in sorted({1,len(ordered)//2,len(ordered)}):
            if not count:continue
            prefix=replay(bundle,ordered[:count]);ids={e['cycle_id'] for e in ordered[:count]};expected=[r for r in result if r['cycle_id'] in ids]
            if prefix!=expected:raise ValueError('Past-prefix mismatch')
            checks+=1
        cues=[r for r in result if r['source_video_sha256']==source and r['session']['pt_cues']]
        if any(b['available_at_seconds']-a['available_at_seconds']<8 for a,b in zip(cues,cues[1:])):raise ValueError('Cooldown violation')
    write(a.output_dir/'bodyweight-results.json',{'rows':result,'role':'development_offline_assisted_context_no_anatomical_accuracy_claim'})
    cue_events=[{'source':r['source_id'],'seconds':r['available_at_seconds'],'text':r['session']['narration'],'category':r['cue_category'],'cycle_id':r['cycle_id']} for r in result if r['session']['pt_cues']]
    summary={'mode':'standard_bodyweight_squat','reference_cycles':25,'framing_control_cycles':7,'total_events':32,'source_recordings':5,
             'framing_setup_cue_events':len(cue_events),'anatomical_or_movement_correction_events':0,
             'reference_development_cue_events':sum(bool(r['session']['pt_cues']) for r in result if r['input_role']=='reference_development'),
             'persistent_unmapped_difference_events':sum(bool(r['persistent_unmapped_differences']) for r in result),
             'pure_abstention_events':sum(not r['session']['pt_cues'] for r in result),'cue_events':cue_events,
             'replay_prefix_checks_passed':checks,'saved_policy_exact_events':len(restored),'timing_or_depth_targets_imposed':False,
             'anatomical_corrective_accuracy':None,'w12_used':False,'new_pose_inference':0,'new_reference_fit_on_w01':False,
             'seconds':time.perf_counter()-started,'python':platform.python_version(),'numpy':np.__version__,
             'artifact_hashes':{name:sha(a.output_dir/name) for name in ['policy-lock.json','standard-bodyweight-bundle.json','development-events.json','bodyweight-results.json']},
             'limits':'Framing assistance is not movement-coaching success. Source context and two clipping confirmations are supplied offline evidence, not autonomous live vision. Positive residual extent cannot establish a needed anatomical action.'}
    write(a.output_dir/'summary.json',summary);print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
