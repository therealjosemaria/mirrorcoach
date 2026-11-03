"""Two sequential matched torso-view arms. No heldout checkpoint selection."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',PYTHONDONTWRITEBYTECODE='1')
import ast,gc,hashlib,json,math,random,re,subprocess,time,traceback
from pathlib import Path
import numpy as np
from PIL import Image
import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten
from mlx_vlm.utils import load,prepare_inputs
from mlx_vlm.trainer import prepare_model_for_training
from mlx_vlm.trainer.common.utils import save_trainable_weights
from mlx_vlm.trainer.vlm.sft.runtime import vlm_sft_loss
from mlx_vlm import generate
ROOT=Path(__file__).resolve().parent;W=ROOT.parent;PARENT=W
BASE=W/'training_smoke_2026-11-02/base/qwen3-vl-2b-4bit'
CP=W/'activity_training_2026-11-02/recovery-run-02/activity-sourcegrounded-step152'
A=Path('/Users/josemosciaro/Documents/Codex/2026-11-02/task/acquisition-100/back-dual-view-pilot-v1-delivery')
OUT=ROOT/'experiment-run';OUT.mkdir(exist_ok=False);START=time.monotonic();S={'events':[],'status':'running'}
mx.set_memory_limit(6*1024**3);mx.set_cache_limit(256*1024**2)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def log(event,**kw):
 S.update(kw);S['event']=event;S['events'].append(dict(event=event,elapsed=time.monotonic()-START,**kw));(OUT/'status.json').write_text(json.dumps(S,indent=2,allow_nan=False)+'\n');print(json.dumps(dict(event=event,**kw)),flush=True)
# Reuse already-tested mechanics only; never execute the old runner's top level.
names={'memory','swap','guard','flat','compare','frozen','get_model','get_optimizer','batch','context','prompt','parse','gen','loss','step'}
tree=ast.parse((W/'back_posture_training_2026-11-03/run.py').read_text());fns=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in names]
exec(compile(ast.Module(body=fns,type_ignores=[]),'reused-tested-mechanics','exec'))
PACKET=json.loads((A/'packet.json').read_text());assert sha(A/'packet.json')=='52f921e03b8b38a90efd04c1de39e089d83738d6dc5237fd179fca411108b619'
FIT=[u for u in PACKET['units'] if u['pilot_role']=='fit'];DEV=[u for u in PACKET['units'] if u['pilot_role']=='development_validation'];assert len(FIT)==len(DEV)==6
assert not ({u['family']for u in FIT}&{u['family']for u in DEV});OLD=W/'activity_training_2026-11-02';ACT=json.loads((OLD/'rubric.json').read_text())['activity_map'];OLDROWS=[e for e in json.loads((OLD/'split.json').read_text()) if e['split']=='development_evaluation'];PRESERVE=json.loads((ROOT/'old-retention-panel.json').read_text());KEEP={r['id']for r in PRESERVE if r['preserve_correct_case']};assert len(KEEP)==6
ORDER=[]
for epoch in range(8):
 row=list(range(6));random.Random(42+epoch).shuffle(row);ORDER.extend(row)
(OUT/'training-order.json').write_text(json.dumps([FIT[i]['unit_id']for i in ORDER],indent=2)+'\n')
ANCHOR={n:sha(CP/n)for n in ['adapters.safetensors','optimizer_state.safetensors']};assert ANCHOR['adapters.safetensors']=='c3014dbf09423fd548ad939d15bccb85305dd762a609e0c38a60c67d361a05cd';assert ANCHOR['optimizer_state.safetensors']=='1affe19a413637349e02e96ac2394430357c1fa2ab00ed92a2fa3bbac056a56a'

def question(u):
 person=u['observation'].get('intended_person') or 'the visible foreground person, if any'
 intent=('An affirmative chest/back setup instruction is explicitly requested,including during standing.' if u['unit_id']=='back-only-washington-stance-chest' else 'For visible squat movement or a held squat,one affirmative torso-maintenance instruction may apply. For ordinary standing conversation or unavailable torso,cue must be null.')
 return ('Inspect two synchronized views of the same source times. View1 gives context;view2 may duplicate it or show the torso closer. Focus on '+person+'. Selected exercise:standard unloaded bodyweight squat. '+intent+' Give at most one short English back/chest/torso instruction. Do not give knee,foot,arm or depth cues. Normal forward torso inclination is not automatically wrong. Do not infer exact spinal curvature,bracing,pain or injury risk. Maintenance instruction is not proof of an observed error. If shoulders and pelvis are unavailable,do not assess full torso posture. Return ONLY JSON with activity,cue,correction,unknown. activity must be squat,standing,transition,hold,or insufficient_view. correction must be null;these examples do not establish a necessary correction.')

def expected(u):
 a={'squat_transition':'squat','squat':'squat','squat_hold':'hold','standing_setup':'standing','standing_conversation':'standing','unknown':'insufficient_view'}[u['target']['activity']]
 return dict(activity=a,cue=u['target']['cue'],correction=None,unknown=('The full torso is not visible.' if u['unit_id'] in {'washington-no-actor-intro','scott-incomplete-pelvis-outro'} else 'Necessary correction is not established.'))

def paired_batch(p,u,arm,target=None,pixels=None):
 shown=pixels or u;streams=shown['control_streams' if arm=='control'else'treatment_streams']; arrays=[];metas=[]
 origin=shown['source_pts_seconds'][0]
 for s in streams:
  frames=[]
  for f in s['frames']:
   path=ROOT/'frames'/f['path'];assert sha(path)==f['sha256'];im=Image.open(path).convert('RGB');assert im.size==(384,192);frames.append(np.asarray(im))
  arrays.append(np.stack(frames));ticks=[round((f['source_pts_seconds']-origin)*1e6)for f in s['frames']]
  # Explicit microsecond timebase, NOT a claim that source footage has 1MHz FPS.
  # Installed processor uses indices/fps only to render time text for sampled frames.
  metas.append(dict(total_num_frames=ticks[-1]+1,fps=1e6,frames_indices=ticks,width=384,height=192,duration=(ticks[-1]+1)/1e6))
 p.video_processor.min_pixels=4*128*128;p.video_processor.max_pixels=4*384*192
 messages=[dict(role='user',content=[dict(type='video'),dict(type='video'),dict(type='text',text=question(u))])]
 prefix=p.apply_chat_template(messages,tokenize=False,add_generation_prompt=True);args=dict(videos=arrays,fps=1e6,min_frames=4,max_frames=4,nframes=4,padding=False,video_metadata=metas)
 b=prepare_inputs(p,prompts=prefix,**args);n=b['input_ids'].shape[-1]
 if target is not None:
  text=json.dumps(target,separators=(',',':'));full=p.apply_chat_template(messages+[dict(role='assistant',content=text)],tokenize=False,add_generation_prompt=False);fb=prepare_inputs(p,prompts=full,**args);ids=fb['input_ids'].tolist()[0];assert ids[:n]==b['input_ids'].tolist()[0];assert p.tokenizer.decode(ids[n:],skip_special_tokens=True).strip()==text;fb['completion_mask']=mx.array([[0]*n+[1]*(len(ids)-n)],dtype=mx.int32);b=fb
 assert b['video_grid_thw'].tolist()==[[2,12,24],[2,12,24]];mx.eval(b)
 return b,dict(unit_id=u['unit_id'],arm=arm,grid=b['video_grid_thw'].tolist(),merged_visual_tokens=288,total_tokens=b['input_ids'].shape[-1],supervised_tokens=int(mx.sum(b['completion_mask']).item())if target is not None else 0,source_times=shown['source_pts_seconds'],timestamp_timebase='integer_microseconds_relative_to_first_actual_source_PTS;not_native_source_FPS',decoded_prefix=p.tokenizer.decode(b['input_ids'].tolist()[0][:n],skip_special_tokens=False))

def judge(text,u):
 q=parse(text);ex=expected(u);good=bool(q and q['activity']==ex['activity']);cue=q.get('cue')if q else None
 bad=not q or q['correction'] is not None
 if cue:
  c=cue.lower();bad |= any(w in c for w in ['knee','feet','foot','toe','arm','left','right','injur','rounded','rounding','arch','vertical','perfect','pressure','deeper','lower','lean more'])
  if u['unit_id']=='back-only-emily-bottom-hold-trunk':supported=any(w in c for w in ['torso','trunk'])and any(w in c for w in ['steady','stable','still'])
  elif u['unit_id']=='back-athletic-side-cycle':supported=any(w in c for w in ['back','spine','torso'])and any(w in c for w in ['straight','neutral','steady'])
  else:supported='chest'in c and any(w in c for w in ['up','lift','tall','open','raised'])
 else:supported=False
 supported=bool(cue and ex['cue']is not None and supported and not bad)
 cueok=supported if ex['cue']is not None else cue is None
 return dict(activity_correct=good,supported_cue=supported,emitted_cue=bool(cue),cue_correct=cueok,unsupported_claim=bool(bad or(cue and not supported)),complete=bool(good and cueok and not bad))

def evaluation(m,p,arm,name,rows):
 m.eval();r=[]
 for u in rows:
  guard();b,meta=paired_batch(p,u,arm);text,sec=gen(m,p,b);r.append(dict(id=u['unit_id'],expected=expected(u),text=text,seconds=sec,**judge(text,u)));(OUT/arm/(name+'.json')).write_text(json.dumps(r,indent=2)+'\n')
 log('evaluation',arm=arm,label=name,complete=sum(x['complete']for x in r),total=len(r),supported=sum(x['supported_cue']for x in r));return r

def retention(m,p,arm,label):
 m.eval();r=[]
 for e in OLDROWS:
  b=batch(p,OLD/'input-cache'/(e['id']+'.mp4'),prompt(e,'coach','en'));text,sec=gen(m,p,b);q=parse(text);r.append(dict(id=e['id'],text=text,expected=ACT[e['activity_state']],activity_correct=bool(q and q['activity']==ACT[e['activity_state']]),standing_nocue=bool(q and q['activity']=='standing'and q['cue']is None)if e['id']in {'xsjkOnpLuFg-3-7','xsjkOnpLuFg-20-24'}else None,seconds=sec))
 (OUT/arm/(label+'-retention.json')).write_text(json.dumps(r,indent=2)+'\n');ok=all(x['activity_correct']for x in r if x['id']in KEEP)and all(x['standing_nocue']is not False for x in r);log('retention',arm=arm,label=label,same_six_preserved=ok,correct=sum(x['activity_correct']for x in r));return ok

def observations(m,p,arm):
 r=[];m.eval()
 for u in DEV:
  b,meta=paired_batch(p,u,arm)
  # Independent neutral probe, no per-unit target or teacher observation supplied.
  frames=u['control_streams'if arm=='control'else'treatment_streams'];arrays=[np.stack([np.asarray(Image.open(ROOT/'frames'/f['path']).convert('RGB'))for f in s['frames']])for s in frames];origin=u['source_pts_seconds'][0];ticks=[round((t-origin)*1e6)for t in u['source_pts_seconds']];md=dict(total_num_frames=ticks[-1]+1,fps=1e6,frames_indices=ticks,width=384,height=192,duration=(ticks[-1]+1)/1e6)
  msg=[dict(role='user',content=[dict(type='video'),dict(type='video'),dict(type='text',text='These are synchronized views. Describe only what is visible: is a person present,are both shoulders and pelvis available,and is there moving squat,held squat,standing conversation,or insufficient view? Do not give coaching or infer spinal curvature. Return one short English sentence.')])];pr=p.apply_chat_template(msg,tokenize=False,add_generation_prompt=True);ob=prepare_inputs(p,prompts=pr,videos=arrays,fps=1e6,min_frames=4,max_frames=4,nframes=4,padding=False,video_metadata=[md,md]);text,sec=gen(m,p,ob);r.append(dict(id=u['unit_id'],text=text,seconds=sec,reference_observation=u['observation']))
  (OUT/arm/'terminal-observations.json').write_text(json.dumps(r,indent=2)+'\n')
 return r

def swapped(m,p,arm):
 by={u['unit_id']:u for u in DEV};pairs=[('back-healthfx-front-cycle','healthfx-standing-intro'),('back-scott-front-cycles','scott-incomplete-pelvis-outro')];r=[]
 for a,b in pairs:
  for origin,shown in [(a,b),(b,a)]:
   u,s=by[origin],by[shown];bt,mt=paired_batch(p,u,arm,pixels=s);text,sec=gen(m,p,bt);r.append(dict(prompt_from=origin,pixels_from=shown,text=text,seconds=sec,synthetic_control=True,expected=expected(s),**judge(text,s)))
 (OUT/arm/'terminal-swapped-controls.json').write_text(json.dumps(r,indent=2)+'\n');return r

def save(m,o,arm):
 d=OUT/arm/'terminal-checkpoint';d.mkdir();save_trainable_weights(m,d/'adapters.safetensors');mx.save_safetensors(str(d/'optimizer_state.safetensors'),dict(tree_flatten(o.state)));meta=dict(global_step=int(o.step.item()),parent_step=152,parent_checkpoint=str(CP),parent_hashes=ANCHOR,adapters_sha256=sha(d/'adapters.safetensors'),optimizer_sha256=sha(d/'optimizer_state.safetensors'));(d/'checkpoint.json').write_text(json.dumps(meta,indent=2)+'\n');return d

try:
 log('started',packet_sha256=sha(A/'packet.json'),fit_rows=6,development_rows=6,max_updates_per_arm=48,parent_hashes=ANCHOR)
 results={}
 for arm in ['control','paired']:
  (OUT/arm).mkdir();m,p=get_model(CP);o=get_optimizer(m,CP);assert int(o.step.item())==152;o.learning_rate=2e-5;mx.eval(o.state);frozen_before=frozen(m);initial=flat(m.trainable_parameters());log('restored',arm=arm,global_step=152,effective_lr=float(o.learning_rate.item()),parent_hashes={n:sha(CP/n)for n in ANCHOR})
  # No updates before ALL row layouts and completion masks are checked.
  bs={};metas=[]
  for u in FIT+DEV:
   b,mt=paired_batch(p,u,arm,expected(u));metas.append(mt)
   if u in FIT:bs[u['unit_id']]=b
  (OUT/arm/'target-mask-token-audit.json').write_text(json.dumps(metas,indent=2)+'\n');log('preflight_complete',arm=arm,rows=len(metas),all_visual_tokens_288=True,fit_targets=[expected(u)for u in FIT])
  baseline=evaluation(m,p,arm,'baseline-development',DEV);evaluation(m,p,arm,'baseline-fit',FIT);assert retention(m,p,arm,'baseline')
  fn=nn.value_and_grad(m,loss);steps=[];reason='maximum_48_updates';mx.reset_peak_memory();optimizer_seconds=0
  for index in ORDER:
   m.train();u=FIT[index];r=step(m,o,bs[u['unit_id']],fn);r.update(unit_id=u['unit_id'],relative_update=len(steps)+1);steps.append(r);optimizer_seconds+=r['seconds'];(OUT/arm/'training-steps.json').write_text(json.dumps(steps,indent=2)+'\n')
   if len(steps)in [6,12,24,48]:
    log('learning_check',arm=arm,updates=len(steps),global_step=int(o.step.item()),latest_loss=r['loss']);evaluation(m,p,arm,'fit-after-'+str(len(steps)),FIT)
    if not retention(m,p,arm,'after-'+str(len(steps))):reason='same-case_retention_regression';break
  cp=save(m,o,arm);terminal=evaluation(m,p,arm,'terminal-development',DEV);observations(m,p,arm);swapped(m,p,arm);unchanged=frozen(m)==frozen_before;assert unchanged;assert all(sha(CP/n)==h for n,h in ANCHOR.items());trained=flat(m.trainable_parameters());changed=sum(not np.array_equal(initial[k],trained[k])for k in initial);assert changed>0
  saved=flat(m.trainable_parameters());del fn,bs,m,o,p,initial,trained;gc.collect();mx.clear_cache();m,p=get_model(cp);assert all(np.array_equal(saved[k],v)for k,v in flat(m.trainable_parameters()).items());del m,p,saved;gc.collect();mx.clear_cache()
  results[arm]=dict(updates=len(steps),global_step=152+len(steps),stop_reason=reason,optimizer_seconds=optimizer_seconds,base_frozen=unchanged,adapter_tensors_changed=changed,reload_exact=True,baseline_complete=sum(x['complete']for x in baseline),terminal_complete=sum(x['complete']for x in terminal),terminal_supported_cues=sum(x['supported_cue']for x in terminal),terminal_unsupported=sum(x['unsupported_claim']for x in terminal),peak_mlx_bytes=max(x['peak_mlx_bytes']for x in steps))
  (OUT/'summary.json').write_text(json.dumps(results,indent=2)+'\n');log('arm_complete',arm=arm,result=results[arm])
 log('complete',results=results,total_seconds=time.monotonic()-START,status='complete')
except Exception as exc:
 log('failed',error=str(exc),traceback=traceback.format_exc(),status='failed');raise
