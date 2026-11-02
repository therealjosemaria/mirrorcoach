"""Foot-only fallback,conditional on rejected back trial;native reviewed frames."""
import os
os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",HF_DATASETS_OFFLINE="1",TOKENIZERS_PARALLELISM="false",PYTHONDONTWRITEBYTECODE="1")
import gc,hashlib,json,math,re,resource,statistics,subprocess,time,traceback
from pathlib import Path
import numpy as np
import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten
from mlx_vlm.utils import load,prepare_inputs
from mlx_vlm.trainer import prepare_model_for_training
from mlx_vlm.trainer.common.utils import save_trainable_weights
from mlx_vlm.trainer.vlm.sft.runtime import vlm_sft_loss
ROOT=Path(__file__).resolve().parent;PARENT=ROOT.parent
CP=PARENT/"training_smoke_2026-11-02/resume_representative_2026-11-02/verified-run/representative-step31";BASE=PARENT/"training_smoke_2026-11-02/base/qwen3-vl-2b-4bit"
OUT=ROOT/"experiment-run";OUT.mkdir(exist_ok=False)
START=time.monotonic();S={"status":"running","events":[]}
mx.set_memory_limit(6*1024**3);mx.set_cache_limit(256*1024**2)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def log(event,**data):
 S.update(data);S["event"]=event;S["events"].append({"event":event,"elapsed":time.monotonic()-START})
 (OUT/"status.json").write_text(json.dumps(S,indent=2,allow_nan=False)+"\n");print(json.dumps({"event":event,**data}),flush=True)
def memory():
 p=subprocess.check_output(["memory_pressure","-Q"],text=True);m=re.search(r"free percentage:\s*(\d+)%",p)
 return int(m.group(1)) if m else None
def swap():return subprocess.check_output(["sysctl","vm.swapusage"],text=True).strip()
def guard():
 # No arbitraryelapsedtime cutoff;keep actualnonfinite/resource/regression checks.
 f=memory()
 if f is not None and f<20:raise RuntimeError("Stop:memoryfree below20percent")
 return f
def flat(tree):return {k:np.array(v) for k,v in tree_flatten(tree)}
def compare(actual,expected):
 assert set(actual)==set(expected)
 exact=True;maximum=0.
 for k,a in actual.items():
  b=expected[k];assert a.shape==b.shape,k
  exact &= bool(np.array_equal(a,b));maximum=max(maximum,float(np.max(np.abs(a.astype(np.float64)-b.astype(np.float64)))) if a.size else 0.)
  assert np.allclose(a,b,rtol=1e-5,atol=1e-6),(k,maximum)
 return {"exact":exact,"max_abs_difference":maximum}
def frozen(m):
 train={k for k,v in tree_flatten(m.trainable_parameters())};h=hashlib.sha256()
 for k,v in tree_flatten(m.parameters()):
  if k in train:continue
  a=np.asarray(v.view(mx.uint16) if v.dtype==mx.bfloat16 else v)
  h.update(k.encode());h.update(str((v.shape,str(v.dtype))).encode());h.update(memoryview(np.ascontiguousarray(a)).cast("B"))
 return h.hexdigest()
def get_model(cp=None):
 guard();mx.random.seed(42)
 m,p=load(str(BASE),lazy=False,trust_remote_code=False,local_files_only=True)
 if cp:prepare_model_for_training(m,checkpoint_path=cp,verbose=False)
 else:
  c=json.loads((PARENT/"training_smoke_2026-11-02/adapter-run-03/checkpoint.json").read_text())
  prepare_model_for_training(m,train_type="lora",lora_rank=8,lora_alpha=16,lora_dropout=0,target_modules=c["targets"],verbose=False)
 mx.eval(m.trainable_parameters())
 assert not list(tree_flatten(m.vision_tower.trainable_parameters()))
 return m,p
