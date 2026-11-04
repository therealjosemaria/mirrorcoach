"""Cached algebraic feature diagnostic; no model, image or coaching execution."""
from itertools import product
import math


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def mean(a, b):
    return tuple((x+y)/2 for x, y in zip(a, b))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def unit(vector):
    if len(vector) != 3 or not all(math.isfinite(x) for x in vector):
        raise ValueError('Finite three-dimensional vector required')
    length = math.sqrt(dot(vector, vector))
    if length <= 1e-8:
        raise ValueError('Degenerate vector')
    return tuple(x/length for x in vector)


def planar(vector, up):
    amount = dot(vector, up)
    return tuple(x-amount*y for x, y in zip(vector, up))


def raw_factors(points):
    if len(points) != 33 or any(len(p) < 3 or not all(math.isfinite(x) for x in p[:3]) for p in points):
        raise ValueError('Complete finite cached world landmarks required')
    xyz = [tuple(p[:3]) for p in points]
    return {
        'foot': sub(xyz[31], xyz[29]),
        'up': sub(mean(xyz[11], xyz[12]), mean(xyz[27], xyz[28])),
        'lateral': mean(sub(xyz[11], xyz[12]), sub(xyz[23], xyz[24])),
    }


def component(foot, up, lateral):
    normalized_up = unit(up)
    normalized_lateral = unit(planar(lateral, normalized_up))
    normalized_foot = unit(planar(foot, normalized_up))
    return dot(normalized_foot, normalized_lateral)


def factorial(baseline, contrast):
    sources = {0: baseline, 6: contrast}
    result = []
    for foot, up, lateral in product((0, 6), repeat=3):
        result.append({
            'foot_frame': foot, 'up_frame': up, 'lateral_frame': lateral,
            'model_left_component': component(sources[foot]['foot'], sources[up]['up'], sources[lateral]['lateral']),
        })
    return result


def pinhole(point, focal_length):
    x, y, z = point
    if z <= 0 or focal_length <= 0:
        raise ValueError('Positive depth and focal length required')
    return (focal_length*x/z, focal_length*y/z)


def parallel_perspective_control():
    # Synthetic arbitrary units. No source camera or physical measurement is fitted.
    heels = ((-.25, 1., 3.), (.25, 1., 3.))
    toes = ((-.25, 1., 2.75), (.25, 1., 2.75))
    foot_vectors = tuple(sub(t, h) for t, h in zip(toes, heels))
    assert foot_vectors[0] == foot_vectors[1]
    projected_heels = tuple(pinhole(p, 1000.) for p in heels)
    projected_toes = tuple(pinhole(p, 1000.) for p in toes)
    heel_span = math.dist(*projected_heels)
    toe_span = math.dist(*projected_toes)
    return {
        'parallel_equal_3d_directions': True,
        'heel_span_pixels': heel_span,
        'toe_span_pixels': toe_span,
        'gap_pixels': toe_span-heel_span,
        'normalized_projected_gap': (toe_span-heel_span)/heel_span,
        'synthetic_points': {'heels': heels, 'toes': toes},
    }
