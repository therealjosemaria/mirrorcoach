"""Narrow projected hip-back teaching task; no anatomical form diagnosis."""
import math

SELECTED = (23, 25, 27, 29, 31)  # Previously selected foreground model-left leg.
CUE = 'As you lower, move your hips back.'


def measure(points, size, rules):
    if points is None:
        return {'observable': False, 'reason': 'No pose detected'}
    if len(points) != 33 or len(size) != 2 or min(size) <= 0:
        raise ValueError('Full pose and positive image dimensions required')
    width, height = size
    margin = rules['image_margin_pixels']
    for index in SELECTED:
        p = points[index]
        if len(p) != 4 or not all(math.isfinite(x) for x in p):
            return {'observable': False, 'reason': 'Required landmark is not finite'}
        if (p[3] < rules['minimum_visibility'] or
                not margin <= p[0] * width <= width - margin or
                not margin <= p[1] * height <= height - margin):
            return {'observable': False, 'reason': 'Hip, knee or foot is not sufficiently visible/in frame'}
    hip, knee, ankle = [(points[i][0] * width, points[i][1] * height)
                        for i in SELECTED[:3]]
    a = (hip[0] - knee[0], hip[1] - knee[1])
    b = (ankle[0] - knee[0], ankle[1] - knee[1])
    femur, shank = math.hypot(*a), math.hypot(*b)
    if min(femur, shank) < rules['minimum_segment_pixels']:
        return {'observable': False, 'reason': 'Projected leg segment too short'}
    cosine = max(-1., min(1., (a[0] * b[0] + a[1] * b[1]) / (femur * shank)))
    return dict(observable=True, hip_y_pixels=hip[1],
                hip_relative_ankle_x_pixels=hip[0] - ankle[0],
                knee_internal_degrees=math.degrees(math.acos(cosine)),
                minimum_visibility=min(points[i][3] for i in SELECTED))


def describe(first, second, rules, facing='image_left', guided_practice=True):
    """Consume measurements only: no case names, transcripts or expected labels."""
    if facing not in ('image_left', 'image_right'):
        raise ValueError('Explicit supported side view required')
    result = dict(phase='unresolved', relationship='unresolved', action='none',
                  cue=None, instruction_purpose=None, correction_needed=None)
    frames = [first] if second is None else [first, second]
    if not all(m['observable'] for m in frames):
        result.update(phase='unobservable', relationship='cannot_assess',
                      action='cannot_assess', reason=next(m['reason'] for m in frames if not m['observable']))
        return result
    if second is None:
        result.update(phase='motion_not_established',
                      relationship=('upright_visible' if first['knee_internal_degrees'] >= rules['upright_minimum_degrees']
                                    else 'bent_pose_visible'))
        return result
    dy = second['hip_y_pixels'] - first['hip_y_pixels']
    bend = first['knee_internal_degrees'] - second['knee_internal_degrees']
    back = (second['hip_relative_ankle_x_pixels'] - first['hip_relative_ankle_x_pixels'])
    if facing == 'image_right':
        back = -back
    result['evidence'] = dict(hip_vertical_delta_pixels=dy,
                              knee_bend_change_degrees=bend,
                              hip_back_relative_ankle_delta_pixels=back)
    if dy >= rules['minimum_hip_delta_pixels'] and bend >= rules['minimum_bend_delta_degrees']:
        result['phase'] = 'descent'
        if back >= rules['minimum_hip_delta_pixels']:
            result['relationship'] = 'hips_back_with_knee_bending'
            if guided_practice:
                result.update(action='affirmative_teaching', cue=CUE,
                              instruction_purpose='guided_reference_practice')
    elif dy <= -rules['minimum_hip_delta_pixels'] and bend <= -rules['minimum_bend_delta_degrees']:
        result.update(phase='ascent', relationship=('hips_returning_forward' if back <= -rules['minimum_hip_delta_pixels']
                                                  else 'hip_direction_unresolved'))
    return result
