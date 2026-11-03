import pathlib,json,subprocess,concurrent.futures
from acquisition_registry import Registry,now
p=pathlib.Path(__file__).parent;tool=p.parent/'pi-acquisition-trial/tools/2026.10.26/yt-dlp';reg=Registry(p/'acquisition-registry.json')
queries=[('pt','ytsearch30:agachamento livre sem peso como fazer fisioterapeuta'),('it','ytsearch30:squat corpo libero tutorial fisioterapista')]
def run(pair):
 label,query=pair;path=p/('bodyweight-nonCC-discovery-07-'+label+'.json')
 if path.exists():return label,path
 result=subprocess.run([str(tool),'--flat-playlist','--skip-download','--dump-single-json',query],capture_output=True,text=True,timeout=150);(p/(path.stem+'.log')).write_text(result.stderr)
 if result.returncode:return label,None
 path.write_text(result.stdout);return label,path
out=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 for label,path in pool.map(run,queries):
  if not path:out.append({'language':label,'result':'search_failed_no_retry'});continue
  j=json.loads(path.read_text());fresh=[]
  for e in j.get('entries',[]):
   sid=e.get('id');url=e.get('url')
   if not sid or not url:continue
   r=reg.add({'url':url,'source_id':sid,'status':'candidate','source_family':e.get('channel_id'),'trainer_lead_unverified':e.get('channel'),'reason':'Public multilingual squat instruction search lead; actual preview required','discovery_query':j.get('original_url'),'discovery_artifact':path.name,'preview':{'result':'not_yet_reviewed'},'rights_metadata':{'informational_not_gate':True}})
   if r['status'] in ('candidate','queued') and not r.get('access_denied'):fresh.append({'source_id':sid,'publisher':e.get('channel'),'channel_id':e.get('channel_id'),'title':e.get('title'),'duration':e.get('duration')})
  out.append({'language':label,'query':j.get('original_url'),'candidate_results':len(j.get('entries',[])),'registry_eligible_for_preview':fresh})
(p/'new-language-discovery-07-summary.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2,ensure_ascii=False))
