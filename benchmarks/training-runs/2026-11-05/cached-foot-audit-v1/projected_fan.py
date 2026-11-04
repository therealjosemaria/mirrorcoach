"""Image endpoint-spread descriptor only; no foot-yaw or coaching decision."""
import itertools
import math

INDICES = (29, 30, 31, 32)


def gap(points):
    heel_span = math.dist(points[0], points[1])
    toe_span = math.dist(points[2], points[3])
    return toe_span - heel_span, heel_span


def measure(image_points, image_size):
    if image_points is None:
        return dict(observable=False, reason="No cached image landmarks")
    if len(image_points) != 33 or len(image_size) != 2 or min(image_size) <= 0:
        raise ValueError("Full image landmarks and positive dimensions required")
    for index in INDICES:
        point = image_points[index]
        if len(point) != 4 or not all(math.isfinite(v) for v in point):
            return dict(observable=False, reason="Nonfinite foot landmark")
        if point[3] < .6 or not all(0 <= point[i] <= 1 for i in (0, 1)):
            return dict(observable=False, reason="Foot landmark visibility/frame guard")
    width, height = image_size
    pixels = [(image_points[i][0] * width, image_points[i][1] * height) for i in INDICES]
    value, heel_span = gap(pixels)
    lengths = [math.dist(pixels[0], pixels[2]), math.dist(pixels[1], pixels[3])]
    if heel_span < 10 or min(lengths) < 3:
        return dict(observable=False, reason="Heel span or projected foot axis below frozen guard")
    corners = []
    for offsets in itertools.product((-1., 1.), repeat=8):
        varied = [(x + offsets[2*i], y + offsets[2*i+1]) for i, (x, y) in enumerate(pixels)]
        delta, span = gap(varied)
        corners.append((delta, delta / span))
    minimum = min([value] + [x[0] for x in corners])
    maximum = max([value] + [x[0] for x in corners])
    relation = ("corner_stable_projected_fan" if minimum > 0 else
                "corner_stable_projected_convergence" if maximum < 0 else "corner_sensitive")
    return dict(observable=True, projected_gap_pixels=value, heel_span_pixels=heel_span,
                projected_axis_lengths_pixels=lengths, normalized_gap=value / heel_span,
                corner_min_gap_pixels=minimum, corner_max_gap_pixels=maximum,
                corner_min_normalized_gap=min([value / heel_span] + [x[1] for x in corners]),
                corner_max_normalized_gap=max([value / heel_span] + [x[1] for x in corners]),
                relation=relation, corners=256,
                meaning="Projected endpoint spread; corner sensitivity is not calibrated error or a certified continuous bound. Not outward yaw or correct form.")
