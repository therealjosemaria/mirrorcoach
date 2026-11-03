"""Pi preparation: synchronized four-frame streams, pending visual publication QA."""
import hashlib, importlib.util, json, pathlib, subprocess
from PIL import Image, ImageOps, ImageDraw
R=pathlib.Path('/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt');A=R/'runs/acquisition-100';O=R/'runs/pi-preprocessing-b-2026-11-02';D=O/'back-dual-view-pilot-v1';D.mkdir(exist_ok=True)
sp=R/'runs/split-audit-2026-11-03/family-split-v4.json';S='d31481cabe32aaf6afad370d10ace4abb06341f305f2f56806a16aa4231c8915';assert hashlib.sha256(sp.read_bytes()).hexdigest()==S
roles={r['source_id']:r for r in json.loads(sp.read_text())['roles']}
spec=importlib.util.spec_from_file_location('sec',A/'pi_section_transfer_b.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
config={
 'back-only-wodstar-chest-maintenance':('fit',[300,45,245,350]),
 'back-only-marine-chest-feet':('fit',[160,15,190,235]),
 'back-only-emily-bottom-hold-trunk':('fit',[200,80,205,230]),
 'back-only-washington-stance-chest':('fit',[255,60,145,215]),
 'back-healthfx-front-cycle':('development_validation',[215,30,180,260]),
 'back-healthfx-side-cycle':('development_validation',[210,20,175,265]),
 'back-athletic-side-cycle':('development_validation',[100,250,300,460]),
 'back-scott-front-cycles':('development_validation',[235,25,185,280]),
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def transform(im,box):
 x,y,w,h=box;assert x>=0 and y>=0 and x+w<=im.width and y+h<=im.height
 roi=im.crop((x,y,x+w,y+h));scale=min(384/w,192/h);size=(round(w*scale),round(h*scale));resized=roi.resize(size,Image.Resampling.LANCZOS);xy=((384-size[0])//2,(192-size[1])//2);out=Image.new('RGB',(384,192));out.paste(resized,xy)
 return out,{'crop_xywh_native':box,'output_wh':[384,192],'resized_wh':list(size),'pad_left_top':list(xy),'scale_xy':[size[0]/w,size[1]/h],'aspect_preserving_rounding_max_pixels':1,'resampler':'Pillow_LANCZOS','letterbox_rgb':[0,0,0]}
rows=[]
for folder in ['back-only-pilot-v1','back-only-expansion-v2']:
 parent=O/folder/'packet.json';pd=sha(parent)
 for u in json.loads(parent.read_text())['units']:
  if u['unit_id'] not in config:continue
  role,box=config[u['unit_id']];sid=u['source_id'];r=roles[sid];assert r['assigned_role']=='training_pool';src=pathlib.Path(r['video_path']);assert sha(src)==u['source_sha256']==r['sha256']
  rawprobe=m.probe(src);origin=float(rawprobe['format'].get('start_time',0));pts=m.frame_pts(src)
  fs=[u['training_input']['frames'][i] for i in [0,2,5,7]];inds=[min(range(len(pts)),key=lambda j:abs(pts[j]-origin-f['source_pts_seconds'])) for f in fs];assert len(set(inds))==4
  for i,f in zip(inds,fs):assert abs(pts[i]-origin-f['source_pts_seconds'])<=.002
  unitdir=D/u['unit_id'];unitdir.mkdir(exist_ok=True);native=unitdir/'native';native.mkdir(exist_ok=True)
  if not list(native.glob('*.png')):
   sel='+'.join(f'eq(n,{i})' for i in inds).replace(',',r'\,');subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(src),'-vf','select='+sel,'-vsync','0','-frames:v','4',str(native/'frame-%02d.png')],check=True)
  originals=sorted(native.glob('*.png'));assert len(originals)==4;full=[];torso=[];qa=Image.new('RGB',(1536,408),'white');draw=ImageDraw.Draw(qa)
  for k,(p,i) in enumerate(zip(originals,inds)):
   im=Image.open(p).convert('RGB')
   for view,bb,arr,yy in [('full_body',[0,0,im.width,im.height],full,0),('torso',box,torso,210)]:
    rendered,tf=transform(im,bb);path=unitdir/(view+f'-{k+1:02d}.jpg');rendered.save(path,quality=95,subsampling=0)
    arr.append({'path':str(path.relative_to(D)),'sha256':sha(path),'source_frame_index':i,'source_pts_seconds':pts[i]-origin,'transform':tf,'source_native_frame_sha256':sha(p)})
    qa.paste(rendered,(384*k,yy));draw.text((384*k,yy+193),f'{view} PTS={pts[i]-origin:.6f}',fill='black')
  qa.save(unitdir/'paired-review.jpg',quality=94)
  evidence=u.get('instruction_evidence',{});rawpath=u.get('raw_transcript_path',evidence.get('raw_transcript_path'));originalspeak=u.get('original_instruction_windows')
  if originalspeak is None and rawpath:
   raw=json.loads(pathlib.Path(rawpath).read_text());ids=evidence.get('segment_ids',[]);originalspeak=[s for s in raw['raw_asr']['segments'] if s['id'] in ids]
  rows.append({'unit_id':u['unit_id'],'source_id':sid,'source_sha256':r['sha256'],'family':u['family'],'original_assigned_role':'training_pool','pilot_role':role,'prior_exposure':{'appeared_in_checked_preparation_packet':True,'teacher_selection_exposed':True,'student_weight_or_evaluation_exposure':'unknown_pending_step152_ancestry_audit','unseen_claim':False},'parent_packet_path':str(parent),'parent_packet_sha256':pd,'visual_window_source_seconds':u['visual_window_source_seconds'],'source_instruction':{'native_utterance_windows':originalspeak,'raw_transcript_path':rawpath,'raw_transcript_sha256':sha(pathlib.Path(rawpath)) if rawpath else None,'note':'Instruction is prescribed maintenance, not evidence of an observed defect. Historical visual-alignment spans are not utterance timestamps.'},'observation':{'intended_person':u.get('intended_person'),'activity':u['target']['activity'],'phase':u['target']['phase'],'observed_back_defect':None,'clinical_or_precise_curvature_claim':False},'target':u['target'],'task':'Describe the visible activity and phase, then give one back or trunk posture cue in English when applicable.','source_pts_seconds':[f['source_pts_seconds'] for f in full],'control_streams':[{'view':'full_body','frames':full},{'view':'duplicate_full_body','frames':full}],'treatment_streams':[{'view':'full_body','frames':full},{'view':'torso','frames':torso}],'frame_order':'stream1_t0_t1_t2_t3_then_stream2_t0_t1_t2_t3','view_pairs_count_as_one_section':True,'same_actor_and_timestamps':True,'visual_qa_status':'pending_actual_rendered_pair_review','caption_qa_status':'pending_both_views_visual_review','crop_confounds':['Background removal and target scale differ in treatment.','Static union ROI adds pose/location priors; no crop selected from an inferred defect.','Publisher/background and logos may remain recognizable.'],'pressure_targets':False})
  (D/'candidate-packet.json').write_text(json.dumps({'schema_version':1,'readiness':'CANDIDATES_NOT_PUBLISHED','split_sha256':S,'frame_contract':{'stream_count':2,'frames_per_stream':4,'decoded_frames_total':8,'image_wh':[384,192],'aspect_preserving_letterbox':True},'sealed_test_processed':0,'canonical_split_unchanged':True,'units':rows},indent=2));print(u['unit_id'],flush=True)