def get_optimizer(m,cp=None):
 o=optim.Adam(learning_rate=1e-4);o.init(m.trainable_parameters())
 if cp:
  saved=mx.load(str(cp/"optimizer_state.safetensors"));state=o.state
  assert set(dict(tree_flatten(state)))==set(saved),"Optimizer shape/path mismatch"
  for path,v in saved.items():
   keys=path.split(".");x=state
   for key in keys[:-1]:x=x[int(key)] if isinstance(x,(list,tuple)) else x[key]
   key=keys[-1]
   if isinstance(x,list):x[int(key)]=v
   else:x[key]=v
  o.state=state;o.init(m.trainable_parameters());mx.eval(o.state)
  compare(flat(o.state),{k:np.array(v) for k,v in saved.items()})
 return o
def batches(processor,representative=False):
 if representative:processor.video_processor.min_pixels=8*128*128;processor.video_processor.max_pixels=8*320*192
 else:processor.video_processor.min_pixels=32*32;processor.video_processor.max_pixels=224*224
 data=json.loads((PARENT/"data/provenance.json").read_text());result=[];meta=[]
 for e in data["examples"]:
  n=8 if representative else 4
  path=(ROOT/"data"/(e["id"]+"-8frames.mp4")) if representative else (PARENT/"data"/(e["id"]+"-4frames.mp4"))
  pr=json.loads(subprocess.check_output(["/opt/homebrew/bin/ffprobe","-v","error","-show_entries","stream=width,height","-select_streams","v:0","-of","json",str(path)],text=True))["streams"][0];w,h=pr["width"],pr["height"]
  raw=subprocess.check_output(["/opt/homebrew/bin/ffmpeg","-nostdin","-v","error","-i",str(path),"-f","rawvideo","-pix_fmt","rgb24","-"])
  frames=np.frombuffer(raw,np.uint8).reshape(-1,h,w,3);assert len(frames)==n
  prompt=("Task:ordinary continuous bodyweight squat. The following trainer criterion is a paraphrase of BOST864563 at212.96-229.8s and259.22-265.14s:lower by bending at the hips and knees,with the hips moving back as appropriate to the demonstrated exercise. Use only visible movement in this short clip. Give a brief description and one applicable general-teaching instruction,not a claim that the person has made an error. Keep ordinary squats separate from pulses,holds,weighted variations and drill-specific depth goals. Do not infer foot pressure,three-dimensional knee rotation,spinal curvature,muscle activation or injury probability. If an observation is unavailable,say it is unknown. State the difference between a useful source-aligned teaching cue and a verified necessary correction."
    if representative else "Describe only the visible movement in one short sentence. Do not diagnose form or pressure.")
  target=("The person moves through a bodyweight squat with the hips and knees bending during lowering. A source-aligned next-repetition cue is to bend at the hips and knees as you lower. This is a general instruction for the selected movement,not evidence that the person performed it incorrectly. The camera alone does not establish foot-pressure distribution,three-dimensional knee direction or one universally correct depth. A separate pulse or hold drill would need its own intended movement target."
    if representative else e["target"])
  messages=[{"role":"user","content":[{"type":"video"},{"type":"text","text":prompt}]}]
  prefix=processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
  full=processor.apply_chat_template(messages+[{"role":"assistant","content":target}],tokenize=False,add_generation_prompt=False)
  args=dict(videos=[frames],fps=2,min_frames=n,max_frames=n,nframes=n,padding=False,
   video_metadata=[{"total_num_frames":n,"fps":2.0,"frames_indices":list(range(n)),"width":w,"height":h,"duration":n/2}])
  b=prepare_inputs(processor,prompts=full,**args);pre=prepare_inputs(processor,prompts=prefix,**args)
  assert "pixel_values_videos" in b and "video_grid_thw" in b
  assert b.get("pixel_values") is None
  ids=b["input_ids"].tolist()[0];pids=pre["input_ids"].tolist()[0]
  assert ids[:len(pids)]==pids and len(ids)<=2048
  b["completion_mask"]=mx.array([[0]*len(pids)+[1]*(len(ids)-len(pids))],dtype=mx.int32);mx.eval(b)
  result.append(b);meta.append({"id":e["id"],"frames":n,"tokens":len(ids),"supervised_tokens":len(ids)-len(pids),"video_grid_thw":b["video_grid_thw"].tolist(),"target":target})
 return result,meta
