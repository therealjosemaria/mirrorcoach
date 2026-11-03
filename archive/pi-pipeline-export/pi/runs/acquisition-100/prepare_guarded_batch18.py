import pathlib,json,subprocess
from acquisition_registry import Registry,now
p=pathlib.Path(__file__).parent;reg=Registry(p/'acquisition-registry.json');old=json.load(open(p/'content-fingerprints-v8.json'))
for file in ['batch12-dense-fingerprint.json','batch13-dense-fingerprints.json','batch14-dense-fingerprints.json','batch14-portrait-dense-fingerprints.json','batch15-dense-fingerprints.json','batch16-dense-fingerprints.json','batch17-dense-fingerprints.json']:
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
selected={'IaInMN_WZDM': [[18, 24], 'AskDoctorJo ordinary unsupported bodyweight squat, standing and flexed side phases show feet,knees,trunk. Source teaches knees-behind-toes and chest/hip cues; retain as source-specific instruction, never universalize that constraint. No wall, box, hand support or load.'], 'iIIqHDGH0B8': [[125, 145], 'Shapeshift Wellness medium-depth ordinary bodyweight squat teaching, front and side fullbody standing/bottom views. Source-specific medium depth, no hand support,box,wall or loading; anatomy diagrams are instruction context, not additional people/sources.'], 'oN0mB5oLXHY': [[70, 85], 'Mathew Hawkes/Hawkes Physiotherapy ordinary unsupported squat lesson, fullbody front/side flexed movement and standing/rest with feet,knees,trunk visible. Plinth next to demonstrator unused; separate later external weighted exercise inserts and dose/medical claims.'], '90zm6D6FHH0': [[12, 21], 'Barts Health NHS Trust ordinary unsupported free squat, fullbody standing and flexed side phases visible in physiotherapy room. Plinth nearby unused, no external load/support; source-specific shallower depth and narration/context retained.'], '6NrRS08ZpIk': [[55, 75], 'CHI Health ordinary unsupported squat mechanics instruction, fullbody side standing/flexed motion and front teaching with feet,knees,trunk visible. Treatment table nearby unused. Separate explanatory closeups and source health claims.'], 'GvrvBJYaOSM': [[18, 22], 'Nuffield Health coach and trainee ordinary unsupported squat instruction. Wide standing and front/side bottom shots show feet,knees,trunk; separate cropped body-part closeups. No box,wall,hand support or external load in target.'], '5C9cXLIhltE': [[5, 11], 'Kingston and Richmond NHS Foundation Trust short ordinary unsupported bodyweight squat positive demonstration. Fullbody side standing/flexed views show feet,knees,trunk. No load or support; narration/ASR not yet established, do not fabricate literal cues from movement alone.'], 'K6rQt3EgYa0': [[26, 40], 'BlenderBottle/Bobby Maximus ordinary free air-squat lesson, fullbody front standing and flexed repetitions show feet,knees,trunk. Gym equipment unused in target; source-specific depth and stance instruction, not general marketing/fitness claims.'], 'WTaypN04omQ': [[18, 24], 'Athletic Expression/Happy Tiger Fitness ordinary unsupported air-squat tutorial. Fullbody standing and flexed side phase feet,knees,trunk visible; nearby wall and hanging equipment are not used as support. Preserve depth, knee tracking and hip extension instruction conditionally.']}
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
 batch.append({'url':'https://www.youtube.com/watch?v='+sid,'source_id':sid,'source_family':m.get('channel_id'),'trainer':m.get('channel'),'exercise_context':context,'preview':{'visibility':visibility,'constraint_review':{'ordinary_unloaded_unsupported':True,'wall_constraint':False,'box_support':False,'hand_support':False,'external_loading':False,'evidence':context},'result':'relevant_target_confirmed','target_time_range':span,'evidence':'Actual middle and surrounding-context public storyboard sequences viewed. '+context},'content_comparison':{'compared_against_inventory':True,'result':'no_match_found' if not flags else 'possible_match_requires_review','evidence':str(p/'batch18-preview-content-comparison.json')},'rights_metadata':{'license':m.get('license'),'source_metadata':str(p/(sid+'.preview-metadata.json')),'informational_not_gate':True},'metadata_file':sid+'.preview-metadata.json','target_name':sid+'-registered.mp4','expected_bytes':20000000})
for sid,reason in [('kPKhf6t-ycs','Actual reviewed standing and side flexed views crop the trunk/head or feet. Reliable target with standing and bottom-phase feet,knees,trunk visibility not established; defer before full download.')]:
 with reg.transaction() as rows:
  x=next(x for x in rows if x['key']=='youtube:'+sid);x.update(status='rejected',reason=reason,preview={'result':'unsupported_fullbody_target_not_confirmed','evidence':reason},updated_at=now())
(p/'registered-batch18.json').write_text(json.dumps(batch,indent=2));(p/'batch18-preview-content-comparison.json').write_text(json.dumps(comp,indent=2));print(json.dumps([{'source_id':x['source_id'],'prior_count':x['prior_recordings_compared'],'flags':x['flags'],'nearest':x['nearest'][:1]} for x in comp],indent=2))
