import pathlib,json,hashlib,os
from acquisition_registry import Registry,now
p=pathlib.Path(__file__).parent;authority=p.parent/'split-audit-2026-11-03/family-split-v1.json';digest=hashlib.sha256(authority.read_bytes()).hexdigest();assert digest=='aeeaad02ae0bc560973c5de7662a75304bb13016a1e2381bee93a1db82d51cb8'
prior=json.loads(authority.read_text());oldids={r['source_id'] for r in prior['roles']};oldfamilies={r['source_family_id'] for r in prior['roles']};additions=json.loads((p/'batch17-preparation-additions.json').read_text());roles={'RoyfbpR5nmA':'final_test','vE6z5hARhKs':'final_test','oas5rJiC61w':'validation','aUpuffoGm_A':'training_pool'}
rows=[]
for e in additions['entries']:
 sid=e['source_id'];assert sid not in oldids and e['source_family_channel_id'] not in oldfamilies
 row={'source_id':sid,'source_family_id':e['source_family_channel_id'],'publisher':e['channel'],'source_sha256':e['sha256'],'video_path_pi':e['video_path'],'intended_role':roles[sid],'status':'reserved_new_family_pending_integration_versioned_extension','project_exposure':'acquisition previews and saved-media decode/context/content-dedup QA only; no ASR, university teacher or student model run','known_related_component_labels':[e['source_family_channel_id'],e['channel']]+(['Victor Tellez','vtellez_coach'] if sid=='oas5rJiC61w' else ['Raul, DeportesUncomo trainer; surname not verified'] if sid=='vE6z5hARhKs' else []),'component_limits':'Known publisher/explicit-person labels only. No known cross-component relation found; not verified person-disjoint. Merge transitive related-person/repost/near-duplicate components before split acceptance; collect more groups if percentages conflict.','source_scope':'qualifies source with useful ordinary passages, not whole-video training','no_training_preparation_until_authority_updated':True}
 if row['intended_role']=='final_test':row['seal']='No ASR, teacher selection, training extraction, or student inference for tuning.'
 if sid=='vE6z5hARhKs':row['saved_target_range_seconds']=[194,197];row['timing_note']='Saved local video differs slightly from approximate public storyboard timing; use original-video coordinates for downstream alignment.'
 if sid=='aUpuffoGm_A':row['saved_target_range_seconds']=[15.5,18.5]
 rows.append(row)
proposal={'schema_version':1,'created_at_utc':now(),'authoritative_parent':str(authority),'authoritative_parent_sha256':digest,'frozen_parent_modified':False,'status':'separate reservation/proposal; integration worker to accept as versioned split extension before training prep','new_source_count':4,'entries':rows,'combined_source_count_if_integrated':61,'combined_training_pool_if_integrated':43,'combined_diagnostic_sources':6,'combined_validation_if_integrated':5,'combined_sealed_final_test_if_integrated':7,'planning_validation_total_including_diagnostics':11,'remaining_deficits_if_integrated':{'training':27,'validation_including_monitoring':4,'sealed_final_test':8,'total':39},'base_model_pretraining_exposure':'unknown; public footage not guaranteed absent','family_grouping':'Transitive known person/publisher/repost/near-duplicate components take precedence over exact percentages; frozen unrelated sources unchanged.'}
def save(path,obj):
 t=path.with_name(path.name+'.tmp');t.write_text(json.dumps(obj,indent=2));os.replace(t,path)
save(p/'family-split-extension-batch17-proposal.json',proposal)
reg=Registry(p/'acquisition-registry.json')
with reg.transaction() as records:
 for row in rows:
  x=next(x for x in records if x.get('key')=='youtube:'+row['source_id']);x.update(split_reservation=row['intended_role'],split_reservation_manifest='family-split-extension-batch17-proposal.json',preparation_hold_until_versioned_authority=True,updated_at=now())
latest=json.loads((p/'LATEST.json').read_text());latest.update(distinct_preparation_sources=61,additional_qualified_sources_needed=39,separate_split_extension_proposal='family-split-extension-batch17-proposal.json',discovery_provenance='discovery-methods-and-source-trail.json',next_batch='batch18-preview-results.json');save(p/'LATEST.json',latest)
assert hashlib.sha256(authority.read_bytes()).hexdigest()==digest
print(json.dumps({k:v for k,v in proposal.items() if k!='entries'},indent=2))
