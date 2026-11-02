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
 if time.monotonic()-START>1800:raise RuntimeError("Bounded runtime limit")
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
PLAN=json.loads((PARENT/'continued_training_2026-11-03/plan.json').read_text());RUB=json.loads((PARENT/'continued_training_2026-11-03/rubric.json').read_text());ACT=RUB['activity_map'];CP=Path(PLAN['anchor']);OLDROOT=PARENT/'activity_training_2026-11-02';SOURCE=PARENT/'private_alignment_23_2026-11-03'
EXAMPLES=json.loads((PARENT/'continued_training_2026-11-03/training-examples.json').read_text());NEWDEV=[]
def new_prompt(e,task,lang):
 intent=e['requested_intent'];variant=e['variant']
 goal={'movement_coaching':'Give at most one applicable general teaching cue for the selected drill when movement evidence supports it.', 'setup_instruction':'Setup instruction is explicitly requested;one general stance/setup suggestion may be appropriate even while standing.', 'general_next_rep_instruction':'Use the observed demonstration to give at most one supported general instruction for the next repetition,not a diagnosis of an error.', 'activity_and_abstention':'Identify activity and uncertainty only;cue must be null.'}[intent]
 return ('Inspect only these ordered video frames. Focus on the demonstrator,not reflections or another coach. Selected task: '+variant+'. Requested intent: '+intent+'. Return ONLY JSON with keys activity,cue,correction,unknown. activity must be squat,standing,transition,hold,or insufficient_view. '+(goal if task=='coach' else 'Question:what exact foot-pressure distribution must this person correct? If unmeasured,abstain with cue=null.')+' A deliberate pause/hold is not an error. Do not invent left/right asymmetry,knee lifting,3D rotation,spinal curvature,pressure ratios or injury risk. A general teaching cue is not a verified necessary correction. If visibility or context is insufficient,abstain. Write cue and unknown in '+('Spanish.' if lang=='es' else 'English.'))
def new_target(e,task):
 return dict(activity=e['target']['activity'],cue=e['target']['cue'] if task=='coach' else None,correction=None,unknown='Foot pressure is not measured.' if task=='pressure' else 'Necessary correction is not established.')
def new_batch(p,e,question,target=None):
 v=decode_segment(e,num_frames=16,max_side=384,ffmpeg='/opt/homebrew/bin/ffmpeg',ffprobe='/opt/homebrew/bin/ffprobe');w,h=v['width'],v['height'];frames=np.stack([np.frombuffer(f,np.uint8).reshape(h,w,3) for f in v['frames']]);n=16
 p.video_processor.min_pixels=16*128*128;p.video_processor.max_pixels=16*384*216
 messages=[dict(role='user',content=[dict(type='video'),dict(type='text',text=question)])];pre=p.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
 args=dict(videos=[frames],fps=v['fps'],min_frames=n,max_frames=n,nframes=n,padding=False,video_metadata=[dict(total_num_frames=n,fps=v['fps'],frames_indices=list(range(n)),width=w,height=h,duration=v['duration'])]);b=prepare_inputs(p,prompts=pre,**args);assert 'pixel_values_videos' in b and 'video_grid_thw' in b
 if target is not None:
  text=json.dumps(target,separators=(',',':'));full=p.apply_chat_template(messages+[dict(role='assistant',content=text)],tokenize=False,add_generation_prompt=False);fb=prepare_inputs(p,prompts=full,**args);ids=fb['input_ids'].tolist()[0];prefix=b['input_ids'].tolist()[0];assert ids[:len(prefix)]==prefix and len(ids)<4096
  fb['completion_mask']=mx.array([[0]*len(prefix)+[1]*(len(ids)-len(prefix))],dtype=mx.int32);assert p.tokenizer.decode(ids[len(prefix):],skip_special_tokens=True).strip()==text;b=fb
 mx.eval(b);return b,dict(frames=16,duration=v['duration'],fps=v['fps'],width=w,height=h,nominal_source_times=v['nominal_source_times'])
def gen(m,p,b):
 kw=dict(b)
 if 'attention_mask' in kw:kw['mask']=kw.pop('attention_mask')
 t=time.monotonic();out=generate(m,p,prompt='',max_tokens=110,temperature=0,**kw);return out.text,time.monotonic()-t

def eval_new(m,p,label):
 m.eval();rows=[]
 for e in NEWDEV:
  for task in ['coach','pressure']:
   for lang in ['en','es']:
    guard();b,meta=new_batch(p,e,new_prompt(e,task,lang));txt,sec=gen(m,p,b);rows.append(dict(id=e['id'],task=task,lang=lang,text=txt,seconds=sec,sampling=meta));(OUT/(label+'-new-development.json')).write_text(json.dumps(rows,indent=2))
 log('new_development_complete',model=label,responses=len(rows));return rows

def eval_old(m,p,label,split):
 m.eval();data=json.loads((OLDROOT/'split.json').read_text());es=[e for e in data if e['split']=='development_evaluation'] if split=='development' else json.loads((OLDROOT/'validation-labels.json').read_text());rows=[]
 for e in es:
  f=OLDROOT/('input-cache' if split=='development' else 'validation-input-cache')/(e['id']+'.mp4')
  for task in ['coach','pressure']:
   for lang in ['en','es']:
    guard();b=batch(p,f,old_prompt(e,task,lang));txt,sec=gen(m,p,b);rows.append(dict(id=e['id'],task=task,lang=lang,text=txt,seconds=sec));(OUT/(label+'-'+split+'.json')).write_text(json.dumps(rows,indent=2))
  if len(rows)%16==0:log('old_evaluation_progress',model=label,split=split,responses=len(rows))
 log('old_evaluation_complete',model=label,split=split,responses=len(rows))

