"""Two-outcome feedback for an explicitly selected torso-inclination pattern."""
import math

AFFIRMATION = 'Good. Keep your chest lifted.'
ADJUSTMENT = 'Lift your chest a little.'


def feedback_for(angle, criterion, *, exercise, view_context, position_context):
    """Compare admitted current geometry; do not infer context or universal form."""
    if exercise != 'bodyweight_squat' or exercise != criterion.get('exercise'):
        raise ValueError('Selected squat context required')
    if not view_context or view_context != criterion.get('view_context'):
        raise ValueError('Selected comparable view required')
    if not position_context or position_context != criterion.get('position_context'):
        raise ValueError('Selected comparable squat position required')
    values = [angle, criterion.get('minimum_degrees'),
              criterion.get('target_degrees'), criterion.get('maximum_degrees')]
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or
           not math.isfinite(v) for v in values):
        raise ValueError('Finite measured angle and frozen criterion required')
    current, minimum, target, maximum = values
    if not 0 <= minimum <= target <= maximum < 90:
        raise ValueError('Ordered forward-inclination criterion required')
    if current < minimum or current >= 90:
        raise ValueError('Outside this one-direction selected-pattern task')
    follows = current <= maximum
    return {
        'outcome': 'affirmation' if follows else 'adjustment',
        'message': AFFIRMATION if follows else ADJUSTMENT,
        'relationship': 'matches_selected_pattern' if follows else
                        'more_forward_than_selected_pattern',
        'adjustment_direction': None if follows else 'less_forward_lean',
        'evidence': {
            'current_degrees': current,
            'target_degrees': target,
            'minimum_degrees': minimum,
            'maximum_degrees': maximum,
            'criterion_id': criterion.get('id'),
        },
        'scope': 'Selected-pattern consistency; not general squat correctness',
    }
