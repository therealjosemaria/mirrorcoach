from copy import deepcopy

import pytest

from mirrorcoach.hip_back_guidance import SELECTED, measure
from mirrorcoach.hip_practice import assess
from mirrorcoach.locked_hip_leg import LockedHipLeg, RIGHT


RULES = dict(minimum_visibility=.8, image_margin_pixels=2.,
             minimum_segment_pixels=10., minimum_hip_delta_pixels=3.,
             minimum_bend_delta_degrees=10., upright_minimum_degrees=150.)
SIZE = (100, 100)


def pose(left_visibility=1., right_visibility=1., bent=False):
    points = [[.5, .5, 0., 1.] for _ in range(33)]
    values = [(50, 30), (50, 55), (50, 80), (55, 85), (40, 85)]
    if bent:
        values = [(65, 50), (40, 60), (50, 80), (55, 85), (40, 85)]
    for indices, visibility in ((SELECTED, left_visibility), (RIGHT, right_visibility)):
        for index, (x, y) in zip(indices, values):
            points[index] = [x / 100, y / 100, 0., visibility]
    return points


def test_default_left_measurement_is_identical_even_with_better_right_visibility():
    points = pose(left_visibility=.8, right_visibility=1.)
    lock = LockedHipLeg(points, SIZE, RULES)
    assert lock.side == 'left' and lock.indices == SELECTED
    assert lock.setup_measurement == measure(points, SIZE, RULES)
    for current in (points, pose(bent=True), None):
        assert lock.measure(current, SIZE) == measure(current, SIZE, RULES)


def test_right_fallback_uses_only_setup_and_matches_copied_slot_measurement():
    points = pose(left_visibility=.79)
    original = deepcopy(points)
    lock = LockedHipLeg(points, SIZE, RULES)
    adapted = deepcopy(points)
    for destination, source in zip(SELECTED, RIGHT):
        adapted[destination] = deepcopy(points[source])
    assert lock.side == 'right' and lock.indices == RIGHT
    assert lock.setup_measurement == measure(adapted, SIZE, RULES)
    assert lock.measure(points, SIZE) == measure(adapted, SIZE, RULES)
    assert points == original


@pytest.mark.parametrize('initial_side', ['left', 'right'])
def test_later_visibility_changes_never_switch_the_locked_leg(initial_side):
    setup = pose(left_visibility=1. if initial_side == 'left' else .79)
    lock = LockedHipLeg(setup, SIZE, RULES)
    later = pose(left_visibility=.79 if initial_side == 'left' else 1.,
                 right_visibility=.79 if initial_side == 'right' else 1., bent=True)
    current = lock.measure(later, SIZE)
    assert not current['observable']
    assert lock.side == initial_side
    with pytest.raises(ValueError, match='observable'):
        assess(lock.setup_measurement, current, exercise='bodyweight_squat',
               facing='image_left')
    assert lock.measure(pose(bent=True), SIZE)['observable']
    assert lock.side == initial_side


def test_selection_does_not_depend_on_the_later_coaching_answer():
    setup = pose(left_visibility=.79)
    lock = LockedHipLeg(setup, SIZE, RULES)
    lowering = lock.measure(pose(bent=True), SIZE)
    first = lock.setup_measurement
    positive = assess(first, lowering, exercise='bodyweight_squat', facing='image_left')
    opposite = assess(first, lowering, exercise='bodyweight_squat', facing='image_right')
    assert positive['outcome'] == 'affirmation'
    assert opposite['outcome'] == 'adjustment'
    assert lock.side == 'right'


def test_inputs_rules_and_reported_setup_cannot_mutate_the_stored_setup():
    points = pose(left_visibility=.79)
    rules = deepcopy(RULES)
    original = deepcopy(points)
    lock = LockedHipLeg(points, SIZE, rules)
    expected = lock.setup_measurement
    lock.measure(pose(bent=True), SIZE)
    assert points == original and rules == RULES
    points[24][0] = .9
    rules['minimum_visibility'] = 0.
    reported = lock.setup_measurement
    reported['observable'] = False
    assert lock.setup_measurement == expected
    assert not lock.measure(pose(right_visibility=.79), SIZE)['observable']
    with pytest.raises(AttributeError):
        lock.side = 'left'


@pytest.mark.parametrize('points', [None, pose(.79, .79)])
def test_no_usable_setup_leg_stops_without_inventing_a_measurement(points):
    with pytest.raises(ValueError, match='No usable setup leg'):
        LockedHipLeg(points, SIZE, RULES)


def test_unchanged_margin_and_segment_rules_also_apply_to_fallback():
    points = pose(left_visibility=.79)
    points[24][0] = .01
    with pytest.raises(ValueError, match='No usable setup leg'):
        LockedHipLeg(points, SIZE, RULES)
    points = pose(left_visibility=.79)
    points[24] = deepcopy(points[26])
    with pytest.raises(ValueError, match='No usable setup leg'):
        LockedHipLeg(points, SIZE, RULES)


def test_changed_dimensions_require_new_context_and_rules_cannot_be_retuned():
    lock = LockedHipLeg(pose(), SIZE, RULES)
    with pytest.raises(ValueError, match='dimensions'):
        lock.measure(pose(), (200, 100))
    for key, value in [('minimum_visibility', .79), ('image_margin_pixels', 1.),
                       ('minimum_segment_pixels', 9.)]:
        changed = {**RULES, key: value}
        with pytest.raises(ValueError, match='Unchanged'):
            LockedHipLeg(pose(), SIZE, changed)
