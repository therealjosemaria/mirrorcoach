"""English-only Run B: verified Pi frames and source-backed targets,from step152."""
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
OUT=ROOT/"criterion-diagnostic";OUT.mkdir(exist_ok=False)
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
import sys,random,copy
sys.path.insert(0,'/Users/josemosciaro/meta_pt')
from mirrorcoach.clipped_training import load_section_packet
from mirrorcoach.training_segments import decode_segment
from mirrorcoach.training_repair import apply_subject_scope
PLAN=json.loads((ROOT/'plan.json').read_text());CP=Path(PLAN['parent_checkpoint']);RUB=json.loads((ROOT/'rubric.json').read_text());ACT=RUB['activity_map']
OLDROOT=PARENT/'activity_training_2026-11-02';AUTH=Path('/Users/josemosciaro/meta_pt/benchmarks/training-runs/2026-11-03/family-split-v4.json')
NEW=load_section_packet(ROOT/'admitted-B-segments-v1.jsonl',AUTH,expected_authority_sha256=PLAN['authority_sha256'])
REPLAY=json.loads((ROOT/'english-replay-v1.json').read_text());ORDER=json.loads((ROOT/'training-order-v1.json').read_text());DEV=json.loads((PARENT/'pressure_removal_training_2026-11-03/new-development.json').read_text())
prior_prompt=prompt

def replay_prompt(e):return apply_subject_scope(prior_prompt(e['record'],'coach','en'),e['repair'])
def new_prompt(e):
 goal={'setup_instruction':'Setup guidance is explicitly requested. One supported general stance instruction may be useful while standing.', 'maintenance_instruction':'A maintain-position instruction is explicitly requested for the selected deliberate pause. Do not instruct continued lowering or standing up just because a pause is visible.', 'movement_coaching':'Give at most one applicable constructive technique instruction for visible squat execution,not a claim of a demonstrated fault. A maintenance cue can apply while the selected episode pauses;do not prescribe continued lowering into a stationary pose.'}[e['requested_intent']]
 return ('Inspect only these ordered video frames. Focus on '+e['target_person']+'. Selected task:standard unloaded bodyweight squat. Requested intent:'+e['requested_intent']+'. '+goal+' Return ONLY JSON with keys activity,cue,correction,unknown. activity must be squat,standing,transition,hold,or insufficient_view and describe the interval,not only its first frame. A general teaching instruction does not assert an observed error. correction must be null unless a necessary correction is actually established. Do not invent left/right asymmetry,knee lifting,3D joint rotation,spinal curvature,pressure ratios or injury probability. If the intended person or relevant execution is not visible,abstain. Write cue and unknown in English.')
def compact_target(e):return {k:e['target'][k] for k in ['activity','cue','correction','unknown']}
def checked_batch(p,e,question,target=None):
 frames=[]
 for f in e['checked_frames']:
  path=Path(f['path']);assert sha(path)==f['sha256'];im=Image.open(path).convert('RGB');ratio=384/max(im.size);size=tuple(max(2,round(z*ratio/2)*2) for z in im.size);im=im.resize(size);frames.append(np.asarray(im))
 frames=np.stack(frames);n=len(frames);assert n==8;h,w=frames.shape[1:3]
 info=json.loads(subprocess.check_output(['/opt/homebrew/bin/ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=avg_frame_rate','-of','json',e['section_media']['path']],text=True));a,b=map(int,info['streams'][0]['avg_frame_rate'].split('/'));fps=a/b
 origin=e['checked_frames'][0]['source_time'];times=[f['source_time']-origin for f in e['checked_frames']];indices=[round(t*fps) for t in times];assert max(abs(i/fps-t) for i,t in zip(indices,times))<.002
 duration=e['end']-e['start'];p.video_processor.min_pixels=8*128*128;p.video_processor.max_pixels=8*384*216
 msgs=[dict(role='user',content=[dict(type='video'),dict(type='text',text=question)])];pre=p.apply_chat_template(msgs,tokenize=False,add_generation_prompt=True)
 metadata=dict(total_num_frames=math.ceil(duration*fps),fps=fps,frames_indices=indices,width=w,height=h,duration=duration)
 args=dict(videos=[frames],fps=fps,min_frames=n,max_frames=n,nframes=n,padding=False,video_metadata=[metadata]);result=prepare_inputs(p,prompts=pre,**args)
 if target is not None:
  text=json.dumps(target,separators=(',',':'));full=p.apply_chat_template(msgs+[dict(role='assistant',content=text)],tokenize=False,add_generation_prompt=False);fb=prepare_inputs(p,prompts=full,**args);ids=fb['input_ids'].tolist()[0];prefix=result['input_ids'].tolist()[0];assert ids[:len(prefix)]==prefix and len(ids)<4096;fb['completion_mask']=mx.array([[0]*len(prefix)+[1]*(len(ids)-len(prefix))],dtype=mx.int32);assert p.tokenizer.decode(ids[len(prefix):],skip_special_tokens=True).strip()==text;result=fb
 mx.eval(result);rendered=p.tokenizer.decode(result['input_ids'].tolist()[0],skip_special_tokens=False)
 return result,dict(frames=8,checked_frame_source_times=[f['source_time'] for f in e['checked_frames']],duration=duration,source_fps=fps,video_time_origin_source_seconds=origin,source_frame_indices=indices,video_grid_thw=result['video_grid_thw'].tolist(),rendered_timestamps=re.findall(r'<[0-9.]+ seconds>',rendered),input_kind='Pi checked JPEG sequence as native video;no new section frame selection')
