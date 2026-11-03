"""Two frozen base-only generations using the exact historical posture builder."""
import argparse
import ast
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import time

from mirrorcoach.packet_contract import score_response
from mirrorcoach.repaired_run import grid_check, isolated_helpers, relative_ticks, sha
from scripts.audit_instruction_pipeline import checked_member
from scripts.training.run_field_balanced_pilot import memory_free
from scripts.training.run_repaired_task import verify_pixels


def packet_builder(path, expected, scope):
    """Compile only the pinned nested input builder, never its training main."""
    if sha(path) != expected:
        raise ValueError('Historical builder changed')
    main = next(n for n in ast.parse(Path(path).read_text()).body
                if isinstance(n, ast.FunctionDef) and n.name == 'main')
    nodes = [n for n in main.body if isinstance(n, ast.FunctionDef) and n.name == 'new_batch']
    if len(nodes) != 1:
        raise ValueError('Exactly one historical input builder required')
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), 'exec'), scope)
    return scope['new_batch']


def checked_cases(packet, ids):
    if len(ids) != 2 or len(set(ids)) != 2:
        raise ValueError('Exactly two distinct frozen cases required')
    selected = {r['id']: r for r in packet['records'] if r['id'] in ids}
    if set(selected) != set(ids) or any(r['official_role'] != 'training_pool' or r['local_role'] != 'fit' for r in selected.values()):
        raise ValueError('Only the two historical fit cases are eligible')
    return [selected[key] for key in ids]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[2]
    card = json.loads((args.root/'CARD.json').read_text())
    if (args.root/'RUN_LOCK.json').exists():
        raise FileExistsError('No repeated probe')
    for name, expected in card['anchors'].items():
        if sha(repo/name) != expected:
            raise ValueError('Frozen dependency changed: '+name)
    historical = repo/'benchmarks/training-runs/2026-11-03'
    packet = json.loads((historical/card['input_packet']).read_text())
    rows = checked_cases(packet, card['cases'])
    rubric = {r['id']:r for r in json.loads((historical/card['rubric']).read_text())['cases']}
    old = {r['id']:r for r in json.loads((historical/card['reference_baseline']).read_text())}
    receipts = {r['id']:r for r in json.loads((historical/'repaired-task-run-v1/evidence/processor-mask-receipts.compact.json').read_text())}
    settings = json.loads((historical/'repaired-task-v1/PROPOSED_SETTINGS.json').read_text())
    base = args.workspace/'training_smoke_2026-11-02/base/qwen3-vl-2b-4bit'
    if sha(base/'model.safetensors') != settings['base']['model_sha256']:
        raise ValueError('Base identity changed')
    start = time.monotonic()
    def write(name, value):
        (args.root/name).write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')
    def guard():
        if time.monotonic()-start > card['max_active_seconds']:
            raise RuntimeError('Run time cap reached')
        if memory_free(subprocess.check_output(['memory_pressure','-Q'],text=True)) < card['minimum_memory_free_percent']:
            raise RuntimeError('Memory guard')
    write('RUN_LOCK.json',dict(card_sha256=sha(args.root/'CARD.json'),runner_sha256=sha(__file__),generations=0))
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
    import numpy as np
    from PIL import Image, ImageOps
    import mlx.core as mx
    from mlx.utils import tree_flatten
    from mlx_vlm.utils import load, prepare_inputs
    from mlx_vlm import generate
    audit = historical/'pipeline-audit-v1'
    audits = {r['unit_id']:r for r in json.loads((audit/'reviewed-records.json').read_text())['records']}
    origins = {r['id']:r for r in json.loads((audit/'selection.json').read_text())['packets']}
    for row in rows:
        origin=origins[audits[row['unit_id']]['packet_id']]
        if sha(origin['path']) != origin['sha256'] or ('frame_bundle' in origin and sha(origin['frame_bundle']) != origin['frame_bundle_sha256']):
            raise ValueError('Historical delivery changed')
    mx.set_memory_limit(card['mlx_memory_bytes']); mx.set_cache_limit(card['cache_bytes']); mx.random.seed(card['seed'])
    scope=dict(globals()); scope.update(locals())
    helper=repo/'scripts/training/run_paired_torso_pilot.py'
    isolated_helpers(helper,card['anchors'][str(helper.relative_to(repo))],{'gen','frozen'},scope)
    builder=repo/'scripts/training/run_repaired_task.py'
    make=packet_builder(builder,card['anchors'][str(builder.relative_to(repo))],scope)
    guard()
    model,processor=load(str(base),lazy=False,trust_remote_code=False,local_files_only=True)
    model.freeze(); model.eval()
    if list(tree_flatten(model.trainable_parameters())):
        raise ValueError('Base must have zero trainable tensors')
    before=scope['frozen'](model); results=[]; stop='two_fixed_calls_completed'
    for row in rows:
        guard()
        _,batch,meta=make(processor,row)
        expected=receipts[row['id']]
        for field in ('grid','frame_receipts','source_ticks','temporal_centers_seconds','prompt_sha256','decoded_prefix'):
            if meta[field] != expected[field]:
                raise ValueError('Historical input mismatch: '+field)
        write('preflight-'+row['unit_id']+'.json',meta)
        raw,seconds=scope['gen'](model,processor,batch)
        scores=score_response(raw,rubric[row['id']])
        results.append(dict(id=row['id'],text=raw,seconds=seconds,**scores,cached_step152=old[row['id']]))
        write('responses.json',results); print(json.dumps(results[-1]),flush=True)
        if not scores['format_valid'] or scores['correction_null'] is False:
            stop='invalid_or_asserted_correction'; break
        if scores['cue_status']=='unverified_or_unsupported' and json.loads(raw)['cue'] is not None:
            stop='unverified_or_unsupported_instruction'; break
    unchanged=scope['frozen'](model)==before and sha(base/'model.safetensors')==settings['base']['model_sha256']
    if not unchanged:
        raise ValueError('Inference changed weights')
    write('summary.json',dict(generations=len(results),complete=sum(r['complete'] for r in results),passed=len(results)==2 and all(r['complete'] for r in results),stop=stop,parameters_unchanged=unchanged,training_updates=0,elapsed_seconds=time.monotonic()-start))


if __name__ == '__main__':
    main()
