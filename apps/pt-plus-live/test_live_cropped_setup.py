"""Live framing through the Pi service: cropped feet in front and side views, and a turn to the side mid-set.

Frames pass through the same pose adapter, readiness checks and counter as the
public live camera. The amber camera border clears only when the service
reports both `count_armed` and fresh motion readiness (see camera.js).
"""

from base64 import b64encode
from io import BytesIO
from math import cos, radians, sin
from types import SimpleNamespace
from unittest import TestCase
from uuid import uuid4

import numpy as np
from PIL import Image

from mirrorcoach.direct_view_geometry import PartialSquatProfile
from mirrorcoach.pi_squat_browser import display_state
from mirrorcoach.pi_squat_pose import SETUP_CROP_WAIT, PiSquatPose
from mirrorcoach.pi_squat_service import SquatDevelopment
from scripts.audit_squat_motion import features

HIDDEN = (.5, 1.06, 0., .1)


def front(depth=0., *, crop="full", bow=0., knee_raise=0., chain_hidden=False, world_landmarks=True):
    """A person facing a portrait camera; depth 1 is a counted squat bottom."""
    image = [list(HIDDEN) for _ in range(33)]
    world = [[0., 0., 0.] for _ in range(33)]
    image[0] = [.48, .12 + .12 * depth, 0., .95]
    thigh, shin = radians(80 * depth), radians(40 * depth)
    for side, x in enumerate((.38, .58)):
        visibility = .1 if chain_hidden else .95
        image[11 + side] = [x, .24 + .12 * depth + bow, 0., visibility]
        image[23 + side] = [x, .44 + .103 * depth, 0., visibility]
        image[25 + side] = [x + (.025 if side else -.025) * depth,
                            .66 + .027 * depth - (knee_raise if side == 0 else 0.), 0., visibility]
        image[27 + side] = [x, .86, 0., .95]
        image[29 + side] = [x - .005, .88, 0., .95]
        image[31 + side] = [x + .005, .93, 0., .95]
        # World landmarks around the hips: the thigh swings toward the camera.
        wx = -.13 if side == 0 else .13
        world[11 + side] = [wx, -.5, -.2 * depth]
        world[23 + side] = [wx, 0., 0.]
        world[25 + side] = [wx, .42 * cos(thigh), -.42 * sin(thigh)]
        world[27 + side] = [wx, .42 * cos(thigh) + .42 * cos(shin), -.42 * sin(thigh) + .42 * sin(shin)]
    if crop == "ankles":
        for index in range(27, 33):
            image[index] = list(HIDDEN)
    elif crop == "toe":
        image[31] = [.385, 1.02, 0., .9]
    elif crop == "edge_toe":
        image[31] = [.385, .985, 0., .9]
    elif crop == "foot":
        for index in (28, 30, 32):
            image[index][3] = .1
    return image, world if world_landmarks else None


def side(depth=0., *, crop="ankles", bow=0., knee_raise=0., chain_hidden=False):
    """A person in profile facing image right, with the far side less visible."""
    image = [list(HIDDEN) for _ in range(33)]
    image[0] = [.57 + .06 * depth, .12 + .10 * depth, 0., .95]
    for index, offset in enumerate((0., .02)):
        visibility = .1 if chain_hidden else (.95 if index == 0 else .7)
        image[11 + index] = [.50 + offset + .05 * depth, .24 + .10 * depth + bow, 0., visibility]
        image[23 + index] = [.48 + offset - .08 * depth, .44 + .12 * depth, 0., visibility]
        image[25 + index] = [.50 + offset + .12 * depth, .66 - (knee_raise if index == 0 else 0.), 0., visibility]
    if crop == "toe":
        image[27] = [.49, .86, 0., .95]
        image[29] = [.47, .88, 0., .95]
        image[31] = [.55, 1.02, 0., .9]
    return image, None


