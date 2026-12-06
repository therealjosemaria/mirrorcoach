"""Exercise partial phone framing through the pose adapter and session counter."""

from base64 import b64encode
from io import BytesIO
from io import StringIO
from contextlib import redirect_stdout
import json
from types import SimpleNamespace
from unittest import TestCase
from uuid import uuid4

import numpy as np
from PIL import Image

from mirrorcoach.pi_squat_guided import FRAME_CHECKS, check
from mirrorcoach.pi_squat_pose import PiSquatPose
from mirrorcoach.pi_squat_service import SquatDevelopment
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
    def points(*, descent=0., raised_knee=0., pan=0., bow=0., hidden_knee=False, lean=0.):
        landmarks = [(.5, 1.06, 0., .1)] * 33
        landmarks[0] = (.5, -.04 + pan, 0., .9)
        for side, x in enumerate((.38, .58)):
            confidence = .97 if side == 0 else .85
            # Leaning toward the camera lowers the shoulders on screen.
            landmarks[11 + side] = (x, .24 + .12 * descent + lean * descent + bow + pan, 0., confidence)
            landmarks[23 + side] = (x, .44 + .103 * descent + pan, 0., confidence)
            landmarks[25 + side] = (x + .025 * descent, .66 + .027 * descent - raised_knee + pan, 0.,
                                    .2 if hidden_knee else confidence)
        return landmarks

    def feed(self, frames=1, *, jpeg=None, no_pose=False, **measurements):
        for _ in range(frames):
            self.sequence += 1
            self.now += .1
            quality = {name: check("green", "Usable frame") for name in FRAME_CHECKS}
            points = None if no_pose else self.points(**measurements)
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

    def live(self):
        self.pose.browser_counting = self.pose.replay_near_edge = self.pose.live_continuity = True
        self.pose.features = features
        self.pose.reset()
        self.session.begin(0, require_ready=False)
        self.feed(8)
        self.assertEqual(self.pose.counting_profile, "partial")

    def live_setup(self):
        """Start live counting with exactly three standing frames: a tentative reference."""
        self.pose.browser_counting = self.pose.replay_near_edge = self.pose.live_continuity = True
        self.pose.features = features
        self.pose.reset()
        self.session.begin(0, require_ready=False)
        observed = self.feed(3)
        self.assertEqual(self.pose.counting_profile, "partial")
        self.assertEqual(observed.angle, 174.)
        self.assertFalse(self.session.armed)

    def full_squat(self, **position):
        for phase in (.25, .5, .8, 1., 1., 1., .8, .5, .25):
            self.feed(descent=phase, **position)
        self.feed(6, **position)

    def test_live_setup_reference_follows_a_steady_shifted_standing_view(self):
        # 6 December live session: a valid cropped view stood still for about
        # 18 s with the border amber, never armed, and the first squat stayed
        # at 0. A tentative reference taken before the person settled
        # reproduces it with no delivery gaps.
        for pan in (0., .08):
            with self.subTest(pan=pan):
                self.setUp()
                self.live_setup()
                for _ in range(200):
                    observed = self.feed(pan=pan)
                    self.assertTrue(observed.framed)
                self.assertTrue(self.session.ready(self.now))
                self.assertTrue(self.session.armed, "a steady standing view must reach counting")
                self.assertTrue(self.session.status(self.now)["count_armed"])
                self.full_squat(pan=pan)
                self.assertEqual(self.session.current, 1)

    def test_live_setup_does_not_take_a_held_half_squat_or_a_bottom_as_standing(self):
        standing_hip = self.points()[23][1]
        for hold in (.5, 1.):
            with self.subTest(hold=hold):
                self.setUp()
                self.live_setup()
                self.feed(200, descent=hold)
                self.assertAlmostEqual(self.pose.partial_profile.anchor[1][1], standing_hip, places=3)
                self.assertFalse(self.session.armed)
                self.feed(6)
                self.assertTrue(self.session.armed)
                self.assertEqual(self.session.current, 0, "no rep was armed before the hold")
                self.full_squat()
                self.assertEqual(self.session.current, 1)

    def test_live_confirmed_reference_is_not_moved_by_a_shifted_standing_view(self):
        self.live()
        anchor = self.pose.partial_profile.anchor
        self.feed(200, pan=.08)
        self.assertEqual(self.pose.partial_profile.anchor, anchor)
        self.assertEqual(self.session.current, 0)

    def test_live_forward_lean_squat_counts_while_the_torso_looks_short(self):
        self.live()
        bottom = self.points(descent=1, lean=.1)
        standing_torso = self.points()[23][1] - self.points()[11][1]
        self.assertLess((bottom[23][1] - bottom[11][1]) / standing_torso, .55, "below the previous limit")
        for phase in (.25, .5, .8, 1., 1., 1., .8, .5, .25):
            observed = self.feed(descent=phase, lean=.1)
            self.assertTrue(observed.framed)
        self.feed(3)
        self.assertEqual(self.session.current, 1)
        # A forward bow without lowering the hips still never counts.
        self.feed(8, bow=.13)
        self.feed(8)
        self.assertEqual(self.session.current, 1)

    def test_live_hidden_knee_and_dropped_pose_after_a_measured_bottom_keep_the_rep(self):
        self.live()
        for phase in (.25, .5, .8, 1., 1.):
            self.feed(descent=phase, lean=.1)
        self.assertTrue(self.session.pending_upright)
        held = self.feed(5, descent=1, lean=.1, hidden_knee=True)
        self.assertFalse(held.framed)
        self.assertTrue(held.replay_pose_continuity)
        self.assertTrue(self.session.status(self.now)["holding_rep"])
        self.feed(no_pose=True)
        self.feed(2, descent=1, lean=.1, hidden_knee=True)
        self.assertEqual(self.session.current, 0)
        for phase in (1., .8, .5, .25):
            self.feed(descent=phase, lean=.1)
        self.feed(3)
        self.assertEqual(self.session.current, 1)
        self.assertFalse(self.session.status(self.now)["holding_rep"])

    def test_live_hold_without_a_measured_bottom_or_beyond_the_gap_limit_cannot_count(self):
        self.live()
        self.feed(4, descent=.5)
        observed = self.feed(5, descent=.5, hidden_knee=True)
        self.assertFalse(observed.replay_pose_continuity, "no bottom was measured")
        self.feed(8)
        self.assertEqual(self.session.current, 0)
        for phase in (.25, .5, .8, 1., 1.):
            self.feed(descent=phase)
        self.feed(25, descent=1, hidden_knee=True)
        for phase in (.8, .5, .25):
            self.feed(descent=phase)
        self.feed(3)
        self.assertEqual(self.session.current, 0, "a 2.5 s hold exceeds the 1.75 s limit")
        self.squat()
        self.assertEqual(self.session.current, 1)

    def test_live_return_counts_after_the_phone_image_shifts_during_the_rep(self):
        # 6 December live session: the phone tilted during a squat, so after
        # the return every landmark sat lower on screen than the standing
        # reference and the rep never finished.
        self.live()
        for phase in (.25, .5, .8, 1., 1., 1., .8, .5, .25):
            self.feed(descent=phase)
        self.feed(3, pan=.06)
        self.assertEqual(self.session.current, 1)
        # The next squat in the shifted image needs its own measured bottom
        # and return.
        self.feed(6, pan=.06)
        self.assertEqual(self.session.current, 1)
        for phase in (.25, .5, .8, 1., 1., 1., .8, .5, .25):
            self.feed(descent=phase, pan=.06)
        self.feed(3, pan=.06)
        self.assertEqual(self.session.current, 2)

    def test_live_shifted_standing_before_a_measured_bottom_is_not_standing(self):
        # Body shape alone finishes only a measured squat. Before a bottom
        # the absolute standing reference decides, so a stale reference that
        # the image has moved away from cannot pass for standing.
        self.live()
        observed = self.feed(4, pan=.06)
        self.assertLess(observed.angle, 175)
        self.feed(8, pan=.13)
        self.feed(8)
        self.assertEqual(self.session.current, 0)

    def test_manual_start_keeps_fresh_standing_reference_when_user_descends_immediately(self):
        self.feed(6)
        self.session.begin(self.now, require_ready=False)
        self.assertTrue(self.session.armed)
        self.squat()
        self.assertEqual(self.session.current, 1)

    def test_live_full_view_keeps_counting_visible_motion_after_partial_occlusion(self):
        self.pose.browser_counting = self.pose.replay_near_edge = self.pose.live_continuity = True
        self.pose.features = features
        self.pose.np, self.pose.image = np, Image
        self.pose.mp = SimpleNamespace(Image=lambda **args: args, ImageFormat=SimpleNamespace(SRGB=1))
        self.pose.detector = SimpleNamespace(detect=lambda _: SimpleNamespace(
            pose_landmarks=[image_points], pose_world_landmarks=[world_points],
        ))
        workout = SquatDevelopment(self.pose, split_voice=True, phone_tracking=True, manual_counting=True,
                                   continuous_counting=True, clock=lambda: self.now)
        self.session = workout.session
        self.generation = str(uuid4())
        pixels = np.indices((480, 360)).sum(axis=0) % 2
        image = BytesIO()
        Image.fromarray((100 + pixels * 60).astype(np.uint8)).save(image, format="JPEG")
        jpeg = b64encode(image.getvalue()).decode()
        image_points, world_points = [], []
        events = []

        def post(path, **body):
            result = workout.dispatch("/v1/" + path, {"generation": self.generation, **body})
            events.extend(result["events"])
            return result

        def feed(phases, hidden=(), *, knee_forward=0.):
            for depth in phases:
                image_points[:] = [SimpleNamespace(x=.5, y=.5, z=0., visibility=.95) for _ in range(33)]
                world_points[:] = [SimpleNamespace(x=0., y=0., z=0.) for _ in range(33)]
                image_points[0].y = .12 + .12 * depth
                for side, x in enumerate((.37, .58)):
                    image_points[11 + side].x, image_points[11 + side].y = x, .24 + .16 * depth
                    image_points[23 + side].x, image_points[23 + side].y = x, .43 + .22 * depth
                    image_points[25 + side].x = x + .17 * depth + knee_forward
                    image_points[25 + side].y = .66 + .02 * depth
                    for index in (27, 29, 31):
                        image_points[index + side].x, image_points[index + side].y = x, .87
                    world_points[23 + side].x = -.13 if side == 0 else .13
                    world_points[23 + side].z = -.06 if side == 0 else .06
                for index in hidden:
                    image_points[index].visibility = .2
                self.sequence += 1
                self.now += .1
                result = post("frame", sequence=self.sequence, seconds=self.now, jpeg=jpeg)
            return result

        stand = (0.,) * 10
        descent = (.25, .5, .75, 1., 1., 1.)
        ascent = (.75, .5, .25)
        occluded = (0, 12, 24, 26, 27, 28, 29, 30, 31, 32)
        preview = post("preview")
        post("control/begin", revision=preview["workout"]["revision"])
        self.assertTrue(feed(stand)["count_armed"])
        self.assertEqual(self.pose.counting_profile, "oblique")
        feed(descent + ascent + stand)
        self.assertEqual(self.session.current, 1)
        self.assertTrue(self.pose.full_view_depth_observed)

        feed(descent[:2])
        diagnostic_output = StringIO()
        with redirect_stdout(diagnostic_output):
            feed(descent[2:] + ascent, occluded)
        diagnostics = [json.loads(line) for line in diagnostic_output.getvalue().splitlines()]
        self.assertTrue(any("left ankle" in item["missing_landmarks"] for item in diagnostics))
        self.assertTrue(all(len(item["sample"]["landmarks"]) == 33 for item in diagnostics))
        self.assertTrue(all(item["sample"]["head_luma"] is not None for item in diagnostics))
        self.assertTrue(all(item["sample"]["body_luma"] is not None for item in diagnostics))
        self.assertTrue(all("jpeg" not in item and "landmarks" not in item for item in diagnostics))
        views = [item["sample"]["view"] for item in diagnostics]
        self.assertTrue(all(view["mode"] == "oblique" and view["fallback"]["anchored"] for view in views))
        self.assertTrue(all(set(view) <= {"mode", "partial", "fallback", "knee", "turn", "agreement",
                                          "anchor", "span_ratio"} for view in views))
        # Hip height alone can look upright while the visible thigh is
        # still forward. Keep the rep open until that thigh has returned.
        feed((0.,) * 3, occluded, knee_forward=.075)
        self.assertEqual(self.session.current, 1)
        feed(stand, occluded)
        self.assertEqual(self.session.current, 2)

        feed(descent, occluded)
        self.assertTrue(self.session.pending_upright)
        feed((1.,) * 4, occluded + (11, 23, 25))
        feed(ascent + stand)
        self.assertEqual([event["text"] for event in events if event["kind"] == "count"], ["1", "2"])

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
