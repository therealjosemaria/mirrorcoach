"""Frozen review cases: delivery history must not become measurement history."""
from mirrorcoach.technique_session import TechniqueSession
from mirrorcoach.torso_response import assess


def step(s,t,value,upper,attempt='1'):
    ref=dict(id='same-bank',exercise='bodyweight_squat',view_context='near-side',position_context='compatible',
             minimum_degrees=20.,target_degrees=25.,maximum_degrees=upper)
    row=assess(value,ref,evidence_id=f'frame-{t}',view_context='near-side',position_context='compatible')
    return s.observe(t,context_id='same-person-view',attempt_id=attempt,assessments=[row])


def heard():
    s=TechniqueSession(stable_samples=1)
    event=step(s,0,50,30)['events'][0]
    assert s.acknowledge(event['id'],started_at=0)
    return s


def test_changed_reference_keeps_acknowledged_delivery_and_reminder_budget():
    s=heard();step(s,5,50,30.1)
    assert s.history['torso']['delivered']['time']==0
    p=step(s,13,50,30.2,attempt='2')
    assert p['events'][0]['response_state']=='reminder'
    assert s.acknowledge(p['events'][0]['id'],started_at=13)
    p=step(s,26,50,30.3,attempt='3')
    assert p['events'][0]['response_state']=='reminder'
    assert s.acknowledge(p['events'][0]['id'],started_at=26)
    assert not step(s,39,50,30.4,attempt='4')['events']


def test_actual_improvement_can_be_acknowledged_when_neighbour_bounds_shift():
    s=heard();p=step(s,5,45,30.1)
    assert p['states']['torso']['state']=='improving_still_outside'
    assert p['events'][0]['message']=='Better. Lift your chest slightly more.'


def test_reference_change_alone_cannot_produce_better_or_claim_compliance():
    s=heard();p=step(s,5,50,40)
    assert not p['events']
    assert p['states']['torso']['state']=='unchanged'
    p=step(s,6,50,55)
    assert p['states']['torso']['state']=='accepted_reference_update'
    assert p['events'][0]['message']=='Good, keep your chest up.'


def test_reference_only_match_then_departure_does_not_restart_reminders():
    s=heard()
    for t,n in ((13,'2'),(26,'3')):
        p=step(s,t,50,30,attempt=n)
        assert s.acknowledge(p['events'][0]['id'],started_at=t)
    p=step(s,39,50,55,attempt='4')
    assert p['events'][0]['outcome']=='affirmation'
    assert s.acknowledge(p['events'][0]['id'],started_at=39)
    assert not step(s,52,50,30,attempt='5')['events']