def turned(depth=0., *, turn=1., bow=0., knee_raise=0., knee_forward=.045, shoulder_raise=0., hip_raise=0.,
           chain_hidden=False):
    """The front() person turning toward image right; turn 1 is a side view.

    In the side view the right knee, ankle and foot are behind the near left
    leg, so the whole-body landmark check fails, as it did after the person
    turned sideways in a 7 December 2026 phone workout. Standing in profile,
    the near thigh points slightly forward of its front-view direction (0.08
    of the standing shoulder-to-knee height): within the partial profile's
    standing tolerance, beyond the 0.07 thigh-direction limit of the fallback
    reference. knee_forward sets that offset in image widths. shoulder_raise
    lifts the shoulders and hip_raise the hips and knees by a fraction of the
    image height at any turn, as hands on the hips and a side view did in
    replays of recorded turns. chain_hidden drops the shoulder, hip and knee
    visibility, as in a blurred frame. At depth 1 the side-view hip
    and shoulder are about 0.37 of the span lower than standing, as in the
    recorded side-view squats.
    """
    image, world = front()
    angle = radians(90 * turn)
    for index, point in enumerate(world):
        x, y, z = point
        world[index] = [x * cos(angle) + z * sin(angle), y, z * cos(angle) - x * sin(angle)]
    profile = {0: (.55 + .06 * depth, .12 + .14 * depth, .95)}
    for side, offset in enumerate((0., .02)):
        near = side == 0
        profile[11 + side] = (.47 + offset + .05 * depth, .24 + .15 * depth + bow, .95 if near else .7)
        profile[23 + side] = (.47 + offset - .08 * depth, .44 + .16 * depth, .95 if near else .7)
        profile[25 + side] = (.47 + knee_forward + offset + .12 * depth, .66 - (knee_raise if near else 0.),
                              .95 if near else .3)
        for index, (x, y) in ((27, (.47, .86)), (29, (.45, .88)), (31, (.53, .93))):
            profile[index + side] = (x + offset, y, .95 if near else .3)
    for index, (x, y, visibility) in profile.items():
        start = image[index]
        image[index] = [start[0] + turn * (x - start[0]), start[1] + turn * (y - start[1]), 0.,
                        start[3] + turn * (visibility - start[3])]
    for index, lift in ((11, shoulder_raise), (12, shoulder_raise), (23, hip_raise), (24, hip_raise),
                        (25, hip_raise), (26, hip_raise)):
        image[index][1] -= lift
        if chain_hidden:
            image[index][3] = .1
    return image, world