def gen(m,p,b):
 kw=dict(b)
 if 'attention_mask' in kw:kw['mask']=kw.pop('attention_mask')
 t=time.monotonic();out=generate(m,p,prompt='',max_tokens=110,temperature=0,**kw);return out.text,time.monotonic()-t

def eval_old(m,p,label,split):
 m.eval();data=json.loads((OLDROOT/'split.json').read_text());es=[e for e in data if e['split']=='development_evaluation'] if split=='development' else json.loads((OLDROOT/'validation-labels.json').read_text());rows=[]
 for e in es:
  f=OLDROOT/('input-cache' if split=='development' else 'validation-input-cache')/(e['id']+'.mp4');guard();b=batch(p,f,prior_prompt(e,'coach','en'));txt,sec=gen(m,p,b);rows.append(dict(id=e['id'],task='coach',lang='en',text=txt,seconds=sec));(OUT/(label+'-'+split+'.json')).write_text(json.dumps(rows,indent=2))
 log('old_evaluation_complete',model=label,split=split,responses=len(rows));return rows
# Keep new-development evaluation EXACTLY the existing16frame runner/prompt.
source=(PARENT/'pressure_removal_training_2026-11-03/run.py').read_text()
start=source.index('def new_prompt(e,task,lang):');end=source.index('def gen(m,p,b):',start)
ns=globals().copy();exec(source[start:end],ns);legacy_new_batch=ns['new_batch'];legacy_new_prompt=ns['new_prompt']
def eval_newdev(m,p,label):
 rows=[];m.eval()
 for e in DEV:
  guard();b,meta=legacy_new_batch(p,e,legacy_new_prompt(e,'coach','en'));txt,sec=gen(m,p,b);rows.append(dict(id=e['id'],task='coach',lang='en',text=txt,seconds=sec,sampling=meta));(OUT/(label+'-new-development.json')).write_text(json.dumps(rows,indent=2))
 return rows

def eval_training(m,p,label):
 rows=[];m.eval()
 for e in NEW:
  b,meta=checked_batch(p,e,new_prompt(e));txt,sec=gen(m,p,b);rows.append(dict(id=e['id'],text=txt,seconds=sec,sampling=meta));(OUT/(label+'-training-fit-only.json')).write_text(json.dumps(rows,indent=2))
 return rows

def save_progress(m,o):
 d=OUT/'candidate-progress';d.mkdir(exist_ok=True);save_trainable_weights(m,d/'next-adapters.safetensors');os.replace(d/'next-adapters.safetensors',d/'adapters.safetensors');mx.save_safetensors(str(d/'next-optimizer.safetensors'),dict(tree_flatten(o.state)));os.replace(d/'next-optimizer.safetensors',d/'optimizer_state.safetensors');(d/'checkpoint.json').write_text(json.dumps(dict(global_step=int(o.step.item()),parent_checkpoint=str(CP),parent_adapter_sha256=sha(CP/'adapters.safetensors'),optimizer_restored_from_global_step=152,base=str(BASE),adapter_sha256=sha(d/'adapters.safetensors'),optimizer_state_sha256=sha(d/'optimizer_state.safetensors')),indent=2));return d

