import unittest

from mirrorcoach.person_selection import CoveragePersonSelector


def pose(cx, *, width=.08, hip_y=.55, shoulder_y=.30, missing=()):
    p = [[cx, .5, 0., .9] for _ in range(33)]
    for index in (11, 23): p[index] = [cx-width/2, shoulder_y if index == 11 else hip_y, 0., .9]
    for index in (12, 24): p[index] = [cx+width/2, shoulder_y if index == 12 else hip_y, 0., .9]
    for index in (25, 26): p[index] = [cx+(-1 if index == 25 else 1)*width/2, .70, 0., .9]
    for index in (27, 28, 29, 30, 31, 32): p[index] = [cx+(-1 if index % 2 else 1)*width/2, .90, 0., .9]
    for index in missing: p[index][3] = .1
    return p


def acquire(selector, poses):
    assert selector.choose(poses).index is None
    assert selector.choose(poses).index is None
    return selector.choose(poses)


class SelectionTest(unittest.TestCase):
    def test_initial_selection_chooses_best_landmark_coverage(self):
        s = CoveragePersonSelector()
        self.assertEqual(acquire(s, [pose(.2, missing=(25, 27, 29, 31)), pose(.7)]).index, 1)

    def test_input_order_does_not_swap_locked_person(self):
        s = CoveragePersonSelector()
        self.assertEqual(acquire(s, [pose(.2, missing=(25, 27)), pose(.7)]).index, 1)
        self.assertEqual(s.choose([pose(.69), pose(.2)]).index, 0)

    def test_occlusion_does_not_switch_to_full_bystander(self):
        s = CoveragePersonSelector()
        acquire(s, [pose(.7)])
        self.assertEqual(s.choose([pose(.2), pose(.69, missing=(25, 27, 31))]).index, 1)
        self.assertIsNone(s.choose([pose(.2)]).index)
        self.assertEqual(s.choose([pose(.7), pose(.2)]).index, 0)

    def test_ambiguous_overlap_does_not_pick_an_arbitrary_person(self):
        s = CoveragePersonSelector()
        acquire(s, [pose(.5)])
        result = s.choose([pose(.49), pose(.51)])
        self.assertIsNone(result.index)
        self.assertEqual(result.reason, 'person match ambiguous')
        self.assertEqual(s.choose([pose(.5), pose(.8)]).index, 0)

    def test_matching_hip_alone_cannot_override_displaced_visible_shoulders(self):
        s = CoveragePersonSelector()
        acquire(s, [pose(.5)])
        intruder = pose(.5)
        intruder[11][0] += .4
        intruder[12][0] += .4
        self.assertIsNone(s.choose([intruder]).index)
        self.assertEqual(s.choose([pose(.5)]).index, 0)

    def test_empty_detections_and_invalid_landmarks_do_not_unlock(self):
        s = CoveragePersonSelector()
        acquire(s, [pose(.7)])
        self.assertIsNone(s.choose([]).index)
        self.assertIsNone(s.choose([pose(.2), pose(.7, missing=(11, 12, 23, 24))]).index)
        self.assertEqual(s.choose([pose(.7)]).index, 0)

    def test_temporary_upper_body_occlusion_preserves_target(self):
        s = CoveragePersonSelector()
        acquire(s, [pose(.7)])
        self.assertEqual(s.choose([pose(.2), pose(.69, missing=(11, 12))]).index, 1)
        self.assertEqual(s.choose([pose(.7), pose(.2)]).index, 0)

    def test_temporary_lower_body_occlusion_preserves_target(self):
        s = CoveragePersonSelector()
        acquire(s, [pose(.7)])
        self.assertEqual(s.choose([pose(.2), pose(.69, missing=(23, 24, 25, 26))]).index, 1)
        self.assertEqual(s.choose([pose(.7), pose(.2)]).index, 0)

    def test_no_shared_anchor_does_not_invent_association(self):
        s = CoveragePersonSelector()
        self.assertEqual(acquire(s, [pose(.7, missing=(23, 24))]).index, 0)
        self.assertIsNone(s.choose([pose(.7, missing=(11, 12))]).index)
        self.assertEqual(s.choose([pose(.7)]).index, 0)

    def test_new_workout_reset_allows_new_best_candidate(self):
        s = CoveragePersonSelector()
        acquire(s, [pose(.7)])
        self.assertIsNone(s.choose([pose(.2)]).index)
        s.reset()
        self.assertEqual(acquire(s, [pose(.2)]).index, 0)

    def test_spurious_initial_detection_is_replaced_before_lock(self):
        s = CoveragePersonSelector()
        self.assertIsNone(s.choose([pose(.2)]).index)
        self.assertIsNone(s.choose([pose(.7)]).index)
        self.assertIsNone(s.choose([pose(.7)]).index)
        self.assertEqual(s.choose([pose(.7)]).index, 0)
        self.assertIsNone(s.choose([pose(.2)]).index)

    def test_acquisition_requires_consecutive_detections(self):
        s = CoveragePersonSelector()
        self.assertIsNone(s.choose([pose(.7)]).index)
        self.assertIsNone(s.choose(None).index)
        self.assertEqual(acquire(s, [pose(.7)]).index, 0)

    def test_malformed_or_small_torso_is_not_selected(self):
        s = CoveragePersonSelector()
        self.assertIsNone(s.choose([[], pose(.5, shoulder_y=.54)]).index)
        p = pose(.5); p[11][0] = float('nan'); p[23][0] = float('nan')
        self.assertIsNone(s.choose([p]).index)


if __name__ == '__main__':
    unittest.main()
