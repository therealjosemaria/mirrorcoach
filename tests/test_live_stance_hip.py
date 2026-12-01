import copy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from mirrorcoach.live_stance_hip import LiveStanceHip


REPO = Path(__file__).resolve().parents[1]
REFERENCE = REPO / "benchmarks/training-runs/2026-11-04/stance-transfer-v1/reference.json"
QUALITY = {"light": {"state": "green"}, "blur": {"state": "green"}}
SESSION = SimpleNamespace(started=True, current=1, previous_sets=())


class LiveStanceHipTests(unittest.TestCase):
    def setUp(self):
        data = json.loads(REFERENCE.read_text())
        self.points = data["points"]
        self.size = data["image_size"]
        self.world = [[0., 0., 0.] for _ in range(33)]
        self.world[23] = [-.1, 0., 0.]
        self.world[24] = [.1, 0., 0.]
        self.coach = LiveStanceHip()

    def call(self, t, points=None, quality=QUALITY):
        return self.coach.observe(t, (self.points if points is None else points, self.world,
                                       self.size, quality), SESSION)

    def test_reference_match_and_missing_foot_stay_quiet(self):
        for i in range(4):
            self.assertEqual(self.call(i * .1), [])
        points = copy.deepcopy(self.points)
        points[31][3] = .1
        for i in range(4, 9):
            self.assertEqual(self.call(i * .1, points), [])

    def test_narrow_stance_is_corrected_once(self):
        points = copy.deepcopy(self.points)
        midpoint = (points[27][0] + points[28][0]) / 2
        for i in (27, 28):
            points[i][0] = midpoint + (points[i][0] - midpoint) * .5
        events = [event for i in range(9) for event in self.call(i * .1, points)]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["component"], "stance")
        self.assertEqual(events[0]["text"], "Place your feet about shoulder-width apart.")

    def test_narrow_stance_waits_until_first_completed_rep(self):
        points = copy.deepcopy(self.points)
        midpoint = (points[27][0] + points[28][0]) / 2
        for index in (27, 28):
            points[index][0] = midpoint + (points[index][0] - midpoint) * .5
        session = SimpleNamespace(started=True, current=0, previous_sets=(), lowered=False)
        data = (points, self.world, self.size, QUALITY)
        for i in range(8):
            self.assertEqual(self.coach.observe(i * .1, data, session), [])
        self.assertEqual(self.coach.last_evidence["stance"], "warranted")
        self.assertIsNone(self.coach.last_stance_offer)
        session.current = 1
        self.assertEqual(self.coach.observe(.8, data, session), [
            {"component": "stance", "text": "Place your feet about shoulder-width apart."}])

        # A camera reset or a new set retains completed workout history.
        self.coach.reset()
        session.current, session.previous_sets = 0, (1,)
        events = [item for i in range(3) for item in self.coach.observe(1 + i * .1, data, session)]
        self.assertEqual(len(events), 1)

        # A new workout has no completed reps, even with the same camera.
        self.coach.reset_workout()
        session.previous_sets = ()
        for i in range(4):
            self.assertEqual(self.coach.observe(2 + i * .1, data, session), [])

    def test_pre_rep_narrow_stance_does_not_survive_a_visible_correction(self):
        narrow = copy.deepcopy(self.points)
        midpoint = (narrow[27][0] + narrow[28][0]) / 2
        for index in (27, 28):
            narrow[index][0] = midpoint + (narrow[index][0] - midpoint) * .5
        session = SimpleNamespace(started=True, current=0, previous_sets=(), lowered=False)
        for i in range(3):
            self.assertEqual(self.coach.observe(i * .1, (narrow, self.world, self.size, QUALITY), session), [])
        session.current = 1
        for i in range(3, 7):
            self.assertEqual(self.coach.observe(i * .1, (self.points, self.world, self.size, QUALITY), session), [])
        self.assertEqual(self.coach.last_evidence["stance"], "cleared")

    def test_narrow_stance_offers_fresh_evidence_at_most_once_per_second(self):
        points = copy.deepcopy(self.points)
        midpoint = (points[27][0] + points[28][0]) / 2
        for i in (27, 28):
            points[i][0] = midpoint + (points[i][0] - midpoint) * .5
        offers = []
        for i in range(32):
            t = i / 10
            if self.call(t, points):
                offers.append(t)
            if i >= 2:
                self.assertEqual(self.coach.last_evidence["stance"], "warranted")
        self.assertEqual(offers, [.2, 1.2, 2.2])

        # Missing or unsuitable evidence is unknown rather than cleared.
        missing = copy.deepcopy(points)
        missing[31][3] = .1
        self.call(3.2, missing)
        self.assertEqual(self.coach.last_evidence["stance"], "unknown")
        # An observed matching stance clears the queued suggestion only after
        # three independent consecutive observations.
        for i in range(3):
            self.call(3.3 + .1 * i, self.points)
        self.assertEqual(self.coach.last_evidence["stance"], "cleared")

    def test_observed_wide_stance_clears_widen_advice_without_new_correction(self):
        wide = copy.deepcopy(self.points)
        midpoint = (wide[27][0] + wide[28][0]) / 2
        for i in (27, 28):
            wide[i][0] = midpoint + (wide[i][0] - midpoint) * 1.2
        for i in range(3):
            self.assertEqual(self.call(i / 10, wide), [])
        self.assertEqual(self.coach.last_evidence["stance"], "cleared")

    def test_hip_offer_is_refreshed_only_while_supported_not_on_ascent(self):
        self.world[23] = [0., 0., -.1]
        self.world[24] = [0., 0., .1]
        points = copy.deepcopy(self.points)
        for index, xy in {23: (.35, .43), 25: (.35, .65), 27: (.35, .87),
                          29: (.34, .88), 31: (.39, .88)}.items():
            points[index][:2] = xy
            points[index][3] = .99
        self.call(0., points)
        bent = copy.deepcopy(points)
        bent[23][1], bent[25][0] = .50, .42
        self.assertEqual(len(self.call(.1, bent)), 1)
        self.assertEqual(self.coach.last_evidence["hips"], "warranted")
        self.assertEqual(self.call(.6, bent), [])
        self.assertEqual(self.coach.last_evidence["hips"], "warranted")
        self.assertEqual(len(self.call(1.1, bent)), 1)
        self.assertEqual(self.coach.last_evidence["hips"], "warranted")
        self.assertEqual(self.call(1.2, points), [])
        self.assertEqual(self.coach.last_evidence["hips"], "unknown")

    def test_different_components_do_not_run_when_view_or_light_is_unknown(self):
        self.assertEqual(self.coach.observe(0, None, SESSION), [])
        dark = {"light": {"state": "red"}, "blur": {"state": "unknown"}}
        self.assertEqual(self.call(.1, quality=dark), [])
        self.assertIsNone(self.coach.hip_anchor)

    def test_side_hip_initiation_uses_one_locked_leg_and_one_cue(self):
        self.world[23] = [0., 0., -.1]
        self.world[24] = [0., 0., .1]
        points = copy.deepcopy(self.points)
        for index, xy in {23: (.35, .43), 25: (.35, .65), 27: (.35, .87),
                          29: (.34, .88), 31: (.39, .88)}.items():
            points[index][:2] = xy
            points[index][3] = .99
        self.assertEqual(self.call(0., points), [])
        bent = copy.deepcopy(points)
        bent[23][1] = .50
        bent[25][0] = .42
        events = [event for i in range(1, 6) for event in self.call(i * .1, bent)]
        self.assertEqual([event["component"] for event in events], ["hips"])

    def test_first_rep_gate_does_not_suppress_hip_correction(self):
        self.world[23], self.world[24] = [0., 0., -.1], [0., 0., .1]
        points = copy.deepcopy(self.points)
        for index, xy in {23: (.35, .43), 25: (.35, .65), 27: (.35, .87),
                          29: (.34, .88), 31: (.39, .88)}.items():
            points[index][:2] = xy
            points[index][3] = .99
        session = SimpleNamespace(started=True, current=0, previous_sets=(), lowered=False)
        self.assertEqual(self.coach.observe(0., (points, self.world, self.size, QUALITY), session), [])
        bent = copy.deepcopy(points)
        bent[23][1], bent[25][0] = .50, .42
        events = self.coach.observe(.1, (bent, self.world, self.size, QUALITY), session)
        self.assertEqual([event["component"] for event in events], ["hips"])

    def test_real_healthfx_front_samples_have_the_expected_setup_correction(self):
        trace = Path("/Users/josemosciaro/meta_pt/benchmarks/private/four-component-measurement-v2/POSE_TRACE.json")
        if not trace.exists():
            self.skipTest("Private cached trace unavailable")
        rows = json.loads(trace.read_text())
        events = []
        for row in sorted((r for r in rows if r["view"] == "front" and r["dense_rate_sample"]),
                          key=lambda r: r["source_pts_seconds"]):
            events.extend((row["source_pts_seconds"], item) for item in self.coach.observe(
                row["source_pts_seconds"], (row["image_points"], row["world_points"], row["image_size"], QUALITY), SESSION))
        self.assertTrue(events)
        self.assertTrue(all(item["component"] == "stance" for _, item in events))
        self.assertTrue(all(b[0] - a[0] >= 1.0 - 1e-9 for a, b in zip(events, events[1:])))


if __name__ == "__main__":
    unittest.main()
