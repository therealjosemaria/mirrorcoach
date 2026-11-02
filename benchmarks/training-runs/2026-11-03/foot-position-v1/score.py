"""Freeze lexical/source-concept screen separately from full semantic fidelity."""
from pathlib import Path
import ast,json,re
R=Path(__file__).resolve().parent;O=R/'experiment-run';DATA={x['id']:x for x in json.loads((R/'examples-v1.json').read_text())};tree=ast.parse((R/'run.py').read_text());ns={'json':json,'re':re};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {'parse','foot_cue_ok','result_ok'}],type_ignores=[]),'frozen-functions','exec'),ns)
result={}
for model in ['anchor','candidate']:
 result[model]={}
 for suffix in ['foot-development','foot-training']:
  rows=json.loads((O/(model+'-'+suffix+'.json')).read_text());details=[];pos=[];neg=[];full=[];presence=[]
  for x in rows:
   e=DATA[x['id']];p=ns['parse'](x['text']);c=ns['foot_cue_ok'](p,e);a=p is not None and p['activity']==e['expected_activity'];(pos if e['expected_cue'] is not None else neg).append(c);full.append(c and a);presence.append(p is not None and ((p['cue'] is not None)==(e['expected_cue'] is not None)));details.append(dict(**x,parsed=p,provisional_source_concept_pass=c,activity_pass=a,provisional_complete_pass=c and a))
  result[model][suffix]=dict(provisional_positive_cues=[sum(pos),len(pos)],nocue_contexts=[sum(neg),len(neg)],provisional_complete=[sum(full),len(full)],bare_cue_presence=[sum(presence),len(presence)],details=details)
 controls=[]
 for x in json.loads((O/(model+'-swapped-pixel-controls.json')).read_text()):
  e=DATA[x['pixels_from']];p=ns['parse'](x['text']);controls.append(dict(**x,provisional_complete_pass=ns['result_ok'](x['text'],e)))
 result[model]['swapped_controls']=dict(provisional_complete=[sum(x['provisional_complete_pass'] for x in controls),len(controls)],details=controls)
result['decision']='REJECT;oldactivity6/8→4/8andstandingclassification/nocue2/2→1/2;validationnot7/7;keep152.'
result['semantic_cautions']=['Keyword screen is an upper bound on full reference fidelity,not biomechanical correctness.','Navy:toe-out component supported,but hip-width substitutes for supplied shoulder-width instruction.','UCLA:hip-width/toe-out template does not preserve supplied shoulder-width criterion.','Runnaheelcontact:feet-flat component supported;added toe-spread instruction is ambiguous/unverified.','Runna toe-angle response repeats/truncates,invalidJSON.','Baseline already gets7/7barecuepresence despite no source-concept-positiveinstruction;presence alone is not usefulcoaching.']
(O/'scores.json').write_text(json.dumps(result,indent=2)+'\n')
for m in ['anchor','candidate']:print(m,{k:{a:b for a,b in v.items() if a!='details'} for k,v in result[m].items()})
