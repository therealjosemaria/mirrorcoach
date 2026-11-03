import pathlib,json,hashlib,os,importlib.util
p=pathlib.Path(__file__).parent;path=p.parent/'split-audit-2026-11-03/family-split-v3.json';digest=hashlib.sha256(path.read_bytes()).hexdigest();assert digest=='d6419ffaa9a0b134862a47d9c728534731a8fc1be87c0839acb7955b2104004a';split=json.loads(path.read_text())
spec=importlib.util.spec_from_file_location('sections',p/'pi_section_transfer.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);blocked=[]
for r in split['roles']:
 if r['assigned_role']=='training_pool':assert m.check_partition({'source_id':r['source_id']},split)=='training_pool'
 else:
  try:m.check_partition({'source_id':r['source_id']},split)
  except ValueError:blocked.append({'source_id':r['source_id'],'role':r['assigned_role']})
  else:raise RuntimeError('nontraining_guard_failed')
assert len(blocked)==27 and sum(r['role']=='final_test' for r in blocked)==13
policy=json.loads((p/'future-transfer-policy.json').read_text());previous=policy['authoritative_family_split_sha256'];policy.update(authoritative_family_split=str(path),authoritative_family_split_sha256=digest,current_frozen_counts=split['counts'],planning_only_deficits={'training':20,'validation_including_six_diagnostics':1,'final_test':2,'additional_qualified_unique_sources':23})
m.atom(p/'future-transfer-policy.json',policy);latest=json.loads((p/'LATEST.json').read_text());records=json.loads((p/'acquisition-registry.json').read_text());active=[{'key':x['key'],'worker_pid':x.get('worker_pid')} for x in records if x['status']=='inprogress'];latest.update(frozen_family_split='../split-audit-2026-11-03/family-split-v3.json',frozen_family_split_sha256=digest,running_processes=active);m.atom(p/'LATEST.json',latest)
receipt={'previous_policy_hash':previous,'new_authoritative_split':str(path),'verified_sha256':digest,'frozen_roles':split['counts'],'nontraining_sources_blocked':len(blocked),'sealed_final_sources_blocked':13,'old_split_v1_untouched':True,'student_or_teacher_calls':0,'no_media_or_frozen_training_data_changes':True}
m.atom(p/'split-authority-upgrade-v3-receipt.json',receipt);print(json.dumps(receipt,indent=2))
