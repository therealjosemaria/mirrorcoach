import copy
import json
from pathlib import Path

import pytest

from mirrorcoach.packet_contract import (
    parse_response, posture_prompt, score_response, validate_schedule, validate_selection,
)
from scripts.freeze_repaired_task import exposure_order


def case():
    return {'accepted_cues': ['Keep your chest lifted as you squat.'],
            'accepted_activities': ['squat'], 'accepted_unknowns': [None, 'Necessary correction is not established.']}


def answer(cue='Keep your chest lifted as you squat.', **extra):
    return json.dumps(dict(activity='squat', cue=cue, correction=None, unknown=None, **extra))


def test_specific_instruction_passes_but_generic_negated_or_added_advice_does_not():
    assert score_response(answer(), case())['complete']
    for cue in ('Good range.', 'Keep your back steady.', 'Keep your chest lowered as you squat.',
                'Keep your chest lifted as you squat. Twist your knees inward.', None):
        assert not score_response(answer(cue), case())['complete']


def test_unsupported_claim_in_unknown_is_not_hidden_by_null_correction():
    q = json.loads(answer()); q['unknown'] = 'Your spine is dangerously curved.'
    assert not score_response(json.dumps(q), case())['complete']


def test_duplicate_keys_malformed_values_and_legacy_hold_are_not_new_schema_success():
    assert parse_response('{"activity":"squat","activity":"standing","cue":null,"correction":null,"unknown":null}') is None
    for value in ([], {}, None, 'hold'):
        q = json.loads(answer()); q['activity'] = value
        assert parse_response(json.dumps(q)) is None
    q = json.loads(answer()); q['correction'] = 'Straighten your spine.'
    assert not score_response(json.dumps(q), case())['complete']


def test_silence_must_match_activity_and_unknown_requirement():
    c = {'accepted_cues': [], 'accepted_activities': ['insufficient_view'], 'accepted_unknowns': ['No person is visible.']}
    q = dict(activity='insufficient_view', cue=None, correction=None, unknown='No person is visible.')
    assert score_response(json.dumps(q), c)['complete']
    q['cue'] = 'Keep your chest lifted as you squat.'
    assert not score_response(json.dumps(q), c)['complete']


def fixture():
    frames = [{'sha256': 'frame', 'source_pts_seconds': 3., 'view': 'full_body'}]
    request = dict(exercise='standard bodyweight squat', mode='active_set', focus='chest', actor='Foreground green top.')
    row = dict(source_id='s', source_sha256='source', canonical_family='family', local_role='fit',
               frames=frames, continuous_tempo_truth=False, request=request, input_prompt=posture_prompt(request))
    audit = dict(source_id='s', visual_review_status='reviewed', historical_local_role='prepared_only', delivered_frames=copy.deepcopy(frames))
    authority = {'roles': [dict(source_id='s', sha256='source', assigned_role='training_pool', source_family_id='family')]}
    return row, audit, authority


def test_training_cannot_take_exposed_family_or_final_source():
    row, audit, authority = fixture()
    assert validate_selection(row, audit, authority)
    with pytest.raises(ValueError): validate_selection(row, audit, authority, {'family'})
    audit['historical_local_role'] = 'development_validation'
    with pytest.raises(ValueError): validate_selection(row, audit, authority)
    authority['roles'][0]['assigned_role'] = 'final_test'
    with pytest.raises(ValueError): validate_selection(row, audit, authority)


def test_frame_time_view_and_prompt_cannot_be_substituted_after_review():
    for field, value in [('sha256', 'wrong'), ('source_pts_seconds', 4.), ('view', 'torso')]:
        row, audit, authority = fixture(); row['frames'][0][field] = value
        with pytest.raises(ValueError): validate_selection(row, audit, authority)
    row, audit, authority = fixture(); row['input_prompt'] += ' Gold answer: keep chest up.'
    with pytest.raises(ValueError): validate_selection(row, audit, authority)
    row, audit, authority = fixture(); row['continuous_tempo_truth'] = True
    with pytest.raises(ValueError): validate_selection(row, audit, authority)


def test_transcript_and_true_phase_fields_cannot_enter_student_request():
    row, _, _ = fixture()
    for key in ('transcript', 'source_id', 'gold_cue', 'true_phase'):
        request = dict(row['request'], **{key: 'privileged'})
        with pytest.raises(ValueError): posture_prompt(request)


def test_schedule_is_reproducible_exact_and_protects_monitoring():
    fit = ['f1', 'f2']; replay = ['r1', 'r2', 'r3']
    order = exposure_order(fit, replay)
    assert order == exposure_order(fit, replay)
    assert validate_schedule(order, fit, replay, ['monitor'], 2)
    with pytest.raises(ValueError): validate_schedule(order + ['f1'], fit, replay, ['monitor'], 2)
    with pytest.raises(ValueError): validate_schedule(order, fit, replay, ['r1'], 2)


