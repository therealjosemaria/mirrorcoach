"""Recorded-view safeguards for dim scenes, setup, and editing cuts."""
import unittest

import numpy as np

from mirrorcoach.direct_view_geometry import ReplayViewProfile
from mirrorcoach.pi_squat_pose import pixel_checks, replay_scene_changed, replay_subject_checks
from mirrorcoach.pi_squat_session import Observation, PiSquatSession


def landmarks():
    points = [(.50, .5, 0., .95)] * 33
    points[0] = (.50, .16, 0., .95)
    points[11], points[12] = (.44, .28, 0., .95), (.56, .28, 0., .95)
    points[23], points[24] = (.46, .50, 0., .95), (.54, .50, 0., .95)
    points[27], points[28] = (.44, .86, 0., .95), (.56, .86, 0., .95)
    points[31], points[32] = (.44, .9, 0., .95), (.56, .9, 0., .95)
    return points


class ReplayVisibilityTest(unittest.TestCase):
    def test_dim_background_requires_a_lit_detailed_whole_subject(self):
        image = np.full((240, 480, 3), 18, dtype=np.uint8)
        points = landmarks()
        image[38:216, 211:269:2] = 96
        original = pixel_checks(image, np)
        self.assertEqual(original["light"]["state"], "red")
        self.assertEqual(replay_subject_checks(image, points, original, np)["light"]["state"], "green")
        cropped = points.copy()
        cropped[31] = (.44, .99, 0, .95)
        self.assertEqual(replay_subject_checks(image, cropped, original, np), original)
        dark = np.full_like(image, 14)
        self.assertEqual(replay_subject_checks(dark, points, pixel_checks(dark, np), np)["light"]["state"], "red")
        glare = np.full_like(image, 253)
        self.assertEqual(replay_subject_checks(glare, points, pixel_checks(glare, np), np)["light"]["state"], "red")

    def test_hard_cut_requires_a_broad_scene_change(self):
        base = np.full((14, 24), 40, dtype=np.uint8)
        small = base.copy()
        small[2:5, 8:12] = 240
        self.assertFalse(replay_scene_changed(None, base, np))
        self.assertFalse(replay_scene_changed(base, small, np))
        self.assertTrue(replay_scene_changed(base, np.full_like(base, 85), np))

    def test_oblique_signal_demands_stable_setup_and_verified_return(self):
        points = landmarks()
        profile = ReplayViewProfile()
        for _ in range(2):
            profile.calibrate_oblique(.4, (176., 172.), points)
        self.assertIsNone(profile.mode)
        profile.calibrate_oblique(.4, (176., 172.), points)
        self.assertEqual(profile.mode, "oblique")
        lowered = points.copy()
        lowered[23], lowered[24] = (.46, .64, 0., .95), (.54, .64, 0., .95)
        self.assertGreaterEqual(profile.oblique_angle((164., 105.), lowered), 125.)
        self.assertLess(profile.oblique_angle((113., 96.), lowered), 90.)
        self.assertLess(profile.oblique_angle((170., 165.), points), 175.)
        self.assertLess(profile.oblique_angle((176., 172.), points), 175.)
        self.assertEqual(profile.oblique_angle((176., 172.), points), 180.)

    def test_cut_discards_seeded_partial_rep_but_a_fresh_rep_counts(self):
        session = PiSquatSession(replay_tracking=True)
        session.preview("edit")
        sequence = 0

        def feed(angle, length, *, source_changed=False):
            for index in range(length):
                nonlocal sequence
                sequence += 1
                timestamp = sequence / 10
                session.receive("edit", sequence, timestamp, timestamp, Observation(
                    angle, True, confirm_upright=True, replay_setup_pose=True,
                    replay_view_changed=source_changed and index == 0))

        for angle in (174., 180., 174.):
            feed(angle, 1)
        session.begin(.3)
        self.assertTrue(session.armed)
        feed(70, 15)
        self.assertTrue(session.pending_upright)
        feed(180., 12, source_changed=True)
        self.assertEqual(session.current, 0)
        feed(70, 15)
        feed(180., 12)
        self.assertEqual(session.current, 1)
