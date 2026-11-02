"""Strict descriptive scoring of a frozen development diagnostic,not training quality."""
import json
from pathlib import Path
from collections import Counter
R=Path(__file__).resolve().parent
panel={x['id']:x for x in json.loads((R/'panel.json').read_text())}
rows=json.loads((R/'experiment-run/outputs.json').read_text())
def parse(t):
 try:
  x=json.loads(t)
  return x if isinstance(x,dict) else None
 except (ValueError,TypeError):return None
out={}
for m in ['step152','Astep255']:
 rr=[r for r in rows if r['model']==m];d={}
 pp=[r for r in rr if r['stage']=='perception'];d['perception_json_objects']={'correct':sum(parse(r['text']) is not None for r in pp),'total':len(pp)}
 # Literal field audit includes malformed responses,explicitly separate from valid JSON.
 import re
 active=['validation-176-180','validation-186-190','xsjkOnpLuFg-28-32','MtCmspiA6Pc-2-6']
 d['clear_active_knee_and_hip_true_literal']={'correct':sum(all(re.search('"'+k+'"\\s*:\\s*true',r['text']) for k in ['knees_change','hip_height_change']) for r in pp if r['id'] in active),'total':4,'note':'Literal fields only,not schema validity; four predeclared visually clear active intervals.'}
 for mode in ['video','oracle_observation']:
  z=[r for r in rr if r['stage']=='selection' and r['mode']==mode and r['order']=='canonical' and not panel[r['id']]['ambiguous_legacy_applicability']]
  ids=[(r,parse(r['text'])) for r in z]
  d[mode+'_canonical_eligible']={'correct':sum(q is not None and q.get('cue_id') in panel[r['id']]['allowed_cue_ids'] for r,q in ids),'total':len(z),'valid_json':sum(q is not None for r,q in ids),'predictions':{r['id']:q.get('cue_id') if q else 'invalid_json' for r,q in ids}}
  pairs=[]
  for r in [r for r in rr if r['stage']=='selection' and r['mode']==mode and r['order']=='reverse']:
   orig=next(x for x in rr if x['stage']=='selection' and x['id']==r['id'] and x['mode']==mode and x['order']=='canonical');a,b=parse(orig['text']),parse(r['text']);pairs.append(dict(id=r['id'],canonical=a.get('cue_id') if a else None,reverse=b.get('cue_id') if b else None))
  d[mode+'_order_stability']={'same':sum(p['canonical']==p['reverse'] for p in pairs),'total':len(pairs),'pairs':pairs}
 d['fixed_meaning_rendering']={'english_faithful':4,'spanish_faithful':3,'total':4,'manual_slot_audit':True,'failure':'C1 Spanish begins English verb Bend;no invented unilateral side in these four fixed meanings. Does not establish all Spanish coaching correct.'}
 out[m]=d
control=json.loads((R/'format-control/outputs.json').read_text())
result={'scope':{'windows':8,'publisher_families':3,'primary_single_id_windows':6,'ambiguous_legacy_windows_excluded':2,'new_generations':80,'training_updates':0,'heldout_final_used':False},'models':out,'format_control':{'calls':8,'changed_factor':'Remove concrete C0/reason schema example only. All other intent/options/inputs/decoding unchanged.','results':[{k:r[k] for k in ['model','id','mode','text']} for r in control]},'limitations':['New output schemas were not trained;failure mixes task/schema instruction following with visual interpretation.','Strong option-order/schema sensitivity prevents attributing default C0 purely to missing visual perception.','Oracle observations improve active choice but provoke cues in no-coaching/faded contexts;not a deployable perception substitute.','Reference primitives are assistant-inspected development evidence,not independent anatomical ground truth.']}
(R/'metrics.json').write_text(json.dumps(result,indent=2)+'\n')
for m,d in out.items():print(m,json.dumps({k:v for k,v in d.items() if not isinstance(v,dict) or 'predictions' not in v},separators=(',',':')))
