import pytest

from mirrorcoach.feedback import FeedbackPlanner


def cycle(t=2.):
    return {'generated_at':t,'source_frame_time_max':t,'fully_bounded_cycle':True,
            'refined_boundaries':{'standing_reached':t},
            'refined_durations_seconds':{'descent':1.,'bottom_hold':0.,'ascent':1.,'total':2.}}


def test_unverified_activity_and_posture_never_get_unearned_advice():
    result=FeedbackPlanner().plan(cycle(),now=2.)
    assert result['status']=='activity_unverified' and result['spoken_text'] is None
    assert 'lowering 1.0' in result['diagnostic_tempo_proposal']
    assert result['posture_correction'] is None


def test_confirmed_activity_gets_measured_tempo_only_with_cooldown():
    planner=FeedbackPlanner()
    first=planner.plan(cycle(),now=2.,activity_confirmed=True)
    assert first['status']=='descriptive_tempo_only'
    assert 'Estimated lowering 1.0, rising 1.0 seconds.'==first['spoken_text']
    assert planner.plan(cycle(),now=2.,activity_confirmed=True)['status']=='duplicate_cycle'
    assert planner.plan(cycle(3.),now=3.,activity_confirmed=True)['status']=='speech_cooldown'
    assert planner.plan(cycle(9.),now=9.,activity_confirmed=True)['spoken_text']


def test_stale_future_incomplete_and_nonmonotonic_feedback_rejected():
    assert FeedbackPlanner().plan(cycle(),now=3.,activity_confirmed=True)['status']=='stale_evidence'
    assert FeedbackPlanner().plan(cycle(),now=1.)['status']=='invalid_or_future_evidence'
    bad={**cycle(),'source_frame_time_max':3.}
    assert FeedbackPlanner().plan(bad,now=2.)['status']=='invalid_or_future_evidence'
    assert FeedbackPlanner().plan({**cycle(),'fully_bounded_cycle':False},now=2.)['status']=='incomplete_or_invalid_cycle'
    planner=FeedbackPlanner();planner.plan(cycle(),now=2.)
    with pytest.raises(ValueError):planner.plan(cycle(),now=1.)


def test_recent_report_cannot_make_old_or_invalid_motion_fresh():
    old={**cycle(3.4375),'refined_boundaries':{'standing_reached':1.6875}}
    assert FeedbackPlanner().plan(old,now=3.4375,activity_confirmed=True)['status']=='stale_motion_evidence'
    for endpoint in (None,float('nan'),4.):
        record={**cycle(3.),'refined_boundaries':{'standing_reached':endpoint}}
        assert FeedbackPlanner().plan(record,now=3.,activity_confirmed=True)['status']=='invalid_or_missing_motion_endpoint'


def test_feedback_audit_exposes_other_activity_counterfactual_without_runtime_label_leak():
    from scripts.audit_feedback import audit
    report={'records':[cycle()]}
    squat=audit(report,'squats');other=audit(report,'pushups')
    assert squat['tempo_messages_with_oracle_activity']==1
    assert other['tempo_messages_with_oracle_activity']==0
    assert other['raw_squatlike_cycles_on_other_activity']==1
    assert other['unguarded_messages_on_other_activity']==1
    assert squat['runtime_spoken_message_count']==other['runtime_spoken_message_count']==0
    assert squat['feedback'][0]['runtime_without_activity_verification']==other['feedback'][0]['runtime_without_activity_verification']
    assert squat['actionable_posture_corrections']==0
