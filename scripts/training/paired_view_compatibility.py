"""No-update two-video compatibility check; existing training frames only."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',TOKENIZERS_PARALLELISM='false')
import json,time,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
import mlx.core as mx
from mlx_vlm.utils import load,prepare_inputs
from mlx_vlm.trainer import prepare_model_for_training
from mlx_vlm.trainer.vlm.sft.runtime import vlm_sft_loss
W=Path(os.environ['MIRRORPT_WORKSPACE']); ROOT=Path(os.environ.get('MIRRORPT_PAIRED_OUTPUT',str(W/'paired_torso_pilot_2026-11-03'))); ROOT.mkdir(parents=True,exist_ok=True)
CP=W/'activity_training_2026-11-02/recovery-run-02/activity-sourcegrounded-step152'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
before={n:sha(CP/n) for n in ['adapters.safetensors','optimizer_state.safetensors']}
assert before['adapters.safetensors']=='c3014dbf09423fd548ad939d15bccb85305dd762a609e0c38a60c67d361a05cd'
assert before['optimizer_state.safetensors']=='1affe19a413637349e02e96ac2394430357c1fa2ab00ed92a2fa3bbac056a56a'
e=next(x for x in json.loads((W/'back_posture_training_2026-11-03/examples-v1.json').read_text()) if x['id']=='back-only-wodstar-chest-maintenance')
fs=[e['checked_frames'][i] for i in [0,2,5,7]]
arr=[]
for f in fs:
 assert sha(Path(f['path']))==f['sha256']
 arr.append(np.asarray(ImageOps.pad(Image.open(f['path']).convert('RGB'),(384,192),method=Image.Resampling.LANCZOS,color=(0,0,0))))
a=np.stack(arr); fps=23.976023976023978;times=[f['source_time']-fs[0]['source_time'] for f in fs]; indices=[round(t*fps) for t in times]
meta=dict(total_num_frames=round((times[-1]+1/fps)*fps),fps=fps,frames_indices=indices,width=384,height=192,duration=times[-1]+1/fps)
mx.set_memory_limit(6*1024**3);mx.set_cache_limit(256*1024**2);start=time.monotonic()
m,p=load(str(W/'training_smoke_2026-11-02/base/qwen3-vl-2b-4bit'),lazy=False,trust_remote_code=False,local_files_only=True)
prepare_model_for_training(m,checkpoint_path=CP,verbose=False);m.eval();mx.eval(m.trainable_parameters())
p.video_processor.min_pixels=4*128*128;p.video_processor.max_pixels=4*384*192
msg=[dict(role='user',content=[dict(type='video'),dict(type='video'),dict(type='text',text='These are two synchronized views of the same person. Describe only the visible torso movement; do not infer spinal curvature or a necessary correction.')])]
prefix=p.apply_chat_template(msg,tokenize=False,add_generation_prompt=True)
target='The torso changes inclination during a bodyweight squat. No necessary correction is established.'
full=p.apply_chat_template(msg+[dict(role='assistant',content=target)],tokenize=False,add_generation_prompt=False)
args=dict(videos=[a,a],fps=fps,min_frames=4,max_frames=4,nframes=4,padding=False,video_metadata=[meta,dict(meta)])
b=prepare_inputs(p,prompts=full,**args);pr=prepare_inputs(p,prompts=prefix,**args);n=pr['input_ids'].shape[-1];ids=b['input_ids'].tolist()[0];assert ids[:n]==pr['input_ids'].tolist()[0]
b['completion_mask']=mx.array([[0]*n+[1]*(len(ids)-n)],dtype=mx.int32)
assert p.tokenizer.decode(ids[n:],skip_special_tokens=True).strip()==target
mx.eval(b);gr=b['video_grid_thw'].tolist();assert len(gr)==2 and gr[0]==gr[1]
l=vlm_sft_loss(m,b,train_on_completions=True,assistant_id=None)[0];mx.eval(l);v=float(l.item());assert np.isfinite(v)
out=dict(kind='no_optimizer_compatibility_only',source_training_id=e['id'],unique_source_frames=4,video_streams=2,total_decoded_frames=8,source_times=[f['source_time'] for f in fs],relative_frame_indices=indices,source_fps=fps,video_grid_thw=gr,merged_video_tokens=sum(np.prod(g)//4 for g in gr),input_tokens=len(ids),supervised_tokens=len(ids)-n,finite_forward_loss=v,seconds=time.monotonic()-start,peak_mlx_bytes=mx.get_peak_memory(),checkpoint_before=before,checkpoint_after={n:sha(CP/n) for n in before},rendered_prompt=p.tokenizer.decode(pr['input_ids'].tolist()[0],skip_special_tokens=False),training_updates=0,views_identical=True,actual_roi_tested=False)
assert out['checkpoint_before']==out['checkpoint_after']
(ROOT/'compatibility.json').write_text(json.dumps(out,indent=2,default=lambda x:int(x))+'\n'); print(json.dumps({k:v for k,v in out.items() if k!='rendered_prompt'},default=lambda x:int(x)),flush=True)
