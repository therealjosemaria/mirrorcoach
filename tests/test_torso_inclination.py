import math

import pytest

from mirrorcoach.torso_inclination import feedback_for


def criterion():
    return dict(id='test_selected_pattern', exercise='bodyweight_squat',
                view_context='same_side', position_context='low',
                minimum_degrees=24., target_degrees=27., maximum_degrees=31.)


def assess(angle, **overrides):
    context = dict(exercise='bodyweight_squat', view_context='same_side',
                   position_context='low')
    context.update(overrides)
    return feedback_for(angle, criterion(), **context)


def test_natural_forward_lean_affirms_without_forcing_vertical():
    result = assess(30.)
    assert result['outcome'] == 'affirmation'
    assert result['message'] == 'Good. Keep your chest lifted.'
    assert result['adjustment_direction'] is None


def test_extra_forward_lean_requests_chest_lift_not_more_forward_lean():
    result = assess(44.)
    assert result['outcome'] == 'adjustment'
    assert result['message'] == 'Lift your chest a little.'
    assert result['adjustment_direction'] == 'less_forward_lean'
    assert result['evidence']['current_degrees'] == 44.


@pytest.mark.parametrize('context', [dict(exercise='lunge'),
                                    dict(view_context='oblique'),
                                    dict(position_context='standing')])
def test_other_exercise_view_or_depth_is_not_a_posture_fault(context):
    with pytest.raises(ValueError):
        assess(44., **context)


@pytest.mark.parametrize('value', [math.nan, math.inf, True])
def test_invalid_measurement_cannot_be_praised(value):
    with pytest.raises(ValueError):
        assess(value)


def test_more_upright_case_does_not_get_opposite_direction_chest_lift():
    with pytest.raises(ValueError):
        assess(8.)


def test_unordered_or_missing_target_cannot_generate_feedback():
    c = criterion()
    c['target_degrees'] = 40.
    with pytest.raises(ValueError):
        feedback_for(30., c, exercise='bodyweight_squat',
                     view_context='same_side', position_context='low')
