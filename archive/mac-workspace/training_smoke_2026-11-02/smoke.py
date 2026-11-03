"""Bounded genuine adapter-training smoke test; not coaching-quality validation."""
import os
os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",HF_DATASETS_OFFLINE="1",TOKENIZERS_PARALLELISM="false",PYTHONDONTWRITEBYTECODE="1")
import gc,hashlib,json,math,re,resource,statistics,subprocess,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.environ["HF_HOME"]=str(ROOT/"offline-hf-cache")
os.environ["MPLCONFIGDIR"]=str(ROOT/"mpl-cache")
BASE=ROOT/"base/qwen3-vl-2b-4bit"
OUT=ROOT/"adapter-run-03";OUT.mkdir(exist_ok=False)
START=time.monotonic()
STATE={"purpose":"real_weight_update_mechanics_not_trained_coach","native_video":False,"completed_steps":0,"status":"starting","steps":[]}

def write():
 (OUT/"status.json").write_text(json.dumps(STATE,indent=2,allow_nan=False)+"\n")
def log(stage,**data):
 STATE["stage"]=stage;STATE.update(data);write();print(json.dumps({"stage":stage,**data}),flush=True)
def pressure():
 p=subprocess.run(["memory_pressure","-Q"],capture_output=True,text=True,timeout=8)
 match=re.search(r"free percentage:\\s*(\\d+)%",p.stdout)
 # Pattern kept explicit to avoid interpreting an unavailable reading as free RAM.
 if match is None:match=re.search(r"free percentage:\s*(\d+)%",p.stdout)
 return int(match.group(1)) if match else None
def guard():
 if time.monotonic()-START>3000:raise RuntimeError("50minute process limit reached")
 value=pressure()
 if value is not None and value<20:raise RuntimeError("Stop:system memory free percentage below20")
 return value
def filehash(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(8*1024*1024),b""):h.update(b)
 return h.hexdigest()

