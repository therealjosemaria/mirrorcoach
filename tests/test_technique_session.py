from copy import deepcopy
import pytest
from mirrorcoach.technique_session import TechniqueSession, LiveCueQueue


def row(value, *, component='stance', evidence_id='x', reference_id='ref', supported=True):
    relation='below' if value<.9 else 'above' if value>1.1 else 'inside'
    return dict(component=component,relation=relation,value=value,lower=.9,upper=1.1,
        distance=max(.9-value,0,value-1.1),reference_id=reference_id,evidence_id=evidence_id,
        correction=('Move your feet a little farther apart.' if relation=='below' else
                    'Bring your feet a little closer together.') if supported else None,
        affirmation='Good stance.',source_ids=['source'],reason='Controlled test, not real footage')


def pair(session,t,value, *, context='person-front',attempt='1',**kwargs):
    first=session.observe(t,context_id=context,attempt_id=attempt,
                    assessments=[row(value,evidence_id=f'{t}-a',**kwargs)])
    second=session.observe(t+.2,context_id=context,attempt_id=attempt,
                           assessments=[row(value,evidence_id=f'{t}-b',**kwargs)])
    second['events']=first['events']+second['events']
    return second


def hear(session,packet):
    for e in packet['events']:assert session.acknowledge(e['id'],started_at=e['evidence_time'])


def test_correction_improvement_under_correction_then_match_and_maintenance():
    s=TechniqueSession()
    first=pair(s,0,.6);assert first['events'][0]['response_state']=='needs_adjustment';hear(s,first)
    progress=pair(s,5,.72);assert progress['events'][0]['response_state']=='improving_still_outside'
    assert progress['events'][0]['message'].startswith("Better.");hear(s,progress)
    fixed=pair(s,7,1.0);assert fixed['events'][0]['response_state']=='corrected'
    assert fixed['events'][0]['message']=="That's it. Keep your feet there.";hear(s,fixed)
    assert not pair(s,9,1.0)['events']


def test_over_correction_gets_opposite_supported_direction_and_recurrence():
    s=TechniqueSession();hear(s,pair(s,0,.6))
    over=pair(s,5,1.4)
    assert over['events'][0]['response_state']=='overcorrected'
    assert 'closer' in over['events'][0]['message'];hear(s,over)
    hear(s,pair(s,7,1.0))
    again=pair(s,10,.7)
    assert again['events'][0]['response_state']=='recurred'
    assert 'wider' in again['events'][0]['message']


def test_unsupported_overshoot_is_logged_without_invented_direction():
    s=TechniqueSession();hear(s,pair(s,0,1.4,component='torso'))
    p=pair(s,5,.6,component='torso',supported=False)
    assert p['states']['torso']['state']=='overcorrected_unsupported_direction'
    assert p['events']==[]


def test_reminder_requires_heard_instruction_time_and_new_attempt_then_is_bounded():
    s=TechniqueSession();hear(s,pair(s,0,.6))
    assert not pair(s,5,.6,attempt='2')['events']
    assert not pair(s,13,.6,attempt='1')['events']
    p=pair(s,14,.6,attempt='2');assert p['events'][0]['response_state']=='reminder';hear(s,p)
    p=pair(s,27,.6,attempt='3');assert p['events'];hear(s,p)
    assert not pair(s,40,.6,attempt='4')['events']


def test_undelivered_events_do_not_imply_user_ignored_or_responded_to_advice():
    s=TechniqueSession();pair(s,0,.6)
    assert not pair(s,5,.72)['events']
    p=pair(s,13,.72,attempt='2')
    assert p['events'][0]['response_state']=='unheard_adjustment_retry'


@pytest.mark.parametrize('activity',['off_task','ended'])
def test_leaving_or_lying_down_as_supplied_off_task_blocks_old_context_until_reset(activity):
    s=TechniqueSession();pending=pair(s,0,.6)['events'][0]
    p=s.observe(1,context_id='person-front',activity=activity)
    assert p['invalidate_all'] and p['coaching_status']=='new_context_required'
    assert not s.acknowledge(pending['id'],started_at=1)
    p=pair(s,2,1.0);assert not p['events'] and p['invalidate_all']
    new=pair(s,3,1.0,context='person-front-reset');assert new['events']


def test_missing_landmarks_retains_accepted_state_without_fresh_praise():
    s=TechniqueSession();hear(s,pair(s,0,1.0))
    p=s.observe(1,context_id='person-front',assessments=[{'component':'stance','relation':'unavailable'}])
    assert p['states']['stance']['retained_relation']=='inside' and p['events']==[]
    assert p['invalidate_components']==['stance']
    assert not pair(s,2,1.0)['events']


