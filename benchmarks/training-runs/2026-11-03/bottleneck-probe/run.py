"""Bounded checkpoint continuation and8frame native-video training benchmark."""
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
 # No arbitraryelapsedtime stop;retain actualresourcechecks.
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

old_prompt=prompt
old_target=target
import sys,os,shutil
sys.path.insert(0,'/Users/josemosciaro/meta_pt')
from mirrorcoach.training_segments import load_training_segments,decode_segment

PANEL=json.loads((ROOT/'panel.json').read_text());BANK=json.loads((ROOT/'cue-inventory.json').read_text());REG=json.loads((ROOT/'preregister.json').read_text())
def text_batch(p,question):
 pre=p.apply_chat_template([dict(role='user',content=[dict(type='text',text=question)])],tokenize=False,add_generation_prompt=True);b=prepare_inputs(p,prompts=pre,padding=False);mx.eval(b);return b

def ask(m,p,question,path=None,max_tokens=150):
 guard();b=batch(p,Path(path),question) if path else text_batch(p,question);kw=dict(b)
 if 'attention_mask' in kw:kw['mask']=kw.pop('attention_mask')
 beg=time.monotonic();result=generate(m,p,prompt='',max_tokens=max_tokens,temperature=0,**kw);return result.text,time.monotonic()-beg

def selection_prompt(e,order,oracle=False):
 options=BANK if order=='canonical' else list(reversed(BANK));small=[{k:x[k] for k in ['id','meaning','phase','context']} for x in options]
 subject=e['record'].get('target_person','Focus on the foreground demonstrator,not a reflection or background person.')
 question=('Select one ID from the source-backed positive teaching inventory. '+subject+' Selected intent: '+e['selected_intent']+'. A constructive instruction can help a normal demonstration;do not invent an observed defect. Select according to visible phase and the stated intent. Return ONLY JSON {"cue_id":"C0", "evidence_frames":[], "reason":"brief visible evidence"};C0 is just the schema example,not the answer. Frame IDs0–7 refer to ordered input frames;encoder groups pairs,so be modest about exact citation. Inventory: '+json.dumps(small,separators=(',',':')))
 if oracle:question+=' This privileged neutral reference observation substitutes for video for diagnosis only: '+e['neutral_reference_observation']
 return question

try:
 out=[];log('started',training_updates=0,max_new_calls=72)
 for label,cp in [('step152',PARENT/'activity_training_2026-11-02/recovery-run-02/activity-sourcegrounded-step152'),('Astep255',PARENT/'pressure_removal_training_2026-11-03/experiment-run/candidate-step255')]:
  m,p=get_model(cp);m.eval()
  for e in PANEL:
   subject=e['record'].get('target_person','Focus on the foreground demonstrator,not a reflection or background person.')
   question=('Report only neutral visible primitives,not exercise advice or correctness. '+subject+' Use all eight ordered frames;IDs0–7 are their order,with temporal pairs fused by the encoder. feet_stationary means similar visible foot locations,not force or pressure. knees_change and hip_height_change mean visible changes over this interval,not a particular named exercise. trunk_change is visible inclination change,not spinal curvature. Use true,false,or null if not established. Return ONLY JSON with keys person,feet_stationary,knees_change,hip_height_change,trunk_change,end_visible,evidence_frames. person is a short clothing/position description;end_visible says whether target is visible in the last frames;evidence_frames lists a few support indices.')
   text,sec=ask(m,p,question,e['cache'],180);out.append(dict(stage='perception',model=label,id=e['id'],text=text,seconds=sec));(OUT/'outputs.json').write_text(json.dumps(out,indent=2)+'\n')
   orders=['canonical','reverse'] if e['id'] in REG['rotated_cases'] else ['canonical']
   for order in orders:
    for mode in ['video','oracle_observation']:
     question=selection_prompt(e,order,mode=='oracle_observation');text,sec=ask(m,p,question,e['cache'] if mode=='video' else None,130);out.append(dict(stage='selection',model=label,id=e['id'],order=order,mode=mode,text=text,seconds=sec,prompt_sha256=hashlib.sha256(question.encode()).hexdigest()));(OUT/'outputs.json').write_text(json.dumps(out,indent=2)+'\n')
   log('case_complete',model=label,id=e['id'],calls=len(out))
  for cue in BANK[1:]:
   spec={k:cue[k] for k in ['id','meaning','body_parts','action','side','degree']};question=('Language rendering diagnostic only,no image or action selection. Render this fixed approved cue meaning as one brief constructive general instruction in English and Spanish. Preserve body parts,side,action,phase and degree;do not add left/right,more,or an observed error. Return ONLY JSON {"en":"...","es":"..."}. Fixed meaning andslots: '+json.dumps(spec,separators=(',',':')))
   text,sec=ask(m,p,question,None,150);out.append(dict(stage='rendering',model=label,cue_id=cue['id'],text=text,seconds=sec));(OUT/'outputs.json').write_text(json.dumps(out,indent=2)+'\n')
  del m,p;gc.collect();mx.clear_cache()
 assert len(out)==72
 log('completed',status='succeeded',training_updates=0,new_calls=len(out),seconds=time.monotonic()-START,peak_mlx_bytes=mx.get_peak_memory(),active_process=False)
except BaseException as e:log('failed',status='failed',error=str(e),traceback=traceback.format_exc());raise
