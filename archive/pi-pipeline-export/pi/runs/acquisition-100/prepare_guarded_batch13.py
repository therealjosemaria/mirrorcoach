import pathlib,json,subprocess
from acquisition_registry import Registry,now
p=pathlib.Path(__file__).parent;reg=Registry(p/'acquisition-registry.json');old=json.load(open(p/'content-fingerprints-v8.json'));extra=json.load(open(p/'batch12-dense-fingerprint.json'));old.append({'source_id':extra['source_id'],'dhash64':extra['frame_hashes'][::max(1,len(extra['frame_hashes'])//5)]})
selected={'HFnSsLIB7a4':([140,195],'Fullbody outdoor ordinary unsupported squat instruction, standing/rest and static squat/bench variations retained separately. Intro weighted footage and other contexts excluded from ordinary positives.'),'JjI2zj6eSxI':([45,125],'Group air-squat coaching with AdrianBozman outdoors, trainer speech and fullbody participants; isolate positive/error/group member passages after ASR. Same CrossFit publisher family as saved media, not independent publisher.'),'BMZiC83SpF8':([100,145],'Fullbody beginner air-squat instruction front/side; standing explanation retained. Existing same-family ckvHymGK3s0 saved contact sheet compared: surfboards/darkshirt scene differs from new plants/gray-shirt scene; not the same excerpt. Group both under DrCarlBaird.')}
batch=[];comparisons=[]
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
 rank.sort(key=lambda x:(-x['close_frames'],x['mean_min_distance']));flags=[x for x in rank if x['close_frames']>=3]
 compare={'source_id':sid,'preview_times':times,'preview_dhash64':[f'{x:016x}' for x in hashes],'prior_recordings_compared':len(old),'flags':flags,'nearest':rank[:3],'limitations':'Sparse lowresolution previews cannot certify complete uniqueness; fullsavedcontentsequenceverificationrequired.'};comparisons.append(compare)
 item={'url':'https://www.youtube.com/watch?v='+sid,'source_id':sid,'source_family':m.get('channel_id'),'trainer':m.get('channel'),'exercise_context':context,'preview':{'result':'relevant_target_confirmed','target_time_range':span,'evidence':'Actual public storyboard sequences and surrounding-context sheets viewed. '+context},'content_comparison':{'compared_against_inventory':True,'result':'no_match_found' if not flags else 'possible_match_requires_review','evidence':str(p/'batch13-preview-content-comparison.json')},'rights_metadata':{'license':m.get('license'),'source_metadata':str(p/(sid+'.preview-metadata.json')),'informational_not_gate':True},'metadata_file':sid+'.preview-metadata.json','target_name':sid+'-registered.mp4','expected_bytes':25000000};batch.append(item)
for sid,reason in [('14dySbveKEI','Actual preview has useful discussion but cropped legs/feet or head in many motion passages; reliable fullbody target passage not established before acquisition.'),('7B4agWhfMIM','Actual beginning/middle/end previews show frequent lower-leg/feet crops; defer until useful fullbody motion can be established.')]:
 with reg.transaction() as rows:
  r=next(x for x in rows if x['key']=='youtube:'+sid);r.update(status='rejected',reason=reason,preview={'result':'fullbody_target_not_established','evidence':reason},updated_at=now())
(p/'batch13-preview-content-comparison.json').write_text(json.dumps(comparisons,indent=2));(p/'registered-batch13.json').write_text(json.dumps(batch,indent=2))
print(json.dumps([{'source_id':r['source_id'],'flags':r['flags'],'nearest':r['nearest'][:1]} for r in comparisons],indent=2))
