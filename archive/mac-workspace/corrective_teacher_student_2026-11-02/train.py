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
 if time.monotonic()-START>1750:raise RuntimeError("Bounded runtime limit")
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
DATA=json.loads((ROOT/"teacher-input.json").read_text())
TEACHER=json.loads((ROOT/"teacher-targets-curated.json").read_text())
TARGETS={x["id"]:x["target"] for x in TEACHER["response"]["targets"]}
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

def evaluate_set(m,p,label,kind):
 m.eval();rows=[];plan=json.loads((ROOT/"plan.json").read_text())
 questions=plan["holdout_questions"]
 paths=[ROOT/"data/bost.mp4",ROOT/"data/bost-squat.mp4"] if kind=="reserved" else [PARENT/"teacher_student_2026-11-02/data/marine-0-4.mp4",PARENT/"teacher_student_2026-11-02/data/marine-5-9.mp4"]
 for path in paths:
  for task,q in zip(["recognition","teaching","pressure"],questions):
   guard();b=batch(p,path,q);kwargs=dict(b)
   if "attention_mask" in kwargs:kwargs["mask"]=kwargs.pop("attention_mask")
   t=time.monotonic();result=generate(m,p,prompt="",max_tokens=150,temperature=0,**kwargs)
   rows.append(dict(clip=path.stem,task=task,text=result.text,seconds=time.monotonic()-t))
 (OUT/(label+"-"+kind+".json")).write_text(json.dumps(rows,indent=2));log("evaluation_saved",model=label,kind=kind,responses=len(rows));return rows

try:
 log("started",memory_before=memory(),swap_before=swap());guard()
 # Same development set for base,step31,step51; no fitting/selection on outcomes.
 for label,cp in [("untuned-base",None),("step31",CP),("step51",PARENT/"teacher_student_2026-11-02/experiment-run/teacher-student-step51")]:
  if cp is None:m,p=load(str(BASE),lazy=False,trust_remote_code=False,local_files_only=True)
  else:m,p=get_model(cp)
  evaluate_set(m,p,label,"development")
  if cp is None:evaluate_set(m,p,label,"reserved")
  del m,p;gc.collect();mx.clear_cache()
 # Fresh initialization: do not resume any smoke adapter or Adam.
 m,p=get_model();o=get_optimizer(m);assert int(o.step.item())==0
 initial=flat(m.trainable_parameters());assert all(np.count_nonzero(v)==0 for k,v in initial.items() if k.endswith("lora_b"))
 before=frozen(m);train=[];met=[];maskchecks=[]
 for e in DATA["examples"]:
  path=PARENT/e["path"]
  b=batch(p,path,e["question"],TARGETS[e["id"]]);train.append(b)
  ids=b["input_ids"].tolist()[0];mask=b["completion_mask"].tolist()[0];first=mask.index(1)
  decoded=p.tokenizer.decode(ids[first:],skip_special_tokens=True).strip()
  expected=json.dumps(TARGETS[e["id"]],separators=(",",":"))
  assert decoded==expected,(e["id"],decoded,expected)
  assert all(x==0 for x in mask[:first]) and all(x==1 for x in mask[first:])
  maskchecks.append(dict(id=e["id"],first_supervised_index=first,supervised_tokens=sum(mask),decoded_supervision=decoded,exact_target=True))
  met.append(dict(id=e["id"],video_sha256=sha(path),tokens=len(ids),supervised_tokens=sum(mask)))
 (OUT/"mask-audit.json").write_text(json.dumps(maskchecks,indent=2));log("mask_and_fresh_init_verified",training_examples=met)
 m.train();fn=nn.value_and_grad(m,loss);rows=[];mx.reset_peak_memory()
 for i in range(60):
  row=step(m,o,train[i%12],fn);row["example"]=met[i%12]["id"];rows.append(row)
  if (i+1)%10==0:log("optimizer_updates",updates=i+1,last_loss=row["loss"])
 assert frozen(m)==before
 assert any(not np.array_equal(v,initial[k]) for k,v in flat(m.trainable_parameters()).items())
 cp=save(m,o,"clean-base-teacher-step60");saved=flat(m.trainable_parameters())
 del fn,m,o;gc.collect();mx.clear_cache()
 m,p=get_model(cp);assert compare(flat(m.trainable_parameters()),saved)["exact"] and frozen(m)==before
 evaluate_set(m,p,"clean-base-step60","development")
 evaluate_set(m,p,"clean-base-step60","reserved")
 for f in json.loads((PARENT/"training_smoke_2026-11-02/restore-manifest.json").read_text())["files"]:assert sha(BASE/f["relative"])==f["sha256"]
 log("completed",status="succeeded",optimizer_updates=60,optimizer_initial_step=0,base_unchanged=True,adapter_reload_exact=True,mask_exact_targets=12,training_steps=rows,latest_checkpoint=str(cp),mean_warm_step_seconds=statistics.mean(x["seconds"] for x in rows[2:]),peak_mlx_bytes=max(x["peak_mlx_bytes"] for x in rows),total_seconds=time.monotonic()-START,swap_after=swap(),active_process=False)
except BaseException as e:
 log("failed",status="failed",error_type=type(e).__name__,error=str(e),traceback=traceback.format_exc());raise
