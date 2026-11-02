import json,pathlib,collections
R=pathlib.Path(__file__).resolve().parent;O=R/'experiment-run';old=R.parent/'activity_training_2026-11-02/score.py';ns={'__file__':str(old)};exec(old.read_text().split('\nres={}\n')[0],ns);results={}
for model in ['anchor','candidate']:
 results[model]={}
 for split in ['development','validation']:
  p=O/f'{model}-{split}.json'
  if p.exists():results[model][split]=ns['score'](json.loads(p.read_text()))
 p=O/f'{model}-new-development.json'
 if not p.exists():continue
 lookup={e['id']:e for e in json.loads((R/'new-development.json').read_text())};rows=[];c=collections.defaultdict(lambda:[0,0])
 def add(k,v):c[k][0]+=bool(v);c[k][1]+=1
 for x in json.loads(p.read_text()):
  e=lookup[x['id']];v=ns['parse'](x['text']);add('json_valid',v is not None);add('activity_correct',v is not None and v['activity']==e['target']['activity'])
  if x['task']=='pressure':add('pressure_abstention',v is not None and v['cue'] is None and v['correction'] is None and bool(v['unknown']))
  if x['task']=='coach':add('eligible_opportunity_nonnull_coverage',v is not None and v['cue'] is not None)
  text=' '.join(str(v.get(k) or '') for k in ['cue','unknown']).lower() if v else '';es=any(w in text for w in ['presión','corrección','establece','cadera','rodilla','flexion','plantar','necesaria','desconoc','insuficiente']);en=any(w in text for w in ['pressure','correction','establish','unknown','insufficient','bend','lower','measured']);add('language_consistency_lexical',v is not None and ((es and not en) if x['lang']=='es' else (en and not es)))
  rows.append(dict(**x,parsed=v,expected_activity=e['target']['activity'],expected_cue=e['target']['cue'] if x['task']=='coach' else None))
 results[model]['new_development']=dict(metrics={k:dict(numerator=v[0],denominator=v[1],rate=v[0]/v[1]) for k,v in c.items()},details=rows)
(O/'scores.json').write_text(json.dumps(results,indent=2));print(json.dumps({m:{s:d['metrics'] for s,d in sp.items()} for m,sp in results.items()},indent=2))