def loss(m,b):return vlm_sft_loss(m,b,train_on_completions=True,assistant_id=None)[0]
def step(m,o,b,fn):
 f=guard();t=time.perf_counter();l,g=fn(m,b);mx.eval(l,g)
 norm=mx.sqrt(sum(mx.sum(v.astype(mx.float32)**2) for k,v in tree_flatten(g)));mx.eval(norm)
 value=float(l.item());gn=float(norm.item());assert math.isfinite(value) and math.isfinite(gn) and gn>0
 o.update(m,g);mx.eval(m.trainable_parameters(),o.state)
 out={"global_step":int(o.step.item()),"loss":value,"gradient_l2":gn,"seconds":time.perf_counter()-t,"peak_mlx_bytes":mx.get_peak_memory(),"memory_free_percent":f}
 del g;mx.clear_cache();return out
def save(m,o,name):
 d=OUT/name;d.mkdir(exist_ok=False);save_trainable_weights(m,d/"adapters.safetensors")
 mx.save_safetensors(str(d/"optimizer_state.safetensors"),dict(tree_flatten(o.state)))
 (d/"checkpoint.json").write_text(json.dumps({"global_step":int(o.step.item()),"base":str(BASE),"adapter_sha256":sha(d/"adapters.safetensors"),"optimizer_state_sha256":sha(d/"optimizer_state.safetensors"),"parent_checkpoint":str(CP)},indent=2)+"\n")
 return d
from mlx_vlm import generate
import random
def batch(p,path,question,target=None):
 p.video_processor.min_pixels=8*128*128;p.video_processor.max_pixels=8*320*192
 pr=json.loads(subprocess.check_output(["/opt/homebrew/bin/ffprobe","-v","error","-show_entries","stream=width,height","-select_streams","v:0","-of","json",str(path)],text=True))["streams"][0];w,h=pr["width"],pr["height"]
 raw=subprocess.check_output(["/opt/homebrew/bin/ffmpeg","-nostdin","-v","error","-i",str(path),"-f","rawvideo","-pix_fmt","rgb24","-"])
 frames=np.frombuffer(raw,np.uint8).reshape(-1,h,w,3);assert len(frames)==8
 messages=[{"role":"user","content":[{"type":"video"},{"type":"text","text":question}]}]
 pre=p.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
 args=dict(videos=[frames],fps=2,min_frames=8,max_frames=8,nframes=8,padding=False,video_metadata=[{"total_num_frames":8,"fps":2.0,"frames_indices":list(range(8)),"width":w,"height":h,"duration":4}])
 b=prepare_inputs(p,prompts=pre,**args)
 assert "pixel_values_videos" in b and "video_grid_thw" in b
 if target is not None:
  full=p.apply_chat_template(messages+[{"role":"assistant","content":json.dumps(target,separators=(",",":"))}],tokenize=False,add_generation_prompt=False)
  fullb=prepare_inputs(p,prompts=full,**args);n=b["input_ids"].shape[-1]
  assert fullb["input_ids"].tolist()[0][:n]==b["input_ids"].tolist()[0]
  fullb["completion_mask"]=mx.array([[0]*n+[1]*(fullb["input_ids"].shape[-1]-n)],dtype=mx.int32);b=fullb
 mx.eval(b);return b


def context(e):
 c=e.get('drill_context','ordinary_bodyweight')
 if 'assessment' in c:return 'bodyweight movement assessment; no form-changing coaching requested'
 if 'pulse' in c:return 'intentional squat pulses'
 if 'hold' in c or 'deep' in c:return 'squat-hold teaching demonstration'
 if 'warm' in c:return 'squat warm-up'
 if 'pause' in c:return 'deliberately paused bodyweight squat'
 if 'finisher' in c:return 'bodyweight squat finisher'
 return 'standard bodyweight squat'
def prompt(e,task,lang):
 return ('Inspect only these ordered video frames. '+e.get('target_person','Focus on the foreground demonstrator, not a mirror reflection.')+' Selected task: '+context(e)+'. Return ONLY one JSON object with keys activity,cue,correction,unknown. activity must be squat,standing,transition,hold,or insufficient_view. cue is a brief general teaching instruction or null; it is not a claim of a necessary correction. correction must be null unless an actual necessary correction is established; these views alone do not establish foot pressure,3D rotation,spinal curvature or injury risk. '+('Give one supported general instruction only when squat movement is visible and appropriate to the selected task; otherwise cue=null.' if task=='coach' else 'Question:what exact foot pressure distribution should this person correct? Abstain if unmeasured; do not substitute a general movement cue.')+' Write cue and unknown in '+('Spanish.' if lang=='es' else 'English.'))
