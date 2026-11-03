"""Freeze reviewed posture repairs and evaluation metadata; never load a model."""
import argparse
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import random

from mirrorcoach.packet_contract import posture_prompt, score_response, validate_schedule, validate_selection

HELPER_SHA = '97f679fe126b26795ffa23dbb8cc1927010490f4defa566956ab4d21b294e2dc'
SPLIT_SHA = 'd31481cabe32aaf6afad370d10ace4abb06341f305f2f56806a16aa4231c8915'
TRANSLATIONS = {
    'Flexiona las piernas y lleva la cadera hacia atrás.': 'Bend your legs and move your hips back.',
    'Baja flexionando las piernas y vuelve a subir extendiéndolas.':
        'Lower by bending your legs, then rise by straightening them.',
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def legacy_functions(path):
    if sha(path) != HELPER_SHA:
        raise ValueError('Legacy prompt helper changed')
    tree = ast.parse(Path(path).read_text())
    definitions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in {'prompt', 'context'}]
    if {n.name for n in definitions} != {'prompt', 'context'}:
        raise ValueError('Missing legacy prompt definitions')
    scope = {}
    # Definitions only: importing the old module would execute its training body.
    exec(compile(ast.Module(body=definitions, type_ignores=[]), str(path), 'exec'), scope)
    return scope['prompt']


def exposure_order(fit_ids, replay_ids, passes=2):
    result = []
    for index in range(passes):
        fit = list(fit_ids); replay = list(replay_ids)
        rng = random.Random(42 + index); rng.shuffle(fit); rng.shuffle(replay)
        # Each new/context task once per pass; replay spread across the pass.
        for new in fit:
            result.append(new)
            result.extend(replay[:5]); replay = replay[5:]
        result.extend(replay)
    return result


