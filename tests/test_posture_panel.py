import pytest
from mirrorcoach.posture_panel import admission,validate_source_plan


def fixture():
    slots=['opportunity_candidate']*6+['acceptable_variation']*2+['standing_transition','insufficient_view']
    return dict(cases=[dict(id=str(i),slot=s,source_role='training_pool',source_window_seconds=[i*3,i*3+2],source_sha256=str(i//2),correction_needed=None if i<6 or s=='insufficient_view' else False,visible_correction_evidence=False,label_status='unresolved' if i<6 else 'supported',expected_decision=None if i<6 else 'insufficient_evidence' if s=='insufficient_view' else 'no_adjustment') for i,s in enumerate(slots)])


def test_ten_cases_do_not_fabricate_positive_opportunities():
    result=admission(fixture())
    assert result['case_count']==10 and result['unique_recordings']==5
    assert result['correction_opportunities_admitted']==0
    assert result['ready_for_model_testing'] is False


def test_source_instruction_without_visible_evidence_cannot_be_positive():
    p=fixture();p['cases'][0].update(correction_needed=True,label_status='supported')
    with pytest.raises(ValueError,match='Narration'):admission(p)
    for c in p['cases'][:6]:c.update(correction_needed=True,label_status='supported',visible_correction_evidence=True)
    assert admission(p)['ready_for_model_testing'] is True


def test_sealed_duplicate_or_unbounded_inputs_rejected():
    p=fixture();p['cases'][0]['source_role']='sealed_final'
    with pytest.raises(ValueError):admission(p)
    with pytest.raises(ValueError):validate_source_plan([dict(id='same',start=0,end=2)]*10)
    cases=[dict(id=str(i),start=0,end=7) for i in range(10)]
    with pytest.raises(ValueError,match='60'):validate_source_plan(cases)


def test_unresolved_controls_and_renamed_duplicate_window_cannot_pass():
    p=fixture()
    for c in p['cases'][:6]:c.update(correction_needed=True,label_status='supported',visible_correction_evidence=True)
    p['cases'][6]['label_status']='unresolved'
    assert admission(p)['ready_for_model_testing'] is False
    p=fixture();p['cases'][1]['source_window_seconds']=p['cases'][0]['source_window_seconds']
    with pytest.raises(ValueError,match='duplicate'):admission(p)
