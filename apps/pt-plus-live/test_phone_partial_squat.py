"""Exercise partial phone framing through the pose adapter and session counter."""

from io import BytesIO
from types import SimpleNamespace
from unittest import TestCase

import numpy as np
from PIL import Image

from mirrorcoach.pi_squat_guided import FRAME_CHECKS, check
from mirrorcoach.pi_squat_pose import PiSquatPose
from mirrorcoach.pi_squat_session import PiSquatSession
from scripts.audit_squat_motion import features


class PhonePartialSquatTest(TestCase):
    def setUp(self):
        self.pose = PiSquatPose.__new__(PiSquatPose)
        self.pose.direct_view = self.pose.frontal_profile = self.pose.phone_partial = True
        self.pose.replay_near_edge = False
        self.pose.mirror_bounds = None
        self.pose.reset()
        self.session = PiSquatSession(phone_tracking=True)
        self.generation = "front"
        self.session.preview(self.generation)
        self.sequence = -1
        self.now = 0.

    @staticmethod
    def points(*, descent=0., raised_knee=0., pan=0., bow=0., hidden_knee=False):
        landmarks = [(.5, 1.06, 0., .1)] * 33
        landmarks[0] = (.5, -.04 + pan, 0., .9)
        for side, x in enumerate((.38, .58)):
            confidence = .97 if side == 0 else .85
            landmarks[11 + side] = (x, .24 + .12 * descent + bow + pan, 0., confidence)
            landmarks[23 + side] = (x, .44 + .103 * descent + pan, 0., confidence)
            landmarks[25 + side] = (x + .025 * descent, .66 + .027 * descent - raised_knee + pan, 0.,
                                    .2 if hidden_knee else confidence)
        return landmarks

    def feed(self, frames=1, *, jpeg=None, **measurements):
        for _ in range(frames):
            self.sequence += 1
            self.now += .1
            quality = {name: check("green", "Usable frame") for name in FRAME_CHECKS}
            points = self.points(**measurements)
            if jpeg is None:
                observed = self.pose.observe_landmarks(points, None, 480, 640, quality)
            else:
                self.detector_points = [
                    SimpleNamespace(x=x, y=y, z=z, visibility=confidence) for x, y, z, confidence in points
                ]
                observed = self.pose(jpeg)
            self.session.receive(self.generation, self.sequence, self.now, self.now, observed)
        return observed

    def squat(self):
        for phase in (.25, .5, .8, 1., 1., 1., .8, .5, .25):
            self.feed(descent=phase)
        self.feed(3)

    def test_start_can_precede_video_and_count_shallow_reps_with_head_and_ankles_out_of_frame(self):
        with self.assertRaises(ValueError):
            self.session.begin(0)
        self.session.begin(0, require_ready=False)
        self.assertTrue(self.session.started)
        self.assertEqual(self.session.current, 0)
        observed = self.feed(6)
        self.assertTrue(observed.framed)
        self.assertEqual(observed.quality["body"]["state"], "green")
        self.squat()
        self.squat()
        self.assertEqual(self.session.current, 2)

    def test_browser_sources_use_the_same_partial_body_profile(self):
        for replay in (False, True):
            with self.subTest(replay=replay):
                self.setUp()
                self.pose.browser_counting = self.pose.replay_near_edge = True
                self.pose.features = features
                self.pose.reset()
                self.session = PiSquatSession(phone_tracking=not replay, replay_tracking=replay)
                self.session.preview(self.generation)
                self.session.begin(0, require_ready=False)
                self.feed(8)
                self.assertEqual(self.pose.counting_profile, "partial")
                self.squat()
                self.squat()
                self.assertEqual(self.session.current, 2)

    def test_manual_start_keeps_fresh_standing_reference_when_user_descends_immediately(self):
        self.feed(6)
        self.session.begin(self.now, require_ready=False)
        self.assertTrue(self.session.armed)
        self.squat()
        self.assertEqual(self.session.current, 1)

    def test_losing_tracking_discards_partial_rep_and_does_not_count_a_pan_bow_or_knee_lift(self):
        self.session.begin(0, require_ready=False)
        self.feed(6)
        for case in ({"pan": .13}, {"bow": .13}, {"raised_knee": .14}):
            with self.subTest(case=case):
                self.feed(8, **case)
                self.feed(8)
                self.assertEqual(self.session.current, 0)
        self.feed(8, descent=1)
        self.assertTrue(self.session.pending_upright)
        self.assertFalse(self.feed(hidden_knee=True).framed)
        self.feed(8)
        self.assertEqual(self.session.current, 0)
        self.squat()
        self.assertEqual(self.session.current, 1)

    def test_lens_switch_preserves_completed_count_and_cannot_finish_the_previous_rep(self):
        self.session.begin(0, require_ready=False)
        self.feed(6)
        self.squat()
        self.feed(8, descent=1)
        self.assertTrue(self.session.pending_upright)
        self.generation = "rear"
        self.pose.reset()
        self.session.preview(self.generation)
        self.session.settle_after_lens_switch()
        self.sequence = -1
        self.feed(14)
        self.assertEqual(self.session.current, 1)
        self.squat()
        self.assertEqual(self.session.current, 2)

    def test_an_empty_frame_returns_no_measurement_and_keeps_the_stream_open(self):
        self.pose.np, self.pose.image = np, Image
        self.pose.mp = SimpleNamespace(Image=lambda **args: args, ImageFormat=SimpleNamespace(SRGB=1))
        self.pose.detector = SimpleNamespace(detect=lambda _: SimpleNamespace(
            pose_landmarks=[], pose_world_landmarks=[],
        ))
        output = BytesIO()
        Image.new("RGB", (96, 80), (96, 96, 96)).save(output, format="JPEG")
        observed = self.pose(output.getvalue())
        self.assertFalse(observed.framed)
        self.assertIsNone(observed.angle)
        self.assertIn("shoulder, hip and knee", observed.quality["body"]["reason"])

    def test_a_camera_scene_jump_cannot_turn_an_observed_bottom_into_a_count(self):
        self.pose.np, self.pose.image = np, Image
        self.pose.mp = SimpleNamespace(Image=lambda **args: args, ImageFormat=SimpleNamespace(SRGB=1))
        self.pose.detector = SimpleNamespace(detect=lambda _: SimpleNamespace(
            pose_landmarks=[self.detector_points], pose_world_landmarks=[],
        ))

        def jpeg(level):
            pixels = np.indices((96, 80)).sum(axis=0) % 2
            output = BytesIO()
            Image.fromarray((level + pixels * 48).astype(np.uint8)).save(output, format="JPEG")
            return output.getvalue()

        before, after = jpeg(68), jpeg(150)
        self.session.begin(0, require_ready=False)
        self.feed(7, jpeg=before)
        self.feed(8, jpeg=before, descent=1)
        self.assertTrue(self.session.pending_upright)
        self.assertTrue(self.feed(jpeg=after).replay_view_changed)
        self.feed(7, jpeg=after)
        self.assertEqual(self.session.current, 0)
