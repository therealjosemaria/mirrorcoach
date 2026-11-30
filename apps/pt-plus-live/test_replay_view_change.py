"""A measured side view can use one locked leg, without carrying partial reps."""
from unittest import TestCase

from mirrorcoach.direct_view_geometry import ReplayViewProfile
from mirrorcoach.pi_squat_guided import FRAME_CHECKS, check
from mirrorcoach.pi_squat_pose import PiSquatPose
from mirrorcoach.pi_squat_session import Observation, PiSquatSession


class ReplayViewChangeTest(TestCase):
    def test_side_replay_can_start_with_one_visible_ankle_and_hidden_feet(self):
        pose = PiSquatPose.__new__(PiSquatPose)
        pose.replay_near_edge = True
        pose.reset()
        points = [(.5, .5, 0., .95)] * 33
        points[25], points[27] = (.5, .65, 0., .95), (.5, .80, 0., .95)
        points[26] = points[28] = points[29] = points[30] = points[31] = points[32] = (.5, .82, 0., .2)
        world = points.copy()
        world[24] = (.51, .5, .15, .95)
        geometry = {"left_knee_degrees": 170, "left_visibility": .95,
                    "right_knee_degrees": None, "right_visibility": .2}
        quality = {name: check("green", "Visible") for name in FRAME_CHECKS}

        for _ in range(3):
            self.assertIsNone(pose.observe_replay_view(points, world, geometry, quality.copy(), None))
        observed = pose.observe_replay_view(points, world, geometry, quality.copy(), None)
        self.assertEqual(pose.angle_profile.side, 0)
        self.assertTrue(observed.replay_profile_ankle and observed.framed)
        self.assertEqual(observed.angle, 180)

        points[27] = (.60, .80, 0., .95)
        moved = pose.observe_replay_view(points, world, geometry, quality.copy(), "side")
        self.assertFalse(moved.framed or moved.replay_pose_continuity or moved.replay_ankle_jitter)
        points[27] = (.50, .77, 0., .95)
        jitter = pose.observe_replay_view(points, world, geometry, quality.copy(), "side")
        self.assertTrue(jitter.replay_ankle_jitter)
        self.assertFalse(jitter.framed)

        points[27] = (.5, 1.01, 0., .95)
        cut_off = pose.observe_replay_view(points, world, geometry, quality.copy(), "side")
        self.assertFalse(cut_off.framed or cut_off.replay_pose_continuity)

    def test_pending_profile_rep_requires_a_fresh_planted_return(self):
        for missing, anchored, cut, expected in ((4, True, False, 1), (6, True, False, 0),
                                                   (1, False, False, 0), (1, True, True, 0)):
            with self.subTest(missing=missing, anchored=anchored, cut=cut):
                session = PiSquatSession(replay_tracking=True)
                session.preview("fixture")
                sequence = 0

                def feed(observation, frames=1):
                    nonlocal sequence
                    for _ in range(frames):
                        sequence += 1
                        now = sequence / 10
                        session.receive("fixture", sequence, now, now, observation)

                upright = Observation(180, True, confirm_upright=True, replay_profile_ankle=True)
                feed(upright, 4)
                session.begin(.4)
                feed(upright, 3)
                feed(Observation(75, True, confirm_upright=True, replay_profile_ankle=True), 8)
                self.assertTrue(session.pending_upright)
                feed(Observation(None, False, replay_pose_continuity=True, replay_profile_ankle=True), missing)
                self.assertEqual(session.current, 0)
                feed(Observation(180, True, confirm_upright=True, replay_profile_ankle=anchored,
                                 replay_view_changed=cut))
                self.assertEqual(session.current, expected)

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