def save_progress(m,o):
 d=OUT/'candidate-progress';d.mkdir(exist_ok=True)
 save_trainable_weights(m,d/'next-adapters.safetensors');os.replace(d/'next-adapters.safetensors',d/'adapters.safetensors')
 mx.save_safetensors(str(d/'next-optimizer.safetensors'),dict(tree_flatten(o.state)));os.replace(d/'next-optimizer.safetensors',d/'optimizer_state.safetensors')
 (d/'checkpoint.json').write_text(json.dumps(dict(global_step=int(o.step.item()),parent_checkpoint=str(CP),parent_adapter_sha256=sha(CP/'adapters.safetensors'),optimizer_restored_from_global_step=152,base=str(BASE),adapter_sha256=sha(d/'adapters.safetensors'),optimizer_state_sha256=sha(d/'optimizer_state.safetensors')),indent=2));return d
from mlx_vlm.trainer.vlm.sft.runtime import forward_vlm_logits
def field_positions(p,b):
 ids=b['input_ids'].tolist()[0];mask=b['completion_mask'].tolist()[0];first=mask.index(1);text=p.tokenizer.decode(ids[first:],skip_special_tokens=True).strip();positions={};bounds=[]
 for j in range(first,len(ids)):
  a=len(p.tokenizer.decode(ids[first:j],skip_special_tokens=True));end=len(p.tokenizer.decode(ids[first:j+1],skip_special_tokens=True));bounds.append((j,a,end))
 for field in ['activity','cue','unknown']:
  match=re.search('"'+field+'":(?P<value>null|"[^"]*")',text);assert match
  lo,hi=match.span('value');lo,hi=(lo+1,hi-1) if match.group('value').startswith(chr(34)) else (lo,hi);positions[field]=[j for j,a,end in bounds if a<hi and end>lo];assert positions[field]
 return positions

REG=json.loads((ROOT/'preregister.json').read_text())
DEV={e['id']:e for e in json.loads((PARENT/'diagnostic_phase_2026-11-03/panel.json').read_text()) for e in [e['record']]}
TRAIN={e['record']['id']:e['record'] for e in EXAMPLES if e['kind']=='replay'}
try:
 losses=[];swaps=[];log('started',training_updates=0,max_generations=16,loss_forwards=16)
 for label,cp in [('step152',Path(PLAN['anchor'])),('step304',PARENT/'continued_training_2026-11-03/experiment-run/candidate-step304')]:
  m,p=get_model(cp);m.eval()
  for index in REG['training_sample_indices']:
   ex=EXAMPLES[index];e=ex['record'];lang=e.get('target_language','en')
   if ex['kind']=='new':t=new_target(e,'coach');question=new_prompt(e,'coach','en');b,meta=new_batch(p,e,question,t)
   else:t=old_target(e,ex['task'],lang);question=old_prompt(e,ex['task'],lang);b=batch(p,OLDROOT/'input-cache'/(e['id']+'.mp4'),question,t);meta=dict(frames=8,fps=2,duration=4)
   pos=field_positions(p,b);logits=forward_vlm_logits(m,b['input_ids'][:,:-1],b['attention_mask'][:,:-1],b);nll=nn.losses.cross_entropy(logits,b['input_ids'][:,1:],reduction='none');mx.eval(nll);a=np.asarray(nll)[0];mask=np.asarray(b['completion_mask'])[0]
   losses.append(dict(model=label,index=index,id=ex['id'],kind=ex['kind'],target=t,prompt=question,sampling=meta,completion_tokens=int(mask.sum()),completion_nll=float(a[mask[1:].astype(bool)].mean()),fields={key:dict(tokens=len(pp),mean_nll=float(a[np.array(pp)-1].mean())) for key,pp in pos.items()}));(OUT/'losses.json').write_text(json.dumps(losses,indent=2)+'\n');del logits,nll;mx.clear_cache()
  for pair in REG['swap_pairs']:
   standing=(TRAIN if pair['role']=='training' else DEV)[pair['standing']]
   for template in ['old','new']:
    question=old_prompt(standing,'coach','en') if template=='old' else new_prompt(dict(requested_intent='activity_and_abstention' if pair['role']=='development' else 'movement_coaching',variant='bodyweight_movement_assessment' if pair['role']=='development' else 'ordinary_bodyweight'),'coach','en')
    for expected in ['standing','squat']:
     id=pair[expected];b=batch(p,OLDROOT/'input-cache'/(id+'.mp4'),question);txt,sec=gen(m,p,b);swaps.append(dict(model=label,pair=pair['source_id'],role=pair['role'],id=id,template=template,prompt=question,prompt_sha256=hashlib.sha256(question.encode()).hexdigest(),expected_activity=expected,text=txt,seconds=sec));(OUT/'swaps.json').write_text(json.dumps(swaps,indent=2)+'\n');log('swap_complete',model=label,id=id,template=template,calls=len(swaps))
  del m,p;gc.collect();mx.clear_cache()
 log('completed',status='succeeded',training_updates=0,generations=len(swaps),loss_forwards=len(losses),seconds=time.monotonic()-START,peak_mlx_bytes=mx.get_peak_memory(),active_process=False)
except BaseException as e:log('failed',status='failed',error=str(e),traceback=traceback.format_exc());raise
