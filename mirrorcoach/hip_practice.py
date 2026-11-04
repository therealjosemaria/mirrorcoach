"""Source-conditioned hip-back coaching for admitted current lowering windows."""
import math

AFFIRMATION = 'Good. Your hips are moving back as you lower.'
ADJUSTMENT = 'As you lower, move your hips back.'


def assess(first, second, *, exercise, facing, minimum_bend=10):
    """Use current-person measurements only; no trainer image or cue-time gate."""
    if exercise != 'bodyweight_squat' or facing not in ('image_left','image_right'):
        raise ValueError('Selected squat and explicit supported side view required')
    if not math.isfinite(minimum_bend) or minimum_bend <= 0:
        raise ValueError('Positive finite bending evidence threshold required')
    for item in (first,second):
        if not item.get('observable'):
            raise ValueError('Admitted observable movement required')
        for key in ('hip_relative_ankle_x_pixels','knee_internal_degrees'):
            if not math.isfinite(item[key]):
                raise ValueError('Finite movement measurements required')
    bend = first['knee_internal_degrees']-second['knee_internal_degrees']
    if bend < minimum_bend:
        raise ValueError('This motion criterion requires observed knee bending')
    backward = second['hip_relative_ankle_x_pixels']-first['hip_relative_ankle_x_pixels']
    if facing == 'image_right': backward = -backward
    following = backward > 0
    return dict(outcome='affirmation' if following else 'adjustment',
                message=AFFIRMATION if following else ADJUSTMENT,
                evidence=dict(knee_bend_change_degrees=bend,hip_back_change_pixels=backward),
                assessed_practice='hip-back movement during admitted squat lowering')
