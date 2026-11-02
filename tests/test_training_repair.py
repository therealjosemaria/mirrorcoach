import copy
import pytest
from mirrorcoach.training_repair import apply_subject_scope, validate_repaired_examples

ROLES = [dict(source_id='source',source_family_id='family',assigned_role='training_pool')]

def example():
    return dict(id='row',kind='replay',record=dict(source_id='source',source_family='family'),repair=dict(review_status='admitted',subject_identity_confidence='reviewed_unique',subject_wording='the person in a grey shirt on the right',temporal_scope='whole_interval_activity',phase_annotation_kind='movement_episode',evidence_sha256='a'*64))

def test_neutral_subject_without_answer_leak():
    e=example();p=apply_subject_scope('Focus on the demonstrator,not reflections or another coach. Selected task:bodyweight.',e['repair'])
    assert 'grey shirt on the right' in p and 'not only its final frame' in p
    assert 'another coach' not in p
    with pytest.raises(ValueError):apply_subject_scope('',dict(subject_wording='the squatting person'))

@pytest.mark.parametrize('change', ['excluded','unresolved','single_phase','missing_evidence','unknown_source','family_mismatch','heldout'])
def test_fail_closed_review_and_split(change):
    e=example();roles=copy.deepcopy(ROLES)
    if change=='excluded':e['repair']['review_status']='excluded'
    if change=='unresolved':e['repair']['subject_identity_confidence']='uncertain'
    if change=='single_phase':e['repair']['phase_annotation_kind']='descent_only_unverified'
    if change=='missing_evidence':e['repair']['evidence_sha256']=''
    if change=='unknown_source':e['record']['source_id']='unassigned'
    if change=='family_mismatch':e['record']['source_family']='other'
    if change=='heldout':roles[0]['assigned_role']='final_test'
    with pytest.raises(ValueError):validate_repaired_examples([e],roles)

def test_duplicate_and_restored_hold_protection():
    e=example();assert validate_repaired_examples([e],ROLES)==[e]
    with pytest.raises(ValueError):validate_repaired_examples([e,copy.deepcopy(e)],ROLES)
    e.update(restored_hold=True);e['record'].update(activity_state='squat_hold_instruction',conditional_teaching_target=dict(cue=None));e['repair']['phase_annotation_kind']='held_pose_only'
    assert validate_repaired_examples([e],ROLES)==[e]
    e['record']['conditional_teaching_target']['cue']='Lower more'
    with pytest.raises(ValueError):validate_repaired_examples([e],ROLES)
