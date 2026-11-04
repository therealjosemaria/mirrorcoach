import pytest
from mirrorcoach.hip_practice import assess, AFFIRMATION, ADJUSTMENT


def measurement(hip, knee, **extra):
    return dict(observable=True,hip_relative_ankle_x_pixels=hip,knee_internal_degrees=knee,**extra)


@pytest.mark.parametrize('back,outcome,message', [(10,'affirmation',AFFIRMATION),(0,'adjustment',ADJUSTMENT),(-10,'adjustment',ADJUSTMENT)])
def test_two_outputs_follow_measured_direction(back,outcome,message):
    result=assess(measurement(5,160),measurement(5+back,100),exercise='bodyweight_squat',facing='image_left')
    assert (result['outcome'],result['message']) == (outcome,message)


def test_reflection_changes_coordinate_direction_not_message():
    left=assess(measurement(5,160),measurement(15,100),exercise='bodyweight_squat',facing='image_left')
    right=assess(measurement(-5,160),measurement(-15,100),exercise='bodyweight_squat',facing='image_right')
    assert left == right


def test_hip_down_position_does_not_block_supported_practice():
    first=measurement(5,160,hip_y_pixels=100)
    second=measurement(15,100,hip_y_pixels=100)
    assert assess(first,second,exercise='bodyweight_squat',facing='image_left')['outcome']=='affirmation'


@pytest.mark.parametrize('second_knee',[160,175])
def test_still_or_ascent_not_mislabelled_as_nonfollowing(second_knee):
    with pytest.raises(ValueError):
        assess(measurement(5,160),measurement(5,second_knee),exercise='bodyweight_squat',facing='image_left')


def test_missing_and_nonfinite_evidence_not_praised():
    for first in [dict(observable=False),measurement(float('nan'),160)]:
        with pytest.raises(ValueError):
            assess(first,measurement(10,100),exercise='bodyweight_squat',facing='image_left')


def test_other_exercise_not_given_squat_advice():
    with pytest.raises(ValueError):
        assess(measurement(5,160),measurement(15,100),exercise='deadlift',facing='image_left')
