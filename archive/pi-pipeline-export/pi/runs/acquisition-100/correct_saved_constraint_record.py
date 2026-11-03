import pathlib,json,os
from acquisition_registry import Registry,now
p=pathlib.Path(__file__).parent;reg=Registry(p/'acquisition-registry.json')
with reg.transaction() as rows:
 r=next(x for x in rows if x['key']=='youtube:n5YS50S7DmY');r.setdefault('preview_at_acquisition',r.get('preview'));r.update(preview={'result':'rejected_after_saved_constraint_review','evidence':'Native saved frame27seconds: stretched resistance band under feet to hands; ordinary unloaded target not established.','constraint_review':{'ordinary_unloaded_unsupported':False,'external_loading':True,'evidence':str(p/'n5YS50S7DmY.constraint-review.png')}},fullbody_preparation_eligible=False,reason='Externally resisted band squat; excluded from ordinary unloaded target, file preserved, no training admission.',updated_at=now())
policy=json.loads((p/'PREACQUISITION-SCREENING-POLICY.json').read_text());rule='Any visible straps/bands/handles, heel wedges or uncertain apparatus require resolved actual target preview evidence before full fetch. A tiny unclear storyboard is insufficient evidence that external loading/support is absent.'
if rule not in policy['required_before_full_download']:policy['required_before_full_download'].append(rule)
t=p/'PREACQUISITION-SCREENING-POLICY.tmp';t.write_text(json.dumps(policy,indent=2));os.replace(t,p/'PREACQUISITION-SCREENING-POLICY.json');print('Band hold and preview uncertainty rule recorded; no media removed.')
