import copy
import pytest

from mirrorcoach.hip_back_guidance import SELECTED, CUE, measure, describe

RULES = dict(minimum_visibility=.8, image_margin_pixels=2., minimum_segment_pixels=10.,
             minimum_hip_delta_pixels=3., minimum_bend_delta_degrees=10.,
             upright_minimum_degrees=150.)


def pose(bent=False, offset=0., mirror=False):
    p = [[.5, .5, 0., 1.] for _ in range(33)]
    values = [(50, 30), (50, 55), (50, 80), (55, 85), (40, 85)]
    if bent:
        values = [(65, 50), (40, 60), (50, 80), (55, 85), (40, 85)]
    for i, (x, y) in zip(SELECTED, values):
        x += offset
        p[i] = [(100-x if mirror else x)/100, y/100, 0., 1.]
    return p


def m(p):
    return measure(p, (100, 100), RULES)


def test_motion_and_static_controls():
    up, down = m(pose()), m(pose(True))
    result = describe(up, down, RULES)
    assert result['phase'] == 'descent' and result['cue'] == CUE
    assert result['evidence']['hip_back_relative_ankle_delta_pixels'] == pytest.approx(15)
    assert result['correction_needed'] is None
    assert describe(down, up, RULES)['phase'] == 'ascent'
    assert describe(down, up, RULES)['cue'] is None
    assert describe(up, None, RULES)['relationship'] == 'upright_visible'
    assert describe(up, None, RULES)['cue'] is None


def test_common_horizontal_translation_and_explicit_facing():
    a = describe(m(pose()), m(pose(True, offset=10)), RULES)
    assert a['evidence']['hip_back_relative_ankle_delta_pixels'] == pytest.approx(15)
    b = describe(m(pose(mirror=True)), m(pose(True, mirror=True)), RULES, facing='image_right')
    assert b['cue'] == CUE
    with pytest.raises(ValueError):
        describe(m(pose()), m(pose(True)), RULES, facing='auto')


def test_bend_without_back_movement_cannot_emit_teaching_action():
    first, second = m(pose()), m(pose(True))
    second['hip_relative_ankle_x_pixels'] = first['hip_relative_ankle_x_pixels']
    result = describe(first, second, RULES)
    assert result['phase'] == 'descent'
    assert result['relationship'] == 'unresolved' and result['cue'] is None
    assert describe(first, m(pose(True)), RULES, guided_practice=False)['cue'] is None


@pytest.mark.parametrize('index', SELECTED)
def test_hidden_or_clipped_required_point_cannot_be_used(index):
    p = pose(True)
    p[index][3] = .79
    assert not m(p)['observable']
    p[index][3] = 1.
    p[index][1] = .995
    result = describe(m(pose()), m(p), RULES)
    assert result['relationship'] == 'cannot_assess' and result['cue'] is None


def test_small_or_nonfinite_geometry_is_not_an_observation():
    p = pose();p[23] = copy.copy(p[25])
    assert not m(p)['observable']
    p = pose();p[23][0] = float('nan')
    assert not m(p)['observable']
    assert not measure(None, (100, 100), RULES)['observable']
