"""A measured side view can use one locked leg, without carrying partial reps."""
from unittest import TestCase

from mirrorcoach.direct_view_geometry import ReplayViewProfile
from mirrorcoach.pi_squat_session import Observation, PiSquatSession


class ReplayViewChangeTest(TestCase):
    def test_steady_side_view_locks_the_visible_leg_and_can_reacquire_front(self):
        profile = ReplayViewProfile()
        front = {"turn": .1, "agreement": 0, "angles": [170, 170]}
        points = [(0.5, .5, 0., 1.)] * 33
        points[27] = points[28] = (.5, .9, 0., 1.)
        for _ in range(6):
            profile.angle(175, front, points)
        self.assertEqual(profile.mode, "frontal")
        for _ in range(3):
            profile.follow_turn(.9, {1: 170}, points, None)
        self.assertEqual(profile.mode, "frontal")
        profile.follow_turn(.9, {1: 170}, points, None)
        self.assertEqual(profile.mode, "side")
        self.assertIsNone(profile.side_angle(.9, {0: 170}, points))
        self.assertEqual(profile.side_angle(.9, {1: 170}, points), 180)
        points[24] = (.5, .65, 0., 1.)
        self.assertLess(profile.side_angle(.9, {1: 90}, points), 90)
        points[24] = (.5, .5, 0., 1.)
        for _ in range(6):
            profile.follow_turn(.1, {0: 175, 1: 175}, points, front)
        self.assertEqual(profile.mode, "frontal")

    def test_turn_cannot_finish_old_descent_and_keeps_existing_count(self):
        session = PiSquatSession()
        session.preview("fixture")
        sequence = 0

        def feed(angle, frames, change=False):
            nonlocal sequence
            for i in range(frames):
                sequence += 1
                now = sequence / 10
                session.receive("fixture", sequence, now, now, Observation(
                    angle, True, confirm_upright=True, replay_view_changed=i == 0 and change))

        feed(179, 6)
        session.begin(.6)
        feed(179, 10)
        feed(70, 15)
        feed(179, 15)
        self.assertEqual(session.current, 1)
        feed(70, 15)
        self.assertTrue(session.pending_upright)
        feed(179, 15, change=True)
        self.assertEqual(session.current, 1)
        feed(70, 15)
        feed(179, 15)
        self.assertEqual(session.current, 2)