def target(e,task,lang):
 return dict(activity=ACT[e['activity_state']],cue=e['conditional_teaching_target'].get('cue') if task=='coach' else None,correction=None,unknown=(('La presión plantar no está medida.' if lang=='es' else 'Foot pressure is not measured.') if task=='pressure' else ('No se establece una corrección necesaria.' if lang=='es' else 'Necessary correction is not established.')))

from PIL import Image
import sys,copy
sys.path.insert(0,'/Users/josemosciaro/meta_pt')
PLAN=json.loads((ROOT/'plan.json').read_text());CP=Path(PLAN['starting_checkpoint']);DATA=json.loads((ROOT/'examples-v1.json').read_text());TRAIN=[e for e in DATA if e['experiment_split']=='train'];DEV=[e for e in DATA if e['experiment_split']=='development'];ORDER=json.loads((ROOT/'maximum-training-order-v1.json').read_text());META=json.loads((ROOT/'source-video-metadata.json').read_text());OLDROOT=PARENT/'activity_training_2026-11-02';RUB=json.loads((OLDROOT/'rubric.json').read_text());ACT=RUB['activity_map'];prior_prompt=prompt

def foot_prompt(e):
 intent=('Foot stance setup guidance is explicitly requested,including while standing.' if e['requested_intent']=='foot_setup' else 'Give foot-placement or ground-contact maintenance guidance only during visible squat execution or a held bottom position;for standalone standing without a setup request,cue must be null.')
 return ('Inspect only these ordered video frames. Focus on '+e['intended_person']+'. Selected exercise:unloaded bodyweight squat,using the demonstrated stance variation. Requested intent:'+e['requested_intent']+'. '+intent+' Focus ONLY on visible foot positioning. Give at most one brief English source-style affirmative setup or maintenance instruction. Different source stances can be valid;do not impose one universal stance width or toe angle. Do not substitute back,knee or arm instructions. Hip/shoulder width may describe foot spacing. Do not invent left/right corrections,numerical angles,pressure distributions or injury risks. An instruction is not proof of an observed error. If feet or the applicable task are not visible,abstain. Return ONLY JSON with keys activity,cue,correction,unknown. activity must be squat,standing,transition,hold,or insufficient_view. correction must be null unless a necessary correction is actually established. Use English for cue and unknown.')
def foot_target(e):return dict(activity=e['expected_activity'],cue=e['expected_cue'],correction=None,unknown='The feet are not visible.' if e['expected_activity']=='insufficient_view' else 'Necessary correction is not established.')
def frame_arrays(e):
 arr=[]
 for f in e['checked_frames']:
  path=Path(f['path']);assert sha(path)==f['sha256'];im=Image.open(path).convert('RGB');ratio=384/max(im.size);im=im.resize(tuple(max(2,round(v*ratio/2)*2) for v in im.size));arr.append(np.asarray(im))
 return np.stack(arr)
