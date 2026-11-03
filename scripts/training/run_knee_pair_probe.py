"""Four fixed still-image comparisons with unchanged step152; no optimizer."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

from mirrorcoach.repaired_run import isolated_helpers, sha
from scripts.training.run_field_balanced_pilot import HELPER_SHA, memory_free

QUESTION = ('Compare the visible knee bend of the same foreground person in images 1 and 2. '
            'Which image shows more knee bend? Reply first, second, similar, or uncertain. '
            'Do not judge exercise form.')
CASES = (('A/B','A','B','second'),('B/A','B','A','first'),
         ('A/A','A','A','similar'),('B/B','B','B','similar'))


def parse_answer(raw):
    label=raw.strip().casefold().removesuffix('.')
    return label if label in {'first','second','similar','uncertain'} else None


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workspace',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(); repo=Path(__file__).resolve().parents[2]; start=time.monotonic()
    if a.output.exists(): raise FileExistsError('Do not overwrite a prior probe')
    audit=json.loads((repo/'benchmarks/training-runs/2026-11-03/pipeline-audit-v1/reviewed-records.json').read_text())['records']
    unit=next(x for x in audit if x['unit_id']=='back-healthfx-side-cycle')
    assert unit['source_id']=='t_QsjDtqHN4' and unit['historical_local_role']=='development_validation'
    frame_root=a.workspace/'paired_torso_pilot_2026-11-03/frames'
    selected={}
    for label,pts in [('A',64.6),('B',67.3)]:
        frame=next(f for f in unit['delivered_frames'] if f['view']=='full_body' and f['source_pts_seconds']==pts)
        path=frame_root/frame['original_packet_path']
        if sha(path)!=frame['sha256']: raise ValueError('Selected image changed')
        selected[label]=dict(path=str(path),sha256=frame['sha256'],source_pts_seconds=pts)
    BASE=a.workspace/'training_smoke_2026-11-02/base/qwen3-vl-2b-4bit'
    cp=a.workspace/'activity_training_2026-11-02/recovery-run-02/activity-sourcegrounded-step152'
    settings=json.loads((repo/'benchmarks/training-runs/2026-11-03/repaired-task-v1/PROPOSED_SETTINGS.json').read_text())
    anchors={str(BASE/'model.safetensors'):settings['base']['model_sha256'],
             str(cp/'adapters.safetensors'):settings['parent']['adapter_sha256'],
             str(cp/'optimizer_state.safetensors'):settings['parent']['optimizer_sha256']}
    if any(sha(path)!=expected for path,expected in anchors.items()): raise ValueError('Base/152 identity changed')
    a.output.mkdir(parents=True)
    def write(name,value): (a.output/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
    write('declaration.json',dict(question=QUESTION,question_sha256=hashlib.sha256(QUESTION.encode()).hexdigest(),
          cases=CASES,images=selected,anchors=anchors,max_calls=4,temperature=0,max_new_tokens=16,
          active_run_seconds_cap=1800,training_updates=0,runner_sha256=sha(Path(__file__)),
          scoring='Whitespace/case and one final period normalized; otherwise only exact allowed labels. Invalid output stops; uncertainty is valid but not passing.'))
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
    import numpy as np
    from PIL import Image
    import mlx.core as mx
    from mlx.utils import tree_flatten
    from mlx_vlm.utils import load,prepare_inputs
    from mlx_vlm.trainer import prepare_model_for_training
    from mlx_vlm import generate
    def guard():
        if time.monotonic()-start>1800: raise RuntimeError('Effort/run cap reached')
        if memory_free(subprocess.check_output(['memory_pressure','-Q'],text=True))<20: raise RuntimeError('Memory pressure')
    scope=dict(globals());scope.update(locals());scope.update(PARENT=a.workspace,guard=guard)
    isolated_helpers(repo/'scripts/training/run_paired_torso_pilot.py',HELPER_SHA,{'get_model','frozen'},scope)
    mx.set_memory_limit(6*1024**3);mx.set_cache_limit(256*1024**2)
    model,processor=scope['get_model'](cp);model.freeze();model.eval()
    before=scope['frozen'](model)
    images={label:Image.open(info['path']).convert('RGB') for label,info in selected.items()}
    rows=[];stop='four_fixed_calls_completed'
    for name,left,right,expected in CASES:
        guard()
        # Only pixels and the unchanged neutral question enter the model request.
        messages=[dict(role='user',content=[dict(type='image'),dict(type='image'),dict(type='text',text=QUESTION)])]
        prompt=processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
        batch=prepare_inputs(processor,images=[images[left],images[right]],prompts=prompt,padding=False)
        if len(batch['image_grid_thw'].tolist())!=2: raise ValueError('Expected exactly two image grids')
        kw=dict(batch)
        if 'attention_mask' in kw: kw['mask']=kw.pop('attention_mask')
        t=time.monotonic();result=generate(model,processor,prompt='',max_tokens=16,temperature=0,**kw)
        raw=result.text;answer=parse_answer(raw)
        rows.append(dict(condition=name,image_order=[left,right],expected=expected,raw_response=raw,
                         parsed_answer=answer,passed=answer==expected,seconds=time.monotonic()-t,
                         image_grid_thw=batch['image_grid_thw'].tolist(),input_ids_sha256=hashlib.sha256(json.dumps(batch['input_ids'].tolist()).encode()).hexdigest()))
        write('responses.json',rows);print(json.dumps(rows[-1]),flush=True)
        if answer is None: stop='invalid_output_stop';break
    if scope['frozen'](model)!=before or any(sha(path)!=value for path,value in anchors.items()):
        raise ValueError('Inference changed model or checkpoint')
    summary=dict(calls=len(rows),passed=sum(r['passed'] for r in rows),required=4,
                 local_diagnostic_pass=len(rows)==4 and all(r['passed'] for r in rows),stop=stop,
                 elapsed_run_seconds=time.monotonic()-start,training_updates=0,parameters_unchanged=True,
                 checkpoint_files_unchanged=True,new_sources=0,generalization_established=False)
    write('summary.json',summary);print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
