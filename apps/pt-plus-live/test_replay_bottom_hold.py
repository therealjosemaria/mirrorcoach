"""Partial pose may retain one observed bottom, without creating a count."""
from unittest import TestCase

from mirrorcoach.pi_squat_session import Observation, PiSquatSession


class ReplayBottomHoldTest(TestCase):
    def setUp(self):
        self.squat = PiSquatSession()
        self.squat.preview("fixture")
        self.frame = 0
        self.events = []
        self.feed(179, 6)
        self.squat.begin(.6)

    def feed(self, angle, frames, *, hold=False, delay=0):
        for _ in range(frames):
            self.frame += 1
            seconds = self.frame / 10 + delay
            observation = Observation(angle, angle is not None, confirm_upright=True,
                                      replay_pose_continuity=hold)
            self.events.extend(self.squat.receive("fixture", self.frame, seconds, seconds, observation))

    def test_short_supported_hold_waits_for_measured_stand(self):
        self.feed(179, 8)
        self.feed(65, 16)
        self.assertTrue(self.squat.pending_upright)
        self.feed(None, 8, hold=True)
        self.assertFalse(self.squat.framed)
        self.assertEqual(self.squat.current, 0)
        self.feed(65, 5)
        self.feed(179, 16)
        self.assertEqual(self.squat.current, 1)
        self.assertEqual([event["text"] for event in self.events], ["1"])

    def test_real_loss_and_overlong_partial_hold_discard_pending_rep(self):
        for frames, supported in ((2, False), (20, True)):
            with self.subTest(frames=frames, supported=supported):
                self.setUp()
                self.feed(179, 8)
                self.feed(65, 16)
                self.feed(None, frames, hold=supported)
                self.feed(179, 16)
                self.assertEqual(self.squat.current, 0)

    def test_partial_bottom_cannot_supply_the_descent(self):
        self.feed(179, 8)
        self.feed(None, 8, hold=True)
        self.feed(179, 16)
        self.assertEqual(self.squat.current, 0)

    def test_active_replay_bridges_short_delivery_delay_only(self):
        for delay, expected in ((.23, 1), (.46, 0)):
            with self.subTest(delay=delay):
                self.squat = PiSquatSession(replay_tracking=True)
                self.squat.preview("fixture")
                self.frame = 0
                self.feed(179, 6)
                self.squat.begin(.6)
                self.feed(179, 8)
                self.feed(65, 16)
                self.feed(179, 16, delay=delay)
                self.assertEqual(self.squat.current, expected)
