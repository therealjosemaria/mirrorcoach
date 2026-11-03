import pathlib,json,hashlib,importlib.util,subprocess,collections
R=pathlib.Path('/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt');A=R/'runs/acquisition-100';O=R/'runs/pi-preprocessing-b-2026-11-02';D=O/'checked-b-packet-v2-reviewed-additions';D.mkdir(exist_ok=True);S=R/'runs/split-audit-2026-11-03/family-split-v4.json';SH='d31481cabe32aaf6afad370d10ace4abb06341f305f2f56806a16aa4231c8915'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(S)==SH;roles={r['source_id']:r for r in json.loads(S.read_text())['roles']};meta={e['source_id']:e for e in json.loads((A/'source-preparation-100-manifest.json').read_text())['entries']};spec=importlib.util.spec_from_file_location('sec',A/'pi_section_transfer_b.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
# Record indices refer to immutable university responses. Every locally shortened target is checked against the original clause.
plans=[
 ('navy-stance','9jzO-mRvLok',[0,1],['stance_feet'],'Keep feet shoulder-width apart with toes turned slightly outward.'),
 ('runna-toe-direction','P-yaD24bUE8',[1],['stance_feet'],'Angle your toes slightly outward.'),
 ('runna-heels-grounded','P-yaD24bUE8',[3],['stance_feet'],'Keep your heels on the floor at the bottom.'),
 ('ucla-stance','zhGVm7IBPuY',[0],['stance_feet'],'Place your feet shoulder-width apart.'),
 ('ucla-chest-maintenance','zhGVm7IBPuY',[4],['trunk_back'],'Keep your chest tall.'),
 ('welift-stance','B1-PSPaVhFs',[0,1],['stance_feet'],'Stand with legs slightly wider than shoulder-width and toes rotated outward.'),
 ('welift-knee-direction','B1-PSPaVhFs',[4],['knees'],'Keep your knees from caving inward.'),
 ('canberra-chest-maintenance','Lk7l09-m1LU',[2],['trunk_back'],'Keep your chest up and open.'),
 ('canberra-knee-direction','Lk7l09-m1LU',[3],['knees'],'Direct your knees outward toward your toes, without collapsing inward.'),
 ('washington-stance-chest','MdUaeVJGyR0',[0,1],['stance_feet','trunk_back'],'Position your feet under your shoulders and keep your chest up.'),
 ('washington-knee-direction','MdUaeVJGyR0',[2],['knees'],'Direct your knees outward.'),
 ('hawkes-stance','oN0mB5oLXHY',[0,1],['stance_feet'],'Stand with feet hip- to shoulder-width apart, pointing naturally forward.'),
 ('hawkes-knees-back','oN0mB5oLXHY',[2,3],['knees','trunk_back'],'Keep your knees tracking over your feet and your back reasonably straight.'),
 ('seric-stance-translated','aUpuffoGm_A',[0],['stance_feet'],'Place your feet wider than hip-width.')
];sources={};units=[];validations=[]
for uid,sid,indices,categories,cue in plans:
 r=roles[sid];assert r['assigned_role']=='training_pool';assert sha(pathlib.Path(r['video_path']))==r['sha256'];rp=O/'batch02-teacher/b-batch02-relay'/(sid+'.response.json');response=json.loads(rp.read_text());choice=response['raw_response']['choices'][0];assert choice['finish_reason']=='stop';teacher=json.loads(choice['message']['content']);assert teacher['source_id']==sid;rawpath=O/'training-transcripts-v2'/sid/'raw-asr.json';raw=json.loads(rawpath.read_text());assert raw['source_video_sha256']==r['sha256'];ss={str(s['id']):s for s in raw['raw_asr']['segments']};selected=[teacher['records'][i] for i in indices];ids=list(dict.fromkeys(str(q['segment_id']) for q in selected));supports=[]
 for q in selected:
  support=q['original_support'];qid=str(q['segment_id']);assert len(support.split())<=25;context=[qid]
  if support not in ss[qid]['text']:
   keys=list(ss);k=keys.index(qid);choices=[keys[max(0,k-1):k+1],keys[k:k+2]];found=next((c for c in choices if support in ' '.join(ss[z]['text'].strip() for z in c)),None)
   if not found:raise ValueError((sid,'unfaithful_support_not_in_adjacent_source_context',support))
   context=found
  for z in context:
   if z not in ids:ids.append(z)
  supports.append({'segment_id':q['segment_id'],'source_context_segment_ids':context,'source_quote':support,'English_support':q['support_english'],'raw_teacher_cue':q['cue_en'],'cross_segment_support_repaired_from_adjacent_original_text':len(context)>1})
 ids.sort(key=lambda z:ss[z]['start'])
 start=min(ss[i]['start'] for i in ids);end=max(ss[i]['end'] for i in ids);original_instruction_windows=[{'id':ss[i]['id'],'start':ss[i]['start'],'end':ss[i]['end'],'text':ss[i]['text']} for i in ids];recuts={'ucla-stance':(11.5,19.5),'ucla-chest-maintenance':(29.82,42.8),'hawkes-stance':(26.5,35.3),'washington-knee-direction':(27.64,44.5)};start,end=recuts.get(uid,(start,end));text=' '.join(ss[i]['text'].strip() for i in ids);unit={'unit_id':uid,'source_id':sid,'family':r['source_family_id'],'publisher':r['publisher'],'source_sha256':r['sha256'],'assigned_role':'training_pool','source_language':raw['raw_asr']['language'],'instruction_language':'en','target_language':'en','cue_categories':categories,'target':{'activity':'pending_visual_review','phase':'pending_visual_review','cue':cue},'supports':supports,'visual_window_source_seconds':[start,end],'speech_act':'conditional_instruction_or_maintenance_no_observed_defect_claim','pressure_targets':False,'raw_teacher_path':str(rp),'raw_teacher_sha256':sha(rp),'raw_transcript_path':str(rawpath),'raw_transcript_sha256':sha(rawpath),'original_instruction_windows':original_instruction_windows,'visual_recut':uid in recuts,'visual_recut_reason':'Exclude title/outro or link explicit standing instruction to subsequent unsupported demonstration' if uid in recuts else None,'readiness':'candidate_not_training_admitted'};units.append(unit);sources.setdefault(sid,{'units':[],'segments':[],'records':[],'rawpath':rawpath,'teacherpath':rp});b=sources[sid];b['units'].append(unit);b['segments'].append({'id':uid,'start':start,'end':end,'text':text,'asr_uncertainty':'Source-bound machine transcript or original-language captions; source display/ASR timing uncertainty preserved.'});b['records'].append({'segment_id':uid,'start':start,'end':end,'support':supports[0]['source_quote'],'instruction_paraphrase':cue,'phase':'requires_visual_review'})
for sid,b in sources.items():
 sd=D/sid;sd.mkdir(exist_ok=True);r=roles[sid];packet={'source_id':sid,'source_family':r['source_family_id'],'split':'training_pool','source_sha256':r['sha256'],'segments':b['segments']};selection={'identity':{'packet':packet},'output':{'records':b['records']},'local_derivation':{'raw_response_path':str(b['teacherpath']),'raw_response_sha256':sha(b['teacherpath']),'kind':'exact native support validated; multiple clauses combined or visibly geometric clause narrowed; English targets','new_teacher_requests':False}};pp=sd/'packet.json';sp=sd/'validated-source-selection.json';pp.write_text(json.dumps(packet,indent=2));sp.write_text(json.dumps(selection,indent=2));request_source=dict(meta[sid]);request_source.update({'frame_crop':{'x':244,'y':44,'width':152,'height':272}} if sid=='Lk7l09-m1LU' else {});request={'source':request_source,'partition_manifest':str(S),'teacher_packet':str(pp),'teacher_selection':str(sp),'timestamped_transcript':str(b['rawpath']),'context_padding_seconds':1.5};req=sd/'request.json';req.write_text(json.dumps(request,indent=2));manifest=m.build(req,A/'checked-b-v2-sections-2026-11-02'/sid);contacts=[]
 for u in b['units']:
  start,end=u['visual_window_source_seconds'];section=next(s for s in manifest['sections'] if s['source_start']<=start+.05 and s['source_end']>=end-.05);video=pathlib.Path(section['section_path']);times=m.frame_pts(video);offset=section['source_time_mapping']['video_offset_seconds'];eligible=[i for i,t in enumerate(times) if start<=t+offset<end];assert len(eligible)>=8;(ud:=D/u['unit_id']).mkdir(exist_ok=True);(fd:=ud/'frames').mkdir(exist_ok=True);indices=[eligible[round(k*(len(eligible)-1)/7)] for k in range(8)];assert len(set(indices))==8
  if not list(fd.glob('*.jpg')):
   filt='+'.join(f'eq(n,{i})' for i in indices).replace(',',r'\,');subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(video),'-vf','select='+filt,'-fps_mode','passthrough','-frames:v','8','-q:v','2','-n',str(fd/'frame-%02d.jpg')],check=True)
  frames=sorted(fd.glob('*.jpg'));assert len(frames)==8;u['training_input']={'task':'Describe the visible activity and give supported coaching guidance in English.','frames':[{'path':str(p),'sha256':sha(p),'section_pts_seconds':times[i],'source_pts_seconds':times[i]+offset} for p,i in zip(frames,indices)]};u['section']=section;u['source_family_split_sha256']=SH;u['original_spoken_instruction_segments']=[s for s in b['segments'] if s['id']==u['unit_id']];(ud/'candidate.json').write_text(json.dumps(u,indent=2));contact=ud/'contact.jpg'
  if not contact.exists():subprocess.run(['ffmpeg','-nostdin','-v','error','-pattern_type','glob','-i',str(fd/'*.jpg'),'-vf','scale=320:-2,tile=4x2','-frames:v','1','-q:v','2','-n',str(contact)],check=True)
  contacts.append(contact)
 cmd=['ffmpeg','-nostdin','-v','error']
 for p in contacts:cmd+=['-i',str(p)]
 if len(contacts)>1:cmd+=['-filter_complex',f'vstack=inputs={len(contacts)}']
 cmd+=['-frames:v','1','-q:v','2','-n',str(D/(sid+'-review.jpg'))]
 if not (D/(sid+'-review.jpg')).exists():subprocess.run(cmd,check=True)
 print('CANDIDATE_SOURCE',sid,'units',len(b['units']),'sections',len(manifest['sections']),flush=True)
result={'split_sha256':SH,'candidate_units':len(units),'source_count':len(sources),'new_model_weight_updates':0,'v1_packet_unchanged':True,'readiness':'not_admitted_until_selected_frame_visual_review','units':units,'explicit_rejections':[{'source_id':'aUpuffoGm_A','teacher_record':1,'reason':'Translation incorrectly changed contextual knees to feet; rejected, not trained.'},{'source_id':'aUpuffoGm_A','teacher_record':2,'reason':'Ambiguous 90-degree/height paraphrase; not forced into training.'},{'source_id':'9jzO-mRvLok','teacher_record':2,'reason':'Incomplete lumbar support; no 3D spinal correctness inference.'}]};(D/'candidates.json').write_text(json.dumps(result,indent=2));print('TOTAL',len(units),len(sources))
