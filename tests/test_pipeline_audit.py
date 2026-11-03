import copy
import pytest
from mirrorcoach.pipeline_audit import audit_unit, attach_visual_review


def fixtures():
    unit = {'unit_id': 'one', 'source_id': 's', 'source_sha256': 'h',
            'visual_window_source_seconds': [30., 35.], 'target': {'activity': 'squat_hold', 'cue': 'Keep your torso steady.'},
            'original_instruction_windows': [{'start': 10., 'end': 15., 'text': 'Hold your torso steady.'}],
            'training_input': {'task': 'Observe.', 'frames': [{'source_pts_seconds': t, 'sha256': str(t)} for t in (30., 32., 34.)]}}
    authority = {'roles': [{'source_id': 's', 'sha256': 'h', 'assigned_role': 'training_pool', 'source_family_id': 'f'}]}
    return unit, authority


def test_earlier_instruction_is_preserved_not_relabelled_as_visual_time():
    unit, authority = fixtures(); r = audit_unit(unit, authority)
    assert r['native_instruction_windows'][0]['start'] == 10.
    assert r['visual_source_seconds'] == [30., 35.]
    assert not r['native_instruction_overlaps_visual'] and r['prior_instruction_gap_seconds'] == 15.
    assert r['training_ready'] is False


def test_final_sources_and_changed_hashes_fail_closed():
    u, a = fixtures(); a['roles'][0]['assigned_role'] = 'final_test'
    with pytest.raises(ValueError): audit_unit(u, a)
    a['roles'][0].update(assigned_role='training_pool', sha256='different')
    with pytest.raises(ValueError): audit_unit(u, a)


def test_unordered_or_outside_frames_cannot_pass_timing():
    u, a = fixtures(); u['training_input']['frames'][0]['source_pts_seconds'] = 40.
    with pytest.raises(ValueError): audit_unit(u, a)
    u, a = fixtures(); u['training_input']['frames'][0]['source_pts_seconds'] = 29.
    with pytest.raises(ValueError): audit_unit(u, a)


def test_duplicate_views_do_not_count_as_extra_source_instants():
    u, a = fixtures(); frames = u['training_input']['frames']
    u['control_streams'] = [{'frames': frames}, {'frames': copy.deepcopy(frames)}]
    r = audit_unit(u, a)
    assert r['duplicated_full_body_stream'] and r['unique_instants'] == 3


def test_metadata_alone_or_a_review_never_auto_admits_training():
    u, a = fixtures(); r = audit_unit(u, a)
    with pytest.raises(ValueError): attach_visual_review(r, {'decision': 'candidate_with_explicit_context'})
    r['delivered_frames'] = [{'sha256': 'frame'}]
    r = attach_visual_review(r, {'reviewed_frame_sha256s': ['frame'], 'visible_evidence': 'Standing still.',
                               'decision': 'needs_revision', 'reason': 'Task asks motion-only coaching.'})
    assert not r['training_ready'] and r['visual_review_status'] == 'reviewed'


def test_review_cannot_bind_different_or_missing_evidence():
    u, a = fixtures(); r = audit_unit(u, a)
    review = {'reviewed_frame_sha256s': ['other'], 'visible_evidence': 'Standing.',
              'decision': 'needs_revision', 'reason': 'Context missing.'}
    with pytest.raises(ValueError): attach_visual_review(r, review)
    r['delivered_frames'] = [{'sha256': 'frame'}]
    with pytest.raises(ValueError): attach_visual_review(r, review)
