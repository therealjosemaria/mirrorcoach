"""Replay-specific controls exercised with a maintained synthetic image clock."""

import test_finish_confirmation
from replay_workout import ReplayLane
import unittest
from unittest.mock import patch


class ReplayControlsTest(unittest.TestCase):
    def setUp(self):
        self.setup = test_finish_confirmation.FinishConfirmationTest()
        self.setup.setUp()
        self.lane = ReplayLane(None, "fixture.invalid", "test", None)
        self.lane.pi = self.setup.pi
        self.lane.lease = self.lane.pi.app.session.generation
        self.lane.voice = self.setup.lane
        self.lane.full = True
        self.lane.paused_at = None
        self.lane.pause_elapsed = 0
        self.lane.pi.app.clock = self.lane.clock

    def test_pause_and_same_count(self):
        session = self.lane.pi.app.session
        start = self.setup.now
        session.lowered = True
        with patch("replay_workout.monotonic", return_value=start) as clock:
            self.assertTrue(self.lane.set_paused(True)["paused"])
            self.assertEqual(self.lane.clock(), start)
            clock.return_value += 40
            self.assertFalse(self.lane.set_paused(False)["paused"])
        self.assertEqual(self.lane.pause_elapsed, 40)
        self.assertTrue(session.lowered)
        self.assertEqual(session.current, 1)
        self.assertEqual(session.sets_completed, 0)

    def test_early_next_set_exactly_once(self):
        app = self.lane.pi.app
        state = app.guided.status(self.setup.now, app.session)
        events = app.guided.advance_set_from_replay(state["revision"], self.setup.now, app.session)
        self.assertEqual(events[0]["text"], "Next set.")
        self.assertEqual(list(app.session.previous_sets), [1])
        self.assertEqual(app.session.current, 0)
        self.assertEqual(app.guided.stage, "active")
        with self.assertRaises(ValueError):
            app.guided.advance_set_from_replay(state["revision"], self.setup.now, app.session)

    def test_inactivity_keeps_same_set(self):
        for _ in range(8 * 12):
            self.setup.frame(179)
        app = self.lane.pi.app
        self.assertEqual(app.session.current, 1)
        self.assertFalse(app.session.resting)
        for angle, frames in ((68, 17), (179, 12)):
            for _ in range(frames):
                self.setup.frame(angle)
        self.assertEqual(app.session.current, 2)
        self.assertEqual(app.session.sets_completed, 0)


if __name__ == "__main__":
    unittest.main()