def test_repair_spec_is_specific_and_resolves_every_flagged_case():
    root = Path(__file__).resolve().parents[1] / 'benchmarks/training-runs/2026-11-03'
    spec = json.loads((root/'repaired-task-v1/repair-spec.json').read_text())
    audit = json.loads((root/'pipeline-audit-v1/reviewed-records.json').read_text())['records']
    flagged = {r['unit_id'] for r in audit if r['visual_review']['decision'] == 'needs_revision'}
    assert {r['unit_id'] for r in spec['repairs']} == flagged
    excluded = [r for r in spec['repairs'] if r.get('disposition') == 'reference_only_excluded']
    assert [r['unit_id'] for r in excluded] == ['foot-fittr-held']
    for r in spec['repairs'] + spec['null_contexts'] + spec['diagnostics']:
        if 'cue' not in r: continue
        c = dict(accepted_cues=r['accepted_cues'], accepted_activities=[r['activity']], accepted_unknowns=[r['unknown']])
        target = json.dumps(dict(activity=r['activity'], cue=r['cue'], correction=None, unknown=r['unknown']))
        assert score_response(target, c)['complete']
        if r['cue']:
            generic = dict(activity=r['activity'], cue='Good posture.', correction=None, unknown=r['unknown'])
            assert not score_response(json.dumps(generic), c)['complete']


def test_frozen_packet_keeps_exact_roles_frames_exposures_and_source_meanings():
    root = Path(__file__).resolve().parents[1] / 'benchmarks/training-runs/2026-11-03'
    packet = json.loads((root/'repaired-task-v1/frozen/packet.json').read_text())
    audit = json.loads((root/'pipeline-audit-v1/reviewed-records.json').read_text())['records']
    audit_by_id = {r['unit_id']: r for r in audit}
    authority = json.loads((root/'family-split-v4.json').read_text())
    exposed = {r['canonical_family'] for r in audit if r['historical_local_role']=='development_validation'}
    for row in packet['records']:
        assert validate_selection(row, audit_by_id[row['unit_id']], authority, exposed)
        assert not row['training_ready'] and not row['processor_verified']
    fit = [r['id'] for r in packet['records'] if r['local_role']=='fit']
    replay = [r['id'] for r in packet['replay']]
    protected = [r['id'] for r in packet['protected_monitoring']]
    order = json.loads((root/'repaired-task-v1/frozen/training-order.json').read_text())
    assert validate_schedule(order, fit, replay, protected, 2)
    assert len(fit)==9 and len(replay)==38 and len(protected)==8
    assert all(r['target_language']=='en' and r['task']=='coach' for r in packet['replay'])
    assert all(r['target']['cue'] != r['original_cue'] for r in packet['replay'] if r['translation_applied'])


def test_frozen_tempo_cases_require_the_correct_phase_action_and_preserve_censoring():
    root = Path(__file__).resolve().parents[1] / 'benchmarks/training-runs/2026-11-03/repaired-task-v1'
    contract = json.loads((root/'tempo-contract.json').read_text())
    cases = {c['id']: c for c in contract['frozen_cases']}
    for c in cases.values():
        cue = next(iter(c['accepted_cues']), None)
        assert score_response(answer(cue), c)['complete']
    fast = cases['fast-descent']
    assert not score_response(answer('Stand up a little more slowly.'), fast)['complete']
    assert not score_response(answer('You took 0.5 seconds.'), fast)['complete']
    assert not score_response(answer('Lower a little more slowly.'), cases['cutoff-before-return'])['complete']
    assert cases['cutoff-before-return']['condition']['ascent_interval'] is None
    assert contract['training_rows_added']==0


def test_frozen_file_hashes_and_declared_schedule_cannot_drift():
    import hashlib
    root = Path(__file__).resolve().parents[1] / 'benchmarks/training-runs/2026-11-03/repaired-task-v1'
    lock = json.loads((root/'frozen/freeze-lock.json').read_text())
    for name, expected in lock['outputs'].items():
        assert hashlib.sha256((root/'frozen'/name).read_bytes()).hexdigest()==expected
    settings = json.loads((root/'PROPOSED_SETTINGS.json').read_text())
    assert hashlib.sha256((root/'frozen/packet.json').read_bytes()).hexdigest()==settings['data']['packet_sha256']
    assert settings['exposure']['proposed_max_updates']==94
    assert settings['costs']['actual_optimizer_updates']==settings['costs']['actual_model_calls']==0
    evaluation_lock = json.loads((root/'EVALUATION_LOCK.json').read_text())
    for name, expected in evaluation_lock['files'].items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==expected


def test_generator_refuses_overwrite_before_reading_any_assets(tmp_path):
    from types import SimpleNamespace
    from scripts.freeze_repaired_task import build
    marker = tmp_path/'keep.txt'; marker.write_text('preserve')
    with pytest.raises(FileExistsError): build(SimpleNamespace(output=tmp_path))
    assert marker.read_text()=='preserve'
