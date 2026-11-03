import pathlib,json,subprocess
from acquisition_registry import Registry,now
p=pathlib.Path(__file__).parent;reg=Registry(p/'acquisition-registry.json');old=json.load(open(p/'content-fingerprints-v8.json'))
for file in ['batch12-dense-fingerprint.json','batch13-dense-fingerprints.json','batch14-dense-fingerprints.json','batch14-portrait-dense-fingerprints.json','batch15-dense-fingerprints.json','batch16-dense-fingerprints.json']:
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
selected={'RoyfbpR5nmA': [[130, 140], 'Spanish ordinary unsupported squat lesson, Fitness by Vivi. Fullbody side-view standing and squat phases visible; weights remain on the floor unused. Preserve conditional stance and depth cues, standing instruction and error contrasts.'], 'vE6z5hARhKs': [[198, 205], 'Spanish coach and demonstrator ordinary free bodyweight squat instruction on green turf. Wide standing plus side bottom-phase visible feet, knees and trunk confirmed. Separate body-part closeups, coach tactile correction, standing speech and outro.'], 'oas5rJiC61w': [[345, 365], 'Spanish Victor Tellez/CuidatePlus free squat mechanics and breathing lesson. Fullbody standing and flexed squat target visible, foam roller on floor unused. Keep shallower/deeper contrast and forward hinge demonstration context separate; do not universalize depth.'], 'aUpuffoGm_A': [[15, 17.5], 'Spanish Seric Andres short ordinary unsupported 90-degree squat tutorial. Wide standing and bottom-phase inserted around15-18seconds verified with feet,knees,trunk visible. Most other shots crop body parts; use only verified useful interval, preserve source-specific90-degree goal.']}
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
 visibility={phase:{'feet_visible':True,'knees_visible':True,'trunk_visible':True,'evidence':context+' Viewed storyboard standing and flexed target phases, not inferred from title.'} for phase in ['standing','bottom']}
 batch.append({'url':'https://www.youtube.com/watch?v='+sid,'source_id':sid,'source_family':m.get('channel_id'),'trainer':m.get('channel'),'exercise_context':context,'preview':{'visibility':visibility,'constraint_review':{'ordinary_unloaded_unsupported':True,'wall_constraint':False,'box_support':False,'hand_support':False,'external_loading':False,'evidence':context},'result':'relevant_target_confirmed','target_time_range':span,'evidence':'Actual middle and surrounding-context public storyboard sequences viewed. '+context},'content_comparison':{'compared_against_inventory':True,'result':'no_match_found' if not flags else 'possible_match_requires_review','evidence':str(p/'batch17-preview-content-comparison.json')},'rights_metadata':{'license':m.get('license'),'source_metadata':str(p/(sid+'.preview-metadata.json')),'informational_not_gate':True},'metadata_file':sid+'.preview-metadata.json','target_name':sid+'-registered.mp4','expected_bytes':20000000})
for sid,reason in [('BjixzWEw4EY', 'Fullbody standing visible, but reviewed squat bottom views crop feet or use overhead closeups. Clear ordinary fullbody bottom not established; defer before full media.'), ('jAY-jMeFE0A', 'Reviewed target uses barbell across shoulders inside rack; ordinary unloaded unsupported target not established. Rejected before full media.'), ('bQI3wY48D_I', 'Reviewed coach/trainee teaching and exercise contrasts crop feet or trunk. Reliable fullbody positive target not established; defer before full media.'), ('Bjza-39w7-Y', 'Reviewed target uses overhead PVC and shoulder barbell. Ordinary unloaded free target not established; rejected before full media.')]:
 with reg.transaction() as rows:
  x=next(x for x in rows if x['key']=='youtube:'+sid);x.update(status='rejected',reason=reason,preview={'result':'unsupported_fullbody_target_not_confirmed','evidence':reason},updated_at=now())
(p/'registered-batch17.json').write_text(json.dumps(batch,indent=2));(p/'batch17-preview-content-comparison.json').write_text(json.dumps(comp,indent=2));print(json.dumps([{'source_id':x['source_id'],'prior_count':x['prior_recordings_compared'],'flags':x['flags'],'nearest':x['nearest'][:1]} for x in comp],indent=2))
