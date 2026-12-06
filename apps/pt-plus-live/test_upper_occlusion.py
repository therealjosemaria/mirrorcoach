"""Test the phone pose adapter with known good legs and controlled occlusion."""

from dataclasses import replace
from io import BytesIO
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock
from uuid import uuid4

import numpy as np
from PIL import Image

from mirrorcoach.direct_view_geometry import DirectViewProfile, frontal_evidence
from mirrorcoach.pi_squat_guided import FRAME_CHECKS, check
from mirrorcoach.pi_squat_pose import PiSquatPose, pose_checks
from mirrorcoach.pi_squat_service import SquatDevelopment
from mirrorcoach.pi_squat_session import Observation


def landmarks():
    image = [(.5, .5, 0., .95) for _ in range(33)]
    world = [(0., 0., 0.) for _ in range(33)]
    for row, indices in enumerate(((11, 12), (23, 24), (25, 26), (27, 28))):
        for side, index in enumerate(indices):
            x = -0.13 if side == 0 else 0.13
            image[index] = .5 + x / 2, .27 + row * .17, 0., .95
            world[index] = x, row * .22, 0.
    for index in range(29, 33):
        image[index] = .55 if index % 2 else .45, .87, 0., .95
    image[0] = .5, .15, 0., .95
    return image, world


def hide(points, *indices):
    for index in indices:
        x, y, z, _ = points[index]
        points[index] = x, y, z, .2


