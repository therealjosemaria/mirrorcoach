"""Frozen20forward step152 comparison baseline; no optimizer or generation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

from mirrorcoach.hip_pattern_task import LETTERS, build_prompt, rank_options
from mirrorcoach.repaired_run import isolated_helpers
from scripts.training.run_field_balanced_pilot import HELPER_SHA, memory_free


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args(); root = args.root
    repo = Path(__file__).resolve().parents[2]
    contract = json.loads((root/'CONTRACT.json').read_text())
    for file in ['TASK_FREEZE.json', 'CODE_LOCK.json']:
        for path, expected in json.loads((root/file).read_text()).items():
            if sha(repo/path) != expected:
                raise ValueError('Task/input/code changed')
    def write(name, value):
        with (root/name).open('x') as stream:
            json.dump(value, stream, indent=2, allow_nan=False); stream.write('\n')
    def guard():
        import datetime
        elapsed = (datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(contract['started_at_utc'])).total_seconds()
        if elapsed > contract['maximum_elapsed_seconds']:
            raise RuntimeError('Original60minute cap reached')
        if memory_free(subprocess.check_output(['memory_pressure','-Q'], text=True)) < contract['minimum_memory_free_percent']:
            raise RuntimeError('Memory free guard')
    for path, expected in contract['anchors'].items():
        if sha(path) != expected:
            raise ValueError('Exact base/152 checkpoint changed')
    for item in contract['images'].values():
        if sha(repo/item['path']) != item['sha256']:
            raise ValueError('Checked source frame changed')
    write('RUN_LOCK.json', dict(training_updates=0, maximum_forward_calls=20))
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_DATASETS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
    import numpy as np
    from PIL import Image, ImageOps
    import mlx.core as mx
    from mlx.utils import tree_flatten
    from mlx_vlm.utils import load, prepare_inputs
    from mlx_vlm.trainer import prepare_model_for_training
    BASE = Path(next(x for x in contract['anchors'] if x.endswith('/model.safetensors'))).parent
    checkpoint = Path(next(x for x in contract['anchors'] if x.endswith('/adapters.safetensors'))).parent
    scope = dict(globals()); scope.update(locals()); scope['PARENT'] = BASE.parents[2]
    isolated_helpers(repo/'scripts/training/run_paired_torso_pilot.py', HELPER_SHA, {'get_model','frozen'}, scope)
    mx.set_memory_limit(contract['mlx_memory_limit']); mx.set_cache_limit(contract['mlx_cache_limit'])
    guard(); started = time.monotonic()
    model, processor = scope['get_model'](checkpoint)
    model.freeze(); model.eval()
    if list(tree_flatten(model.trainable_parameters())):
        raise ValueError('Inference model must have no trainable tensors')
    before = scope['frozen'](model)
    token_ids = [processor.tokenizer.encode(letter, add_special_tokens=False) for letter in LETTERS]
    if any(len(x) != 1 for x in token_ids) or len({x[0] for x in token_ids}) != 4:
        raise ValueError('Scored letters must be distinct single tokens')
    token_ids = [x[0] for x in token_ids]
    images = {}; receipts = {}
    private = repo/contract['private_directory']
    for key, item in contract['images'].items():
        original = Image.open(repo/item['path']).convert('RGB')
        canvas = ImageOps.pad(original, tuple(contract['image_canvas']), method=Image.Resampling.LANCZOS, color='black')
        images[key] = canvas
        receipts[key] = dict(original_size=list(original.size), canvas_size=list(canvas.size),
                             source_sha256=item['sha256'], pixel_sha256=hashlib.sha256(canvas.tobytes()).hexdigest())
        canvas.save(private/(key+'-input.png'))
    write('INPUTS.json', dict(images=receipts, label_tokens=dict(zip(LETTERS,token_ids)), helper_sha256=HELPER_SHA))
    rows = []; count = 0
    for case in contract['cases']:
        for mapping, order in enumerate(contract['option_orders']):
            guard()
            if count >= contract['maximum_forward_calls']:
                raise RuntimeError('Forward-call budget reached')
            question = build_prompt(contract, order)
            messages = [dict(role='user', content=[dict(type='image'),dict(type='image'),dict(type='text',text=question)])]
            prompt = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            batch = prepare_inputs(processor, images=[images[k] for k in case['images']], prompts=prompt, padding=False)
            grids = batch['image_grid_thw'].tolist()
            if grids != [[1,12,24],[1,12,24]]:
                raise ValueError('Unexpected paired-image visual budget')
            kw = dict(batch)
            if 'attention_mask' in kw:
                kw['mask'] = kw.pop('attention_mask')
            write(f'forward-attempt-{count:02d}.json', dict(case=case['id'], mapping=mapping, image_grid_thw=grids))
            count += 1; t = time.monotonic()
            output = model(**kw)
            logits = np.asarray(output.logits[0,-1,:].astype(mx.float32))
            if not np.all(np.isfinite(logits)):
                raise RuntimeError('Nonfinite next-token logits')
            scores = [float(logits[index]) for index in token_ids]
            ranked = rank_options(scores, order)
            raw_token = int(np.argmax(logits))
            row = dict(case=case['id'], role=case['role'], mapping=mapping, option_order=order,
                       expected=case['expected'], scores=dict(zip(LETTERS,scores)), **ranked,
                       passed=ranked['prediction']==case['expected'],
                       unconstrained_next_token_id=raw_token,
                       unconstrained_next_token_text=processor.tokenizer.decode([raw_token]),
                       unconstrained_token_is_label=raw_token in token_ids,
                       prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(), image_grid_thw=grids,
                       input_ids_sha256=hashlib.sha256(json.dumps(batch['input_ids'].tolist()).encode()).hexdigest(),
                       seconds=time.monotonic()-t)
            write(f'score-{count:02d}.json',row); rows.append(row)
            print(json.dumps({k:row[k] for k in ['case','mapping','expected','prediction','passed','unconstrained_next_token_text']}),flush=True)
            if count == 4:
                write('EARLY_CHECK.json', dict(finite_input_scoring_pass=True, forward_calls=4,
                                              correct_conditions=sum(x['passed'] for x in rows),
                                              continuation='Only frozen remainder;ordinary baseline mistakes are observations,not retries'))
            del output, logits, batch, kw; mx.clear_cache()
    unchanged = scope['frozen'](model) == before and all(sha(path)==value for path,value in contract['anchors'].items())
    if not unchanged:
        raise RuntimeError('Inference changed model/checkpoint')
    pairs = [dict(case=case['id'],role=case['role'],expected=case['expected'],
                  predictions=[r['prediction'] for r in rows if r['case']==case['id']],
                  passed=all(r['passed'] for r in rows if r['case']==case['id'])) for case in contract['cases']]
    write('SUMMARY.json',dict(forward_calls=count,comparisons=pairs,
                             robust_comparisons_correct=sum(x['passed'] for x in pairs),required=10,
                             prompt_conditions_correct=sum(x['passed'] for x in rows),prompt_conditions=20,
                             weights_and_checkpoint_files_unchanged=unchanged,trainable_tensors=0,training_updates=0,
                             elapsed_model_run_seconds=time.monotonic()-started,peak_mlx_bytes=mx.get_peak_memory()))
    print(json.dumps(dict(robust_comparisons_correct=sum(x['passed'] for x in pairs),required=10,training_updates=0)),flush=True)


if __name__ == '__main__':
    main()