try:
 guard()
 import numpy as np
 import mlx.core as mx
 import mlx.nn as nn
 import mlx.optimizers as optim
 from mlx.utils import tree_flatten
 from mlx_vlm.utils import load,prepare_inputs
 from mlx_vlm.trainer import prepare_model_for_training
 from mlx_vlm.trainer.vlm.sft.runtime import vlm_sft_loss
 from mlx_vlm.trainer.common.utils import save_trainable_weights
 mx.set_memory_limit(6*1024**3)
 mx.set_cache_limit(256*1024**2)
 mx.random.seed(42)
 log("loading_local_base",memory_limit_bytes=6*1024**3,memory_free_percent=pressure())
 began=time.monotonic();model,processor=load(str(BASE),lazy=False,trust_remote_code=False,local_files_only=True)
 log("base_loaded",load_seconds=time.monotonic()-began)
 # Bound actual native-video patching. These are compute limits,not exercise targets.
 vp=processor.video_processor
 vp.min_pixels=32*32;vp.max_pixels=224*224
 targets=[f"language_model.model.layers.{i}.self_attn.{name}" for i in range(24,28) for name in ["q_proj","v_proj"]]
 prepare_model_for_training(model,train_type="lora",lora_rank=8,lora_alpha=16,lora_dropout=0,target_modules=targets,verbose=False)
 trainable=dict(tree_flatten(model.trainable_parameters()))
 assert trainable and all(k.startswith("language_model.") and "lora" in k.lower() for k in trainable)
 assert not list(tree_flatten(model.vision_tower.trainable_parameters()))
 initial={k:np.array(v) for k,v in trainable.items()}
 log("adapters_attached",rank=8,target_modules=targets,trainable_parameters=sum(v.size for v in trainable.values()),vision_frozen=True)
 def frozen_hash(m):
  train_names={k for k,v in tree_flatten(m.trainable_parameters())};h=hashlib.sha256()
  for name,value in tree_flatten(m.parameters()):
   if name in train_names:continue
   a=np.asarray(value.view(mx.uint16) if value.dtype==mx.bfloat16 else value)
   h.update(name.encode());h.update(str((value.shape,str(value.dtype))).encode());h.update(memoryview(np.ascontiguousarray(a)).cast("B"))
  return h.hexdigest()
 before_frozen=frozen_hash(model)
 manifest=json.loads((ROOT/"data/provenance.json").read_text())
 batches=[];batchmeta=[]
 for ex in manifest["examples"]:
  path=ROOT/"data"/(ex["id"]+"-4frames.mp4")
  probe=json.loads(subprocess.check_output(["/opt/homebrew/bin/ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height,nb_frames","-of","json",str(path)],text=True))["streams"][0]
  w,h=probe["width"],probe["height"]
  raw=subprocess.check_output(["/opt/homebrew/bin/ffmpeg","-v","error","-i",str(path),"-f","rawvideo","-pix_fmt","rgb24","-"])
  frames=np.frombuffer(raw,dtype=np.uint8).reshape(-1,h,w,3)
  assert len(frames)==4
  messages=[{"role":"user","content":[{"type":"video"},{"type":"text","text":"Describe only the visible movement in one short sentence. Do not diagnose form or pressure."}]}]
  prefix=processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
  full=processor.apply_chat_template(messages+[{"role":"assistant","content":ex["target"]}],tokenize=False,add_generation_prompt=False)
  kwargs=dict(videos=[frames],fps=2,min_frames=4,max_frames=4,nframes=4,padding=False,
   video_metadata=[{"total_num_frames":4,"fps":2.0,"frames_indices":[0,1,2,3],"width":w,"height":h,"duration":2.0}])
  b=prepare_inputs(processor,prompts=full,**kwargs)
  pre=prepare_inputs(processor,prompts=prefix,**kwargs)
  assert "pixel_values_videos" in b and "video_grid_thw" in b,"Nativevideo fields absent;no silent image fallback"
  assert "pixel_values" not in b or b["pixel_values"] is None
  fullids=b["input_ids"].tolist()[0];preids=pre["input_ids"].tolist()[0]
  assert fullids[:len(preids)]==preids,"Completion prefix mismatch"
  assert len(fullids)<=2048
  assert int(mx.sum(b["input_ids"]==model.config.video_token_index).item())>0
  b["completion_mask"]=mx.array([[0]*len(preids)+[1]*(len(fullids)-len(preids))],dtype=mx.int32)
  mx.eval(b)
  batches.append(b);batchmeta.append({"id":ex["id"],"frames":4,"decoded_shape":list(frames.shape),
   "tokens":len(fullids),"supervised_tokens":len(fullids)-len(preids),"native_video_grid_thw":b["video_grid_thw"].tolist(),
   "keys":list(b),"target":ex["target"]})
 log("native_video_batches_ready",native_video=True,batches=batchmeta)
 def lossfn(m,b):return vlm_sft_loss(m,b,train_on_completions=True,assistant_id=None)[0]
 model.eval()
 untuned=[]
 for b in batches:
  l=lossfn(model,b);mx.eval(l);untuned.append(float(l.item()))
 assert all(math.isfinite(x) for x in untuned)
 log("untuned_loss_recorded",untuned_losses=untuned)
 model.train();optimizer=optim.Adam(learning_rate=1e-4)
 grad_fn=nn.value_and_grad(model,lossfn)
 mx.reset_peak_memory()
 for i in range(20):
  free=guard();b=batches[i%len(batches)];began=time.perf_counter()
  loss,grads=grad_fn(model,b);mx.eval(loss,grads)
  gl=[v for k,v in tree_flatten(grads)]
  norm=mx.sqrt(sum(mx.sum(g.astype(mx.float32)**2) for g in gl))
  mx.eval(norm);value=float(loss.item());gn=float(norm.item())
  assert math.isfinite(value) and math.isfinite(gn) and gn>0,"Nonfinite/zero loss or adapter gradient"
  optimizer.update(model,grads);mx.eval(model.trainable_parameters(),optimizer.state)
  elapsed=time.perf_counter()-began
  changed=any(not np.array_equal(np.asarray(v),initial[k]) for k,v in tree_flatten(model.trainable_parameters()))
  assert changed,"Optimizer produced no adapter weight change"
  row={"step":i+1,"example":batchmeta[i%2]["id"],"frames":4,"tokens":batchmeta[i%2]["tokens"],
   "loss":value,"gradient_l2":gn,"seconds":elapsed,"adapter_changed":changed,
   "peak_mlx_bytes":mx.get_peak_memory(),"active_mlx_bytes":mx.get_active_memory(),"memory_free_percent_before":free}
  STATE["steps"].append(row);STATE["completed_steps"]=i+1
  log("optimizer_update_completed",last_step=row)
  mx.clear_cache()
 after_frozen=frozen_hash(model);assert before_frozen==after_frozen,"Frozen base changed in memory"
 model.eval();trained=[]
 for b in batches:
  l=lossfn(model,b);mx.eval(l);trained.append(float(l.item()))
 save_trainable_weights(model,OUT/"adapters.safetensors")
 mx.save_safetensors(str(OUT/"optimizer_state.safetensors"),dict(tree_flatten(optimizer.state)))
 adapter_before_reload={k:np.array(v) for k,v in tree_flatten(model.trainable_parameters())}
 checkpoint={"completed_steps":len(STATE["steps"]),"optimizer":"Adam","learning_rate":1e-4,
  "rank":8,"targets":targets,"seed":42,"batch_size":1,"gradient_accumulation":1,
  "base_path":str(BASE),"native_video":True,"base_frozen_hash":before_frozen,
  "adapters_sha256":filehash(OUT/"adapters.safetensors"),"optimizer_state_sha256":filehash(OUT/"optimizer_state.safetensors")}
 (OUT/"checkpoint.json").write_text(json.dumps(checkpoint,indent=2)+"\n")
 log("adapter_and_optimizer_saved",trained_losses=trained,frozen_base_in_memory_unchanged=True)
 del grad_fn,grads,trainable,model,optimizer
 gc.collect();mx.clear_cache()
 guard();fresh,fresh_processor=load(str(BASE),lazy=False,trust_remote_code=False,local_files_only=True)
 prepare_model_for_training(fresh,checkpoint_path=OUT,verbose=False)
 fresh.eval()
 for k,v in tree_flatten(fresh.trainable_parameters()):assert np.array_equal(np.asarray(v),adapter_before_reload[k])
 reloaded=[]
 for b in batches:
  l=lossfn(fresh,b);mx.eval(l);reloaded.append(float(l.item()))
 assert np.allclose(trained,reloaded,rtol=1e-5,atol=1e-5),(trained,reloaded)
 assert frozen_hash(fresh)==before_frozen
 disk=json.loads((ROOT/"restore-manifest.json").read_text())
 for f in disk["files"]:assert filehash(BASE/f["relative"])==f["sha256"]
 warm=[s["seconds"] for s in STATE["steps"][2:]]
 STATE.update(status="succeeded",trained_losses=trained,reloaded_losses=reloaded,adapter_reload_exact=True,
  frozen_base_files_and_memory_unchanged=True,warm_median_seconds_per_microstep=statistics.median(warm),
  warm_mean_seconds_per_microstep=statistics.mean(warm),max_mlx_bytes=max(s["peak_mlx_bytes"] for s in STATE["steps"]),
  process_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
  final_memory_free_percent=pressure(),elapsed_seconds=time.monotonic()-START,
  interpretation="Actual native-video adapter updates proved;two-example mechanics smoke test,not coaching quality or100video training")
 log("smoke_test_succeeded")
except BaseException as e:
 STATE.update(status="failed",error_type=type(e).__name__,error=str(e),traceback=traceback.format_exc(),elapsed_seconds=time.monotonic()-START)
 write();print(json.dumps({"status":"failed","stage":STATE.get("stage"),"error":str(e)}),flush=True)
 raise
