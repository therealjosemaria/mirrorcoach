"""Phone policy boundaries using controlled observations and the real controller."""

import unittest
from uuid import uuid4
from unittest.mock import Mock
from types import SimpleNamespace

from mirrorcoach.pi_squat_guided import FRAME_CHECKS, check
from mirrorcoach.pi_squat_service import SquatDevelopment
from mirrorcoach.pi_squat_session import Observation, PiSquatSession
from phone_workout import PhoneServer


class PhonePolicyTest(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.seq = 0
        self.generation = str(uuid4())
        self.observation = None
        self.app = SquatDevelopment(Mock(side_effect=lambda _, **__: self.observation), split_voice=True,
                                    phone_tracking=True, clock=lambda: self.now)
        self.events = []
        self.dispatch("preview")
        self.dispatch("squatting")

    def dispatch(self, path, **extra):
        result = self.app.dispatch("/v1/" + path, {"generation": self.generation, **extra})
        self.events.extend(result.get("events", []))
        return result

    def frames(self, angle, count, *, gap=.1, off_center=False, cropped=False):
        quality = {name: check("green", "Visible") for name in FRAME_CHECKS}
        if off_center:
            quality["center"] = check("red", "Move toward the center of the camera view.")
        if cropped:
            quality["body"] = check("red", "Both shoes must be visible.")
            quality["landmarks"] = check("red", "Shoes are outside the frame.")
        self.observation = Observation(angle, not cropped, quality=quality, confirm_upright=True,
                                       full_body_landmarks_inside=not cropped)
        for _ in range(count):
            self.now += gap
            self.seq += 1
            self.dispatch("frame", sequence=self.seq, seconds=self.now, jpeg="AA==")

    def start(self):
        self.frames(179, 5)
        self.dispatch("control/begin", sets=2, reps=6, revision=1)
        self.assertTrue(self.app.session.started)

    def test_center_only_allows_active_count_and_remains_silent(self):
        self.start()
        self.frames(179, 8, off_center=True)
        self.frames(70, 18, off_center=True)
        self.frames(179, 18, off_center=True)
        self.frames(179, 105, off_center=True)
        self.assertEqual(self.app.session.current, 1)
        self.assertGreater(self.app.session.tracking["center_only_frames"], 100)
        warnings = [e for e in self.events if e["text"].startswith("Move toward the center")]
        self.assertEqual(warnings, [])

    def test_off_center_setup_still_waits_for_clear_start_framing(self):
        self.frames(179, 8, off_center=True)
        self.assertFalse(self.app.status()["workout"]["vision_ready"])
        self.dispatch("control/begin", sets=2, reps=6, revision=1, when_framed=True)
        self.frames(179, 8, off_center=True)
        self.assertFalse(self.app.session.started)
        self.frames(179, 8)
        self.assertTrue(self.app.session.started)

    def test_one_short_gap_preserves_observed_descent_and_longer_gap_discards_it(self):
        for gap, expected in ((.34, 1), (.85, 1), (1., 0)):
            with self.subTest(gap=gap):
                self.setUp()
                self.start()
                self.frames(179, 8)
                self.frames(70, 16)
                self.assertTrue(self.app.session.pending_upright)
                self.frames(179, 1, gap=gap)
                self.frames(179, 9)
                self.assertEqual(self.app.session.current, expected)

    def test_batched_delivery_at_observed_relay_intervals_keeps_each_rep(self):
        # The browser sends up to three 12 fps frames per request. Between
        # requests both capture and arrival gaps approach the round trip.
        self.start()
        angles = [179] * 9 + [150, 120, 95, 75, 70, 70, 70, 75, 95, 120, 150] + [179] * 10
        for repetition in range(2):
            for burst in range(0, len(angles), 3):
                capture = self.now + .62
                for index, angle in enumerate(angles[burst:burst + 3]):
                    self.observation = Observation(angle, True, quality={
                        name: check("green", "Visible") for name in FRAME_CHECKS},
                        confirm_upright=True, full_body_landmarks_inside=True)
                    self.seq += 1
                    self.now = capture + index / 12
                    self.dispatch("frame", sequence=self.seq, seconds=self.now, jpeg="AA==")
        self.assertEqual(self.app.session.current, 2)
        self.assertEqual(self.app.session.tracking["lost_motion_gaps"], 0)

    def test_a_stall_longer_than_the_live_gap_discards_unfinished_motion(self):
        self.start()
        self.frames(179, 8)
        self.frames(70, 16)
        self.frames(70, 1, gap=1.2)
        self.frames(179, 12)
        self.assertEqual(self.app.session.current, 0)
        self.assertEqual(self.app.session.tracking["lost_motion_gaps"], 1)

    def test_real_visibility_loss_cannot_bridge_a_rep(self):
        self.start()
        self.frames(179, 8)
        self.frames(70, 18)
        self.frames(70, 2, cropped=True)
        self.frames(179, 20)
        self.assertEqual(self.app.session.current, 0)
        self.assertEqual(self.app.session.tracking["rejected_active_frames"], 2)

    def test_reconnect_ignores_a_single_upright_sample_and_early_motion(self):
        self.start()
        self.generation = str(uuid4())
        self.dispatch("preview")
        self.frames(179, 1)
        self.assertTrue(self.app.status()["camera_reacquiring"])
        self.assertFalse(self.app.session.armed)
        self.frames(70, 18)
        self.frames(179, 18)
        self.assertFalse(self.app.status()["camera_reacquiring"])
        self.assertEqual(self.app.session.current, 0)
        self.assertEqual([e for e in self.events if e["kind"] == "count"], [])
        self.frames(70, 18)
        self.frames(179, 18)
        self.assertEqual(self.app.session.current, 1)

    def test_camera_loss_discards_partial_rep_and_retains_completed_count(self):
        self.start()
        self.frames(179, 8)
        self.frames(70, 18)
        self.frames(179, 18)
        self.frames(70, 18)
        self.assertTrue(self.app.session.pending_upright)
        old_generation = self.generation
        self.app.session.suspend_camera()
        self.assertFalse(self.app.session.pending_upright)
        self.assertTrue(self.app.status()["camera_reacquiring"])
        self.generation = str(uuid4())
        self.dispatch("preview")
        with self.assertRaisesRegex(ValueError, "Old or unknown preview generation"):
            self.dispatch("frame", generation=old_generation, sequence=self.seq + 1,
                          seconds=self.now + .1, jpeg="AA==")
        self.frames(179, 15, cropped=True)
        self.assertTrue(self.app.status()["camera_reacquiring"])
        self.assertEqual(self.app.session.current, 1)
        self.assertEqual(self.app.pose.call_args.kwargs, {})
        self.frames(179, 2)
        self.frames(179, 1, cropped=True)
        self.frames(179, 2)
        self.assertTrue(self.app.status()["camera_reacquiring"])
        self.frames(179, 1)
        self.assertFalse(self.app.status()["camera_reacquiring"])
        self.assertEqual(self.app.session.current, 1)
        self.frames(70, 18)
        self.frames(179, 18)
        self.assertEqual(self.app.session.current, 2)
        self.assertEqual([e["text"] for e in self.events if e["kind"] == "count"], ["1", "2"])
        self.assertEqual(self.app.pose.call_args.kwargs, {"allow_upper_occlusion": True})

    def test_lens_switch_ignores_transition_before_sustained_upright(self):
        self.start()
        self.frames(179, 8)
        self.frames(70, 18)
        self.frames(179, 18)
        self.frames(70, 18)
        self.assertTrue(self.app.session.pending_upright)
        self.assertEqual(self.app.session.current, 1)

        self.generation = str(uuid4())
        self.dispatch("preview")
        self.app.session.settle_after_lens_switch()
        self.frames(179, 3)
        self.assertTrue(self.app.status()["camera_reacquiring"])
        self.frames(70, 14)
        self.frames(179, 4)
        self.assertTrue(self.app.status()["camera_reacquiring"])
        self.assertEqual(self.app.session.current, 1)

        self.frames(179, 4)
        self.assertFalse(self.app.status()["camera_reacquiring"])
        self.frames(70, 18)
        self.frames(179, 18)
        self.assertEqual(self.app.session.current, 2)
        self.assertEqual([event["text"] for event in self.events if event["kind"] == "count"], ["1", "2"])
        self.assertEqual(self.app.status()["workout"]["accepted_plan"], (2, 6))

    def test_camera_loss_does_not_end_rest_or_change_set_results(self):
        self.frames(179, 8)
        self.dispatch("control/begin", sets=2, reps=1, revision=1)
        self.frames(179, 8)
        self.frames(70, 18)
        self.frames(179, 18)
        self.assertEqual(self.app.guided.stage, "rest")
        self.app.session.suspend_camera()
        self.generation = str(uuid4())
        self.dispatch("preview")
        self.frames(70, 12)
        self.frames(179, 12)
        self.assertEqual(self.app.guided.stage, "rest")
        self.assertEqual(list(self.app.session.previous_sets), [1])
        self.assertEqual(self.app.session.current, 0)

    def test_recovery_keeps_visual_checks_without_speaking(self):
        self.start()
        self.frames(179, 20, off_center=True)
        self.frames(179, 5)
        self.frames(179, 20, off_center=True)
        self.assertFalse(any("back in the centre" in e["text"] for e in self.events))
        self.frames(179, 18)
        self.frames(179, 85, off_center=True)
        self.frames(179, 18)
        self.assertFalse(any(e["kind"] == "quality" for e in self.events))

    def test_a_held_bottom_keeps_the_view_counting_until_the_measured_return(self):
        self.start()
        self.frames(179, 8)
        self.frames(70, 16)
        self.assertTrue(self.app.session.pending_upright)
        quality = {name: check("green", "Visible") for name in FRAME_CHECKS}
        self.observation = Observation(None, False, quality=quality, confirm_upright=True,
                                       replay_pose_continuity=True)
        for _ in range(4):
            self.now += .1
            self.seq += 1
            self.dispatch("frame", sequence=self.seq, seconds=self.now, jpeg="AA==")
        status = self.app.status()
        self.assertTrue(status["holding_rep"])
        server = object.__new__(PhoneServer)
        server.lease = self.generation
        server.pi = SimpleNamespace(app=self.app)
        server.token = Mock(return_value="fixture")
        view = server.view(status)
        self.assertTrue(view["motion_ready"] and status["count_armed"], "the camera border stays on counting")
        self.frames(179, 9)
        self.assertEqual(self.app.session.current, 1)
        self.assertFalse(self.app.status()["holding_rep"])

    def test_legacy_counter_keeps_previous_gap_limit(self):
        self.assertEqual(PiSquatSession().active_frame_gap, .25)
        self.assertEqual(PiSquatSession(replay_tracking=True).active_frame_gap, .45)
        self.assertEqual(PiSquatSession(phone_tracking=True).active_frame_gap, .9)

    def test_workout_view_reports_cumulative_reps_across_sets(self):
        self.app.session.previous_sets.extend([4, 6])
        self.app.session.current = 3
        server = object.__new__(PhoneServer)
        server.lease = self.generation
        server.pi = SimpleNamespace(app=self.app)
        server.token = Mock(return_value="fixture")
        view = server.view(self.app.status())
        self.assertEqual(view["current_reps"], 3)
        self.assertEqual(view["total_reps"], 13)
        self.assertEqual(view["workout_id"], self.app.status()["workout"]["workout_id"])


if __name__ == "__main__":
    unittest.main()
