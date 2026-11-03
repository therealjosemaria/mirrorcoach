import pathlib,json,subprocess,math
from acquisition_registry import Registry,migrate,canonical,now
p=pathlib.Path(__file__).parent;reg=migrate(p);sid='DlS-GAF8Edg';m=json.load(open(p/(sid+'.preview-metadata.json')))
fps=next(x for x in m['formats'] if x.get('format_id')=='sb0')['fps'];hs=[]
for t in [16,28,40,54,66,80,92,102]:
 idx=int(t*fps);sheet=idx//25;cell=idx%25;x=(cell%5)*160;y=(cell//5)*90
 raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(p/(sid+'.preview-storyboard-'+str(sheet)+'.jpg')),'-vf',f'crop=160:90:{x}:{y},scale=9:8,format=gray','-frames:v','1','-f','rawvideo','-'])
 h=0
 for row in range(8):
  for col in range(8):h=(h<<1)|int(raw[row*9+col]>raw[row*9+col+1])
 hs.append(h)
old=json.load(open(p/'content-fingerprints-v8.json'));rank=[]
for e in old:
 ds=[min((h^int(x,16)).bit_count() for x in e['dhash64']) for h in hs]
 rank.append({'source_id':e['source_id'],'close_preview_frames':sum(x<=6 for x in ds),'mean_min_hamming':sum(ds)/len(ds),'minimum':min(ds)})
rank.sort(key=lambda x:(-x['close_preview_frames'],x['mean_min_hamming']))
flags=[x for x in rank if x['close_preview_frames']>=3]
comparison={'source_id':sid,'preview_times':[16,28,40,54,66,80,92,102],'dhash64':[f'{h:016x}' for h in hs],'compared_saved_sources':len(old),'possible_matches':flags,'nearest':rank[:5],'limitations':'Sparse low-resolution storyboard comparison cannot rule out crops, retiming, short reused excerpts. Saved full-content sequence check follows acquisition.'}
(p/'batch12-preview-content-comparison.json').write_text(json.dumps(comparison,indent=2))
rejects={'KJ8xAMJdZjQ':'Actual storyboard frames show hands maintaining external support during squat; wrong unsupported-bodyweight target.', 'yPjQi2XQFCk':'Actual preview includes chair; original description explicitly directs chair-assisted/box squat. No useful unsupported fullbody target passage verified before download.', '7HP9UjFVss0':'52min webinar; sampled actual storyboard dominated by slides/stills and headshots. No useful continuous target passage established; deferred from full-video acquisition.', 'zIpMmbT6650':'52min webinar; actual middle storyboard slides/stills and headshots, no useful continuous unsupported target passage established.', 'JtHsQnjn50Y':'54min webinar; actual middle storyboard slides and suspended/TRX squat illustration, no useful continuous unsupported target passage established.'}
for other,reason in rejects.items():
 reg.add({'url':'https://www.youtube.com/watch?v='+other,'source_id':other,'status':'candidate'})
 with reg.transaction() as rows:
  r=next(x for x in rows if x['key']=='youtube:'+other)
  if r['status'] in ('candidate','queued'):r.update(status='rejected',reason=reason,preview={'result':'target_not_confirmed_or_wrong_context','evidence':reason},updated_at=now())
item={'url':'https://www.youtube.com/watch?v='+sid,'source_id':sid,'source_family':m.get('channel_id'),'trainer':m.get('channel'),'exercise_context':'Ordinary unweighted squat instruction approximately0-104s; later short dumbbell progression excluded from ordinary positives; standing/rest retained','preview':{'result':'relevant_target_confirmed','target_time_range':[15,104],'evidence':'Actual three storyboard sheets reviewed across full142sec: fullbody frontal/side ordinary unsupported squat with standing instruction; dumbbell pickup/progression near end isolated. Metadata lists instructional narration and captions.','assets':[str(x) for x in p.glob(sid+'.preview-storyboard-*.jpg')]},'content_comparison':{'compared_against_inventory':True,'result':'no_match_found' if not flags else 'possible_match_requires_review','evidence':str(p/'batch12-preview-content-comparison.json'),'source_family_check':'Channel ID compared with current source labels; no same channel in inventory; scene/instructor preview not present in prior reviewed sheets. Not independent credentials verification.'},'rights_metadata':{'license':m.get('license'),'source_metadata':str(p/(sid+'.preview-metadata.json')),'informational_not_gate':True},'metadata_file':sid+'.preview-metadata.json','target_name':sid+'-registered.mp4','expected_bytes':16000000}
(p/'registered-batch12.json').write_text(json.dumps([item],indent=2));print(json.dumps(comparison,indent=2));print('Rejected5 before full acquisition; prepared1 qualified-preview candidate; content flags',len(flags))
