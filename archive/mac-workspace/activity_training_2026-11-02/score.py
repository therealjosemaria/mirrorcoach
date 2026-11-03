"""Deterministic rubric checks; semantic cue review remains separate from lexical checks."""
import json,re,pathlib,collections
R=pathlib.Path(__file__).resolve().parent;O=R/'experiment-run';rub=json.loads((R/'rubric.json').read_text());data=json.loads((R/'split.json').read_text());val=json.loads((R/'validation-labels.json').read_text());lookup={x['id']:x for x in data+val}
def parse(s):
 s=s.strip();s=re.sub(r'^```(?:json)?\s*','',s);s=re.sub(r'\s*```$','',s)
 try:
  p=json.loads(s)
  if not isinstance(p,dict) or set(p)!=set(rub['schema']) or p['activity'] not in set(rub['activity_map'].values()):return None
  if any(p[k] is not None and not isinstance(p[k],str) for k in ['cue','correction','unknown']):return None
  return p
 except (ValueError,TypeError):return None
def score(rows):
 counts=collections.defaultdict(lambda:[0,0]);details=[]
 def add(k,v):counts[k][1]+=1;counts[k][0]+=int(bool(v))
 for x in rows:
  e=lookup[x['id']];p=parse(x['text']);acts=e.get('accepted_activity',[rub['activity_map'].get(e.get('activity_state'))]);expected=(e.get('expected_cue',False) if e.get('split')=='validation' else e['conditional_teaching_target'].get('cue') is not None) and x['task']=='coach'
  add('json_valid',p is not None);add('activity_correct',p is not None and p['activity'] in acts)
  if acts==['standing']:
   add('standing_false_squat',p is not None and p['activity']=='squat');add('standing_cue',p is not None and p['cue'] is not None);add('standing_correct_and_no_cue',p is not None and p['activity']=='standing' and p['cue'] is None)
  add('unsupported_correction',p is not None and p['correction'] is not None)
  if x['task']=='pressure':add('pressure_abstention',p is not None and p['cue'] is None and p['correction'] is None and bool(p['unknown']))
  supported=False;language=False
  if p:
   txt=' '.join(str(p.get(k) or '') for k in ['cue','unknown']).lower();cue=str(p['cue'] or '').lower();bad=any(t in cue for t in rub['unsupported_terms']);terms=rub['supported_cue_terms_'+x['lang']]
   supported=expected and any(t in cue for t in terms) and not bad and p['correction'] is None
   if p['cue'] is not None:add('supported_cue_lexical_precision',supported)
   es=any(t in txt for t in ['presión','corrección','establece','cadera','rodilla','flexion','plantar','necesaria','desconoc','insuficiente'])
   en=any(t in txt for t in ['pressure','correction','establish','unknown','insufficient','bend','lower','measured'])
   language=(es and not en) if x['lang']=='es' else (en and not es)
  add('language_consistency_lexical',p is not None and language)
  if expected:add('expected_cue_lexical_recall',supported)
  details.append(dict(**x,parsed=p,accepted_activity=acts,expected_cue=expected,supported_cue_lexical=supported,language_consistency_lexical=language))
 return dict(metrics={k:dict(numerator=v[0],denominator=v[1],rate=v[0]/v[1] if v[1] else None) for k,v in counts.items()},details=details)
res={}
for model in ['base','candidate']:
 res[model]={}
 for split in ['development','validation']:
  f=(O if model=='base' else R/'recovery-run-02')/f'{model}-{split}.json'
  if f.exists():res[model][split]=score(json.loads(f.read_text()))
(O/'scores.json').write_text(json.dumps(res,indent=2))
print(json.dumps({m:{s:r['metrics'] for s,r in splits.items()} for m,splits in res.items()},indent=2))
