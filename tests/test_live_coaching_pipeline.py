import base64
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import Mock
from uuid import UUID, uuid4

from mirrorcoach.pi_squat_guided import FRAME_CHECKS
from mirrorcoach.pi_squat_service import SquatDevelopment
from mirrorcoach.pi_squat_session import Observation
from mirrorcoach.live_stance_hip import LiveStanceHip


class LiveCoachingPipelineTest(unittest.TestCase):
    def test_real_stance_coach_waits_for_counted_first_rep(self):
        source = Path(__file__).resolve().parents[1] / "benchmarks/training-runs/2026-11-04/stance-transfer-v1/reference.json"
        data = json.loads(source.read_text())
        points = copy.deepcopy(data["points"])
        midpoint = (points[27][0] + points[28][0]) / 2
        for index in (27, 28):
            points[index][0] = midpoint + (points[index][0] - midpoint) * .5
        world = [[0., 0., 0.] for _ in range(33)]
        world[23], world[24] = [-.1, 0., 0.], [.1, 0., 0.]
        checks = {name: {"state": "green", "reason": "visible"} for name in FRAME_CHECKS}

        class Pose:
            live_continuity = True
            browser_counting = True
            angle = 180.
            def reset(self):
                pass
            def __call__(self, image, **options):
                return Observation(self.angle, True, quality=checks, full_body_landmarks_inside=True,
                                   coaching_input=(points, world, data["image_size"], checks))

        now, pose = [1.], Pose()
        app = SquatDevelopment(pose, clock=lambda: now[0], split_voice=True,
                               phone_tracking=True, manual_counting=True, continuous_counting=True)
        app.live_stance_hip = LiveStanceHip()
        generation = str(uuid4())
        app.dispatch("/v1/preview", {"generation": generation})
        app.dispatch("/v1/control/begin", {"generation": generation,
                                             "revision": app.status()["workout"]["revision"]})
        packets = []
        for sequence, angle in enumerate([180.] * 8 + [80.] * 10 + [180.] * 12):
            pose.angle = angle
            now[0] = 1. + sequence * .1
            packets.append(app.dispatch("/v1/frame", {"generation": generation, "sequence": sequence,
                               "seconds": sequence * .1, "jpeg": base64.b64encode(b"frame").decode()}))
        self.assertEqual(packets[-1]["current_reps"], 1)
        stance = [(row["current_reps"], e["text"]) for row in packets for e in row["events"]
                  if e["kind"] == "correction" and e["text"] == "Place your feet about shoulder-width apart."]
        self.assertTrue(stance)
        self.assertTrue(all(rep >= 1 for rep, _ in stance))

    def test_new_workout_clears_component_reminder_state(self):
        app = SquatDevelopment(None, clock=lambda: 1., split_voice=True,
                               phone_tracking=True, manual_counting=True, continuous_counting=True)
        stance, torso = Mock(), Mock()
        app.live_stance_hip, app.live_torso_coach = stance, torso
        generation = str(uuid4())
        app.dispatch("/v1/preview", {"generation": generation})
        workout_id = app.status()["workout"]["workout_id"]
        self.assertEqual(UUID(workout_id).version, 4)
        self.assertNotEqual(workout_id, generation)
        # A camera/view reset is a tracking reset, not a new workout.
        stance.reset.assert_called_once()
        stance.reset_workout.assert_not_called()
        app.dispatch("/v1/control/begin", {"generation": generation,
                                           "revision": app.status()["workout"]["revision"]})
        # A replacement camera, reload or resume retains this workout's ID.
        generation = str(uuid4())
        preview = app.dispatch("/v1/preview", {"generation": generation})
        self.assertEqual(preview["workout"]["workout_id"], workout_id)
        self.assertEqual(app.status()["workout"]["workout_id"], workout_id)
        app.dispatch("/v1/control/finish", {"generation": generation,
                                            "revision": app.status()["workout"]["revision"]})
        app.dispatch("/v1/control/new-workout", {"generation": generation,
                                                 "revision": app.status()["workout"]["revision"]})
        self.assertNotEqual(app.status()["workout"]["workout_id"], workout_id)
        stance.reset_workout.assert_called_once()
        torso.reset_workout.assert_called_once()

    def test_end_rotates_workout_id_without_reusing_camera_generation(self):
        app = SquatDevelopment(None, clock=lambda: 1., split_voice=True,
                               phone_tracking=True, manual_counting=True, continuous_counting=True)
        generation = str(uuid4())
        app.dispatch("/v1/preview", {"generation": generation})
        old_id = app.status()["workout"]["workout_id"]
        app.dispatch("/v1/end", {"generation": generation})
        new_id = app.status()["workout"]["workout_id"]
        self.assertNotEqual(old_id, new_id)
        self.assertNotEqual(generation, new_id)
        self.assertEqual(UUID(new_id).version, 4)

    def test_bad_coaching_evidence_does_not_block_counting(self):
        checks = {name: {"state": "green", "reason": "visible"} for name in FRAME_CHECKS}
        class Pose:
            live_continuity = True
            browser_counting = True
            def reset(self):
                pass
            def __call__(self, image, **options):
                return Observation(180., True, quality=checks,
                                   coaching_input=([None] * 33, None, (640, 480), checks))
        class FailingCoach:
            def reset(self):
                pass
            def observe(self, *args, **kwargs):
                raise ValueError("Unavailable observation")
        app = SquatDevelopment(Pose(), clock=lambda: 1., split_voice=True,
                               phone_tracking=True, manual_counting=True, continuous_counting=True)
        app.live_torso_coach = FailingCoach()
        generation = str(uuid4())
        app.dispatch("/v1/preview", {"generation": generation})
        app.dispatch("/v1/control/begin", {"generation": generation,
                                             "revision": app.status()["workout"]["revision"]})
        result = app.dispatch("/v1/frame", {"generation": generation, "sequence": 0,
                                           "seconds": .1, "jpeg": base64.b64encode(b"frame").decode()})
        self.assertEqual(result["current_reps"], 0)
        self.assertTrue(result["started"])

    def test_independent_cues_flow_through_frame_without_changing_count(self):
        checks = {name: {"state": "green", "reason": "visible"} for name in FRAME_CHECKS}

        class Pose:
            live_continuity = True
            browser_counting = True
            def reset(self):
                pass
            def __call__(self, image, **options):
                return Observation(180., True, quality=checks,
                                   coaching_input=([None] * 33, None, (640, 480), checks))

        class StanceHip:
            last_evidence = {"stance": "warranted", "hips": "unknown"}
            def reset(self):
                pass
            def observe(self, timestamp, data, session):
                return [{"component": "stance", "text": "Move your feet a little farther apart."}]

        class Torso:
            def reset(self):
                pass
            def observe(self, points, world, size, quality, timestamp, generation, rep, *, standing=False):
                return {"correction": "As you squat, lift your chest and keep it facing forward.", "status": "warranted"}

        now = [1.]
        app = SquatDevelopment(Pose(), clock=lambda: now[0], split_voice=True,
                               phone_tracking=True, manual_counting=True, continuous_counting=True)
        app.live_stance_hip, app.live_torso_coach = StanceHip(), Torso()
        generation = str(uuid4())
        app.dispatch("/v1/preview", {"generation": generation})
        app.dispatch("/v1/control/begin", {"generation": generation,
                                             "revision": app.status()["workout"]["revision"]})
        result = app.dispatch("/v1/frame", {"generation": generation, "sequence": 0,
                                           "seconds": .1, "jpeg": base64.b64encode(b"frame").decode()})
        self.assertEqual(result["current_reps"], 0)
        self.assertEqual(result["correction_evidence"], {"stance": "warranted", "hips": "unknown", "torso": "warranted"})
        self.assertEqual([(event["kind"], event["text"]) for event in result["events"]],
                         [("correction", "Move your feet a little farther apart."),
                          ("correction", "As you squat, lift your chest and keep it facing forward.")])


if __name__ == "__main__":
    unittest.main()
