import pathlib,json,subprocess,urllib.request,concurrent.futures,sys,os
from acquisition_registry import Registry,canonical,now
p=pathlib.Path(__file__).parent;tool=p.parent/'pi-acquisition-trial/tools/2026.10.26/yt-dlp';reg=Registry(p/'acquisition-registry.json')
def fetch(sid):
 url='https://www.youtube.com/watch?v='+sid;r=reg.add({'url':url,'source_id':sid,'status':'candidate','reason':'New discovery; actual preview/context/content check required'})
 if r['status'] not in ('candidate','queued') or r.get('access_denied'):return {'source_id':sid,'result':'registry_blocked','status':r['status']}
 f=p/(sid+'.preview-metadata.json')
 if not f.exists():
  try:z=subprocess.run([str(tool),'--skip-download','--no-playlist','--dump-single-json',url],capture_output=True,text=True,timeout=90)
  except subprocess.TimeoutExpired:return {'source_id':sid,'result':'metadata_timeout_no_retry'}
  (p/(sid+'.preview-access.log')).write_text(z.stderr)
  if z.returncode:
   denied=any(x in z.stderr.lower() for x in ['403','429','sign in','login required','private video','not available'])
   with reg.transaction() as rows:
    x=next(x for x in rows if x['key']=='youtube:'+sid);x.update(status='failed',access_denied=denied,reason='metadata request failed; no automatic retry',updated_at=now())
   return {'source_id':sid,'result':'metadata_failed','access_denied':denied,'reason':z.stderr[-160:]}
  f.write_text(z.stdout)
 m=json.loads(f.read_text());s=next((x for x in m.get('formats',[]) if x.get('format_id')=='sb0'),None)
 if not s:return {'source_id':sid,'result':'no_actual_preview_available'}
 fr=s['fragments'];inds=sorted({round((len(fr)-1)*t) for t in [0,.25,.5,.75,1]});assets=[]
 for i in inds:
  target=p/(sid+'.preview-storyboard-'+str(i)+'.jpg')
  if not target.exists():
   try:target.write_bytes(urllib.request.urlopen(fr[i]['url'],timeout=25).read(2000000))
   except Exception as e:return {'source_id':sid,'result':'preview_failed_no_retry','reason':str(e)}
  assets.append(target.name)
 return {'source_id':sid,'title':m.get('title'),'channel':m.get('channel'),'duration':m.get('duration'),'preview_fps':s['fps'],'rows':s['rows'],'columns':s['columns'],'assets':assets,'result':'actual_previews_ready','description':m.get('description','')[:450]}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:results=list(ex.map(fetch,sys.argv[1:]))
(p/(os.environ.get('ACQUISITION_PREVIEW_LABEL','batch13')+'-preview-results.json')).write_text(json.dumps(results,indent=2))
for r in results:print(json.dumps(r),flush=True)
