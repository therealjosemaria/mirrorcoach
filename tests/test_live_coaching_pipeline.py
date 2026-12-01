import base64
import unittest
from uuid import uuid4

from mirrorcoach.pi_squat_guided import FRAME_CHECKS
from mirrorcoach.pi_squat_service import SquatDevelopment
from mirrorcoach.pi_squat_session import Observation


class LiveCoachingPipelineTest(unittest.TestCase):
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
            def observe(self, *args):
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
            def reset(self):
                pass
            def observe(self, timestamp, data, session):
                return [{"component": "stance", "text": "Move your feet a little farther apart."}]

        class Torso:
            def reset(self):
                pass
            def observe(self, points, world, size, quality, timestamp, generation, rep):
                return {"correction": "Lift your chest a little."}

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
        self.assertEqual([(event["kind"], event["text"]) for event in result["events"]],
                         [("correction", "Move your feet a little farther apart."),
                          ("correction", "Lift your chest a little.")])


if __name__ == "__main__":
    unittest.main()
