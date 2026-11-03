import pathlib,json,subprocess
from acquisition_registry import Registry,now
p=pathlib.Path(__file__).parent;reg=Registry(p/'acquisition-registry.json');old=json.load(open(p/'content-fingerprints-v8.json'))
for file in ['batch12-dense-fingerprint.json','batch13-dense-fingerprints.json','batch14-dense-fingerprints.json','batch14-portrait-dense-fingerprints.json']:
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
selected=json.loads('{"2iqF9z6lIq4": [[135, 170], "Fullbody unsupported bodyweight-squat instruction and standing explanation near a wall; balance/stance assessment and deep/static passages must remain separate. Intro/outro and any wall-touch support passages excluded from ordinary positives."], "IHApHfNA2Ag": [[36, 43], "Fullbody unsupported deep-squat demonstration on neutral background with instructional voiceover/captions; preserve source-specific range and foot/stance context, do not make deep range universal."], "Lk7l09-m1LU": [[25, 43], "Ordinary unsupported bodyweight squats in a three-view composite with narration. All camera views and repeats are one source recording, never separate acquired videos. Preserve publisher aliases LisaLouiseFitness and CanberraPhysio."], "t_QsjDtqHN4": [[54, 60], "Fullbody unsupported bodyweight squat instruction with hands behind head; standing explanation retained. Medicine-ball loading near the end is a distinct excluded weighted context."], "MnPuHBh48bA": [[105, 125], "Fullbody unsupported squat stance/range teaching with spoken conditional cues; preserve which foot/stance/torso/range choice is being taught. Separate static/deep crouches, hands-on-floor positions, external examples and error contrasts; no clinical claim certification."], "O_1-Ux2EXkQ": [[55, 90], "Fullbody ordinary unsupported bodyweight squat front/side with standing instruction/rest/transitions; intro/end notices retained separately. No additional video count from multiple angles."]}')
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
 batch.append({'url':'https://www.youtube.com/watch?v='+sid,'source_id':sid,'source_family':m.get('channel_id'),'trainer':m.get('channel'),'exercise_context':context,'preview':{'result':'relevant_target_confirmed','target_time_range':span,'evidence':'Actual middle and surrounding-context public storyboard sequences viewed. '+context},'content_comparison':{'compared_against_inventory':True,'result':'no_match_found' if not flags else 'possible_match_requires_review','evidence':str(p/'batch15-preview-content-comparison.json')},'rights_metadata':{'license':m.get('license'),'source_metadata':str(p/(sid+'.preview-metadata.json')),'informational_not_gate':True},'metadata_file':sid+'.preview-metadata.json','target_name':sid+'-registered.mp4','expected_bytes':20000000})
for sid,reason in []:
 with reg.transaction() as rows:
  x=next(x for x in rows if x['key']=='youtube:'+sid);x.update(status='rejected',reason=reason,preview={'result':'unsupported_fullbody_target_not_confirmed','evidence':reason},updated_at=now())
(p/'registered-batch15.json').write_text(json.dumps(batch,indent=2));(p/'batch15-preview-content-comparison.json').write_text(json.dumps(comp,indent=2));print(json.dumps([{'source_id':x['source_id'],'prior_count':x['prior_recordings_compared'],'flags':x['flags'],'nearest':x['nearest'][:1]} for x in comp],indent=2))