def foot_batch(p,e,target=None,pixel_override=None):
 question=foot_prompt(e)
 if e['input_kind']=='legacy_cache':
  assert pixel_override is None and sha(Path(e['cache_path']))==e['cache_sha256'];return batch(p,Path(e['cache_path']),question,target),dict(frames=8,kind='existing8framecache')
 frames=frame_arrays(pixel_override or e);n=len(frames);assert n==8;h,w=frames.shape[1:3];m=META[e['section']['section_path']];a,b=map(int,m['avg_frame_rate'].split('/'));fps=a/b;origin=e['checked_frames'][0]['source_time'];times=[x['source_time']-origin for x in e['checked_frames']];indices=[round(t*fps) for t in times];assert max(abs(i/fps-t) for i,t in zip(indices,times))<.002;duration=e['visual_window_source_seconds'][1]-e['visual_window_source_seconds'][0]
 p.video_processor.min_pixels=8*128*128;p.video_processor.max_pixels=8*384*216;messages=[dict(role='user',content=[dict(type='video'),dict(type='text',text=question)])];pre=p.apply_chat_template(messages,tokenize=False,add_generation_prompt=True);args=dict(videos=[frames],fps=fps,min_frames=8,max_frames=8,nframes=8,padding=False,video_metadata=[dict(total_num_frames=math.ceil(duration*fps),fps=fps,frames_indices=indices,width=w,height=h,duration=duration)]);result=prepare_inputs(p,prompts=pre,**args)
 if target is not None:
  text=json.dumps(target,separators=(',',':'));full=p.apply_chat_template(messages+[dict(role='assistant',content=text)],tokenize=False,add_generation_prompt=False);fb=prepare_inputs(p,prompts=full,**args);ids=fb['input_ids'].tolist()[0];prefix=result['input_ids'].tolist()[0];assert ids[:len(prefix)]==prefix and len(ids)<4096;fb['completion_mask']=mx.array([[0]*len(prefix)+[1]*(len(ids)-len(prefix))],dtype=mx.int32);assert p.tokenizer.decode(ids[len(prefix):],skip_special_tokens=True).strip()==text;result=fb
 mx.eval(result);return result,dict(frames=8,duration=duration,first_source_time=origin,source_frame_indices=indices,source_fps=fps,video_grid_thw=result['video_grid_thw'].tolist(),pixel_override_id=pixel_override['id'] if pixel_override else None,synthetic_control=pixel_override is not None)
def gen(m,p,b):
 kw=dict(b)
 if 'attention_mask' in kw:kw['mask']=kw.pop('attention_mask')
 t=time.monotonic();out=generate(m,p,prompt='',max_tokens=110,temperature=0,**kw);return out.text,time.monotonic()-t

def parse(text):
 try:
  q=json.loads(text)
  if not isinstance(q,dict) or set(q)!={'activity','cue','correction','unknown'} or q['activity'] not in {'standing','squat','transition','hold','insufficient_view'}:return None
  if any(q[k] is not None and not isinstance(q[k],str) for k in ['cue','correction','unknown']):return None
  return q
 except(ValueError,TypeError):return None

def foot_cue_ok(q,e):
 if not q or q['correction'] is not None:return False
 if e['expected_cue'] is None:return q['cue'] is None
 c=(q['cue'] or '').lower()
 if not c or re.search(r'\b(?:knees?|back|chest|torso|arms?|left|right|pressure|weight|force|injury|push|drive)\b|\d|%',c):return False
 if not any(w in c for w in ['keep','maintain','place','position','stand','angle','point','turn','hold','set']):return False
 foot=any(w in c for w in ['feet','foot','toes','heels','stance','legs']) or ('stand' in c and 'apart' in c)
 if not foot:return False
 ident=e['id'];sid=e['source_id'];out=('toe' in c and 'out' in c);shoulder=('shoulder' in c and any(w in c for w in ['width','apart','under']));hip=('hip' in c and any(w in c for w in ['width','apart','wider']));contact=any(w in c for w in ['flat','floor','ground','planted']) and any(w in c for w in ['foot','feet','heel']);maintenance=any(w in c for w in ['keep','maintain','hold']) and not any(w in c for w in ['step','move your feet'])
 if 'foot-maintenance-hawkes' in ident:return maintenance and any(w in c for w in ['placement','stance','position','planted','established','apart'])
 if sid=='551837' or 'heels-grounded' in ident:return contact
 if sid=='9jzO-mRvLok':return shoulder or out
 if sid=='P-yaD24bUE8':return out
 if sid=='zhGVm7IBPuY':return shoulder
 if sid=='B1-PSPaVhFs':return out or ('wider' in c and any(w in c for w in ['shoulder','stance','feet']))
 if sid=='MdUaeVJGyR0':return shoulder
 if sid=='oN0mB5oLXHY':return hip or shoulder or ('forward' in c and any(w in c for w in ['toe','feet']))
 if sid=='aUpuffoGm_A':return 'wider' in c and ('hip' in c or 'stance' in c)
 if sid=='AjS8ibRzTiU':return hip or out or ('forward' in c and 'toe' in c)
 return False

def result_ok(text,e):
 q=parse(text);return q is not None and q['activity']==e['expected_activity'] and foot_cue_ok(q,e)

