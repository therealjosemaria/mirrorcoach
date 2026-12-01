import copy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from mirrorcoach.live_stance_hip import LiveStanceHip


REPO = Path(__file__).resolve().parents[1]
REFERENCE = REPO / "benchmarks/training-runs/2026-11-04/stance-transfer-v1/reference.json"
QUALITY = {"light": {"state": "green"}, "blur": {"state": "green"}}
SESSION = SimpleNamespace(started=True, current=0)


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

    def test_real_healthfx_front_samples_have_the_expected_setup_correction(self):
        trace = Path("/Users/josemosciaro/meta_pt/benchmarks/private/four-component-measurement-v2/POSE_TRACE.json")
        if not trace.exists():
            self.skipTest("Private cached trace unavailable")
        rows = json.loads(trace.read_text())
        events = []
        for row in sorted((r for r in rows if r["view"] == "front" and r["dense_rate_sample"]),
                          key=lambda r: r["source_pts_seconds"]):
            events.extend(self.coach.observe(row["source_pts_seconds"],
                          (row["image_points"], row["world_points"], row["image_size"], QUALITY), SESSION))
        self.assertEqual([item["component"] for item in events], ["stance"])


if __name__ == "__main__":
    unittest.main()
