import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
import ast,pathlib,json,sys,subprocess,numpy as np,mlx.core as mx
from mlx_vlm.utils import load_processor,prepare_inputs
import mlx_vlm.models.qwen3_vl.processing_qwen3_vl  # Same NumPy processor registration loaded by model loader.
sys.path.insert(0,'/Users/josemosciaro/meta_pt');from mirrorcoach.training_segments import decode_segment
r=pathlib.Path(__file__).resolve().parent;base=r.parent/'training_smoke_2026-11-02/base/qwen3-vl-2b-4bit';tree=ast.parse((r/'run.py').read_text());ns=dict(np=np,mx=mx,json=json,subprocess=subprocess,prepare_inputs=prepare_inputs,decode_segment=decode_segment)
for n in tree.body:
 if isinstance(n,ast.FunctionDef) and n.name in ['batch','new_batch']:exec(compile(ast.Module(body=[n],type_ignores=[]),'<functions-only>','exec'),ns)
a=load_processor(base,trust_remote_code=False,local_files_only=True);b=load_processor(base,trust_remote_code=False,local_files_only=True);path=r.parent/'activity_training_2026-11-02/input-cache/MtCmspiA6Pc-2-6.mp4';prompt='Describe only visible movement.';first=ns['batch'](a,path,prompt);e=json.loads((r/'new-development.json').read_text())[0];ns['new_batch'](b,e,'Inspect this demonstration.');second=ns['batch'](b,path,prompt)
checks={}
for k in ['input_ids','attention_mask','video_grid_thw','pixel_values_videos']:
 if k in first or k in second:checks[k]=dict(exact=np.array_equal(np.asarray(first[k]),np.asarray(second[k])),shape=list(first[k].shape));assert checks[k]['exact']
out=dict(model_weights_loaded=False,model_generation_calls=0,processor_old_only_vs_new_then_old=checks,conclusion='Old8-framepreprocessingunchangedbyprior16-framepreparation;notproofallotherpossibleinferenceissuesexcluded')
(r/'preprocessing-invariance-check.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