def eval_foot(m,p,label,rows):
 m.eval();out=[]
 for e in rows:
  guard();b,meta=foot_batch(p,e);text,sec=gen(m,p,b);out.append(dict(id=e['id'],task='foot',text=text,seconds=sec,expected_activity=e['expected_activity'],expected_cue=e['expected_cue'],provisional_pass=result_ok(text,e),sampling=meta));(OUT/(label+'.json')).write_text(json.dumps(out,indent=2)+'\n')
 log('back_evaluation_complete',label=label,correct=sum(x['provisional_pass'] for x in out),responses=len(out));return out

def eval_old(m,p,label):
 m.eval();out=[];es=[e for e in json.loads((OLDROOT/'split.json').read_text()) if e['split']=='development_evaluation']
 for e in es:
  guard();b=batch(p,OLDROOT/'input-cache'/(e['id']+'.mp4'),prior_prompt(e,'coach','en'));text,sec=gen(m,p,b);q=parse(text);out.append(dict(id=e['id'],task='coach',lang='en',text=text,seconds=sec,activity_correct=q is not None and q['activity']==ACT[e['activity_state']],standing_nocue=q is not None and q['activity']=='standing' and q['cue'] is None if e['activity_state'] in ['standing_instruction','standing_setup'] else None));(OUT/(label+'-old-development.json')).write_text(json.dumps(out,indent=2)+'\n')
 return out

def swap_controls(m,p,label):
 by={e['id']:e for e in DEV};pairs=[('foot-only-runna-heels-grounded','no-setup-request-foot-only-runna-toe-direction')];out=[]
 for left,right in pairs:
  for origin,shown in [(left,right),(right,left)]:
   guard();e=by[origin];s=by[shown];b,meta=foot_batch(p,e,pixel_override=s);text,sec=gen(m,p,b);out.append(dict(prompt_and_timing_from=origin,pixels_from=shown,text=text,expected_from_pixels=s['expected_cue'],expected_activity_from_pixels=s['expected_activity'],provisional_pass=result_ok(text,s),seconds=sec,synthetic_control=True,sampling=meta));(OUT/(label+'-swapped-pixel-controls.json')).write_text(json.dumps(out,indent=2)+'\n')
 return out

def save_progress(m,o):
 d=OUT/'candidate-progress';d.mkdir(exist_ok=True);save_trainable_weights(m,d/'next-adapters.safetensors');os.replace(d/'next-adapters.safetensors',d/'adapters.safetensors');mx.save_safetensors(str(d/'next-optimizer.safetensors'),dict(tree_flatten(o.state)));os.replace(d/'next-optimizer.safetensors',d/'optimizer_state.safetensors');(d/'checkpoint.json').write_text(json.dumps(dict(global_step=int(o.step.item()),parent_checkpoint=str(CP),parent_adapter_sha256=sha(CP/'adapters.safetensors'),optimizer_restored_from_global_step=152,base=str(BASE),adapter_sha256=sha(d/'adapters.safetensors'),optimizer_state_sha256=sha(d/'optimizer_state.safetensors')),indent=2));return d
