"""Continuity across a single hidden knee with observed side-specific baselines."""

from unittest import TestCase
from base64 import b64encode
from contextlib import redirect_stdout
from io import BytesIO, StringIO
from types import SimpleNamespace
from uuid import uuid4

import numpy as np
from PIL import Image

from mirrorcoach.pi_squat_guided import FRAME_CHECKS, check
from mirrorcoach.pi_squat_service import SquatDevelopment
from scripts.audit_squat_motion import features
import test_phone_partial_squat as fixture


class LivePartialSideTransfer(TestCase):
    def setUp(self):
        self.run = fixture.PhonePartialSquatTest()
        self.run.setUp()
        pose = self.run.pose
        pose.browser_counting = pose.replay_near_edge = pose.live_continuity = True
        pose.features = features
        pose.reset()
        self.run.session.begin(0, require_ready=False)

    def step(self, depth=0., *, hidden=(), favor_right=False, **changes):
        run = self.run
        points = run.points(descent=depth, **changes)
        if favor_right:
            for index in (11, 23, 25):
                x, y, z, _ = points[index]
                points[index] = (x, y, z, .85)
            for index in (12, 24, 26):
                x, y, z, _ = points[index]
                points[index] = (x, y, z, .97)
        for index in hidden:
            x, y, z, _ = points[index]
            points[index] = (x, y, z, .2)
        quality = {name: check("green", "Usable") for name in FRAME_CHECKS}
        observed = run.pose.observe_landmarks(points, None, 480, 640, quality,
                                             allow_upper_occlusion=True)
        run.sequence += 1
        run.now += .1
        run.session.receive(run.generation, run.sequence, run.now, run.now, observed)
        return observed

    def prepare(self, right=False):
        for _ in range(12):
            self.step(favor_right=right)
        profile = self.run.pose.partial_profile
        self.assertEqual(profile.side, 1 if right else 0)
        self.assertIsNotNone(profile.parallel_peer.anchor)
        self.assertEqual(profile.parallel_agreement, 2)

    def test_previously_observed_opposite_side_counts_through_occlusion(self):
        phases = (.25, .5, .8, 1., 1., 1., .8, .5, .25, 0., 0., 0., 0.)
        for right in (False, True):
            for hidden_from in (0, 3, 6):
                with self.subTest(right=right, hidden_from=hidden_from):
                    self.setUp()
                    self.prepare(right)
                    for i, depth in enumerate(phases):
                        self.step(depth, favor_right=right,
                                  hidden=(26 if right else 25,) if i >= hidden_from else ())
                    self.assertEqual(self.run.session.current, 1)

    def test_no_visible_knees_cannot_complete_a_rep(self):
        self.prepare()
        for depth in (.25, .5, .8, 1., 1., 1., .8, .5, .25, 0., 0., 0., 0.):
            self.step(depth, hidden=(25, 26))
        self.assertEqual(self.run.session.current, 0)

    def test_two_reps_with_reverse_switch_after_observed_standing(self):
        self.prepare()
        phases = (.25, .5, .8, 1., 1., 1., .8, .5, .25, 0., 0., 0., 0.)
        for depth in phases:
            self.step(depth, hidden=(25,))
        self.assertEqual(self.run.session.current, 1)
        for _ in range(12):
            self.step()
        profile = self.run.pose.partial_profile
        self.assertEqual(profile.side, 1)
        self.assertEqual(profile.parallel_peer.side, 0)
        self.assertEqual(profile.parallel_agreement, 2)
        for depth in phases:
            self.step(depth, hidden=(26,))
        self.assertEqual(self.run.session.current, 2)

    def test_occluded_side_pan_bow_and_knee_lift_do_not_count(self):
        for disturbance in ({"pan": .13}, {"bow": .13}, {"raised_knee": .14}):
            with self.subTest(disturbance=disturbance):
                self.setUp()
                self.prepare()
                for _ in range(8):
                    self.step(hidden=(25,), **disturbance)
                for _ in range(8):
                    self.step(hidden=(25,))
                self.assertEqual(self.run.session.current, 0)

    def test_reset_does_not_reuse_opposite_standing_reference(self):
        self.prepare()
        self.run.pose.reset()
        for depth in (.25, .5, .8, 1., 1., 1., .8, .5, .25, 0.):
            self.step(depth, hidden=(25,))
        self.assertEqual(self.run.session.current, 0)

    def test_camera_generation_change_cannot_finish_previous_rep(self):
        self.prepare()
        for depth in (.25, .5, .8, 1., 1., 1.):
            self.step(depth, hidden=(25,))
        self.assertEqual(self.run.session.current, 0)
        self.run.generation = "rear"
        self.run.pose.reset()
        self.run.session.preview(self.run.generation)
        self.run.session.settle_after_lens_switch()
        self.run.sequence = -1
        for depth in (.8, .5, .25, 0., 0., 0., 0., 0., 0.):
            self.step(depth, hidden=(25,))
        self.assertEqual(self.run.session.current, 0)

    def test_full_view_to_hidden_knee_uses_real_session_dispatch(self):
        run = self.run
        pose = run.pose
        pose.np, pose.image = np, Image
        pose.mp = SimpleNamespace(Image=lambda **args: args, ImageFormat=SimpleNamespace(SRGB=1))
        image_points, world_points = [], []
        pose.detector = SimpleNamespace(detect=lambda _: SimpleNamespace(
            pose_landmarks=[image_points], pose_world_landmarks=[world_points]))
        app = SquatDevelopment(pose, split_voice=True, phone_tracking=True, manual_counting=True,
                               continuous_counting=True, clock=lambda: run.now)
        generation = str(uuid4())
        pixels = np.indices((480, 360)).sum(axis=0) % 2
        image = BytesIO()
        Image.fromarray((100 + pixels * 60).astype(np.uint8)).save(image, format="JPEG")
        jpeg = b64encode(image.getvalue()).decode()
        result = app.dispatch("/v1/preview", {"generation": generation})
        app.dispatch("/v1/control/begin", {"generation": generation,
                                            "revision": result["workout"]["revision"]})

        def frame(depth, hidden=()):
            image_points[:] = [SimpleNamespace(x=.5, y=.5, z=0., visibility=.95) for _ in range(33)]
            world_points[:] = [SimpleNamespace(x=0., y=0., z=0.) for _ in range(33)]
            image_points[0].y = .12 + .12 * depth
            for side, x in enumerate((.37, .58)):
                image_points[11 + side].x, image_points[11 + side].y = x, .24 + .16 * depth
                image_points[23 + side].x, image_points[23 + side].y = x, .43 + .22 * depth
                image_points[25 + side].x, image_points[25 + side].y = x + .17 * depth, .66 + .02 * depth
                for index in (27, 29, 31):
                    image_points[index + side].x, image_points[index + side].y = x, .87
                world_points[23 + side].x = -.13 if side == 0 else .13
                world_points[23 + side].z = -.06 if side == 0 else .06
            for index in hidden:
                image_points[index].visibility = .2
            run.sequence += 1
            run.now += .1
            return app.dispatch("/v1/frame", {"generation": generation, "sequence": run.sequence,
                                              "seconds": run.now, "jpeg": jpeg})

        phases = (.25, .5, .75, 1., 1., 1., .75, .5, .25, 0., 0., 0., 0.)
        with redirect_stdout(StringIO()):
            for _ in range(16):
                frame(0.)
            for depth in phases:
                frame(depth)
            self.assertEqual(app.session.current, 1)
            self.assertIsNotNone(pose.live_partial_profile.parallel_peer.anchor)
            for depth in phases:
                frame(depth, hidden=(25, 27, 29, 31))
        self.assertEqual(app.session.current, 2)