class UpperOcclusionTest(TestCase):
    def adapter(self, points, world, *, mode="frontal"):
        model = PiSquatPose.__new__(PiSquatPose)
        model.direct_view = model.frontal_profile = True
        model.replay_near_edge = False
        model.mirror_bounds = None
        model.side = "left"
        model.np, model.image = np, Image
        model.mp = SimpleNamespace(Image=lambda **args: args, ImageFormat=SimpleNamespace(SRGB=1))
        model.angle_profile = DirectViewProfile()
        model.angle_profile.mode, model.angle_profile.anchor = mode, 175
        def obj(coords):
            return [SimpleNamespace(**dict(zip(("x", "y", "z", "visibility"), (*values[:3], .95)))) for values in coords]
        image_points = [SimpleNamespace(x=x, y=y, z=z, visibility=conf) for x,y,z,conf in points]
        model.detector = SimpleNamespace(detect=lambda _: SimpleNamespace(
            pose_landmarks=[image_points], pose_world_landmarks=[obj(world)]))
        model.features = lambda *_: {"left_knee_degrees": 165}
        pixels = np.indices((64, 64)).sum(axis=0) % 2
        raw = Image.fromarray((100 + pixels * 60).astype(np.uint8))
        out = BytesIO()
        raw.save(out, format="JPEG")
        return model, out.getvalue()

    def test_requested_overlay_uses_the_same_detection_and_filters_each_point(self):
        points, world = landmarks()
        points[5] = -0.1, .25, 0., .95
        points[6] = float("nan"), .25, 0., .95
        points[7] = .54123456, .1234567, 0., .6
        hide(points, 11, 16)
        model, jpeg = self.adapter(points, world)
        model.detector.detect = Mock(wraps=model.detector.detect)

        plain = model(jpeg, allow_upper_occlusion=True)
        self.assertIsNone(plain.landmarks)
        self.assertEqual(model.detector.detect.call_count, 1)
        offered = model(jpeg, allow_upper_occlusion=True, include_landmarks=True)
        self.assertEqual(model.detector.detect.call_count, 2)
        self.assertEqual(replace(offered, landmarks=None), plain)
        self.assertEqual(len(offered.landmarks), 33)
        self.assertEqual(offered.landmarks[0], (.5, .15))
        self.assertEqual(offered.landmarks[7], (.5412, .1235))
        self.assertTrue(all(offered.landmarks[index] is None for index in (5, 6, 11, 16)))

        model.detector.detect.side_effect = None
        model.detector.detect.return_value = SimpleNamespace(pose_landmarks=[], pose_world_landmarks=[])
        self.assertIsNone(model(jpeg, include_landmarks=True).landmarks)
        self.assertEqual(model.detector.detect.call_count, 3)

    def test_elbows_and_hands_are_optional_even_in_setup(self):
        points, _ = landmarks()
        hide(points, 13, 14, 15, 16)
        self.assertEqual(pose_checks(points, direct_view=True)["body"]["state"], "green")

    def test_calibrated_phone_keeps_count_geometry_when_shoulders_hidden(self):
        for hidden in ((11,), (11, 12)):
            with self.subTest(hidden=hidden):
                points, world = landmarks()
                hide(points, *hidden)
                model, jpeg = self.adapter(points, world)
                self.assertFalse(model(jpeg).framed)
                measured = model(jpeg, allow_upper_occlusion=True)
                self.assertTrue(measured.framed and measured.upper_body_occluded)
                self.assertTrue(measured.confirm_upright)
                self.assertGreater(measured.angle, 175)
                self.assertEqual(measured.quality["landmarks"]["state"], "green")
                self.assertIsNone(frontal_evidence(points, world))

    def test_missing_shoe_or_knee_and_uncalibrated_pose_still_block(self):
        for bad in (25, 27, 29, 31):
            points, world = landmarks()
            hide(points, 11, bad)
            if bad == 29:
                # A heel behind its shoe is not missing; a heel out of frame is.
                points[29] = points[29][0], 1.02, 0., .2
            model, jpeg = self.adapter(points, world)
            measured = model(jpeg, allow_upper_occlusion=True)
            self.assertFalse(measured.upper_body_occluded)
            self.assertEqual(measured.quality["body"]["state"], "red")
        points, world = landmarks()
        hide(points, 11)
        model, jpeg = self.adapter(points, world, mode=None)
        self.assertFalse(model(jpeg, allow_upper_occlusion=True).upper_body_occluded)

    def test_heel_hidden_behind_its_shoe_keeps_shoulder_occlusion_tolerance(self):
        points, world = landmarks()
        hide(points, 11, 29, 30)
        model, jpeg = self.adapter(points, world)
        measured = model(jpeg, allow_upper_occlusion=True)
        self.assertTrue(measured.framed and measured.upper_body_occluded)
        self.assertEqual(measured.quality["body"]["state"], "green")

    def test_hips_still_have_to_support_a_frontal_angle(self):
        points, world = landmarks()
        hide(points, 11)
        world[23] = (-.05, .22, -.1)
        world[24] = (.05, .22, .1)
        model, jpeg = self.adapter(points, world)
        obs = model(jpeg, allow_upper_occlusion=True)
        self.assertIsNone(obs.angle)
        self.assertFalse(obs.upper_body_occluded)

    def test_live_controller_only_requests_upper_body_tolerance_after_start(self):
        generation = str(uuid4())
        now = [0.]
        candidate = [Observation(179, True, quality={k: check("green", "visible") for k in FRAME_CHECKS})]
        model = Mock(side_effect=lambda *args, **kw: candidate[0])
        app = SquatDevelopment(model, split_voice=True, phone_tracking=True, clock=lambda: now[0])
        def post(action, **body):
            return app.dispatch("/v1/" + action, {"generation": generation, **body})
        post("preview")
        post("squatting")
        for seq in range(8):
            now[0] += .1
            post("frame", sequence=seq, seconds=now[0], jpeg="AA==")
        self.assertEqual(model.call_args.kwargs, {})
        post("control/begin", sets=2, reps=5, revision=1)
        for seq in range(8, 52):
            now[0] += .1
            angle = 70 if 16 <= seq < 34 else 179
            candidate[0] = Observation(angle, True, quality=candidate[0].quality,
                                       confirm_upright=True, upper_body_occluded=True)
            post("frame", sequence=seq, seconds=now[0], jpeg="AA==")
        self.assertEqual(model.call_args.kwargs, {"allow_upper_occlusion": True})
        self.assertEqual(app.session.current, 1)
        self.assertEqual(app.session.tracking["upper_body_occluded_frames"], 44)
