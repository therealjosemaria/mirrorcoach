import pathlib,json,hashlib,importlib.util,os
root=pathlib.Path('/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt')
p=root/'runs/acquisition-100'
spec=importlib.util.spec_from_file_location('transfer',p/'pi_section_transfer.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
split=root/'runs/split-audit-2026-11-03/family-split-v1.json';plan=json.loads(split.read_text());guards=[]
for row in plan['roles']:
 if row['assigned_role']=='training_pool':continue
 try:m.check_partition({'source_id':row['source_id']},plan)
 except ValueError as e:guards.append({'source_id':row['source_id'],'role':row['assigned_role'],'blocked':True,'reason':str(e)})
 else:raise RuntimeError('evaluation_guard_failed')
assert len(guards)==15
trial=p/'section-transfer-trial-2026-11-02';manifest=json.loads((trial/'section-transfer-manifest.json').read_text())
before=json.loads((trial/'protected-before.json').read_text())
assert all(m.sha(pathlib.Path(name))==digest for name,digest in before.items()), 'protected_input_changed'
receipt={'authoritative_split_sha256':m.sha(split),'guards':guards,'all_five_final_test_sources_blocked':sum(x['role']=='final_test' for x in guards)==5,'training_example_used':'_cejdPlc4qw','new_university_requests':0,'section_cache_hits':sum(x['cache_hit'] for x in manifest['sections']),'source_bytes':manifest['source_bytes'],'section_payload_bytes':manifest['section_payload_bytes'],'payload_reduction_percent':manifest['payload_reduction_percent'],'unit_tests':{'section_transfer':10,'acquisition_registry':14},'protected_alignment_transcript_teacher_hashes_unchanged':True,'frozen_split_unchanged':m.sha(split)=='aeeaad02ae0bc560973c5de7662a75304bb13016a1e2381bee93a1db82d51cb8'}
m.atom(p/'section-transfer-verification-results.json',receipt)
latest=json.loads((p/'LATEST.json').read_text());latest.update(future_section_transfer_policy='future-transfer-policy.json',future_section_transfer_script='pi_section_transfer.py',future_mac_section_receiver='transfer_sections_to_mac.py',section_transfer_verified_example='section-transfer-trial-2026-11-02/section-transfer-manifest.json',section_transfer_verification='section-transfer-verification-results.json',exposure_audit_reconciled='unexposed-family-candidates-v2.json',frozen_family_split='../split-audit-2026-11-03/family-split-v1.json',confirmed_goal={'qualified_unique_sources':100,'training':70,'validation_including_monitoring':15,'final_test':15},additional_qualified_sources_needed=43)
m.atom(p/'LATEST.json',latest)
print(json.dumps(receipt,indent=2))
