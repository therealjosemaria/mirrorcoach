import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location('pose_reference', Path(__file__).parents[1]/'scripts/audit_pose_reference.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def pose():
    points = [[.5, .5, 0, .9] for _ in range(33)]
    for i, xy in zip(module.JOINTS, ((.4,.2),(.6,.2),(.45,.5),(.55,.5),(.45,.7),(.55,.7),(.45,.9),(.55,.9))):
        points[i][:2] = xy
    return points


def test_normalization_removes_translation_uniform_scale_and_canvas_size():
    p = pose(); original = module.normalize_pose(p, 640, 480)
    transformed = [[.7*x+.1, .7*y+.1, z, v] for x,y,z,v in p]
    assert module.pose_distance(original, module.normalize_pose(transformed, 640, 480)) < 1e-12
    assert module.pose_distance(original, module.normalize_pose(p, 1280, 960)) < 1e-12


def test_posture_change_remains_distinguishable_and_lower_body_weighted():
    p = pose(); original = module.normalize_pose(p, 640, 480)
    p[25][0] += .1
    changed = module.normalize_pose(p, 640, 480)
    assert module.pose_distance(original, changed) > .1
    assert module.pose_distance(original, original) == 0


def test_invalid_visibility_geometry_and_numbers_are_not_good_matches():
    p = pose(); p[27][3] = .1
    assert module.normalize_pose(p, 640, 480) is None
    p = pose(); p[27][0] = 1.2
    assert module.normalize_pose(p, 640, 480) is None
    p = pose(); p[25][0] = float('nan')
    with pytest.raises(ValueError): module.normalize_pose(p, 640, 480)
    p = pose(); p[11][:2] = p[23][:2]; p[12][:2] = p[24][:2]
    assert module.normalize_pose(p, 640, 480) is None


def test_posture_distance_does_not_encode_or_erase_elapsed_time():
    normalized = module.normalize_pose(pose(), 640, 480)
    assert module.pose_distance(normalized, normalized) == 0
    original_times = [0., .5, 1.]
    slower_times = [2*t for t in original_times]
    assert module.playback_span(slower_times) == 2*module.playback_span(original_times)
    for invalid in ([], [0.,0.], [0.,float('nan')]):
        with pytest.raises(ValueError): module.playback_span(invalid)
    # Timing must stay separate: identical geometry is not identical tempo.


def test_temporal_exclusion_removes_self_and_nearby_frames():
    assert module.eligible_indices([0., .5, 1., 1.5, 2.], 1., .5) == [0, 4]
    assert module.eligible_indices([0., .5, 1.], .5, 1.) == []
    with pytest.raises(ValueError): module.eligible_indices([0.], 0., -1.)
