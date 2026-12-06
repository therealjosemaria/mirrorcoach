import importlib.util
import math
import unittest
from pathlib import Path

from mirrorcoach.live_torso_coaching import (FRONT_LEAN_RATIO, LIVE_CHEST_CORRECTION, FrontTorsoLean,
                                            LiveTorsoCoach, projected_features, side_view)


class Bank:
    def assess_bottom(self, query):
        return {"outcome": "adjustment", "message": "Lift your chest a little.", "reason": "test"}


def pose(depth=False):
    points = [[.5, .1, 0., 1.] for _ in range(33)]
    for index, xy in {11:(.48,.15),12:(.50,.15),23:(.50,.45),24:(.52,.45),
                      25:(.62 if depth else .51,.52 if depth else .65),
                      26:(.64 if depth else .53,.52 if depth else .65),
                      27:(.52,.84),28:(.54,.84),29:(.50,.84),30:(.52,.84),
                      31:(.56,.84),32:(.58,.84)}.items():
        points[index][:2] = xy
    return points


class LiveTorsoTests(unittest.TestCase):
    def test_two_compatible_frames_cue_once_per_rep_and_loss_clears_pending(self):
        c = LiveTorsoCoach(Bank())
        quality = {x: {"state": "green"} for x in ("light", "blur")}
        def observe(points, timestamp, rep=0):
            return c.observe(points, None, (640, 480), quality, timestamp, "one", rep)
        self.assertIsNone(observe(pose(), 0.)["correction"])
        self.assertIsNone(observe(pose(depth=True), .2)["correction"])
        self.assertEqual(observe(pose(depth=True), .4)["correction"], "As you squat, lift your chest and keep it facing forward.")
        self.assertIsNone(observe(pose(depth=True), .6)["correction"])
        self.assertIsNone(observe(pose(depth=True), .8, 1)["correction"])
        self.assertIsNone(observe(None, 1., 1)["correction"])
        self.assertIsNone(observe(pose(depth=True), 1.2, 1)["correction"])
        self.assertIsNone(observe(pose(), 1.4, 1)["correction"])
        self.assertIsNone(observe(pose(depth=True), 1.6, 1)["correction"])
        self.assertEqual(observe(pose(depth=True), 1.8, 1)["correction"], "As you squat, lift your chest and keep it facing forward.")

    def test_fresh_candidate_is_reoffered_at_most_once_per_second(self):
        c = LiveTorsoCoach(Bank())
        q = {name: {"state": "green"} for name in ("light", "blur")}
        def observe(points, t, rep, generation="one"):
            return c.observe(points, None, (640, 480), q, t, generation, rep)["correction"]
        observe(pose(), 0., 0)
        observe(pose(depth=True), .2, 0)
        self.assertEqual(observe(pose(depth=True), .4, 0), "As you squat, lift your chest and keep it facing forward.")
        for t in (.6, .8, 1.0, 1.2):
            self.assertIsNone(observe(pose(depth=True), t, 0))
        self.assertEqual(observe(pose(depth=True), 1.41, 0), "As you squat, lift your chest and keep it facing forward.")
        self.assertIsNone(observe(pose(depth=True), 1.6, 1))
        self.assertIsNone(observe(None, 1.8, 1))
        self.assertIsNone(observe(pose(depth=True), 2., 1))
        self.assertEqual(observe(pose(depth=True), 2.42, 1), "As you squat, lift your chest and keep it facing forward.")

    def test_corrected_or_unobservable_posture_has_no_candidate_and_new_workout_resets(self):
        class ConditionalBank:
            def __init__(self):
                self.needs_lift = True
            def assess_bottom(self, query):
                return {"outcome": "adjustment" if self.needs_lift else "affirmation",
                        "message": "Lift your chest a little.", "reason": "test"}
        bank = ConditionalBank()
        c = LiveTorsoCoach(bank)
        q = {name: {"state": "green"} for name in ("light", "blur")}
        def observe(points, t, rep):
            return c.observe(points, None, (640, 480), q, t, "one", rep)["correction"]
        observe(pose(), 0., 0)
        observe(pose(depth=True), .2, 0)
        self.assertEqual(observe(pose(depth=True), .4, 0), "As you squat, lift your chest and keep it facing forward.")
        bank.needs_lift = False
        self.assertIsNone(observe(pose(depth=True), .6, 10))
        self.assertIsNone(observe(pose(depth=True), .8, 10))
        self.assertIsNone(observe(None, 1., 10))
        self.assertEqual(c.last_offer_time, .4)
        bank.needs_lift = True
        c.reset_workout()
        observe(pose(), 1.2, 0)
        observe(pose(depth=True), 1.4, 0)
        self.assertEqual(observe(pose(depth=True), 1.6, 0), "As you squat, lift your chest and keep it facing forward.")

    def test_fresh_status_separates_warranted_cleared_and_unknown(self):
        class ConditionalBank:
            outcome = "adjustment"
            def assess_bottom(self, query):
                return {"outcome": self.outcome, "message": "Lift your chest a little.", "reason": "test"}
        bank = ConditionalBank()
        c = LiveTorsoCoach(bank)
        q = {name: {"state": "green"} for name in ("light", "blur")}
        def status(points, t):
            return c.observe(points, None, (640, 480), q, t, "one", 0)
        self.assertEqual(status(pose(), 0.)["status"], "unknown")
        self.assertEqual(status(pose(depth=True), .2)["status"], "unknown")
        self.assertEqual(status(pose(depth=True), .4)["status"], "warranted")
        throttled = status(pose(depth=True), .6)
        self.assertEqual(throttled["status"], "warranted")
        self.assertIsNone(throttled["correction"])
        bank.outcome = "affirmation"
        cleared = status(pose(depth=True), .8)
        self.assertEqual(cleared["status"], "cleared")
        self.assertIsNone(cleared["correction"])
        self.assertEqual(status(None, 1.)["status"], "unknown")

    def test_known_facing_survives_missing_feet_when_required_points_remain_visible(self):
        c = LiveTorsoCoach(Bank())
        q = {name: {"state": "green"} for name in ("light", "blur")}
        c.observe(pose(), None, (640, 480), q, 0., "one", 0)
        self.assertEqual(c.selected, ("left", "image_right"))
        partial = pose(depth=True)
        for index in (29, 30, 31, 32):
            partial[index][3] = 0.
        self.assertIsNone(c.observe(partial, None, (640, 480), q, .2, "one", 0)["correction"])
        self.assertEqual(c.observe(partial, None, (640, 480), q, .4, "one", 0)["correction"],
                         "As you squat, lift your chest and keep it facing forward.")
        expected = projected_features(pose(depth=True), (640, 480), "image_right", "left")
        actual = projected_features(partial, (640, 480), "image_right", "left", require_foot=False)
        self.assertEqual(actual["features"], expected["features"])
        self.assertEqual(actual["torso_degrees"], expected["torso_degrees"])

    def test_missing_measured_joint_never_creates_a_correction(self):
        q = {name: {"state": "green"} for name in ("light", "blur")}
        for index in (11, 12, 23, 24, 25, 27):
            with self.subTest(index=index):
                c = LiveTorsoCoach(Bank())
                c.observe(pose(), None, (640, 480), q, 0., "one", 0)
                partial = pose(depth=True)
                partial[index][3] = 0.
                self.assertIsNone(c.observe(partial, None, (640, 480), q, .2, "one", 0)["correction"])
                self.assertIsNone(c.observe(partial, None, (640, 480), q, .4, "one", 0)["correction"])

    def test_brief_unknown_or_bad_quality_preserves_side_but_clears_cue_evidence(self):
        q = {name: {"state": "green"} for name in ("light", "blur")}
        for mode in ("missing_pose", "missing_shoulder", "bad_light"):
            with self.subTest(mode=mode):
                c = LiveTorsoCoach(Bank())
                c.observe(pose(), None, (640, 480), q, 0., "one", 0)
                self.assertIsNone(c.observe(pose(depth=True), None, (640, 480), q, .2, "one", 0)["correction"])
                bad = pose(depth=True)
                bad_quality = {k: dict(v) for k, v in q.items()}
                if mode == "missing_pose":
                    bad = None
                elif mode == "missing_shoulder":
                    bad[11][3] = 0.
                else:
                    bad_quality["light"]["state"] = "red"
                self.assertIsNone(c.observe(bad, None, (640, 480), bad_quality, .4, "one", 0)["correction"])
                self.assertEqual(c.selected, ("left", "image_right"))
                partial = pose(depth=True)
                for index in (29, 30, 31, 32):
                    partial[index][3] = 0.
                self.assertIsNone(c.observe(partial, None, (640, 480), q, .6, "one", 0)["correction"])
                self.assertEqual(c.observe(partial, None, (640, 480), q, .8, "one", 0)["correction"],
                                 "As you squat, lift your chest and keep it facing forward.")

    def test_prolonged_view_uncertainty_requires_a_fresh_standing_selection(self):
        q = {name: {"state": "green"} for name in ("light", "blur")}
        c = LiveTorsoCoach(Bank())
        c.observe(pose(), None, (640, 480), q, 0., "one", 0)
        for t in (.2, .4, .6, .8):
            self.assertIsNone(c.observe(None, None, (640, 480), q, t, "one", 0)["correction"])
        self.assertIsNone(c.selected)
        self.assertIsNone(c.observe(pose(depth=True), None, (640, 480), q, 1., "one", 0)["correction"])
        self.assertIsNone(c.observe(pose(depth=True), None, (640, 480), q, 1.2, "one", 0)["correction"])

    def test_lost_view_generation_gap_or_visible_reversal_requires_standing_again(self):
        q = {name: {"state": "green"} for name in ("light", "blur")}
        for mode in ("gap", "generation", "frontal", "reverse", "resize"):
            with self.subTest(mode=mode):
                c = LiveTorsoCoach(Bank())
                c.observe(pose(), None, (640, 480), q, 0., "one", 0)
                if mode == "gap":
                    c.observe(pose(depth=True), None, (640, 480), q, 1., "one", 0)
                    t, generation = 1.2, "one"
                elif mode == "generation":
                    c.observe(pose(depth=True), None, (640, 480), q, .2, "two", 0)
                    t, generation = .4, "two"
                else:
                    changed = pose(depth=True)
                    size = (640, 480)
                    if mode == "frontal":
                        changed[11][0], changed[12][0] = .2, .8
                    elif mode == "reverse":
                        changed[31][0], changed[32][0] = .44, .46
                    else:
                        size = (480, 640)
                    c.observe(changed, None, size, q, .2, "one", 0)
                    t, generation = .4, "one"
                partial = pose(depth=True)
                for index in (29, 30, 31, 32):
                    partial[index][3] = 0.
                self.assertIsNone(c.observe(partial, None, (640, 480), q, t, generation, 0)["correction"])
                self.assertIsNone(c.observe(partial, None, (640, 480), q, t + .2, generation, 0)["correction"])

    def test_projected_features_equal_the_frozen_reference_implementation(self):
        path = Path(__file__).resolve().parents[1] / "benchmarks/training-runs/2026-11-06/reference-posture-run-v1/features.py"
        spec = importlib.util.spec_from_file_location("frozen_reference_features", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        points = pose(depth=True)
        actual = projected_features(points, (640, 480), "image_right", "left")
        expected = module.extract(points, (640, 480), facing="image_right", side="left")
        self.assertEqual(actual["features"], expected["features"])
        self.assertEqual(actual["torso_degrees"], expected["torso_degrees"])
        self.assertEqual(actual["sensitivity_degrees"], expected["sensitivity_degrees"])

    def test_missing_or_frontal_view_is_silent_and_resets_evidence(self):
        c = LiveTorsoCoach(Bank())
        quality = {x: {"state": "green"} for x in ("light", "blur")}
        self.assertTrue(side_view(pose(), (640, 480)))
        self.assertIsNone(c.observe(pose(), None, (640, 480), quality, 0., "one", 0)["correction"])
        self.assertIsNone(c.observe(None, None, (640, 480), quality, .2, "one", 0)["correction"])
        self.assertIsNone(c.previous)
        wide = pose()
        wide[11][0], wide[12][0] = .2, .8
        self.assertFalse(side_view(wide, (640, 480)))
        self.assertIsNone(c.observe(wide, None, (640, 480), quality, .4, "one", 0)["correction"])

    def test_nonfinite_values_are_rejected(self):
        points = pose()
        points[25][0] = math.nan
        with self.assertRaises(ValueError):
            projected_features(points, (640, 480), "image_right", "left")


def front(hip_drop=0., torso=.20, lateral=0., width=.20):
    """A person facing a 360x480 camera; torso is the shoulder-to-hip screen height."""
    points = [[.5, .9, 0., 1.] for _ in range(33)]
    hip_y = .45 + hip_drop
    for side, x in enumerate((.5 - width / 2, .5 + width / 2)):
        points[11 + side][:2] = x + lateral, hip_y - torso
        points[23 + side][:2] = x - width * .1 + width * .2 * side, hip_y
        points[25 + side][:2] = x, .65
        points[27 + side][:2] = x, .85
    return points


class FrontLeanTests(unittest.TestCase):
    size = (360, 480)
    quality = {x: {"state": "green"} for x in ("light", "blur")}

    def standing(self, check, start=0.):
        for step in range(3):
            self.assertEqual(check.observe(front(), self.size, self.quality, start + .1 * step, True)["status"],
                             "unknown")
        return start + .3

    def test_sustained_lean_at_depth_is_warranted_and_offered_once_per_second(self):
        check = FrontTorsoLean()
        t = self.standing(check)
        lean = front(hip_drop=.12, torso=.06)
        first = check.observe(lean, self.size, self.quality, t, False)
        self.assertEqual((first["status"], first["correction"]), ("unknown", None), "one frame is not enough")
        self.assertLess(first["torso_height_ratio"], FRONT_LEAN_RATIO)
        second = check.observe(lean, self.size, self.quality, t + .1, False)
        self.assertEqual((second["status"], second["correction"]), ("warranted", LIVE_CHEST_CORRECTION))
        self.assertIsNone(check.observe(lean, self.size, self.quality, t + .5, False)["correction"])
        self.assertEqual(check.observe(lean, self.size, self.quality, t + 1.2, False)["correction"],
                         LIVE_CHEST_CORRECTION)
        # Rising out of the lean is not evidence that the issue cleared.
        check.observe(front(hip_drop=.12, torso=.16), self.size, self.quality, t + 1.4, False)
        self.assertEqual(check.observe(front(), self.size, self.quality, t + 1.8, True)["status"], "unknown")

    def test_a_rep_kept_upright_at_depth_clears_when_standing_again(self):
        check = FrontTorsoLean()
        t = self.standing(check)
        for step in range(3):
            result = check.observe(front(hip_drop=.12, torso=.15), self.size, self.quality, t + .1 * step, False)
            self.assertEqual((result["status"], result["correction"]), ("unknown", None))
        self.assertEqual(check.observe(front(), self.size, self.quality, t + .5, True)["status"], "cleared")
        self.assertEqual(check.observe(front(), self.size, self.quality, t + .6, True)["status"], "unknown")

    def test_no_judgement_without_depth_front_view_reference_or_clear_frames(self):
        cases = {
            "bow without lowering the hips": (front(torso=.06), self.quality),
            "sideways lean": (front(hip_drop=.12, torso=.06, lateral=.15), self.quality),
            "blurred frame": (front(hip_drop=.12, torso=.06), {**self.quality, "blur": {"state": "red"}}),
        }
        for name, (points, quality) in cases.items():
            with self.subTest(name):
                check = FrontTorsoLean()
                t = self.standing(check)
                for step in range(3):
                    result = check.observe(points, self.size, quality, t + .1 * step, False)
                    self.assertEqual((result["status"], result["correction"]), ("unknown", None))
        oblique = FrontTorsoLean()
        for step in range(3):
            oblique.observe(front(width=.08), self.size, self.quality, .1 * step, True)
        for step in range(3):
            result = oblique.observe(front(hip_drop=.12, torso=.06, width=.08), self.size, self.quality,
                                     .5 + .1 * step, False)
            self.assertEqual(result["status"], "unknown", "not facing the camera")
        unreferenced = FrontTorsoLean()
        for step in range(3):
            self.assertEqual(unreferenced.observe(front(hip_drop=.12, torso=.06), self.size, self.quality,
                                                  .1 * step, False)["status"], "unknown")

    def test_live_coach_uses_the_front_check_only_when_not_side_on(self):
        coach = LiveTorsoCoach(Bank())
        def observe(points, t, standing):
            return coach.observe(points, None, self.size, self.quality, t, "front", 0, standing=standing)
        for step in range(3):
            observe(front(), .1 * step, True)
        observe(front(hip_drop=.12, torso=.06), .4, False)
        result = observe(front(hip_drop=.12, torso=.06), .5, False)
        self.assertEqual((result["status"], result["correction"], result["view"]),
                         ("warranted", LIVE_CHEST_CORRECTION, "front"))
        # A side view resets the front reference; the side check takes over.
        observe(pose(), .6, True)
        self.assertEqual(len(coach.front.standing), 0)
        self.assertEqual(observe(front(hip_drop=.12, torso=.06), .7, False)["status"], "unknown")

    def test_turning_oblique_at_depth_after_front_calibration_does_not_cue(self):
        coach = LiveTorsoCoach(Bank())

        def observe(points, t, standing=False):
            return coach.observe(points, None, self.size, self.quality, t, "front", 0, standing=standing)

        for step in range(3):
            observe(front(), .1 * step, standing=True)
        lean = front(hip_drop=.12, torso=.06)
        oblique = front(hip_drop=.12, torso=.06, width=.08)
        self.assertEqual(observe(lean, .4)["status"], "unknown")
        # Shoulders narrowed by a turn: the shorter torso is not lean evidence,
        # and the two-frame lean streak starts again afterwards.
        for timestamp in (.5, .6):
            result = observe(oblique, timestamp)
            self.assertEqual((result["status"], result["correction"]), ("unknown", None))
        self.assertEqual(observe(lean, .7)["status"], "unknown")
        self.assertEqual(observe(lean, .8)["correction"], LIVE_CHEST_CORRECTION)


if __name__ == "__main__":
    unittest.main()
