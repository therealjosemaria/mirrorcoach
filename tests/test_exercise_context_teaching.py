import copy
import pytest

from mirrorcoach.exercise_context_teaching import offer_instruction
from mirrorcoach.hip_back_guidance import CUE


def context(window='in_set', **extra):
    return dict(known=True, exercise='bodyweight_squat', window=window, **extra)


@pytest.mark.parametrize('window', ['preparing', 'in_set', 'between_sets'])
@pytest.mark.parametrize('phase', ['descent', 'ascent', 'motion_not_established', 'unresolved'])
def test_teaching_opportunity_does_not_depend_on_exact_phase(window, phase):
    observation = dict(phase=phase, observable=True, relationship='unresolved')
    result = offer_instruction(context(window), observation)
    assert result['eligible'] and result['cue'] == CUE
    assert result['instruction_purpose'] == 'source_grounded_affirmative_teaching'
    assert result['visual_observation'] == observation
    assert result['observed_correction'] is None


@pytest.mark.parametrize('known', [False, None, 'yes', 1])
def test_exercise_label_or_standing_pose_does_not_establish_context(known):
    c = context(); c['known'] = known
    result = offer_instruction(c, {'phase': 'motion_not_established'})
    assert not result['eligible'] and result['cue'] is None
    assert offer_instruction(None, {'phase': 'descent'})['cue'] is None


@pytest.mark.parametrize('exercise,window', [('leg_extension', 'in_set'),
                                            ('bodyweight_squat', 'ended'),
                                            ('bodyweight_squat', 'unknown')])
def test_other_ended_and_unknown_exercise_windows_do_not_get_squat_instruction(exercise, window):
    c = context(window); c['exercise'] = exercise
    result = offer_instruction(c, {'phase': 'descent', 'relationship': 'hips_back_with_knee_bending'})
    assert not result['eligible'] and result['cue'] is None
    assert result['source_ids'] == []


def test_clipped_view_is_not_rewritten_as_observed_good_form():
    observation = dict(phase='unobservable', relationship='cannot_assess',
                       observable=False, reason='feet clipped', evidence={'uncertain': True})
    original = copy.deepcopy(observation)
    result = offer_instruction(context(), observation)
    assert result['cue'] == CUE and result['observed_correction'] is None
    assert observation == original and result['visual_observation'] == original
    result['visual_observation']['evidence']['uncertain'] = False
    assert observation == original


def test_more_than_three_planned_sets_does_not_block_teaching():
    result = offer_instruction(context('between_sets', set_index=4, planned_sets=5),
                               {'phase': 'motion_not_established'})
    assert result['eligible'] and result['cue'] == CUE


def test_malformed_api_records_are_rejected():
    with pytest.raises(ValueError):
        offer_instruction('squat', {})
    with pytest.raises(ValueError):
        offer_instruction(context(), None)
