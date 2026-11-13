from copy import deepcopy
import pytest
from mirrorcoach.recent_coaching_observation import retain_pending_hip


def pending():
    evidence=dict(component='hips',relation='inside',phase='lowering',value=12.,distance=0.,
        lower=0.,upper=None,reference_id='hip-reference',evidence_id='real-lowering-1',native_time=1.,pose_available_at=1.03,
        affirmation='Good, hips back.',correction=None)
    return dict(id='technique-4',component='hips',outcome='affirmation',message='Good, hips back.',
                reference_id='hip-reference',context_id='woman/squat/side',evidence_time=1.03,evidence=evidence)


def neutral():return [dict(component='hips',relation='unavailable',evidence_id='current-ascent',reason='not_admitted_side_lowering')]


def run(rows=None,event=None,**changes):
    params=dict(now=3.,context_id='woman/squat/side',activity='active',selected_reference_id='hip-reference',
                current_pose_time=2.9,current_pose_available_at=2.95,hip_observable=True)
    params.update(changes)
    return retain_pending_hip(neutral() if rows is None else rows,pending() if event is None else event,**params)


def test_confirmed_pending_match_bridges_ascent_without_new_evidence_or_mutation():
    event=pending();rows=neutral();original=deepcopy((event,rows))
    admitted,decision=run(rows,event)
    assert decision['retained'] and admitted[0]==event['evidence']
    assert admitted[0]['native_time']==1. and admitted[0]['evidence_id']=='real-lowering-1'
    assert (event,rows)==original
    admitted[0]['value']=999
    assert event['evidence']['value']==12.


@pytest.mark.parametrize('activity',['inactive','unknown','other','unclear','invalid'])
def test_pause_and_unknown_activity_do_not_retain(activity):
    rows,decision=run(activity=activity)
    assert not decision['retained'] and rows==neutral()


@pytest.mark.parametrize('context',['another-person/squat/side','woman/lunge/side','woman/squat/front'])
def test_person_exercise_and_view_changes_cancel(context):
    assert not run(context_id=context)[1]['retained']


@pytest.mark.parametrize('changes',[
    dict(hip_observable=False),dict(current_pose_time=None),dict(current_pose_available_at=None),
    dict(current_pose_time=1.9),dict(current_pose_time=3.1,current_pose_available_at=3.2),
    dict(current_pose_available_at=3.1),dict(current_pose_time=.9),
    dict(selected_reference_id='different-reference'),
])
def test_missing_stale_future_or_changed_reference_cannot_extend_feedback(changes):
    assert not run(**changes)[1]['retained']


def test_original_observation_age_is_not_refreshed_and_expires():
    admitted,decision=run(now=7.,current_pose_time=6.9,current_pose_available_at=6.95)
    assert decision['retained'] and admitted[0]['native_time']==1.
    assert not run(now=7.001,current_pose_time=6.95,current_pose_available_at=6.98)[1]['retained']


@pytest.mark.parametrize('relation',['below','above','inside'])
def test_current_measurements_pass_through_without_being_replaced_by_past_match(relation):
    row=dict(neutral()[0],relation=relation,value=-3. if relation=='below' else 15.)
    admitted,decision=run([row]);assert not decision['retained'] and admitted==[row]


def test_unexplained_missing_evidence_cannot_be_bridged():
    row=dict(neutral()[0],reason='missing_landmarks')
    admitted,decision=run([row]);assert admitted==[row] and not decision['retained']


def test_no_pending_event_or_pending_correction_does_not_create_praise():
    assert not run(event={})[1]['retained']
    assert not run(event=dict(pending(),outcome='adjustment'))[1]['retained']


@pytest.mark.parametrize('changes',[dict(now=float('nan')),dict(maximum_age=0),dict(maximum_age=float('inf')),dict(current_pose_maximum_age=-1)])
def test_invalid_bounds_are_rejected(changes):
    with pytest.raises(ValueError):run(**changes)
