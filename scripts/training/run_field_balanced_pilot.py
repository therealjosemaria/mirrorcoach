"""One matched decision-loss continuation; historical runner is never imported."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re

from mirrorcoach.field_objective import decision_masks

HELPER_SHA = '97f679fe126b26795ffa23dbb8cc1927010490f4defa566956ab4d21b294e2dc'
PACKET_SHA = '52f921e03b8b38a90efd04c1de39e089d83738d6dc5237fd179fca411108b619'
PARENT_HASHES = {'adapters.safetensors': 'c3014dbf09423fd548ad939d15bccb85305dd762a609e0c38a60c67d361a05cd',
                 'optimizer_state.safetensors': '1affe19a413637349e02e96ac2394430357c1fa2ab00ed92a2fa3bbac056a56a'}
HELPERS = ('sha memory swap guard flat compare frozen get_model get_optimizer step batch context prompt gen parse '
           'question expected paired_batch judge evaluation retention save').split()


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def helper_definitions(path):
    if digest(path) != HELPER_SHA:
        raise ValueError('Historical helper source changed')
    tree = ast.parse(Path(path).read_text())
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in HELPERS]
    if {n.name for n in nodes} != set(HELPERS):
        raise ValueError('Incomplete verified helper definitions')
    return ast.Module(body=nodes, type_ignores=[])


def memory_free(text):
    match = re.search(r'free percentage:\s*(\d+)%', text)
    if not match:
        raise ValueError('Cannot measure memory headroom')
    return int(match.group(1))


def verify_roles(packet, authority):
    registry = {row['source_id']: row for row in authority['roles']}
    for unit in packet['units']:
        source = registry.get(unit['source_id'])
        if not source or source.get('assigned_role') != 'training_pool' or source['sha256'] != unit['source_sha256']:
            raise ValueError('Only matching registered training-pool sources admitted')


def decision_loss_parts(model, batch, *, forward, mx, nn):
    clean = {k: v for k, v in batch.items() if not k.startswith('decision_')}
    logits = forward(model, clean['input_ids'][:, :-1], clean['attention_mask'][:, :-1], clean)
    ce = nn.losses.cross_entropy(logits.astype(mx.float32), clean['input_ids'][:, 1:], reduction='none')
    return {key: mx.sum(ce * batch['decision_' + key][:, 1:]) / mx.sum(batch['decision_' + key][:, 1:])
            for key in ('activity', 'cue')}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workspace', type=Path, required=True)
    p.add_argument('--packet', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    repo = Path(__file__).resolve().parents[2]
    helper = repo / 'scripts/training/run_paired_torso_pilot.py'
    definitions = helper_definitions(helper)
    W = a.workspace; ROOT = W / 'paired_torso_pilot_2026-11-03'
    CP = W / 'activity_training_2026-11-02/recovery-run-02/activity-sourcegrounded-step152'
    BASE = W / 'training_smoke_2026-11-02/base/qwen3-vl-2b-4bit'
    if {n: digest(CP / n) for n in PARENT_HASHES} != PARENT_HASHES:
        raise ValueError('Parent checkpoint changed')
    if digest(a.packet / 'packet.json') != PACKET_SHA:
        raise ValueError('Packet identity changed')
    if digest(BASE / 'model.safetensors') != '4750d95a2162829e127a94e83ac350d498d02070aab216c4687da48804a06ffb':
        raise ValueError('Base tensor identity changed')
    if a.output.exists():
        raise FileExistsError('Do not overwrite an existing run')
    packet = json.loads((a.packet / 'packet.json').read_text())
    authority_path = repo / 'benchmarks/training-runs/2026-11-03/family-split-v4.json'
    if digest(authority_path) != 'd31481cabe32aaf6afad370d10ace4abb06341f305f2f56806a16aa4231c8915':
        raise ValueError('Source authority changed')
    verify_roles(packet, json.loads(authority_path.read_text()))
    FIT = [u for u in packet['units'] if u['pilot_role'] == 'fit']
    DEV = [u for u in packet['units'] if u['pilot_role'] == 'development_validation']
    assert len(FIT) == len(DEV) == 6
    assert not {u['family'] for u in FIT} & {u['family'] for u in DEV}
    # Only these already admitted training-pool units are used, never final media.
    import gc
    import math
    import random
    import subprocess
    import time
    import traceback
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_DATASETS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
    import numpy as np
    from PIL import Image
    import mlx.core as mx
    import mlx.nn as nn
    import mlx.optimizers as optim
    from mlx.utils import tree_flatten
    from mlx_vlm.utils import load, prepare_inputs
    from mlx_vlm.trainer import prepare_model_for_training
    from mlx_vlm.trainer.common.utils import save_trainable_weights
    from mlx_vlm.trainer.vlm.sft.runtime import forward_vlm_logits
    from mlx_vlm import generate
    a.output.mkdir(parents=True, exist_ok=False); (a.output / 'control').mkdir()
    START = time.monotonic(); status = {'status': 'running', 'events': []}

    def log(event, **kw):
        status.update(kw); status['event'] = event
        status['events'].append(dict(event=event, elapsed=time.monotonic() - START, **kw))
        (a.output / 'status.json').write_text(json.dumps(status, indent=2, allow_nan=False) + '\n')
        print(json.dumps(dict(event=event, **kw)), flush=True)

    OLD = W / 'activity_training_2026-11-02'
    ACT = json.loads((OLD / 'rubric.json').read_text())['activity_map']
    OLDROWS = [e for e in json.loads((OLD / 'split.json').read_text()) if e['split'] == 'development_evaluation']
    KEEP = {r['id'] for r in json.loads((ROOT / 'old-retention-panel.json').read_text()) if r['preserve_correct_case']}
    assert len(KEEP) == 6
    ANCHOR = dict(PARENT_HASHES); OUT = a.output; PARENT = W
    scope = dict(globals()); scope.update(locals())
    exec(compile(definitions, str(helper), 'exec'), scope)
    # The inherited parser overescaped whitespace. Repair measurement only;
    # fail closed rather than silently treating unavailable headroom as safe.
    def memory():
        return memory_free(subprocess.check_output(['memory_pressure', '-Q'], text=True))
    scope.update(memory=memory, log=log)
    mx.set_memory_limit(6 * 1024**3); mx.set_cache_limit(256 * 1024**2)

    def parts(model, batch):
        return decision_loss_parts(model, batch, forward=forward_vlm_logits, mx=mx, nn=nn)

    def loss(model, batch):
        values = parts(model, batch)
        return .5 * (values['activity'] + values['cue'])

    def diagnostic(model, batches, label):
        rows = []; model.eval()
        for unit in FIT:
            values = parts(model, batches[unit['unit_id']]); mx.eval(values)
            rows.append(dict(id=unit['unit_id'], **{k: float(v.item()) for k, v in values.items()}))
        (OUT / ('field-loss-' + label + '.json')).write_text(json.dumps(rows, indent=2) + '\n')

    try:
        order = []
        for epoch in range(8):
            indices = list(range(6)); random.Random(42 + epoch).shuffle(indices); order.extend(indices)
        (OUT / 'training-order.json').write_text(json.dumps([FIT[i]['unit_id'] for i in order], indent=2) + '\n')
        original_order = json.loads((ROOT / 'experiment-run/training-order.json').read_text())
        assert original_order == [FIT[i]['unit_id'] for i in order]
        log('started', branch='field-balanced-v1', parent_hashes=ANCHOR, packet_sha256=PACKET_SHA,
            helper_sha256=HELPER_SHA, objective='0.5*meanCE(activity_value)+0.5*meanCE(cue_value)',
            runtime={k: __import__('importlib.metadata', fromlist=['version']).version(k) for k in ('mlx', 'mlx-vlm', 'numpy', 'transformers')})
        m, processor = scope['get_model'](CP); optimizer = scope['get_optimizer'](m, CP)
        assert int(optimizer.step.item()) == 152
        optimizer.learning_rate = 2e-5; mx.eval(optimizer.state)
        frozen_before = scope['frozen'](m); initial = scope['flat'](m.trainable_parameters())
        batches = {}; audit = []
        for unit in FIT:
            batch, metadata = scope['paired_batch'](processor, unit, 'control', scope['expected'](unit))
            ids = batch['input_ids'].tolist()[0]; n = len(ids) - metadata['supervised_tokens']
            target = json.dumps(scope['expected'](unit), separators=(',', ':'))
            completion = ids[n:]
            prefixes = [processor.tokenizer.decode(completion[:i], skip_special_tokens=False) for i in range(len(completion) + 1)]
            masks = decision_masks(target, prefixes, n)
            for key, mask in masks.items(): batch['decision_' + key] = mx.array([mask], dtype=mx.float32)
            assert all(all(not w or bool(c) for w, c in zip(mask, batch['completion_mask'].tolist()[0])) for mask in masks.values())
            metadata.update(target=target, value_token_counts={k: sum(v) for k, v in masks.items()},
                            decision_masks=masks, completion_ids=completion)
            audit.append(metadata); batches[unit['unit_id']] = batch
        (OUT / 'target-mask-audit.json').write_text(json.dumps(audit, indent=2) + '\n')
        fit = scope['evaluation'](m, processor, 'control', 'baseline-fit', FIT)
        assert scope['retention'](m, processor, 'control', 'baseline')
        diagnostic(m, batches, 'baseline')
        gradient_fn = nn.value_and_grad(m, loss); steps = []; stop = 'maximum_48_updates'; preserved = True
        mx.reset_peak_memory()
        for index in order:
            m.train(); unit = FIT[index]
            row = scope['step'](m, optimizer, batches[unit['unit_id']], gradient_fn)
            row.update(unit_id=unit['unit_id'], relative_update=len(steps) + 1); steps.append(row)
            (OUT / 'training-steps.json').write_text(json.dumps(steps, indent=2) + '\n')
            if len(steps) in (6, 12, 24, 48):
                fit = scope['evaluation'](m, processor, 'control', 'fit-after-' + str(len(steps)), FIT)
                diagnostic(m, batches, str(len(steps)))
                preserved = scope['retention'](m, processor, 'control', 'after-' + str(len(steps)))
                log('learning_check', updates=len(steps), same_six_preserved=preserved, latest_loss=row['loss'])
                if not preserved:
                    stop = 'same_case_retention_regression'; break
        null_ids = {u['unit_id'] for u in FIT if scope['expected'](u)['cue'] is None}
        fit_gate = preserved and all(r['complete'] for r in fit if r['id'] in null_ids | {'back-only-emily-bottom-hold-trunk'})
        checkpoint = scope['save'](m, optimizer, 'control')
        meta = json.loads((checkpoint / 'checkpoint.json').read_text()); meta.update(branch='field-balanced-v1', objective='equal_mean_activity_cue_values')
        (checkpoint / 'checkpoint.json').write_text(json.dumps(meta, indent=2) + '\n')
        terminal = scope['evaluation'](m, processor, 'control', 'terminal-development', DEV) if fit_gate else []
        unchanged = scope['frozen'](m) == frozen_before; assert unchanged
        assert all(digest(CP / name) == h for name, h in ANCHOR.items())
        trained = scope['flat'](m.trainable_parameters()); changed = sum(not np.array_equal(initial[k], trained[k]) for k in initial)
        assert changed > 0
        summary = dict(branch='field-balanced-v1', updates=len(steps), global_step=152 + len(steps), stop_reason=stop,
                       fit_null_complete=sum(r['complete'] for r in fit if r['id'] in null_ids), fit_null_total=len(null_ids),
                       held_specific_complete=next(r['complete'] for r in fit if r['id'] == 'back-only-emily-bottom-hold-trunk'),
                       same_six_preserved=preserved, fit_gate_passed=fit_gate, development_evaluated=bool(terminal),
                       development_complete=sum(r['complete'] for r in terminal), development_supported=sum(r['supported_cue'] for r in terminal),
                       development_unsupported=sum(r['unsupported_claim'] for r in terminal), frozen_base_unchanged=unchanged,
                       parent_unchanged=True, changed_adapter_tensors=changed, optimizer_seconds=sum(r['seconds'] for r in steps),
                       peak_mlx_bytes=max(r['peak_mlx_bytes'] for r in steps), incumbent='step152', product_accepted=False)
        saved = trained
        del m, processor, optimizer, gradient_fn, batches, initial, trained, batch
        gc.collect(); mx.clear_cache()
        m, processor = scope['get_model'](checkpoint)
        assert all(np.array_equal(saved[k], v) for k, v in scope['flat'](m.trainable_parameters()).items())
        summary['reload_exact'] = True
        summary['total_seconds'] = time.monotonic() - START
        (OUT / 'summary.json').write_text(json.dumps(summary, indent=2, allow_nan=False) + '\n')
        log('complete', result=summary, status='complete')
    except Exception as exc:
        log('failed', error=str(exc), traceback=traceback.format_exc(), status='failed')
        raise


if __name__ == '__main__':
    main()
