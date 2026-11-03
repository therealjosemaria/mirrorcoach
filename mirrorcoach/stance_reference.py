"""Projected stance comparison against an explicit reference, not form diagnosis."""
import math

REQUIRED = (11, 12, 27, 28, 29, 30, 31, 32)
CUE = 'Move your feet a little farther apart to match this stance.'


def measure(points, size, rules):
    if points is None:
        return dict(observable=False, reason='No pose detected')
    if len(points) != 33 or len(size) != 2 or any(x <= 0 for x in size):
        raise ValueError('Full pose and positive image dimensions required')
    for i in REQUIRED:
        p = points[i]
        if len(p) != 4 or not all(math.isfinite(v) for v in p):
            return dict(observable=False, reason='Required landmarks not finite')
        if not (0 <= p[0] <= 1 and 0 <= p[1] <= 1) or p[3] < rules['minimum_visibility']:
            return dict(observable=False, reason='Shoulders or feet not sufficiently visible/in frame')
    shoulder = abs(points[11][0]-points[12][0])*size[0]
    ankle = abs(points[27][0]-points[28][0])*size[0]
    if shoulder < rules['minimum_shoulder_span_pixels'] or ankle < rules['minimum_ankle_span_pixels']:
        return dict(observable=False, reason='Projected span too small for declared comparison')
    return dict(observable=True, shoulder_span_pixels=shoulder, ankle_span_pixels=ankle,
                ratio=ankle/shoulder, minimum_visibility=min(points[i][3] for i in REQUIRED))


def compare(reference, current, tolerance):
    if not reference['observable']:
        raise ValueError('Usable selected reference required')
    if not 0 < tolerance < 1:
        raise ValueError('Relative tolerance must lie between zero and one')
    if not current['observable']:
        return dict(relationship='unobservable', observation='The feet/stance cannot be assessed from this view.',
                    action='cannot_assess', cue=None, reason=current['reason'])
    relative = current['ratio']/reference['ratio']
    if relative < 1-tolerance:
        return dict(relationship='narrower', observation='The visible feet are closer together relative to the shoulders than in the selected reference.',
                    action='widen', cue=CUE, relative_ratio=relative)
    if relative > 1+tolerance:
        raise ValueError('Wider stance is outside the declared action scope; stop')
    return dict(relationship='matches', observation='The measured stance matches the selected reference within the declared tolerance.',
                action='none', cue=None, relative_ratio=relative)
