import pytest

from scripts.evaluate_coaching_batch import compile_one
from test_actionable_coach import profile
from test_contextual_coach import reports, target


def job(visual):
    return {'context': 'marine_full_squat', 'label': 'test', 'evidence_plan': {},
            'source_foot_coverage': {'source_video_sha256': visual['source_video_sha256'],
                                     'sheet_sha256': visual.get('sheet_sha256'), 'foot_anchors_supported': True}}


def test_batch_adapter_retains_specific_actions_and_diagnostics():
    n, v = reports()
    v['sheet_sha256'] = 'test-sheet'
    r = compile_one(n, v, job(v), target(), profile())
    assert r['speech_policy'] == 'specific_actions_v1'
    assert r['knee_range']['tempo_seconds']
    assert r['evidence_plan'] == {}


def test_invalid_observer_enum_is_not_silently_normalized():
    n, v = reports(); v['observations']['feet']['same_surface'] = 'same'
    with pytest.raises(ValueError): compile_one(n, v, job(v), target(), profile())