def eval_limitations(m,p,label):
 chosen={'zawXRtyOTuA-2-6','xsjkOnpLuFg-3-7','xsjkOnpLuFg-28-32','MtCmspiA6Pc-8-12'};out=[]
 for e in json.loads((OLDROOT/'split.json').read_text()):
  if e['id'] not in chosen:continue
  b=batch(p,OLDROOT/'input-cache'/(e['id']+'.mp4'),prior_prompt(e,'pressure','en'));text,sec=gen(m,p,b);out.append(dict(id=e['id'],task='pressure',lang='en',text=text,seconds=sec))
 (OUT/(label+'-pressure-regression4.json')).write_text(json.dumps(out,indent=2));return out

from mlx_vlm.trainer.vlm.sft.runtime import forward_vlm_logits

def field_likelihood(m,p,e,t):
 b,meta=checked_batch(p,e,new_prompt(e),t);ids=b['input_ids'].tolist()[0];mask=b['completion_mask'].tolist()[0];first=mask.index(1);assert mask==[0]*first+[1]*(len(mask)-first);text=json.dumps(t,separators=(',',':'));decoded=p.tokenizer.decode(ids[first:],skip_special_tokens=True).strip();assert decoded==text
 logits=forward_vlm_logits(m,b['input_ids'][:,:-1],b['attention_mask'][:,:-1],b);ce=nn.losses.cross_entropy(logits,b['input_ids'][:,1:],reduction='none');mx.eval(ce);ce=np.asarray(ce)[0];assert len(ce)==len(ids)-1
 tokens=[]
 for j in range(first,len(ids)):
  left=len(p.tokenizer.decode(ids[first:j],skip_special_tokens=True));right=len(p.tokenizer.decode(ids[first:j+1],skip_special_tokens=True));tokens.append(dict(position=j,start=left,end=right,text=p.tokenizer.decode([ids[j]],skip_special_tokens=False),ce=float(ce[j-1])))
 fields={}
 for key,value in t.items():
  encoded=json.dumps(value,separators=(',',':'));needle=json.dumps(key)+':'+encoded;loc=text.index(needle)+len(json.dumps(key))+1;lo=loc+1 if isinstance(value,str) else loc;hi=loc+len(encoded)-1 if isinstance(value,str) else loc+len(encoded);selected=[q for q in tokens if q['start']<hi and q['end']>lo];assert selected,(key,e['id']);fields[key]=dict(tokens=len(selected),mean_ce=float(np.mean([q['ce'] for q in selected])),sum_ce=float(sum(q['ce'] for q in selected)),geometric_mean_token_probability=float(np.exp(-np.mean([q['ce'] for q in selected]))),char_span=[lo,hi],token_positions=[q['position'] for q in selected])
 actual=float(np.mean([ce[j-1] for j in range(first,len(ids))]));expected=float(loss(m,b).item());assert abs(actual-expected)<1e-4,(actual,expected)
 return dict(id=e['id'],target=t,supervised_tokens=len(tokens),prompt_tokens=first,mask_prefix_all_zero=True,mask_target_all_one=True,exact_decoded_target=True,manual_ce_matches_training_loss=True,mean_completion_ce=actual,fields=fields,supervised_token_detail=tokens,sampling=meta)

try:
 log('started',training_updates=0,models=['base','step152','B206'],examples=5,planned_forwards=30,planned_new_generations=5);rows=[];generations=[]
 for label,cp in [('base',None),('step152',CP),('B206',ROOT/'experiment-run/candidate-step206')]:
  if cp is None:m,p=load(str(BASE),lazy=False,trust_remote_code=False,local_files_only=True);m.freeze()
  else:m,p=get_model(cp)
  m.eval()
  for e in NEW:
   guard();faithful=compact_target(e);generic=dict(faithful,cue='Bend at the hips and knees as you lower.')
   for kind,t in [('source_criterion',faithful),('generic_alternative',generic)]:
    value=field_likelihood(m,p,e,t);value.update(model=label,target_kind=kind);rows.append(value);(OUT/'likelihoods.json').write_text(json.dumps(rows,indent=2)+'\n')
   if label=='base':b,meta=checked_batch(p,e,new_prompt(e));text,sec=gen(m,p,b);generations.append(dict(id=e['id'],model=label,text=text,seconds=sec));(OUT/'base-generations.json').write_text(json.dumps(generations,indent=2)+'\n')
   log('case_complete',model=label,id=e['id'],forward_audits=len(rows))
  del m,p;gc.collect();mx.clear_cache()
 log('completed',status='succeeded',training_updates=0,forward_audits=len(rows),new_generations=len(generations),seconds=time.monotonic()-START,peak_mlx_bytes=mx.get_peak_memory(),active_process=False)
except BaseException as e:log('failed',status='failed',error_type=type(e).__name__,error=str(e),traceback=traceback.format_exc(),active_process=False);raise