class LiveCroppedSetupTest(TestCase):
    def setUp(self):
        self.now = 0.
        self.sequence = -1
        self.frame = None
        pose = PiSquatPose.__new__(PiSquatPose)
        pose.direct_view = pose.frontal_profile = pose.browser_counting = True
        pose.replay_near_edge = pose.live_continuity = pose.phone_partial = True
        pose.mirror_bounds = None
        pose.features = features
        pose.np, pose.image = np, Image
        pose.mp = SimpleNamespace(Image=lambda **values: values, ImageFormat=SimpleNamespace(SRGB=1))

        def detect(_):
            if self.frame is None:
                return SimpleNamespace(pose_landmarks=[], pose_world_landmarks=[])
            image, world = self.frame
            points = [SimpleNamespace(x=x, y=y, z=z, visibility=v) for x, y, z, v in image]
            worlds = [] if world is None else [[SimpleNamespace(x=x, y=y, z=z) for x, y, z in world]]
            return SimpleNamespace(pose_landmarks=[points], pose_world_landmarks=worlds)

        pose.detector = SimpleNamespace(detect=detect)
        pose.reset()
        self.pose = pose
        self.app = SquatDevelopment(pose, split_voice=True, phone_tracking=True, manual_counting=True,
                                    continuous_counting=True, clock=lambda: self.now)
        self.generation = str(uuid4())
        pixels = np.indices((480, 360)).sum(axis=0) % 2
        output = BytesIO()
        Image.fromarray((100 + pixels * 60).astype(np.uint8)).save(output, format="JPEG")
        self.jpeg = b64encode(output.getvalue()).decode()
        preview = self.post("preview")
        self.post("control/begin", revision=preview["workout"]["revision"])

    def post(self, path, **body):
        return self.app.dispatch("/v1/" + path, {"generation": self.generation, **body})

    def feed(self, view, frames=1, *, no_pose=False, **pose):
        for _ in range(frames):
            self.frame = None if no_pose else view(**pose)
            self.sequence += 1
            self.now += .1
            self.result = self.post("frame", sequence=self.sequence, seconds=self.now, jpeg=self.jpeg)
        return self.result

    def border(self):
        """camera.js: green needs an active stage, an armed counter and fresh motion readiness."""
        view = display_state(self.result)
        return "green" if (view["stage"] == "active" and self.result["count_armed"]
                           and view["motion_ready"]) else "amber"

    def squat(self, view, **pose):
        for depth in (.25, .5, .8, 1., 1., 1., .8, .5, .25):
            self.feed(view, depth=depth, **pose)
        self.feed(view, 6, **pose)

    @staticmethod
    def setups():
        """Name -> (view, pose options, standing frames before the counter should be ready)."""
        return {
            "front full view": (front, {"crop": "full"}, 12),
            "front ankles hidden": (front, {"crop": "ankles"}, 12),
            # Ankles and world landmarks stay reliable, so the calibrated full
            # view keeps priority for SETUP_CROP_WAIT before the partial view.
            "front clipped toe": (front, {"crop": "toe"}, 12 + round(SETUP_CROP_WAIT * 10)),
            "front missing foot": (front, {"crop": "foot"}, 12),
            "front toe at the border": (front, {"crop": "edge_toe"}, 12),
            # Inside the frame but within the body check's border margin,
            # without world landmarks, so no frontal calibration is possible.
            "front toe at the border, uncalibrated": (front, {"crop": "edge_toe", "world_landmarks": False}, 12),
            "side feet cropped": (side, {"crop": "ankles"}, 12),
            "side clipped toe": (side, {"crop": "toe"}, 12),
        }

    def test_useful_cropped_view_clears_the_border_and_counts_the_first_rep_once(self):
        for name, (view, setup, frames) in self.setups().items():
            with self.subTest(name):
                self.setUp()
                self.feed(view, frames, **setup)
                self.assertEqual(self.border(), "green", "standing in a usable view must arm the counter")
                self.assertIsNotNone(self.pose.counting_profile)
                self.squat(view, **setup)
                self.assertEqual(self.result["current_reps"], 1)
                self.feed(view, 8, **setup)
                self.assertEqual(self.result["current_reps"], 1, "standing still adds nothing")

    def test_brief_dropout_or_hidden_knee_after_readiness_recovers(self):
        for name, (view, setup, frames) in self.setups().items():
            with self.subTest(name):
                self.setUp()
                self.feed(view, frames, **setup)
                self.assertEqual(self.border(), "green")
                # A brief dropout in the same view: no fresh setup wait.
                self.feed(view, no_pose=True)
                self.assertEqual(self.border(), "amber")
                self.feed(view, 2, chain_hidden=True, **setup)
                self.feed(view, 12, **setup)
                self.assertEqual(self.border(), "green", "1.2 s of recovered standing is enough")
                self.assertEqual(self.result["current_reps"], 0)
                self.squat(view, **setup)
                self.assertEqual(self.result["current_reps"], 1)

    def test_long_loss_or_a_new_camera_repeats_the_setup(self):
        for long_loss in (True, False):
            with self.subTest(long_loss=long_loss):
                self.setUp()
                self.feed(front, 12 + round(SETUP_CROP_WAIT * 10), crop="toe")
                self.assertEqual(self.border(), "green")
                if long_loss:
                    self.feed(front, 12, no_pose=True)
                else:
                    self.generation = str(uuid4())
                    self.sequence = -1
                    self.post("preview")
                self.feed(front, 12, crop="toe")
                self.assertEqual(self.border(), "amber", "the full view gets priority again")
                self.feed(front, round(SETUP_CROP_WAIT * 10), crop="toe")
                self.assertEqual(self.border(), "green")
                self.squat(front, crop="toe")
                self.assertEqual(self.result["current_reps"], 1)

    def test_missing_evidence_a_shallow_bow_or_a_knee_raise_never_count(self):
        for name, (view, setup, frames) in self.setups().items():
            with self.subTest(name):
                self.setUp()
                self.feed(view, frames, **setup)
                for depth in (.25, .5, .8, 1., 1., 1., .8, .5, .25):
                    self.feed(view, depth=depth, chain_hidden=True, **setup)
                self.feed(view, 10, **setup)
                for motion in ({"bow": .13}, {"knee_raise": .14}):
                    self.feed(view, 8, **motion, **setup)
                    self.feed(view, 8, **setup)
                self.assertEqual(self.result["current_reps"], 0)
                self.squat(view, **setup)
                self.assertEqual(self.result["current_reps"], 1)

    def test_transient_toe_crop_keeps_the_calibrated_full_view(self):
        # The toe is beyond the frame for 1.5 s, then the whole body is in view:
        # the full view calibrates instead of switching to the partial profile.
        self.feed(front, 15, crop="toe")
        self.assertIsNone(self.pose.counting_profile)
        self.feed(front, 12)
        self.assertEqual(self.pose.counting_profile, "frontal")
        self.assertEqual(self.border(), "green")
        self.squat(front)
        self.assertEqual(self.result["current_reps"], 1)
        self.assertEqual(self.pose.counting_profile, "frontal")

    def test_sustained_toe_crop_reaches_counting_within_the_setup_bound(self):
        # Three frames set the standing reference, the full view keeps
        # priority for SETUP_CROP_WAIT, and three framed frames make it ready.
        ready_by = self.now + .3 + SETUP_CROP_WAIT + .3 + 1e-6
        while self.now + .1 < ready_by - .3:
            self.feed(front, crop="toe")
            self.assertEqual(self.border(), "amber", "the full view keeps priority during the bound")
        while self.now + 1e-6 < ready_by:
            self.feed(front, crop="toe")
        self.assertEqual(self.border(), "green")
        self.assertEqual(self.pose.counting_profile, "partial")
        self.squat(front, crop="toe")
        self.assertEqual(self.result["current_reps"], 1)

    def turn(self, start, end, **pose):
        """Turn while standing, over four frames (0.4 seconds)."""
        for step in range(1, 5):
            self.feed(turned, turn=start + (end - start) * step / 4, **pose)

    def cropped_front_setup(self, *, whole_body_seen):
        self.feed(front, 12, crop="foot")
        self.assertEqual(self.pose.counting_profile, "partial")
        if whole_body_seen:
            # Both feet briefly in view: the fallback reference is set.
            self.feed(front, 6)
            self.assertIsNotNone(self.pose.live_partial_profile.anchor)
        self.assertEqual(self.border(), "green")

    def test_side_view_squats_count_after_turning_from_a_cropped_front_setup(self):
        for whole_body_seen in (True, False):
            with self.subTest(whole_body_seen=whole_body_seen):
                self.setUp()
                self.cropped_front_setup(whole_body_seen=whole_body_seen)
                self.squat(front, crop="foot")
                self.assertEqual(self.result["current_reps"], 1)
                self.turn(0., 1.)
                self.feed(turned, 6)
                self.assertEqual(self.result["current_reps"], 1, "turning adds nothing")
                self.assertEqual(self.border(), "green")
                for reps in (2, 3, 4):
                    self.squat(turned)
                    self.assertEqual(self.result["current_reps"], reps, "each side-view squat counts once")
                self.turn(1., 0.)
                self.feed(front, 6, crop="foot")
                self.assertEqual(self.result["current_reps"], 4, "turning back adds nothing")
                self.squat(front, crop="foot")
                self.assertEqual(self.result["current_reps"], 5)

    def test_turning_bowing_or_raising_a_knee_in_the_side_view_never_counts(self):
        self.cropped_front_setup(whole_body_seen=True)
        for _ in range(2):
            self.turn(0., 1.)
            self.feed(turned, 6)
            for motion in ({"bow": .13}, {"knee_raise": .14}):
                self.feed(turned, 8, **motion)
                self.feed(turned, 8)
            self.turn(1., 0.)
            self.feed(front, 6, crop="foot")
        self.assertEqual(self.result["current_reps"], 0)
        self.turn(0., 1.)
        self.feed(turned, 6)
        self.squat(turned)
        self.assertEqual(self.result["current_reps"], 1)

    def test_side_view_standing_above_the_front_reference_counts(self):
        # Replayed recorded turns put the tracked shoulder 0.12-0.17 and the
        # hip up to 0.14 of the shoulder-to-knee span above the front-view
        # reference while the person stood side-on. After a full-body front
        # setup the fallback reference measures the side view; after a cropped
        # setup the partial profile does.
        raised = {"shoulder": {"shoulder_raise": .06, "knee_forward": .02},
                  "shoulder and hip": {"shoulder_raise": .05, "hip_raise": .05, "knee_forward": .02}}
        for setup, crop in (("full view", "full"), ("cropped feet", "foot")):
            for name, side in raised.items():
                with self.subTest(setup=setup, raised=name):
                    self.setUp()
                    self.feed(front, 12, crop=crop)
                    self.assertEqual(self.pose.counting_profile, "frontal" if crop == "full" else "partial")
                    self.squat(front, crop=crop)
                    self.assertEqual(self.result["current_reps"], 1)
                    # Hands to the hips, still facing the camera, then the turn
                    # with one blurred frame in which the tracked joints drop out.
                    self.feed(turned, 6, turn=0., **side)
                    self.turn(0., .5, **side)
                    self.feed(turned, turn=.5, chain_hidden=True, **side)
                    self.turn(.5, 1., **side)
                    self.feed(turned, 6, **side)
                    self.assertEqual(self.result["current_reps"], 1, "turning adds nothing")
                    self.assertEqual(self.border(), "green", "side-view standing arms the counter")
                    for reps in (2, 3, 4):
                        self.squat(turned, **side)
                        self.assertEqual(self.result["current_reps"], reps, "each side-view squat counts once")
                    self.turn(1., 0., **side)
                    self.feed(front, 6, crop=crop)
                    self.assertEqual(self.result["current_reps"], 4, "turning back adds nothing")
                    self.squat(front, crop=crop)
                    self.assertEqual(self.result["current_reps"], 5)

    def test_raised_side_view_shallow_squat_bow_or_knee_raise_never_counts(self):
        side = {"shoulder_raise": .06, "hip_raise": .03, "knee_forward": .02}
        for setup, crop in (("full view", "full"), ("cropped feet", "foot")):
            with self.subTest(setup=setup):
                self.setUp()
                self.feed(front, 12, crop=crop)
                self.turn(0., 1., **side)
                self.feed(turned, 6, **side)
                for depth in (.2, .35, .45, .45, .35, .2):
                    self.feed(turned, depth=depth, **side)
                self.feed(turned, 8, **side)
                for motion in ({"bow": .13}, {"knee_raise": .14}):
                    self.feed(turned, 8, **motion, **side)
                    self.feed(turned, 8, **side)
                for _ in range(2):
                    self.turn(1., 0., **side)
                    self.feed(front, 6, crop=crop)
                    self.turn(0., 1., **side)
                    self.feed(turned, 6, **side)
                self.assertEqual(self.result["current_reps"], 0)
                self.squat(turned, **side)
                self.assertEqual(self.result["current_reps"], 1)


