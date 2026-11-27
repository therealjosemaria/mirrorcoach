import unittest
from unittest.mock import patch
from uuid import uuid4

from mirrorcoach.pi_squat_service import SquatDevelopment
from mirrorcoach.pi_squat_session import Observation, PiSquatSession


class LiveFixture:
    def __init__(self):
        self.session = PiSquatSession()
        self.generation = str(uuid4())
        self.session.preview(self.generation)
        self.sequence = 0
        self.clock = 0
        self.events = []

    def frames(self, angle, count, *, framed=True, rest=False):
        for _ in range(count):
            self.sequence += 1
            self.clock += 1 / 12
            self.events.extend(self.session.receive(
                self.generation, self.sequence, self.clock, self.clock, Observation(angle, framed, rest),
            ))

    def rep(self):
        self.frames(179, 8)
        self.frames(65, 17)
        self.frames(179, 12)


class TestPiSquatDevelopment(unittest.TestCase):
    def test_eight_then_five_with_pause_and_with_video_loss(self):
        for outage in (False, True):
            with self.subTest(video_loss=outage):
                run = LiveFixture()
                with self.assertRaises(ValueError):
                    run.session.begin(run.clock)
                run.frames(179, 3)
                run.session.begin(run.clock)
                for _ in range(6):
                    run.rep()
                run.frames(179, 36)
                self.assertTrue(run.session.status(run.clock)["candidate_pause"])
                self.assertEqual(run.session.current, 6)
                self.assertFalse(run.session.resting)
                if outage:
                    run.clock += 1.25
                    self.assertFalse(run.session.status(run.clock)["ready"])
                    run.frames(None, 5, framed=False)
                    self.assertEqual(run.session.current, 6)
                    self.assertEqual(list(run.session.previous_sets), [])
                run.rep()
                run.rep()
                self.assertEqual(run.session.current, 8)
                run.frames(179, 6, rest=True)
                self.assertTrue(run.session.resting)
                self.assertEqual([event["kind"] for event in run.events].count("rest"), 1)
                for _ in range(5):
                    run.rep()
                self.assertEqual(run.session.current, 5)
                self.assertFalse(run.session.resting)
                run.events.append(run.session.finish_set(run.clock))
                self.assertEqual(list(run.session.previous_sets), [8, 5])
                self.assertEqual([e["text"] for e in run.events if e["kind"] == "count"],
                                 [str(i) for i in range(1, 9)] + [str(i) for i in range(1, 6)])

    def test_lost_frames_cannot_finish_a_partial_rep_and_old_generations_cannot_return(self):
        run = LiveFixture()
        run.frames(179, 3)
        run.session.begin(run.clock)
        run.frames(179, 5)
        run.frames(65, 18)
        run.clock += 1
        run.frames(179, 12)
        self.assertEqual(run.session.current, 0)
        old = run.generation
        run.generation = str(uuid4())
        run.session.preview(run.generation)
        with self.assertRaisesRegex(ValueError, "old preview"):
            run.session.preview(old)
        run.rep()
        self.assertEqual(run.session.current, 1)

    def test_probe_and_reject_stale_images_before_pose(self):
        class Pose:
            def reset(self):
                pass

            def __call__(self, _):
                self.calls += 1
                return Observation(179, True)

            calls = 0

        pose = Pose()
        app = SquatDevelopment(pose)
        generation = str(uuid4())
        app.dispatch("/v1/preview", {"generation": generation})
        self.assertEqual(app.dispatch("/v1/probe", {"nonce": "00" * 16})["sha256"],
                         "374708fff7719dd5979ec875d56cd2286f6d3cf7ec317a3b25632aab28ec37bb")
        with patch("mirrorcoach.pi_squat_service.time.monotonic", return_value=1.0):
            frame = dict(generation=generation, seconds=0.1, sequence=1, jpeg="YWJj")
            app.dispatch("/v1/frame", frame)
            with self.assertRaises(ValueError):
                app.dispatch("/v1/frame", frame)
            with self.assertRaises(ValueError):
                app.dispatch("/v1/frame", dict(frame, seconds=0.2, sequence=2, cue="widen_stance"))
        self.assertEqual(pose.calls, 1)


if __name__ == "__main__":
    unittest.main()
