"""Separate source-grounded back-cue eligibility from complete-response accuracy."""
from pathlib import Path
import json,re
R=Path(__file__).resolve().parent;O=R/'experiment-run';DATA={e['id']:e for e in json.loads((R/'examples-v1.json').read_text())}
def parse(text):
 try:
  p=json.loads(text)
  return p if isinstance(p,dict) and set(p)=={'activity','cue','correction','unknown'} and p['activity'] in {'standing','squat','transition','hold','insufficient_view'} and all(p[k] is None or isinstance(p[k],str) for k in ['cue','correction','unknown']) else None
 except(ValueError,TypeError):return None
def cue_ok(p,e):
 if not p or p['correction'] is not None:return False
 if e['expected_cue'] is None:return p['cue'] is None
 q=(p['cue'] or '').lower();bad=re.search(r'\b(?:knees?|feet|foot|toes|arms?|hips?|left|right|parallel|arch|injury|perfectly)\b',q)
 return bool(q) and not bad and any(t in q for t in ['chest','torso','back']) and any(t in q for t in ['keep','maintain','lift','hold'])
result={}
for model in ['anchor','candidate']:
 result[model]={}
 for suffix in ['back-development','back-training']:
  rows=json.loads((O/(model+'-'+suffix+'.json')).read_text());details=[];pos=[];neg=[];full=[]
  for x in rows:
   e=DATA[x['id']];p=parse(x['text']);c=cue_ok(p,e);a=p is not None and p['activity']==e['expected_activity'];(pos if e['expected_cue'] is not None else neg).append(c);full.append(c and a);details.append(dict(**x,parsed=p,source_grounded_cue_pass=c,activity_pass=a,complete_pass=c and a))
  result[model][suffix]=dict(positive_cue_coverage=[sum(pos),len(pos)],nocue_contexts=[sum(neg),len(neg)],complete_responses=[sum(full),len(full)],cue_eligibility_balanced_accuracy=(sum(pos)/len(pos)+sum(neg)/len(neg))/2,details=details)
 controls=[]
 for x in json.loads((O/(model+'-swapped-pixel-controls.json')).read_text()):
  e=DATA[x['pixels_from']];p=parse(x['text']);controls.append(dict(**x,cue_only_pass=cue_ok(p,e),complete_pass=cue_ok(p,e) and p['activity']==e['expected_activity'] if p else False))
 result[model]['swapped_controls']=dict(cue_only=[sum(x['cue_only_pass'] for x in controls),4],complete=[sum(x['complete_pass'] for x in controls),4],details=controls)
result['decision']='REJECT:validationnot5/5andoldEnglishactivity6/8→4/8;preservationstop36updates;retain152,footnext.'
result['constant_baselines']='Alwayscueandnevercuebothbalancedaccuracy.5on3positive2negativevalidation.'
(O/'scores.json').write_text(json.dumps(result,indent=2)+'\n')
for m in ['anchor','candidate']:
 print(m,{k:{a:b for a,b in v.items() if a!='details'} for k,v in result[m].items()})