class TurnedStandingToleranceTest(TestCase):
    """The shoulder-hip-knee reference accepts a raised standing posture only after a turn."""

    # Shoulder, hip and knee in image-height units; the span is 0.42.
    STAND = ((.38, .24), (.38, .44), (.38, .66))
    FRONT, SIDE = .15, .02  # projected shoulder widths: 0.36 and 0.05 of the span

    def confirmed(self, width=FRONT):
        profile = PartialSquatProfile()
        for _ in range(4):
            profile.observe(0, self.STAND, width, True)
        self.assertTrue(profile.anchor_confirmed)
        return profile

    def moved(self, hip=0., shoulder=0.):
        (sx, sy), (hx, hy), (kx, ky) = self.STAND
        return (sx, sy - shoulder), (hx, hy - hip), (kx, ky - hip)

    @staticmethod
    def standing(profile, chain, width, follow_turns=True):
        return [profile.observe(0, chain, width, follow_turns) for _ in range(2)][-1] == 180.

    def test_a_raise_counts_as_standing_only_after_a_turn(self):
        raised = self.moved(hip=.05, shoulder=.06)
        self.assertEqual(self.confirmed().facing, "front")
        self.assertTrue(self.standing(self.confirmed(), raised, self.SIDE))
        self.assertFalse(self.standing(self.confirmed(), raised, self.FRONT), "no turn: original limits")
        self.assertFalse(self.standing(self.confirmed(), raised, None), "unmeasured view: original limits")
        self.assertFalse(self.standing(self.confirmed(None), raised, self.SIDE), "unknown reference view")
        self.assertTrue(self.standing(self.confirmed(self.SIDE), raised, self.FRONT), "side to front")
        self.assertFalse(self.standing(self.confirmed(), raised, self.SIDE, False), "a reference that is not counting")
        unconfirmed = PartialSquatProfile()
        for _ in range(3):
            unconfirmed.observe(0, self.STAND, self.FRONT, True)
        self.assertFalse(unconfirmed.anchor_confirmed)
        self.assertFalse(self.standing(unconfirmed, raised, self.SIDE), "a reference that never measured standing")

    def test_a_lowered_or_far_raised_posture_is_not_standing_after_a_turn(self):
        for name, chain in (("lowered hip", self.moved(hip=-.05)), ("lowered shoulder", self.moved(shoulder=-.06)),
                            ("raised beyond the limit", self.moved(hip=.12, shoulder=.12))):
            with self.subTest(name):
                self.assertFalse(self.standing(self.confirmed(), chain, self.SIDE))
