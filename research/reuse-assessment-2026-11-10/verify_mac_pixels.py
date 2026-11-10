"""Inspect processor-visible pixels without any model forward or generation."""
import json,os
from pathlib import Path
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
import numpy as np
from PIL import Image
from mlx_vlm.models.qwen3_vl.processing_qwen3_vl import Qwen3VLProcessor
from mlx_vlm.utils import prepare_inputs

HERE=Path(__file__).resolve().parent

def main():
 f=json.loads((HERE/'MAC_FALLBACK_FREEZE.json').read_text());inputs=json.loads((HERE/'BASELINE_INPUTS.json').read_text())
 processor=Qwen3VLProcessor.from_pretrained(f['model_path'],local_files_only=True,trust_remote_code=False)
 results=[];private=Path('/private/tmp/mirrorpt-reuse-evidence-20261110')
 for case in inputs['cases']:
  paths=[private/f'healthfx-{t:.1f}.png' for t in case['times']]
  images=[Image.open(p).convert('RGB') for p in paths]
  messages=[dict(role='user',content=[*[dict(type='image') for p in paths],dict(type='text',text=inputs['prompts']['raw'])])]
  prompt=processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
  batch=prepare_inputs(processor,images=images,prompts=prompt,padding=False)
  grids=np.asarray(batch['image_grid_thw']);pixels=np.asarray(batch['pixel_values']);ip=processor.image_processor
  pos=0;recovered=[];checks=[]
  for i,(t,h,w) in enumerate(grids):
   n=int(t*h*w);part=pixels[pos:pos+n];pos+=n
   p=ip.patch_size;m=ip.merge_size;tp=ip.temporal_patch_size
   restored=part.reshape(int(t),int(h)//m,int(w)//m,m,m,3,tp,p,p)
   restored=restored.transpose(0,6,5,1,3,7,2,4,8).reshape(int(t)*tp,3,int(h)*p,int(w)*p).transpose(0,2,3,1)
   if ip.do_normalize:restored=restored*np.array(ip.image_std)+np.array(ip.image_mean)
   if ip.do_rescale:restored=restored/ip.rescale_factor
   rgb=np.clip(np.rint(restored[0]),0,255).astype(np.uint8)
   expected=np.asarray(images[i].resize((rgb.shape[1],rgb.shape[0]),Image.Resampling.BICUBIC),dtype=np.float32)
   mae=float(np.mean(np.abs(rgb.astype(np.float32)-expected)))
   out=private/f"processor-{case['id']}-{i}.png";Image.fromarray(rgb).save(out);recovered.append(str(out))
   checks.append(dict(source=str(paths[i]),grid=[int(t),int(h),int(w)],recovered_size=[rgb.shape[1],rgb.shape[0]],resized_pixel_MAE=mae))
  assert len(grids)==3 and pos==len(pixels) and all(c['resized_pixel_MAE']<3 for c in checks)
  results.append(dict(case=case['id'],images=checks,processor_visible_images=recovered))
 (HERE/'PIXEL_INPUT_CHECK.json').write_text(json.dumps(dict(all_checks_passed=True,model_forwards=0,generations=0,cases=results,
  meaning='Numeric patch-order/identity sanity check against resized source images, not proof of semantic reasoning or all runtime equivalence'),indent=2)+'\n')
 print(json.dumps(dict(all_checks_passed=True,mae=[[r['resized_pixel_MAE'] for r in c['images']] for c in results])))
if __name__=='__main__':main()
