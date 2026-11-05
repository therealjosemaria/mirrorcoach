from copy import deepcopy

import pytest

from mirrorcoach.offline_squat_coach import OfflineSquatCoach


CRITERION = dict(exercise='bodyweight_squat', view_context='side', position_context='low',
                 minimum_degrees=23, target_degrees=27, maximum_degrees=31)


def hip(x, knee=100, bout='one'):
    return dict(bout_id=bout, facing='image_left',
                setup=dict(observable=True, knee_internal_degrees=170, hip_relative_ankle_x_pixels=20),
                measurement=dict(observable=True, knee_internal_degrees=knee, hip_relative_ankle_x_pixels=x))


def sequence(shift=0):
    coach=OfflineSquatCoach();events=[]
    for t,stance,hp,tr in [(0,.6,None,None),(.2,.6,None,None),(.4,.6,None,None),
                           (.6,1.,None,None),(.8,1.,None,None),(1.,1.,None,None),
                           (2.,None,hip(30),None),(3.,None,hip(15),dict(angle=27,criterion=CRITERION))]:
        events+=coach.observe(t+shift,context_id='fixed',stance=stance,hip=hp,torso=tr)['events']
    return events


def test_clock_translation_and_supported_three_component_sequence():
    original,shifted=sequence(),sequence(137)
    assert [r['component'] for r in original]==['stance','stance','hips','torso']
    assert [r['outcome'] for r in original]==['adjustment','affirmation','affirmation','affirmation']
    for a,b in zip(original,shifted):
        assert b['evidence_time']==pytest.approx(a['evidence_time']+137)
        assert b['message']==a['message']


def test_missing_data_breaks_stability_without_erasing_confirmed_placement():
    c=OfflineSquatCoach()
    assert not c.observe(0,context_id='fixed',stance=.6)['events']
    c.observe(.2,context_id='fixed')
    assert not c.observe(.4,context_id='fixed',stance=.6)['events']
    c.observe(.6,context_id='fixed',stance=1.)
    c.observe(.8,context_id='fixed',stance=1.)
    assert c.observe(1.,context_id='fixed',stance=1.)['events']
    c.observe(1.2,context_id='fixed')
    for t in (1.4,1.6,1.8):
        r=c.observe(t,context_id='fixed',stance=.6)
        assert not r['events']
        assert r['raw']['stance']['retained_relationship']=='matches'
    for t in (2.,2.2):assert not c.observe(t,context_id='new-placement',stance=.6)['events']
    assert c.observe(2.4,context_id='new-placement',stance=.6)['events'][0]['outcome']=='adjustment'


def test_first_unfavourable_torso_is_not_replaced_by_later_positive_frame():
    c=OfflineSquatCoach()
    r=c.observe(0,context_id='side',torso=dict(angle=40,criterion=CRITERION))
    assert r['events'][0]['message']=='Lift your chest a little.'
    r=c.observe(1,context_id='side',torso=dict(angle=27,criterion=CRITERION))
    assert not r['events'] and r['raw']['torso']['outcome']=='affirmation'


def test_hip_first_forward_start_cannot_be_rescued_by_later_backwards_sample():
    c=OfflineSquatCoach()
    assert c.observe(0,context_id='side',hip=hip(10))['events'][0]['outcome']=='adjustment'
    assert not c.observe(.2,context_id='side',hip=hip(40))['events']
    assert c.observe(.4,context_id='side',hip=hip(40,bout='two'))['events'][0]['outcome']=='affirmation'


@pytest.mark.parametrize('bad',[float('nan'),float('inf'),True,-1])
def test_invalid_measurement_does_not_change_state(bad):
    c=OfflineSquatCoach();old=deepcopy(c.__dict__)
    with pytest.raises(ValueError):c.observe(0,context_id='fixed',stance=bad)
    assert c.__dict__==old


def test_unobservable_or_not_bending_hip_is_not_praised():
    c=OfflineSquatCoach()
    assert not c.observe(0,context_id='side',hip=hip(40,knee=170))['events']
    h=hip(40);h['measurement']['observable']=False
    assert not c.observe(.2,context_id='side',hip=h)['events']


def test_later_torso_nonmatch_is_preserved_after_single_observed_affirmation():
    c=OfflineSquatCoach()
    assert c.observe(0,context_id='side',torso=dict(angle=27,criterion=CRITERION))['events']
    later=c.observe(1,context_id='side',torso=dict(angle=40,criterion=CRITERION))
    assert not later['events']
    assert later['raw']['torso']['outcome']=='adjustment'


def test_missing_torso_does_not_consume_first_admitted_observation():
    c=OfflineSquatCoach()
    assert not c.observe(0,context_id='side',torso=dict(angle=None,criterion=CRITERION))['events']
    assert c.observe(1,context_id='side',torso=dict(angle=27,criterion=CRITERION))['events']


def test_invalidating_view_change_does_not_keep_old_hip_bout_state():
    c=OfflineSquatCoach()
    assert c.observe(0,context_id='view-one',hip=hip(40))['events'][0]['outcome']=='affirmation'
    assert c.observe(1,context_id='view-two',hip=hip(10))['events'][0]['outcome']=='adjustment'
