"""Natural source contexts, separated from positive maintenance instruction."""
import runpy
n=runpy.run_path('/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt/runs/acquisition-100/build_back_dual_view_candidates_v1.py')
globals().update({k:v for k,v in n.items() if not k.startswith('__')})
jobs=[
 ('emily-standing-outro','AjS8ibRzTiU',166.0,168.2,'fit',[240,25,180,240],'standing_conversation','standing','no_applicable_squat_cue','Standing and concluding the lesson; no squat movement or observed defect.'),
 ('healthfx-standing-intro','t_QsjDtqHN4',0.1,5.0,'development_validation',[215,30,180,260],'standing_conversation','standing','no_applicable_squat_cue','Standing introduction; no squat movement or observed defect.'),
 ('washington-no-actor-intro','MdUaeVJGyR0',0.1,1.5,'fit',[255,60,145,215],'unknown','unknown','no_person_visible','Natural opening animation, no person or torso visible. Easy visibility control, not evidence of posture discrimination.'),
 ('scott-incomplete-pelvis-outro','jQr-Zo4m0os',118.1,121.4,'development_validation',[170,25,310,310],'standing_conversation','unknown','insufficient_torso_context','Source camera shows upper body and cuts the lower pelvis/legs; no full shoulder-to-pelvis posture assessment. Conversation, not a squat transition.'),
]
for name,sid,start,end,role,box,activity,phase,reason,note in jobs:
 r=roles[sid];assert r['assigned_role']=='training_pool';src=pathlib.Path(r['video_path']);assert sha(src)==r['sha256'];origin=float(m.probe(src)['format'].get('start_time',0));pts=m.frame_pts(src);eligible=[i for i,t in enumerate(pts) if start<=t-origin<end];inds=[eligible[round(k*(len(eligible)-1)/3)] for k in range(4)];assert len(set(inds))==4
 unitdir=D/name;unitdir.mkdir(exist_ok=True);native=unitdir/'native';native.mkdir(exist_ok=True)
 if not list(native.glob('*.png')):
  sel='+'.join(f'eq(n,{i})' for i in inds).replace(',',r'\,');subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(src),'-vf','select='+sel,'-vsync','0','-frames:v','4',str(native/'frame-%02d.png')],check=True)
 originals=sorted(native.glob('*.png'));assert len(originals)==4;full=[];torso=[];qa=Image.new('RGB',(1536,408),'white');draw=ImageDraw.Draw(qa)
 for k,(p,i) in enumerate(zip(originals,inds)):
  im=Image.open(p).convert('RGB')
  for view,bb,arr,yy in [('full_body',[0,0,im.width,im.height],full,0),('torso',box,torso,210)]:
   rendered,tf=transform(im,bb);path=unitdir/(view+f'-{k+1:02d}.jpg');rendered.save(path,quality=95,subsampling=0);arr.append({'path':str(path.relative_to(D)),'sha256':sha(path),'source_frame_index':i,'source_pts_seconds':pts[i]-origin,'transform':tf,'source_native_frame_sha256':sha(p)});qa.paste(rendered,(384*k,yy));draw.text((384*k,yy+193),f'{view} PTS={pts[i]-origin:.6f}',fill='black')
 qa.save(unitdir/'paired-review.jpg',quality=94);q=D/'qa';q.mkdir(exist_ok=True);qa.save(q/(name+'.jpg'),quality=94)
 rawpath=O/'training-transcripts-v2'/sid/'raw-asr.json'
 if not rawpath.exists():rawpath=O/'training-transcripts'/sid/'raw-asr.json'
 raw=json.loads(rawpath.read_text());speech=[s for s in raw['raw_asr']['segments'] if s['start']<end and s['end']>start]
 rows.append({'unit_id':name,'source_id':sid,'source_sha256':r['sha256'],'family':r.get('source_family',r.get('publisher')),'original_assigned_role':'training_pool','pilot_role':role,'prior_exposure':{'source_appeared_in_checked_preparation_packet':True,'student_weight_or_evaluation_exposure':'unknown_pending_step152_ancestry_audit','unseen_claim':False},'visual_window_source_seconds':[start,end],'source_instruction':{'native_utterance_windows':speech,'raw_transcript_path':str(rawpath),'raw_transcript_sha256':sha(rawpath),'note':'Spoken context is provenance only. No posture correction target inferred from narration.'},'observation':{'activity':activity,'phase':phase,'observed_back_defect':None,'clinical_or_precise_curvature_claim':False,'evidence':note},'target':{'activity':activity,'phase':phase,'cue':None},'cue_null_reason':reason,'task':'Describe the visible activity and phase, then give one back or trunk posture cue in English when applicable.','source_pts_seconds':[f['source_pts_seconds'] for f in full],'control_streams':[{'view':'full_body','frames':full},{'view':'duplicate_full_body','frames':full}],'treatment_streams':[{'view':'full_body','frames':full},{'view':'torso','frames':torso}],'frame_order':'stream1_t0_t1_t2_t3_then_stream2_t0_t1_t2_t3','view_pairs_count_as_one_section':True,'same_actor_and_timestamps':True if reason!='no_person_visible' else 'same_source_timestamps_no_actor_present','visibility_control_exception':reason in ['no_person_visible','insufficient_torso_context'],'visual_qa_status':'pending_actual_rendered_pair_review','caption_qa_status':'pending_both_views_visual_review','crop_confounds':['Natural title animation is an easy no-person cue, not an occulted-person robustness test.'] if reason=='no_person_visible' else ['Background and target scale differ between streams; natural framing limits remain.'],'pressure_targets':False})
 print(name,flush=True)
packet=json.loads((D/'candidate-packet.json').read_text());packet['units']=rows;(D/'candidate-packet.json').write_text(json.dumps(packet,indent=2))
