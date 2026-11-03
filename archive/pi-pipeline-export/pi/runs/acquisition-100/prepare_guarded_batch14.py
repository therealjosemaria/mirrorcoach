import pathlib,json,subprocess
from acquisition_registry import Registry,now
p=pathlib.Path(__file__).parent;reg=Registry(p/'acquisition-registry.json');old=json.load(open(p/'content-fingerprints-v8.json'))
for file in ['batch12-dense-fingerprint.json','batch13-dense-fingerprints.json']:
 x=json.load(open(p/file));xs=x if isinstance(x,list) else [x]
 for e in xs:old.append({'source_id':e['source_id'],'dhash64':e['frame_hashes'][::max(1,len(e['frame_hashes'])//5)]})
# Include recovered TUTO, which was added after the original sparse index.
oldids={x['source_id'] for x in old};inv=json.load(open(p/json.load(open(p/'LATEST.json'))['collection_manifest']))
for e in inv['entries']:
 if e['source_id'] in oldids:continue
 f=e.get('video_path');dur=e.get('duration_seconds')
 if not f or not dur or not pathlib.Path(f).is_file():continue
 hs=[]
 for t in [.15,.35,.55,.75,.9]:
  raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-ss',str(dur*t),'-i',f,'-vf','scale=9:8,format=gray','-frames:v','1','-f','rawvideo','-']);h=0
  for y in range(8):
   for x in range(8):h=(h<<1)|int(raw[y*9+x]>raw[y*9+x+1])
  hs.append(f'{h:016x}')
 old.append({'source_id':e['source_id'],'dhash64':hs})
selected={'Z4h17vtgH7k':([35,46],'Fullbody unsupported unweighted squat instruction, several demonstrators and trainer speech; separate stance/body-part closeups and positive/error examples. One source video regardless of number of demonstrators.'),'4FyUPiHoOm4':([55,65],'Portrait-format lesson with fullbody unsupported bodyweight demonstrations, front/side angles, text overlays and standing speech; isolate cropped speech from motion and retain uncertainty.'),'d6JniqUD92Y':([60,90],'Standard unsupported bodyweight squat with crossed/forward arms, frontal and side fullbody demonstration and standing instruction. Preserve all original audio and rest/transitions.'),'jMPYt0Vha9g':([12,36],'Coach Derek and demonstrator in fullbody side view, ordinary unsupported squat with brief step-by-step instruction and standing/rest context. Two people remain one source.')}
batch=[];comp=[]
for sid,(span,context) in selected.items():
 m=json.load(open(p/(sid+'.preview-metadata.json')));s=next(x for x in m['formats'] if x.get('format_id')=='sb0');hashes=[];times=[span[0]+(span[1]-span[0])*i/9 for i in range(10)]
 for t in times:
  idx=int(t*s['fps']);cells=s['rows']*s['columns'];sheet=idx//cells;cell=idx%cells;image=p/(sid+'.preview-storyboard-'+str(sheet)+'.jpg');assert image.exists()
  raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(image),'-vf',f"crop={s['width']}:{s['height']}:{cell%s['columns']*s['width']}:{cell//s['columns']*s['height']},scale=9:8,format=gray",'-frames:v','1','-f','rawvideo','-']);h=0
  for y in range(8):
   for x in range(8):h=(h<<1)|int(raw[y*9+x]>raw[y*9+x+1])
  hashes.append(h)
 rank=[]
 for e in old:
  ds=[min((h^int(x,16)).bit_count() for x in e['dhash64']) for h in hashes];rank.append({'source_id':e['source_id'],'close_frames':sum(x<=6 for x in ds),'mean_min_distance':sum(ds)/len(ds)})
 rank.sort(key=lambda x:(-x['close_frames'],x['mean_min_distance']));flags=[x for x in rank if x['close_frames']>=3];comp.append({'source_id':sid,'preview_times':times,'preview_dhash64':[f'{h:016x}' for h in hashes],'prior_recordings_compared':len(old),'flags':flags,'nearest':rank[:3],'limitations':'Sparse previews cannot prove global semantic uniqueness; saved sequence and context checks follow.'})
 batch.append({'url':'https://www.youtube.com/watch?v='+sid,'source_id':sid,'source_family':m.get('channel_id'),'trainer':m.get('channel'),'exercise_context':context,'preview':{'result':'relevant_target_confirmed','target_time_range':span,'evidence':'Actual middle and surrounding-context public storyboard sequences viewed. '+context},'content_comparison':{'compared_against_inventory':True,'result':'no_match_found' if not flags else 'possible_match_requires_review','evidence':str(p/'batch14-preview-content-comparison.json')},'rights_metadata':{'license':m.get('license'),'source_metadata':str(p/(sid+'.preview-metadata.json')),'informational_not_gate':True},'metadata_file':sid+'.preview-metadata.json','target_name':sid+'-registered.mp4','expected_bytes':20000000})
for sid,reason in [('7kLaAShaHIM','Actual previews show a squat beside parallel bars with apparent hand support; ordinary unsupported target passage not confirmed. Deferred before full download.'),('TrM_VsG2aAk','Actual previews mix bodyweight, sumo and chair squat contexts with frequent head/leg closeups. Useful ordinary fullbody motion passage not established before full download.')]:
 with reg.transaction() as rows:
  x=next(x for x in rows if x['key']=='youtube:'+sid);x.update(status='rejected',reason=reason,preview={'result':'unsupported_fullbody_target_not_confirmed','evidence':reason},updated_at=now())
(p/'registered-batch14.json').write_text(json.dumps(batch,indent=2));(p/'batch14-preview-content-comparison.json').write_text(json.dumps(comp,indent=2));print(json.dumps([{'source_id':x['source_id'],'prior_count':x['prior_recordings_compared'],'flags':x['flags'],'nearest':x['nearest'][:1]} for x in comp],indent=2))