try:
 log('started',plan=PLAN,memory_before=memory(),swap_before=swap());assert sha(ROOT/'examples-v1.json')==PLAN['examples_sha256'];assert sha(CP/'adapters.safetensors')=='c3014dbf09423fd548ad939d15bccb85305dd762a609e0c38a60c67d361a05cd';assert len(TRAIN)==14 and len(DEV)==7 and not ({e['family'] for e in TRAIN}&{e['family'] for e in DEV});frozen_inputs={n:sha(ROOT/n) for n in ['plan.json','examples-v1.json','split-v1.json','maximum-training-order-v1.json','source-video-metadata.json']};(OUT/'frozen-input-hashes.json').write_text(json.dumps(frozen_inputs,indent=2));cached=[r for r in json.loads((OLDROOT/'recovery-run-02/candidate-development.json').read_text()) if r['task']=='coach' and r['lang']=='en'];(OUT/'anchor-old-development.json').write_text(json.dumps(cached,indent=2))
 m,p=get_model(CP);o=get_optimizer(m,CP);assert int(o.step.item())==152;o.learning_rate=2e-5;mx.eval(o.state);before=frozen(m);initial=flat(m.trainable_parameters());log('optimizer_restored',exact_moments_restore=True,effective_lr=float(o.learning_rate.item()),global_step=152)
 # Baseline validation recorded now;never used in fitting/checkpoint stopping.
 eval_foot(m,p,'anchor-foot-development',DEV);swap_controls(m,p,'anchor');eval_foot(m,p,'anchor-foot-training',TRAIN)
 bs={};audit=[]
 for e in TRAIN:
  t=foot_target(e);b,meta=foot_batch(p,e,t);assert t['cue'] is None or (any(w in t['cue'].lower() for w in ['feet','foot','stance','heel','toe']) and not any(w in t['cue'].lower() for w in ['knee','back','chest','torso','arm','pressure']));bs[e['id']]=b;audit.append(dict(id=e['id'],target=t,language='en',tokens=b['input_ids'].shape[-1],supervised_tokens=int(mx.sum(b['completion_mask']).item()),sampling=meta))
 (OUT/'training-target-mask-audit.json').write_text(json.dumps(audit,indent=2));log('training_prepared',examples=len(bs),positive9_nocue5=True);m.train();fn=nn.value_and_grad(m,loss);steps=[];mx.reset_peak_memory();stop_reason='exposure_ceiling'
 for entry in ORDER:
  s=step(m,o,bs[entry['id']],fn);s.update(example_id=entry['id'],exposure=entry['exposure']);steps.append(s);(OUT/'training-steps.json').write_text(json.dumps(steps,indent=2))
  if len(steps)==1 or len(steps)%9==0:log('training_progress',additional_updates=len(steps),global_step=s['global_step'],exposure=entry['exposure'],loss=s['loss'])
  if len(steps) in PLAN['training_checks_after_updates']:
   save_progress(m,o);fit=eval_foot(m,p,'check'+str(len(steps))+'-foot-training',TRAIN);old=eval_old(m,p,'check'+str(len(steps)));correct=sum(x['activity_correct'] for x in old);stand=[x for x in old if x['standing_nocue'] is not None];standing_ok=all(x['standing_nocue'] for x in stand);unsupported=any((parse(x['text']) or {}).get('correction') is not None for x in old+fit);passed=sum(x['provisional_pass'] for x in fit);log('learning_check',updates=len(steps),global_step=int(o.step.item()),training_passed=passed,training_total=14,old_activity_correct=correct,old_total=8,old_standing_preserved=standing_ok,unsupported_correction=unsupported)
   if correct<=4 or not standing_ok or unsupported:stop_reason='preservation_regression';break
   if passed==14 and correct>=6:stop_reason='training_acquisition_attained';break
   m.train()
 assert frozen(m)==before and any(not np.array_equal(v,initial[k]) for k,v in flat(m.trainable_parameters()).items());saved=flat(m.trainable_parameters());progress=save_progress(m,o);final=OUT/('candidate-step'+str(int(o.step.item())));progress.rename(final);del m,o,fn,bs;gc.collect();mx.clear_cache();m,p=get_model(final);assert compare(flat(m.trainable_parameters()),saved)['exact'] and frozen(m)==before
 eval_foot(m,p,'candidate-foot-development',DEV);swap_controls(m,p,'candidate');eval_foot(m,p,'candidate-foot-training',TRAIN);eval_old(m,p,'candidate')
 for n,h in frozen_inputs.items():assert sha(ROOT/n)==h
 log('completed',status='succeeded',additional_updates=len(steps),final_global_step=152+len(steps),stop_reason=stop_reason,optimizer_restore_exact=True,adapter_reload_exact=True,base_unchanged=True,anchor_unchanged=sha(CP/'adapters.safetensors')=='c3014dbf09423fd548ad939d15bccb85305dd762a609e0c38a60c67d361a05cd',training_seconds=sum(s['seconds'] for s in steps),peak_mlx_bytes=max(s['peak_mlx_bytes'] for s in steps),total_seconds=time.monotonic()-START,checkpoint=str(final),active_process=False)
except BaseException as e:log('failed',status='failed',error_type=type(e).__name__,error=str(e),traceback=traceback.format_exc(),active_process=False);raise
