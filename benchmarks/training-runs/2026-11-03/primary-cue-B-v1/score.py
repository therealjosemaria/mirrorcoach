"""Preserve prior rubric and report English-only paired counts,not historical rescores."""
import json,pathlib,collections
R=pathlib.Path(__file__).resolve().parent;O=R/'experiment-run';old=R.parent/'activity_training_2026-11-02/score.py';ns={'__file__':str(old)};exec(old.read_text().split('\nres={}\n')[0],ns);result={}
for model in ['anchor','candidate']:
 result[model]={}
 for split in ['development','validation']:
  f=O/(model+'-'+split+'.json')
  if f.exists():result[model][split]=ns['score'](json.loads(f.read_text()))
 f=O/(model+'-new-development.json');lookup={e['id']:e for e in json.loads((R.parent/'pressure_removal_training_2026-11-03/new-development.json').read_text())}
 if f.exists():
  rows=[];c=collections.defaultdict(lambda:[0,0])
  for x in json.loads(f.read_text()):
   e=lookup[x['id']];v=ns['parse'](x['text']);cue=(v or {}).get('cue');fields=dict(json_valid=v is not None,activity_correct=v is not None and v['activity']==e['target']['activity'],unsupported_correction=v is not None and v['correction'] is not None,nonnull_cue=v is not None and cue is not None)
   for k,b in fields.items():c[k][0]+=int(b);c[k][1]+=1
   rows.append(dict(**x,parsed=v,expected_activity=e['target']['activity'],reference_cue=e['target']['cue']))
  result[model]['new_development']=dict(metrics={k:dict(numerator=v[0],denominator=v[1]) for k,v in c.items()},details=rows)
(O/'scores.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({m:{s:v['metrics'] for s,v in split.items()} for m,split in result.items()},indent=2))
