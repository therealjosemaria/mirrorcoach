import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
import pathlib,json,ast,sys,inspect,re,time,subprocess,numpy as np,mlx.core as mx,mlx.optimizers as optim
from mlx.utils import tree_flatten
from mlx_vlm.utils import load,prepare_inputs
from mlx_vlm.trainer import prepare_model_for_training
sys.path.insert(0,'/Users/josemosciaro/meta_pt');from mirrorcoach.training_segments import decode_segment
r=pathlib.Path(__file__).resolve().parent;root=r.parent;base=root/'training_smoke_2026-11-02/base/qwen3-vl-2b-4bit';cp=root/'activity_training_2026-11-02/recovery-run-02/activity-sourcegrounded-step152';ns=dict(np=np,mx=mx,optim=optim,json=json,subprocess=subprocess,prepare_inputs=prepare_inputs,decode_segment=decode_segment,tree_flatten=tree_flatten)
for n in ast.parse((root/'continued_training_2026-11-03/run.py').read_text()).body:
 if isinstance(n,ast.FunctionDef) and n.name in ['batch','new_batch','flat','compare','get_optimizer']:exec(compile(ast.Module(body=[n],type_ignores=[]),'<functions-only>','exec'),ns)
m,p=load(str(base),lazy=False,trust_remote_code=False,local_files_only=True);prepare_model_for_training(m,checkpoint_path=cp,verbose=False);o=ns['get_optimizer'](m,cp)
settings={}
for key in ['betas','eps','bias_correction','_betas','_eps','_bias_correction']:
 v=getattr(o,key,None)
 if isinstance(v,(str,int,float,bool,list,tuple)):settings[key]=v
settings['learning_rate']=float(o.learning_rate.item());settings['step']=int(o.step.item());settings['constructor_signature']=str(inspect.signature(optim.Adam));settings['scheduler_kind']='constant1e-4inallthreearchivedconstructors;nocallableschedulerpassed'
scale=getattr(m.language_model.model.layers[24].self_attn.q_proj,'scale',None);rows=[]
old=ns['batch'](p,root/'activity_training_2026-11-02/input-cache/MtCmspiA6Pc-2-6.mp4','Describe visible movement.');items=[('old8',old,8,4.,2.)];e=json.loads((root/'continued_training_2026-11-03/new-development.json').read_text())[0];b,meta=ns['new_batch'](p,e,'Describe visible movement.');items.append(('variable16',b,16,meta['duration'],meta['fps']))
for label,b,n,d,fps in items:
 text=p.tokenizer.decode(b['input_ids'].tolist()[0],skip_special_tokens=False);stamps=re.findall(r'<([0-9.]+) seconds>',text);expected=[f'{(i+.5)/fps:.1f}' for i in range(0,n,2)];rows.append(dict(case=label,input_frames=n,interval_duration=d,supplied_metadata_fps=fps,supplied_metadata_frame_indices=list(range(n)),video_grid_thw=b['video_grid_thw'].tolist(),rendered_group_timestamps=stamps,expected_from_supplied_metadata=expected,exact=stamps==expected,patch_size=p.video_processor.patch_size,temporal_patch_size=p.video_processor.temporal_patch_size));assert rows[-1]['exact']
configs=[]
for rel in ['activity_training_2026-11-02/recovery-run-02/activity-sourcegrounded-step152','continued_training_2026-11-03/experiment-run/candidate-step304','weighted_activity_training_2026-11-03/experiment-run/candidate-step304']:
 cfg=json.loads((root/rel/'adapter_config.json').read_text());configs.append(dict(checkpoint=rel,rank=cfg['lora_parameters']['rank'],scale=cfg['lora_parameters']['scale'],dropout=cfg['lora_parameters']['dropout']))
out=dict(model_generation_calls=0,weight_updates=0,loaded_anchor_lora_scale=scale,optimizer=settings,adapter_configs=configs,temporal_inputs=rows,limits='Timestampsverifiedagainstsuppliedsampled-video clock,notclaimedexactoriginalsourcePTS. Sourceintervaloffsetstoredseparately;resamplingbin/sourceframequantizationuncertaintyremains. No wrongpatchsize,extraalphafactororvariableFPScompressionfoundincheckedcases;notproofnocapture/labelissues.')
(r/'runtime-contract-audit.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
