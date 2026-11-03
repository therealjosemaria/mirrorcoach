import pathlib,json
p=pathlib.Path(__file__).parent;f=p.parent/'split-audit-2026-11-03/family-split-v2.json';old=json.loads(f.read_text());roles={r['source_family_id']:r['assigned_role'] for r in old['roles']}
for name in ['family-split-extension-batch18-proposal.json','family-split-extension-batch19-proposal.json','family-split-extension-batch20-proposal.json']:
 for r in json.loads((p/name).read_text())['entries']:
  fid=r['source_family_id'];role=r['intended_role'];assert roles.get(fid,role)==role;roles[fid]=role
for x in json.loads((p/'registered-batch21.json').read_text()):
 m=json.loads((p/x['metadata_file']).read_text());print(json.dumps({'source_id':x['source_id'],'publisher':m.get('channel'),'source_family_id':m.get('channel_id'),'inherited_role':roles.get(m.get('channel_id'),'new_family_training_pool_proposal')}))
