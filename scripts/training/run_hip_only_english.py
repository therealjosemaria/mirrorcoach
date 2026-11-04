"""Two frozen ordered-image descriptions; inference only, no retries or optimizer."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

from mirrorcoach.repaired_run import isolated_helpers, sha
from scripts.training.run_field_balanced_pilot import HELPER_SHA, memory_free

QUESTION = ("How does the visible front-to-back position of the same person's hips "
            "relative to their feet differ in the second image? Answer briefly in English. "
            "If this cannot be determined, say so. Compare only what is visible; image "
            "order is not necessarily recording time. Do not give exercise-form, safety "
            "or injury judgments.")


def ordered_pairs():
    return [('healthfx0', 'healthfx1'), ('healthfx1', 'healthfx0')]


def claim_attempt(root, number, order):
    if number not in (0, 1):
        raise ValueError('Two-response budget reached')
    with (root/f'attempt-{number}.json').open('x') as stream:
        json.dump(dict(order=order, response_number=number+1), stream)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    root = parser.parse_args().root
    repo = Path(__file__).resolve().parents[2]
    contract = json.loads((root/'CONTRACT.json').read_text())
    for path, expected in json.loads((root/'FREEZE.json').read_text()).items():
        if sha(repo/path) != expected:
            raise ValueError('Frozen task/code/evidence changed: '+path)
    if contract['question'] != QUESTION or contract['orders'] != [list(x) for x in ordered_pairs()]:
        raise ValueError('Question/order mismatch')
    def write(name, value):
        with (root/name).open('x') as stream:
            json.dump(value, stream, indent=2, allow_nan=False); stream.write('\n')
    def guard():
        elapsed = (datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(contract['started_at_utc'])).total_seconds()
        if elapsed > contract['maximum_elapsed_seconds']:
            raise RuntimeError('Original cycle time budget reached')
        if memory_free(subprocess.check_output(['memory_pressure','-Q'], text=True)) < 20:
            raise RuntimeError('Memory guard')
    for path, expected in contract['anchors'].items():
        if sha(path) != expected:
            raise ValueError('Checkpoint changed')
    for item in contract['images'].values():
        if sha(repo/item['path']) != item['sha256']:
            raise ValueError('Source image changed')
    write('RUN_LOCK.json', dict(maximum_responses=2, training_updates=0))
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_DATASETS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
    import numpy as np
    from PIL import Image, ImageOps
    import mlx.core as mx
    from mlx.utils import tree_flatten
    from mlx_vlm.utils import load, prepare_inputs
    from mlx_vlm.trainer import prepare_model_for_training
    from mlx_vlm import generate
    BASE = Path(next(x for x in contract['anchors'] if x.endswith('/model.safetensors'))).parent
    checkpoint = Path(next(x for x in contract['anchors'] if x.endswith('/adapters.safetensors'))).parent
    scope = dict(globals()); scope.update(locals()); scope['PARENT'] = BASE.parents[2]
    isolated_helpers(repo/'scripts/training/run_paired_torso_pilot.py', HELPER_SHA, {'get_model','frozen'}, scope)
    mx.set_memory_limit(6*1024**3); mx.set_cache_limit(256*1024**2)
    guard(); started = time.monotonic()
    model, processor = scope['get_model'](checkpoint)
    model.freeze(); model.eval()
    if list(tree_flatten(model.trainable_parameters())):
        raise ValueError('Model not frozen')
    before = scope['frozen'](model)
    images = {key: ImageOps.pad(Image.open(repo/item['path']).convert('RGB'), (384,192),
              method=Image.Resampling.LANCZOS, color='black') for key,item in contract['images'].items()}
    rows = []
    for number, order in enumerate(ordered_pairs()):
        guard()
        messages = [dict(role='user', content=[dict(type='image'),dict(type='image'),dict(type='text',text=QUESTION)])]
        prompt = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        batch = prepare_inputs(processor, images=[images[key] for key in order], prompts=prompt, padding=False)
        grids = batch['image_grid_thw'].tolist()
        if grids != [[1,12,24],[1,12,24]]:
            raise ValueError('Unexpected image grid')
        kw = dict(batch)
        if 'attention_mask' in kw:
            kw['mask'] = kw.pop('attention_mask')
        claim_attempt(root, number, order)
        t = time.monotonic()
        output = generate(model, processor, prompt='', max_tokens=80, temperature=0, **kw)
        row = dict(order=order, raw_answer=output.text, seconds=time.monotonic()-t,
                   image_grid_thw=grids, prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                   input_ids_sha256=hashlib.sha256(json.dumps(batch['input_ids'].tolist()).encode()).hexdigest(),
                   generation_tokens=getattr(output, 'generation_tokens', None))
        write(f'response-{number+1}.json', row); rows.append(row)
        print(json.dumps(row), flush=True)
        del output, batch, kw; mx.clear_cache()
    unchanged = scope['frozen'](model) == before and all(sha(p)==h for p,h in contract['anchors'].items())
    if not unchanged:
        raise RuntimeError('Inference changed weights')
    write('SUMMARY.json',dict(responses=len(rows), maximum_responses=2, training_updates=0,
          trainable_tensors=0, weights_and_checkpoint_files_unchanged=unchanged,
          elapsed_model_run_seconds=time.monotonic()-started, peak_mlx_bytes=mx.get_peak_memory()))


if __name__ == '__main__':
    main()
