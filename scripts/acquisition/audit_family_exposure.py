"""Read-only exposure audit; dataset/teacher/evaluation artifacts, not catalog mentions."""
import argparse,pathlib,json,hashlib,re,collections,datetime,unicodedata
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKC',str(s)).casefold() if c.isalnum())
def scan(root,entries):
 root=pathlib.Path(root).resolve();ids={e['source_id'] for e in entries};hashids=collections.defaultdict(set);families=collections.defaultdict(set)
 for e in entries:
  if e.get('sha256'):hashids[e['sha256']].add(e['source_id'])
  for k in ['source_family','channel_id','source_family_channel_id','split_family']:
   if e.get(k):families[norm(e[k])].add(e['source_id'])
 hits=[];coverage=[];skipped=[]
 def find(obj,path=''):
  found=set()
  if isinstance(obj,dict):
   for k,v in obj.items():
    if k in ids:found.add(k)
    if k in ['source_family','family','channel_id','split_family'] and isinstance(v,str):found|=families.get(norm(v),set())
    found|=find(v,path+'/'+k)
  elif isinstance(obj,list):
   for v in obj:found|=find(v,path)
  elif isinstance(obj,str):
   if obj in hashids:found|=hashids[obj]
   if obj in ids:found.add(obj)
   for sid in ids:
    if len(sid)==11 and sid in obj:found.add(sid)
    elif sid.isdigit() and (obj.startswith(sid+'-') or '/'+sid+'.' in obj):found.add(sid)
   if obj.startswith('marine-'):found.add('548443')
   if obj.startswith('validation-') and 'continued' in path:found.add('0KtrNQre5rQ')
  return found
 for f in root.rglob('*'):
  if not f.is_file() or f.suffix not in ['.json','.jsonl']:continue
  rel=str(f.relative_to(root));low=rel.lower();name=f.name.lower()
  if any(t in low for t in ['acquisition-100/','pi-acquisition-trial/','test-tmp/','test_tmp/','/models/','/site-packages/','/.git/']):continue
  kind=None
  if name=='training-examples.json' or ('activity-training' in low and name=='split.json') or ('activity_training' in low and name=='split.json'):kind='fitting_input'
  elif 'teacher-extraction' in name or ('cache' in low and name.endswith('.result.json')):kind='teacher_processed'
  elif name.startswith('aligned-examples') or name.startswith('aligned-subset') or name.startswith('admitted-training-segments') or name.startswith('selection-master') or name.startswith('instruction-criteria'):kind='target_preparation'
  elif name=='semantic-audit.json' or name=='evaluation-review.json' or (any(t in low for t in ['experiment-run/','experiment_run/']) and any(t in name for t in ['anchor-','candidate-','evaluation','untuned-base'])):kind='student_evaluation'
  if not kind:continue
  if f.stat().st_size>32*1024**2:skipped.append({'path':str(f),'reason':'artifact_over32MiB_notparsed'});continue
  try:
   if f.suffix=='.jsonl':data=[json.loads(line) for line in f.read_text().splitlines() if line.strip()]
   else:data=json.loads(f.read_text())
  except (ValueError,UnicodeError):skipped.append({'path':str(f),'reason':'parse_failed'});continue
  if kind=='teacher_processed':
   if not isinstance(data,dict) or not isinstance(data.get('output'),dict) or 'records' not in data['output']:continue
   data=data.get('identity',{}).get('packet',data)
  coverage.append({'path':str(f),'kind':kind,'bytes':f.stat().st_size,'sha256':sha(f)})
  for sid in find(data,low):hits.append({'source_id':sid,'kind':kind,'artifact':str(f),'artifact_sha256':coverage[-1]['sha256']})
 return {'root':str(root),'coverage':coverage,'hits':hits,'skipped':skipped,'limits':'Scans recorded artifacts in this root; no claim about absent/unrecorded external work or pretrained model corpora. Catalogs, previews and ASR alone do not count as fitting/teacher-target/model-evaluation use.'}
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--catalog',required=True);ap.add_argument('--root',required=True);ap.add_argument('--out',required=True);a=ap.parse_args();entries=json.loads(pathlib.Path(a.catalog).read_text())['entries'];r=scan(a.root,entries);pathlib.Path(a.out).write_text(json.dumps(r,indent=2));print(json.dumps({'root':r['root'],'artifacts_scanned':len(r['coverage']),'source_ids_with_exposure':len({x['source_id'] for x in r['hits']}),'hits':len(r['hits']),'skipped':len(r['skipped'])}))
