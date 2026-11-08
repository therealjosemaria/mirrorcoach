import copy
import unittest

from mirrorcoach.torso_response import assess, assess_regions


REFERENCE = dict(id="selected", exercise="bodyweight_squat",
                 view_context="near_side", position_context="low_squat",
                 minimum_degrees=23.55277958610673,
                 target_degrees=27.024640429944,
                 maximum_degrees=30.63816690985974)


class TorsoResponseTests(unittest.TestCase):
    def check(self, value, **kwargs):
        args = dict(evidence_id="frame_1", view_context="near_side",
                    position_context="low_squat")
        args.update(kwargs)
        return assess(value, REFERENCE, **args)

    def test_real_exposed_positive_and_inclusive_boundaries(self):
        for angle in (REFERENCE["minimum_degrees"], 30.04530099149876,
                      REFERENCE["maximum_degrees"]):
            with self.subTest(angle=angle):
                r = self.check(angle)
                self.assertEqual(r["relation"], "inside")
                self.assertEqual(r["affirmation"], "Good, keep your chest up.")
                self.assertEqual(r["distance"], 0)
                self.assertIsNone(r["correction"])

    def test_above_has_correct_direction_and_distance(self):
        r = self.check(REFERENCE["maximum_degrees"] + 5)
        self.assertEqual(r["relation"], "above")
        self.assertAlmostEqual(r["distance"], 5)
        self.assertEqual(r["correction"], "Lift your chest a little.")
        self.assertEqual(r["direction"], "less_forward_lean")
        self.assertIsNone(r["affirmation"])

    def test_below_is_not_a_forced_forward_lean_instruction(self):
        r = self.check(REFERENCE["minimum_degrees"] - 5)
        self.assertEqual(r["relation"], "below")
        self.assertAlmostEqual(r["distance"], 5)
        self.assertFalse(r["cue_supported"])
        self.assertIsNone(r["correction"])
        self.assertIsNone(r["affirmation"])

    def test_synthetic_trajectory_preserves_distances_and_overshoot(self):
        values = [40, 35, 35, 30, 20, 40]
        rows = [self.check(v, evidence_id=str(i)) for i, v in enumerate(values)]
        self.assertEqual([r["relation"] for r in rows],
                         ["above", "above", "above", "inside", "below", "above"])
        self.assertGreater(rows[0]["distance"], rows[1]["distance"])
        self.assertEqual(rows[1]["distance"], rows[2]["distance"])
        self.assertIsNone(rows[4]["correction"])

    def test_invalid_or_occluded_cannot_become_praise(self):
        for value in (None, True, "27", float("nan"), float("inf"), -1, 90, 180):
            with self.subTest(value=value):
                r = self.check(value)
                self.assertEqual(r["relation"], "unavailable")
                self.assertIsNone(r["correction"])
                self.assertIsNone(r["affirmation"])
                self.assertIsNone(r["distance"])
        self.assertEqual(self.check(27, observable=False)["relation"], "unavailable")

    def test_incompatible_context_is_unavailable(self):
        for change in (dict(view_context="front"), dict(position_context="standing"),
                       dict(exercise="deadlift"), dict(view_context=None)):
            with self.subTest(change=change):
                self.assertEqual(self.check(27, **change)["relation"], "unavailable")

    def test_reference_is_immutable_and_invalid_config_rejected(self):
        original = copy.deepcopy(REFERENCE)
        self.check(40)
        self.assertEqual(REFERENCE, original)
        for change in (dict(minimum_degrees=32), dict(target_degrees=float("nan")),
                       dict(maximum_degrees=90), dict(id="")):
            r = dict(REFERENCE, **change)
            with self.assertRaises(ValueError):
                assess(27, r, evidence_id="x", view_context="near_side",
                       position_context="low_squat")

    def test_evidence_admission_is_explicit(self):
        for args in (dict(evidence_id=""), dict(observable="yes")):
            with self.assertRaises(ValueError):
                self.check(27, **args)

    def test_disjoint_compatible_regions_do_not_fill_the_gap(self):
        reference = dict(REFERENCE, accepted_intervals=[[10, 20], [40, 50]])
        def call(v):
            return assess_regions(v, reference, evidence_id="regions",
                                  view_context="near_side", position_context="low_squat")
        self.assertEqual(call(45)["relation"], "inside")
        self.assertEqual(call(25)["relation"], "above")
        self.assertEqual(call(25)["correction"], "Lift your chest a little.")
        self.assertEqual(call(35)["relation"], "below")
        self.assertIsNone(call(35)["correction"])
        self.assertIsNone(call(30)["correction"])
        self.assertEqual(call(30)["reason"], "equidistant_regions_no_unique_direction")
        self.assertEqual(call(None)["relation"], "unavailable")

    def test_invalid_regions_rejected(self):
        for regions in ([], [[1, 90]], [[20, 10]], [[True, 30]], [[float("nan"), 20]]):
            with self.subTest(regions=regions), self.assertRaises(ValueError):
                assess_regions(25, dict(REFERENCE, accepted_intervals=regions),
                               evidence_id="bad", view_context="near_side",
                               position_context="low_squat")


if __name__ == "__main__":
    unittest.main()