def test_pausing_cancels_pending_cues_without_claiming_person_stopped_standing():
    s=TechniqueSession();e=pair(s,0,.6)['events'][0]
    assert s.observe(1,context_id='person-front',activity='paused')['invalidate_all']
    assert not s.acknowledge(e['id'],started_at=1)
    assert pair(s,2,1.0)['events']


def test_person_view_reference_and_evidence_identity_boundaries():
    s=TechniqueSession();p=pair(s,0,.6)
    same=row(.6,evidence_id='0-b')
    p=s.observe(1,context_id='person-front',assessments=[same])
    assert p['states']['stance']['state']=='duplicate_evidence' and not p['events']
    assert pair(s,2,1.0,reference_id='different-target')['events']
    assert pair(s,3,.6,context='different-person')['events']


def test_tiny_measurement_changes_do_not_trigger_better_or_change_inputs():
    s=TechniqueSession();hear(s,pair(s,0,.6))
    d=row(.605,evidence_id='later');before=deepcopy(d)
    p=s.observe(5,context_id='person-front',assessments=[d])
    assert d==before and p['events']==[]


def test_invalid_batch_does_not_consume_time_or_alter_history():
    s=TechniqueSession();bad=row(.6);bad['distance']=float('nan')
    with pytest.raises(ValueError):s.observe(1,context_id='ctx',assessments=[bad])
    assert s.previous is None and not s.history
    pair(s,0,.6)
    with pytest.raises(ValueError):pair(s,0,.6)


def event(component,outcome,t=0,context='ctx',identity=None):
    return dict(id=identity or component,component=component,outcome=outcome,
                message='Grounded cue',evidence_time=t,context_id=context)


def test_queue_prioritizes_adjustment_and_preserves_nonoverlap():
    q=LiveCueQueue(pause_seconds=1)
    q.offer(event('stance','affirmation'),duration_seconds=2)
    q.offer(event('hips','adjustment'),duration_seconds=3)
    a=q.poll(0,context_id='ctx');assert a['component']=='hips'
    assert q.poll(3.5,context_id='ctx') is None
    b=q.poll(4,context_id='ctx');assert b['start']>=a['end']+1


def test_queue_cancels_stale_context_missing_and_superseded_feedback():
    q=LiveCueQueue(maximum_age=3)
    q.offer(event('stance','adjustment',identity='old'),duration_seconds=1)
    q.offer(event('stance','affirmation',t=1,identity='new'),duration_seconds=1)
    assert q.discarded[0]['discard_reason']=='superseded'
    assert q.poll(1,context_id='new-person') is None
    q.offer(event('hips','adjustment',t=2),duration_seconds=1)
    assert q.poll(6,context_id='ctx') is None
    q.offer(event('torso','adjustment',t=7),duration_seconds=1)
    assert q.poll(7,context_id='ctx',active=False) is None and not q.pending


def test_queue_never_speaks_future_observations_or_repeats_same_event():
    q=LiveCueQueue();e=event('hips','adjustment',t=10)
    assert q.offer(e,duration_seconds=1)
    assert not q.offer(e,duration_seconds=1)
    assert q.poll(9,context_id='ctx') is None
    assert q.poll(10,context_id='ctx') is not None
    assert q.poll(12,context_id='ctx') is None
    with pytest.raises(ValueError):q.poll(11,context_id='ctx')


def test_queue_confirmation_requires_current_session_evidence():
    s=TechniqueSession();q=LiveCueQueue();packet=pair(s,0,.6)
    e=packet['events'][0];q.offer(e,duration_seconds=1)
    out=q.poll(.2,context_id='person-front')
    assert s.acknowledge(out['id'],started_at=out['start'])
    assert not s.acknowledge(out['id'],started_at=out['start'])


def test_changed_reference_boundary_is_not_physical_progress_or_correction_response():
    s=TechniqueSession(stable_samples=1)
    first=row(.6,evidence_id='a');p=s.observe(0,context_id='ctx',assessments=[first]);hear(s,p)
    next_row=row(.6,evidence_id='b');next_row.update(lower=.65,distance=.05)
    p=s.observe(5,context_id='ctx',assessments=[next_row])
    assert not p['events'] and p['states']['stance']['state']!='improving_still_outside'
    next_row=row(.6,evidence_id='c');next_row.update(lower=.5,relation='inside',distance=0)
    p=s.observe(6,context_id='ctx',assessments=[next_row])
    assert p['states']['stance']['state']=='accepted_reference_update'
    assert p['events'][0]['message']=='Good stance.'
