import copy
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('admission', Path(__file__).parents[1] / 'scripts/audit_training_manifest.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def sample():
    review = {'status': 'verified', 'reviewer': 'unit-test-fixture-only', 'evidence': 'fixture://not-real-labels'}
    return {'minimum_people': 1, 'clips': [{
        'id': 'example', 'person_id': 'p1', 'recording_id': 'r1', 'split': 'pilot',
        'sha256': 'a' * 64, 'source_url': 'https://example.com',
        'permission': {'training': 'allowed', 'evidence': 'fixture://permission'},
        'duration_seconds': 10, 'timing_basis': 'verified_source_timestamps',
        'quality_review': {'reviewer': 'unit-test-fixture-only'},
        'annotations': {kind: {'review': copy.deepcopy(review),
                              'intervals': [{'start': 1, 'end': 4}],
                              'reviewed_fault_types': ['fixture-fault']}
                        for kind in ['phases', 'repetitions', 'faults']}}]}


def test_accepts_complete_record_and_empty_reviewed_fault_intervals():
    data = sample()
    data['clips'][0]['annotations']['faults']['intervals'] = []
    assert module.audit(data) == []


def test_rejects_empty_or_insufficient_people():
    assert module.audit({'clips': []}) == ['No admitted motion clips']
    data = sample(); data['minimum_people'] = 4
    assert any('coverage' in x for x in module.audit(data))


def test_rejects_undefined_rights_and_unreviewed_faults():
    data = sample()
    data['clips'][0]['permission']['training'] = 'unresolved'
    data['clips'][0]['annotations']['faults']['review']['status'] = 'proposed'
    errors = module.audit(data)
    assert any('permission' in x for x in errors)
    assert any('faults review unresolved' in x for x in errors)


def test_rejects_timestamp_errors_and_unverified_speed():
    data = sample()
    data['clips'][0]['timing_basis'] = 'edited-playback-unknown'
    data['clips'][0]['annotations']['phases']['intervals'][0]['end'] = 11
    errors = module.audit(data)
    assert any('source timing' in x for x in errors)
    assert any('outside clip' in x for x in errors)
    data['clips'][0]['duration_seconds'] = float('nan')
    assert any('finite duration' in x for x in module.audit(data))


def test_rejects_cross_split_people_and_duplicate_media():
    data = sample()
    second = copy.deepcopy(data['clips'][0]); second['id'] = 'other'; second['split'] = 'test'
    data['clips'].append(second)
    errors = module.audit(data)
    assert any('crosses splits' in x for x in errors)
    assert any('duplicate media' in x for x in errors)
