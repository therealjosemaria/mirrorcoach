import pytest

from mirrorcoach.context_coaching_replay import ContextCoach
from mirrorcoach.hip_back_guidance import CUE


def event(t, kind, **payload):
    return dict(timestamp=t, kind=kind, **payload)


def test_one_delivery_survives_standing_sets_and_duplicate_selection():
    coach = ContextCoach()
    observation = dict(phase='unresolved', observable=True, relationship='unresolved')
    assert coach.update(event(0, 'observation', visual_observation=observation))['delivery'] is None
    first = coach.update(event(1, 'select_exercise', exercise='bodyweight_squat'))
    assert first['delivery']['cue'] == CUE and first['context']['window'] == 'preparing'
    rows = [coach.update(event(2, 'set_started')), coach.update(event(3, 'set_finished')),
            coach.update(event(4, 'tick')), coach.update(event(5, 'set_started')),
            coach.update(event(6, 'select_exercise', exercise='bodyweight_squat'))]
    assert all(r['candidate']['eligible'] and r['repeat_suppressed'] and r['delivery'] is None for r in rows)
    assert all(r['candidate']['visual_observation'] == observation for r in rows)


def test_end_and_changed_exercise_disable_raw_eligibility_not_only_delivery():
    coach = ContextCoach()
    coach.update(event(0, 'select_exercise', exercise='bodyweight_squat'))
    ended = coach.update(event(1, 'end_exercise'))
    other = coach.update(event(2, 'select_exercise', exercise='leg_extension'))
    assert not ended['candidate']['eligible'] and ended['delivery'] is None
    assert not other['candidate']['eligible'] and other['delivery'] is None


def test_new_explicit_exercise_after_end_can_start_a_new_teaching_opportunity():
    coach = ContextCoach()
    coach.update(event(0, 'select_exercise', exercise='bodyweight_squat'))
    coach.update(event(1, 'end_exercise'))
    assert coach.update(event(2, 'select_exercise', exercise='bodyweight_squat'))['delivery']['cue'] == CUE


def test_no_set_transition_without_ongoing_selected_exercise():
    coach = ContextCoach()
    with pytest.raises(ValueError):
        coach.update(event(0, 'set_started'))
    coach.update(event(1, 'select_exercise', exercise='bodyweight_squat'))
    coach.update(event(2, 'end_exercise'))
    with pytest.raises(ValueError):
        coach.update(event(3, 'set_finished'))


def test_replay_is_causal_and_does_not_mutate_input_observation():
    coach = ContextCoach()
    observation = dict(phase='unobservable', evidence={'visible': False})
    row = coach.update(event(0, 'observation', visual_observation=observation))
    row['candidate']['visual_observation']['evidence']['visible'] = True
    assert observation['evidence']['visible'] is False
    assert coach.observation['evidence']['visible'] is False
    with pytest.raises(ValueError):
        coach.update(event(0, 'tick'))
    with pytest.raises(ValueError):
        coach.update(event(float('nan'), 'tick'))