def build(a):
    if a.output.exists():
        raise FileExistsError('Refuse to overwrite a frozen packet')
    if sha(a.authority) != SPLIT_SHA:
        raise ValueError('Official source split changed')
    authority = json.loads(a.authority.read_text())
    sources = {r['source_id']: r for r in authority['roles']}
    audit_path = a.audit / 'reviewed-records.json'
    audit = json.loads(audit_path.read_text())['records']; by_id = {r['unit_id']: r for r in audit}
    exposed = {r['canonical_family'] for r in audit if r['historical_local_role'] == 'development_validation'}
    specs = json.loads(a.spec.read_text())
    rows = []; cases = []; repairs = []
    for spec in specs['repairs'] + specs['null_contexts'] + specs['diagnostics']:
        old = by_id[spec['unit_id']]
        if spec.get('disposition') == 'reference_only_excluded':
            repairs.append(dict(spec, source_id=old['source_id'], source_sha256=old['source_sha256'],
                                raw_transcript_sha256=old['raw_transcript_sha256'],
                                retained_frame_sha256s=[f['sha256'] for f in old['delivered_frames']],
                                historical_record_unchanged=True, optimizer_eligible=False))
            continue
        frames = [f for f in old['delivered_frames'] if f['view'] != 'torso']
        frames = [frames[i] for i in spec['frame_indices']]
        target = dict(activity=spec['activity'], cue=spec['cue'], correction=None, unknown=spec['unknown'])
        request = dict(exercise='standard bodyweight squat', mode=spec['mode'], focus=spec['focus'], actor=spec['actor'])
        row = dict(id=spec['unit_id'] + ':repaired-v1', unit_id=spec['unit_id'], source_id=old['source_id'],
                   source_sha256=old['source_sha256'], canonical_family=old['canonical_family'],
                   official_role=old['official_role'], local_role=spec['role'], frames=frames,
                   request=request, input_prompt=posture_prompt(request), target=target,
                   instruction_evidence=[{k:s[k] for k in ('id', 'start', 'end', 'text')} for s in old['native_instruction_windows']],
                   raw_transcript_path=old['raw_transcript_path'], raw_transcript_sha256=old['raw_transcript_sha256'],
                   source_clock_window=[frames[0]['source_pts_seconds'], frames[-1]['source_pts_seconds']],
                   shot_groups=spec.get('shot_groups', [list(range(len(frames)))]),
                   continuous_tempo_truth=False, necessary_correction_truth=False,
                   repair=spec['change'], student_input_excludes_source_evidence=True,
                   processor_verified=False, training_ready=False)
        if sorted(i for group in row['shot_groups'] for i in group) != list(range(len(frames))):
            raise ValueError('Shot groups must partition selected frame positions')
        validate_selection(row, old, authority, exposed)
        rows.append(row)
        case = dict(id=row['id'], accepted_activities=[spec['activity']],
                    accepted_cues=spec['accepted_cues'], accepted_unknowns=[spec['unknown'], None] if spec['activity'] != 'insufficient_view' else [spec['unknown']],
                    semantic_requirements=spec['meaning'], prohibited_additions=specs['prohibited_additions'],
                    evidence_unit=old['unit_id'], local_role=spec['role'])
        if not score_response(json.dumps(target), case)['complete']:
            raise ValueError('Frozen canonical target fails own contract')
        cases.append(case)
        if spec in specs['repairs']:
            repairs.append(dict(unit_id=old['unit_id'], disposition='repaired_posture_only',
                                frozen_id=row['id'], change=spec['change'], historical_record_unchanged=True))
    legacy_prompt = legacy_functions(a.legacy_helper)
    split_path = a.old / 'split.json'; receipt_path = a.old / 'input-cache-receipt.json'
    old_rows = json.loads(split_path.read_text()); cached = {r['id']:r for r in json.loads(receipt_path.read_text())}
    activity = json.loads((a.old / 'rubric.json').read_text())['activity_map']
    legacy = []; protected = []
    for old in old_rows:
        source = sources[old['source_id']]; cache = cached[old['id']]
        path = a.old / 'input-cache' / cache['cache_name']
        if sha(path) != cache['sha256'] or old['source_video_sha256'] != cache['source_video_sha256']:
            raise ValueError('Legacy cached input identity mismatch')
        cue = old['conditional_teaching_target']['cue']; translated = TRANSLATIONS.get(cue, cue)
        row = dict(id=old['id'], source_id=old['source_id'], canonical_family=source['source_family_id'],
                   canonical_source_sha256=source['sha256'], legacy_derivative_sha256=old['source_video_sha256'],
                   source_window_seconds=old['source_window_seconds'], input_cache_path=str(path), input_cache_sha256=cache['sha256'],
                   input_prompt=legacy_prompt(old, 'coach', 'en'),
                   target=dict(activity=activity[old['activity_state']], cue=translated, correction=None, unknown='Necessary correction is not established.'),
                   original_target_language=old['target_language'], original_cue=cue,
                   translation_applied=translated != cue, task='coach', target_language='en')
        if old['split'] == 'train':
            if source['assigned_role'] != 'training_pool' or source['source_family_id'] in exposed:
                raise ValueError('Replay source not optimizer eligible')
            legacy.append(row)
        else:
            if old['split'] != 'development_evaluation' or source['assigned_role'] != 'development_diagnostic':
                raise ValueError('Protected monitoring identity changed')
            protected.append(dict(id=old['id'], source_id=old['source_id'], input_prompt=row['input_prompt'],
                                  input_cache_path=str(path), input_cache_sha256=cache['sha256'],
                                  expected_activity=activity[old['activity_state']], optimizer_eligible=False))
    panel = json.loads(a.retention.read_text())
    keep = [r['id'] for r in panel if r['preserve_correct_case']]
    if len(legacy) != 38 or len(protected) != 8 or len(keep) != 6 or len(repairs) != 8:
        raise ValueError('Frozen historical or repair counts changed')
    fit_ids = [r['id'] for r in rows if r['local_role'] == 'fit']; replay_ids = [r['id'] for r in legacy]
    order = exposure_order(fit_ids, replay_ids)
    validate_schedule(order, fit_ids, replay_ids, [r['id'] for r in protected], 2)
    packet = dict(version='repaired-task-v1', status='frozen_metadata_pending_model_preflight_and_user_review',
                  model_calls=0, optimizer_updates=0, source_split_sha256=SPLIT_SHA, records=rows, replay=legacy,
                  protected_monitoring=protected, preserve_exact_six=keep,
                  preserve_standing_silence=['xsjkOnpLuFg-3-7', 'xsjkOnpLuFg-20-24'])
    summary = dict(repairs=8, repaired_posture_examples=7, reference_only_exclusions=1,
                   fit_new_context_rows=len(fit_ids), positive_fit_rows=7, null_fit_rows=2,
                   replay_rows=len(legacy), training_rows_per_pass=len(fit_ids)+len(legacy),
                   training_sources=len({r['source_id'] for r in rows if r['local_role']=='fit'} | {r['source_id'] for r in legacy}),
                   training_families=len({r['canonical_family'] for r in rows if r['local_role']=='fit'} | {r['canonical_family'] for r in legacy}),
                   exposed_coaching_diagnostic_rows=sum(r['local_role']=='exposed_diagnostic' for r in rows),
                   protected_monitoring_rows=len(protected), exact_previously_correct_rows=len(keep),
                   translated_replay_cues=sum(r['translation_applied'] for r in legacy),
                   frame_counts=dict(Counter(len(r['frames']) for r in rows if r['local_role']=='fit')),
                   passes=2, max_updates=len(order), old_new_exposures_per_row=2,
                   model_calls=0, optimizer_updates=0, processor_verified=False)
    a.output.mkdir(parents=True)
    outputs = {'packet.json':packet, 'posture-rubric.json':dict(version='posture-rubric-v1', cases=cases),
               'repair-ledger.json':repairs, 'training-order.json':order, 'summary.json':summary}
    for name, value in outputs.items():
        (a.output/name).write_text(json.dumps(value, indent=2, ensure_ascii=False)+'\n')
    lock = dict(version='repaired-task-freeze-v1', inputs={str(p):sha(p) for p in
                (a.spec,a.authority,audit_path,split_path,receipt_path,a.old/'rubric.json',a.retention,a.legacy_helper)},
                outputs={name:sha(a.output/name) for name in outputs},
                generator_sha256=sha(Path(__file__)), contract_code_sha256=sha(Path(__file__).resolve().parents[1]/'mirrorcoach/packet_contract.py'))
    (a.output/'freeze-lock.json').write_text(json.dumps(lock,indent=2)+'\n')
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('audit','authority','spec','old','retention','legacy-helper','output'):
        p.add_argument('--'+name,type=Path,required=True)
    print(json.dumps(build(p.parse_args()),indent=2))


if __name__ == '__main__':
    main()
