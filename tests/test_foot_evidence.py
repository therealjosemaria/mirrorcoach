import pytest
from mirrorcoach.foot_evidence import validate_foot_evidence


def record(cue=None, feet='not_visible', role='visibility_contrast'):
    # Identity of the historical actual eight-frame FoQ model cache,not its source.
    digest='5ec24fd59e78f72aba2b3d92c19bb22ce3a573c3b90ff5f896998b2ff2289e3c'
    return dict(input_fingerprint=digest,input_frame_ids=list(range(8)),supervised_target=dict(cue=cue),foot_input_evidence=dict(input_fingerprint=digest,role=role,frames=[dict(frame_id=i,feet=feet) for i in range(8)]))


def test_historical_invisible_feet_null_target_is_retained():
    r=record();assert validate_foot_evidence(r) is r


def test_invisible_feet_positive_cue_is_rejected():
    r=record('Stand with feet hip-width apart.');
    with pytest.raises(ValueError,match='Non-null foot cue'):validate_foot_evidence(r)


def test_visible_context_can_correctly_have_no_cue():
    assert validate_foot_evidence(record(None,'both','context_contrast'))


def test_instruction_is_not_silently_an_observed_reference():
    r=record('Place your feet shoulder-width apart.','both','instruction')
    assert validate_foot_evidence(r)
    with pytest.raises(ValueError,match='Instruction alone'):validate_foot_evidence(r,require_demonstration=True)


def test_post_crop_input_identity_requires_new_review():
    r=record();r['input_fingerprint']='a'*64
    with pytest.raises(ValueError,match='actual model input'):validate_foot_evidence(r)


def test_missing_last_frame_review_fails():
    r=record();r['foot_input_evidence']['frames'].pop()
    with pytest.raises(ValueError,match='exactly'):validate_foot_evidence(r)


def test_width_reference_requires_both_feet_witness():
    r=record('Maintain this stance.','partial','demonstrated_reference');r['foot_input_evidence'].update(observed_attribute='Visible established stance',attribute='stance_width',attribute_frame_ids=[0])
    with pytest.raises(ValueError,match='both-feet'):validate_foot_evidence(r,require_demonstration=True)
    r['foot_input_evidence']['frames'][0]['feet']='both';assert validate_foot_evidence(r,require_demonstration=True)


def test_contact_instruction_does_not_claim_pressure_or_full_width():
    r=record('Keep your visible foot flat.','partial','demonstrated_reference');r['foot_input_evidence'].update(observed_attribute='Foot-floor interface visible',attribute='ground_contact',attribute_frame_ids=[0]);assert validate_foot_evidence(r,require_demonstration=True)


def test_raw_source_target_does_not_replace_actual_supervision():
    r=record();r['target']={'cue':'Stand with feet apart.'};assert validate_foot_evidence(r)
    del r['supervised_target']
    with pytest.raises(ValueError,match='actual supervised target'):validate_foot_evidence(r)
