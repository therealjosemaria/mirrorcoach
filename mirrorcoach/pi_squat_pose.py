"""Opt-in Pi development adapter. Media never leaves this process or touches disk."""

from collections import deque
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from .pi_squat_guided import check
from .pi_squat_session import Observation, PHONE_MOTION_GAP, UPRIGHT_ANGLE
from .direct_view_geometry import DirectViewProfile, PartialSquatProfile, ReplayViewProfile, frontal_evidence, hip_turn

MODEL_SHA = "5134a3aad27a58b93da0088d431f366da362b44e3ccfbe3462b3827a839011b1"
MODEL_NAME = "MediaPipe Pose Landmarker Full Tasks 1.2.3"
ANGLE_SETUP = "Stand upright and stay in one view while I check the squat angle."
DIM_LIGHT = "Turn toward more light."
MAX_SIDE = 640
# Live setup with a cropped or border-margin foot: while both legs still give
# reliable ankle and world-landmark evidence, the calibrated full view keeps
# priority for a short time. In a matched front-view replay a toe crop cleared
# after about 1.5 seconds and the full view calibrated 4.6 seconds after
# setup; starting the shoulder-hip-knee profile at once lost reps that the
# full view counted. A toe crop lasting SETUP_CROP_WAIT seconds, or a view
# that has not calibrated within SETUP_CALIBRATION_WAIT, starts it instead.
SETUP_CROP_WAIT = 2.5
SETUP_CALIBRATION_WAIT = 8.
REQUIRED = (0, 11, 12, 23, 24, 25, 26, 27, 28, 31, 32)
PARTS = {
    0: "head", 11: "left shoulder", 12: "right shoulder", 13: "left elbow", 14: "right elbow",
    15: "left hand", 16: "right hand", 23: "left hip", 24: "right hip", 25: "left knee",
    26: "right knee", 27: "left ankle", 28: "right ankle", 31: "left foot", 32: "right foot",
}
SHOULDERS = (11, 12)
HIPS = (23, 24)
TORSO = SHOULDERS + HIPS
PHONE_SQUAT_POINTS = (0, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32)
HEELS = (29, 30)
HEEL_NAMES = {29: "left heel", 30: "right heel"}
ALL_COUNT_POINTS = (*REQUIRED, *HEELS)


def pixel_checks(rgb, np):
    height, width = rgb.shape[:2]
    if min(width, height) < 16:
        return {"blur": check("unknown", "Frame is too small to check sharpness."),
                "light": check("unknown", "Frame is too small to check lighting.")}
    sample = rgb[height // 6:5 * height // 6, width // 6:5 * width // 6].astype(np.float32)
    gray = sample[:, :, 0] * .299 + sample[:, :, 1] * .587 + sample[:, :, 2] * .114
    light = (check("red", DIM_LIGHT) if float(gray.mean()) < 48 else
             check("red", "Move away from the glare.") if float((gray >= 247).mean()) >= .12 else
             check("green", "Enough light without a large clipped highlight."))
    detail = float(np.diff(gray, n=2, axis=0).var() + np.diff(gray, n=2, axis=1).var())
    blur = (check("unknown", "Need usable lighting to judge sharpness.") if light["state"] == "red" else
            check("red", "Hold the glasses steady so I can see you clearly.") if detail < 28 else
            check("green", "Visible edge detail in the exercise area."))
    return {"blur": blur, "light": light}


def inside_frame(point):
    x, y, _, confidence = point
    return confidence is not None and confidence >= .6 and .01 <= x <= .99 and .01 <= y <= .99


def inside_direct_view(point):
    x, y, _, _ = point
    return inside_frame(point) and .03 <= x <= .97 and .025 <= y <= .97


def count_point_inside(points, index, *, direct=False):
    """Whether one counting landmark is in view.

    Facing the camera, each heel is behind its own shoe. In a live session on
    5 December 2026 heel visibility fell to 0.27-0.59 for many frames while the
    heel position, ankles and toes were well inside the frame; that alone
    turned the body check red and discarded squats. A heel therefore needs an
    in-view position, not a visibility score. Ankles and toes still need both.
    """
    point = points[index]
    if index not in HEELS:
        return inside_direct_view(point) if direct else inside_frame(point)
    x, y = point[:2]
    return (.03 <= x <= .97 and .025 <= y <= .97) if direct else (.01 <= x <= .99 and .01 <= y <= .99)


def overlay_landmarks(points):
    """Return display-only coordinates in MediaPipe Pose Landmarker index order."""
    if points is None or len(points) != 33:
        return None
    visible = tuple(
        (round(x, 4), round(y, 4))
        if confidence is not None and .6 <= confidence <= 1 and 0 <= x <= 1 and 0 <= y <= 1 else None
        for x, y, _, confidence in points
    )
    return visible if any(point is not None for point in visible) else None


def pose_checks(points, mirror_bounds=None, *, direct_view=False, shoulders_optional=False):
    if not points:
        return {"body": check("red", "Step into the mirror so I can see your whole body."),
                "center": check("unknown", "Need visible shoulders and hips to check center."),
                "landmarks": check("unknown", "No reliable body landmarks in this frame.")}

    def visible(index):
        return count_point_inside(points, index)

    required = PHONE_SQUAT_POINTS if direct_view and shoulders_optional else REQUIRED
    if not all(visible(i) for i in required):
        body = check("red", "Step back until I can see your head and both feet.")
    elif direct_view:
        direct_points = PHONE_SQUAT_POINTS if shoulders_optional else ALL_COUNT_POINTS
        reason = ("Head and both leg chains have in-frame squat landmarks." if shoulders_optional
                  else "Head and both feet have in-frame landmark evidence.")
        body = (check("green", reason) if all(count_point_inside(points, i, direct=True) for i in direct_points)
                else check("red", "Keep your whole body in view, with space above your head and below your shoes."))
    elif mirror_bounds is None:
        body = check("unknown", "Body landmarks are detected. Head and feet inside the mirror are unverified.")
    else:
        left, top, right, bottom = mirror_bounds
        margin_x, margin_y = .015 * (right - left), .015 * (bottom - top)
        clear = all(left + margin_x <= points[i][0] <= right - margin_x and
                    top + margin_y <= points[i][1] <= bottom - margin_y for i in REQUIRED)
        body = (check("unknown", "Landmarks clear the measured mirror edges. Shoe visibility is unverified.") if clear else
                check("red", "Step back so your head and feet clear the mirror edges."))
    center_points = HIPS if direct_view and shoulders_optional else TORSO
    if all(visible(i) for i in center_points):
        x = sum(points[i][0] for i in center_points) / len(center_points)
        center = (check("green", "Your torso is near the center.") if .28 <= x <= .72 else
                  check("red", "Move toward the center of the mirror."))
    else:
        center = check("unknown", "Need visible shoulders and hips to check center.")
    inspected = required if direct_view else PARTS
    missing = [PARTS.get(i, HEEL_NAMES.get(i)) for i in inspected if not visible(i)]
    landmarks = (check("red", "Bring these into view: " + ", ".join(missing[:4]) + ".") if missing else
                 check("green", "Shoulder view is partial. Both leg chains are visible for counting."
                       if direct_view and shoulders_optional
                       else "Head, shoulders, torso, and both leg chains have sufficient landmark confidence."
                       if direct_view else "Head, arms, torso, and leg landmarks are visible."))
    return {"body": body, "center": center, "landmarks": landmarks}


def shoulder_width(points, aspect):
    """Projected distance between both shoulders in image-height units, if both are in the image."""
    left, right = points[11], points[12]
    if not all(0 <= value <= 1 for value in (*left[:2], *right[:2])):
        return None
    return abs(left[0] - right[0]) * aspect


def all_count_landmarks_inside(points):
    return bool(points) and all(count_point_inside(points, i) for i in ALL_COUNT_POINTS)


def replay_subject_checks(rgb, points, quality, np):
    """Judge dim recorded scenes using the visible subject's pixels."""
    if quality["light"]["reason"] != DIM_LIGHT or not points or not all(
        count_point_inside(points, i, direct=True) for i in ALL_COUNT_POINTS
    ):
        return quality
    height, width = rgb.shape[:2]
    positions = [points[i] for i in ALL_COUNT_POINTS]
    left, right = (round(value * width) for value in (min(p[0] for p in positions), max(p[0] for p in positions)))
    top, bottom = (round(value * height) for value in (min(p[1] for p in positions), max(p[1] for p in positions)))
    if min(right - left, bottom - top) < 16:
        return quality
    subject = rgb[top:bottom, left:right].astype(np.float32)
    gray = subject[:, :, 0] * .299 + subject[:, :, 1] * .587 + subject[:, :, 2] * .114
    low, high = np.percentile(gray, (10, 90))
    if float(gray.mean()) < 48 or high - low < 30 or float((gray >= 247).mean()) >= .12:
        return quality
    detail = float(np.diff(gray, n=2, axis=0).var() + np.diff(gray, n=2, axis=1).var())
    if detail < 28:
        return quality
    return {
        "light": check("green", "Enough light on the visible person in this recording."),
        "blur": check("green", "Visible edge detail on the person in this recording."),
    }


def replay_scene_changed(previous, current, np):
    if previous is None:
        return False
    difference = np.abs(current.astype(np.int16) - previous)
    return float(difference.mean()) >= 24 and float((difference > 25).mean()) >= .38


def confirmed_crop(points, bounds):
    if not points or bounds is None or sum(inside_frame(points[i]) for i in TORSO) < 2:
        return False
    left, top, right, bottom = bounds
    return any(confidence is not None and confidence >= .65 and
               (x < left or x > right or y < top or y > bottom)
               for x, y, _, confidence in (points[i] for i in ALL_COUNT_POINTS))


class PiSquatPose:
    phone_partial = False
    browser_counting = False
    live_continuity = False

    def __init__(self, model_path, *, mirror_bounds=None, direct_view=False, frontal_profile=False,
                 replay_near_edge=False, phone_partial=False, browser_counting=False, live_continuity=False):
        import mediapipe as mp
        import numpy as np
        from PIL import Image
        from scripts.audit_squat_motion import features

        path = Path(model_path)
        if mp.__version__ != "1.2.3" or sha256(path.read_bytes()).hexdigest() != MODEL_SHA:
            raise ValueError("The verified Pi Full pose runtime and bundle are required")
        if mirror_bounds is not None:
            left, top, right, bottom = mirror_bounds
            if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
                raise ValueError("Measured mirror bounds must be normalized and ordered")
        self.mirror_bounds = mirror_bounds
        self.direct_view = direct_view
        self.browser_counting = browser_counting and direct_view and frontal_profile
        self.live_continuity = live_continuity and self.browser_counting
        self.replay_near_edge = replay_near_edge or self.browser_counting
        self.frontal_profile = frontal_profile
        self.phone_partial = self.browser_counting or (phone_partial and direct_view and frontal_profile and not replay_near_edge)
        self.mp, self.np, self.image, self.features = mp, np, Image, features
        vision = mp.tasks.vision
        self.detector = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(path)),
            running_mode=vision.RunningMode.IMAGE, num_poses=1, min_pose_detection_confidence=.5,
            min_pose_presence_confidence=.5, output_segmentation_masks=False,
        ))
        self.reset()

    def reset(self):
        self.side = None
        self.front_metrics = None
        self.angle_profile = ReplayViewProfile() if self.replay_near_edge else DirectViewProfile()
        self.replay_full_frames = 0
        self.replay_full_body_seen = False
        self.replay_ankle_view = False
        self.replay_upper_loss = 0
        self.previous_frame_scene = None
        # The live camera keeps a measured bottom through brief tracking loss.
        hold = getattr(self, "live_continuity", False)
        self.partial_profile = PartialSquatProfile(hold_after_bottom=hold, recover_setup_anchor=hold)
        self.partial_active = False
        # Frame time of the latest standing measurement from the selected
        # live partial profile, so a short dropout keeps that framing choice.
        self.partial_ready_at = None
        self.full_view_depth_observed = False
        self.recent_body = deque(maxlen=6)
        self.live_partial_profile = PartialSquatProfile(require_thigh_return=True, hold_after_bottom=hold)
        self.live_partial_rep = False
        self.full_view_wait = None

    def close(self):
        self.detector.close()

    def __call__(self, encoded, *, allow_upper_occlusion=False, include_landmarks=False, diagnostic_sample=False,
                 coaching_sample=False, frame_time=None):
        # Capture time of this frame, used only to bound the live setup wait.
        self.frame_time = frame_time
        cut = False
        with self.image.open(BytesIO(encoded)) as image:
            width, height = image.size
            if image.format != "JPEG" or not 0 < min(width, height) <= max(width, height) <= MAX_SIDE:
                raise ValueError("Expected an upright JPEG no larger than 640 pixels per side")
            rgb_image = image.convert("RGB")
            rgb = self.np.asarray(rgb_image)
            if self.replay_near_edge or self.phone_partial:
                scene = self.np.asarray(rgb_image.convert("L").resize((24, 14), self.image.Resampling.BOX))
                cut = ((self.replay_near_edge or self.partial_profile.anchor is not None)
                       and replay_scene_changed(self.previous_frame_scene, scene, self.np))
                if cut:
                    self.reset()
        quality = pixel_checks(rgb, self.np)
        result = self.detector.detect(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb))
        points = [(p.x, p.y, p.z, p.visibility) for p in result.pose_landmarks[0]] if len(result.pose_landmarks) == 1 else None
        world = [(p.x, p.y, p.z) for p in result.pose_world_landmarks[0]] if len(result.pose_world_landmarks) == 1 else None
        if self.replay_near_edge:
            quality = replay_subject_checks(rgb, points, quality, self.np)
        observed = self.observe_landmarks(points, world, width, height, quality, allow_upper_occlusion=allow_upper_occlusion)
        if coaching_sample:
            observed = replace(observed, coaching_input=(points, world, (width, height), quality.copy()))
        if diagnostic_sample:
            sample = {"landmarks": None, "head_luma": None, "body_luma": None}
            if points:
                sample["landmarks"] = [
                    [round(x, 4), round(y, 4), round(confidence, 3)] if confidence is not None else None
                    for x, y, _, confidence in points
                ]
                for name, indices in (("head_luma", (0, 7, 8, 9, 10)),
                                      ("body_luma", (11, 12, 23, 24))):
                    visible = [points[i] for i in indices if inside_frame(points[i])]
                    if visible:
                        xs = [point[0] * width for point in visible]
                        ys = [point[1] * height for point in visible]
                        pad = max(4, round(min(width, height) * .04))
                        left, right = max(0, int(min(xs)) - pad), min(width, int(max(xs)) + pad + 1)
                        top, bottom = max(0, int(min(ys)) - pad), min(height, int(max(ys)) + pad + 1)
                        region = rgb[top:bottom, left:right]
                        if region.size:
                            sample[name] = round(float((region[:, :, 0] * .299 + region[:, :, 1] * .587
                                                        + region[:, :, 2] * .114).mean()), 1)
            sample["view"] = self.view_diagnostics(points, world)
            observed = replace(observed, diagnostic_sample=sample)
        if self.live_continuity:
            missing = tuple(PARTS.get(i, HEEL_NAMES.get(i, f"landmark {i}")) for i in ALL_COUNT_POINTS
                            if points is None or not count_point_inside(points, i))
            observed = replace(observed, missing_count_landmarks=missing)
        if include_landmarks:
            observed = replace(observed, landmarks=overlay_landmarks(points))
        if (self.browser_counting and not self.partial_active and observed.framed
                and observed.angle is not None and observed.angle <= 90):
            self.full_view_depth_observed = True
        if self.replay_near_edge or self.phone_partial:
            self.previous_frame_scene = scene
            if cut:
                observed = replace(observed, replay_view_changed=True, replay_pose_continuity=False)
            if self.phone_partial and observed.quality["body"]["state"] == "green":
                return observed
            if observed.replay_upper_leg and (observed.framed or observed.replay_pose_continuity):
                # The profile checks the visible head, torso and tracked
                # thigh. Cropped footwear does not invalidate that evidence.
                return observed
        bounds = (0., 0., 1., 1.) if self.direct_view else self.mirror_bounds
        if quality["blur"]["state"] == quality["light"]["state"] == "green" and confirmed_crop(points, bounds):
            return replace(observed, confirmed_crop=True, replay_pose_continuity=False)
        return observed

    def observe_landmarks(self, points, world, width, height, quality, *, allow_upper_occlusion=False):
        if not self.live_continuity:
            return self._observe_landmarks(points, world, width, height, quality,
                                           allow_upper_occlusion=allow_upper_occlusion)

        # Keep a separate standing reference for the same side in case the
        # primary profile loses a landmark. Never establish it in mid-descent.
        profile = self.live_partial_profile
        partial = None
        observed = None
        if profile.anchor is not None:
            if points:
                partial = self.observe_partial_squat(points, quality.copy(), width / height, profile=profile)
            else:
                profile.miss()
            if (allow_upper_occlusion and partial is not None and partial.framed
                    and (self.live_partial_rep or not all_count_landmarks_inside(points))):
                # A calibrated side view can use one leg even when the opposite
                # landmarks are hidden, and an active shoulder-hip-knee profile
                # measures the same kind of chain against its own standing
                # reference. Prefer that measured angle. The fallback's return
                # test also matches the standing thigh direction, which a turn
                # changes. In a 7 December 2026 phone workout the fallback took
                # over after a turn to the side and its rep stayed open, so
                # later squats went uncounted until the person faced the camera.
                partial_view = getattr(self, "partial_active", False)
                if partial_view or (not self.live_partial_rep and self.angle_profile.mode == "side"
                                    and all(inside_direct_view(points[i]) for i in (0, *TORSO))):
                    observed = self._observe_landmarks(points, world, width, height, quality,
                                                       allow_upper_occlusion=allow_upper_occlusion)
                    if observed.framed and observed.angle is not None:
                        self.live_partial_rep = False
                        return observed
                # A reappearing shoe doesn't switch the measurement while
                # the fallback is verifying its own return to standing.
                if observed is None or not observed.replay_view_changed:
                    self.live_partial_rep = partial.angle < UPRIGHT_ANGLE
                    return partial
            self.live_partial_rep = False

        if observed is None:
            observed = self._observe_landmarks(points, world, width, height, quality,
                                               allow_upper_occlusion=allow_upper_occlusion)
        if (partial is not None and partial.replay_pose_continuity and not partial.framed
                and not (observed.framed and observed.angle is not None)):
            # The fallback reference measured this bottom and is waiting for
            # the return while the knee is hidden.
            return partial
        if self.live_partial_profile.anchor is None:
            if (observed.framed and observed.angle is not None and observed.angle >= UPRIGHT_ANGLE
                    and all_count_landmarks_inside(points)
                    and not observed.replay_view_changed):
                self.observe_partial_squat(points, quality.copy(), width / height, profile=self.live_partial_profile)
            else:
                self.live_partial_profile.miss()
        return observed

    def _observe_landmarks(self, points, world, width, height, quality, *, allow_upper_occlusion):
        self.front_metrics = None
        if not points:
            # A dropped pose while a measured bottom waits for its return is a
            # tracking gap, not a new camera view. Keep the standing reference.
            holding = self._holding_bottom()
            if holding:
                if getattr(self, "partial_active", False):
                    self.partial_profile.miss()
                holding = self._holding_bottom()
            elif self.recent_partial_setup():
                # A short detector dropout in the same camera view keeps the
                # partial framing already chosen, so setup is not repeated.
                # The frame is still unframed and resets unfinished motion.
                self.partial_profile.miss()
            elif self.replay_near_edge:
                self.reset()
            elif self.phone_partial:
                self.partial_profile.miss()
            camera_check = pose_checks(None)
            if self.direct_view:
                camera_check["body"]["reason"] = (
                    "Step into camera view so a shoulder, hip and knee are visible."
                    if self.phone_partial
                    else "Step into the camera view so your head and shoes are visible."
                )
            return Observation(None, False, quality={**quality, **camera_check}, confirm_upright=holding,
                               replay_pose_continuity=holding)
        shoulders_optional = (
            allow_upper_occlusion and self.direct_view and self.angle_profile.mode is not None
            and not all(inside_frame(points[i]) for i in SHOULDERS)
            and all(count_point_inside(points, i, direct=True) for i in PHONE_SQUAT_POINTS)
        )
        if self.direct_view and world:
            self.front_metrics = frontal_evidence(points, world, shoulders_optional=shoulders_optional)
        quality.update(pose_checks(points, self.mirror_bounds, direct_view=self.direct_view,
                                   shoulders_optional=shoulders_optional))
        if self.direct_view:
            for name, old, new in (
                ("center", "center of the mirror", "center of the camera view"),
                ("blur", "Hold the glasses steady", "Keep the phone on its stand"),
            ):
                quality[name]["reason"] = quality[name]["reason"].replace(old, new)
        prior_view = self.angle_profile.mode
        if self.browser_counting:
            partial = self.observe_browser_partial(points, quality, width / height)
            if partial is not None:
                if partial.framed and partial.angle >= UPRIGHT_ANGLE:
                    self.partial_ready_at = getattr(self, "frame_time", None)
                return partial
        elif self.phone_partial:
            if self.partial_profile.anchor is not None or quality["body"]["state"] != "green":
                return self.observe_partial_squat(points, quality, width / height)
            self.partial_profile.standing.clear()
        geometry = self.features(points, width, height)
        if self.replay_near_edge:
            knees = tuple(geometry[f"{side}_knee_degrees"] for side in ("left", "right"))
            turn = hip_turn(world) if world else None
            usable = (turn is not None and all(points[i][3] >= .74 for i in ALL_COUNT_POINTS)
                      and all(quality[name]["state"] == "green" for name in ("body", "center", "light", "blur")))
            if usable and self.angle_profile.mode in (None, "oblique"):
                self.angle_profile.calibrate_oblique(turn, knees, points)
                if self.angle_profile.mode == "oblique":
                    if turn > .80 or not self.angle_profile.oblique_feet_planted(points):
                        self.reset()
                        return Observation(None, False, quality=quality, replay_view_changed=True)
                    angle = self.angle_profile.oblique_angle(knees, points)
                    return Observation(angle, angle is not None, quality=quality, confirm_upright=True,
                                       replay_setup_pose=True,
                                       replay_view_changed=prior_view not in (None, "oblique"))
            elif self.angle_profile.mode == "oblique":
                self.reset()
                return Observation(None, False, quality=quality, replay_view_changed=True)
            if not usable:
                self.angle_profile.oblique_standing.clear()
            side_observation = self.observe_replay_view(points, world, geometry, quality, prior_view, width / height)
            if side_observation is not None:
                return side_observation
        framed = shoulders_optional or all(inside_frame(points[i]) for i in REQUIRED)
        if not framed:
            if self.replay_near_edge:
                self.angle_profile.angle(None, None, points)
            support = self.replay_continuity_support(points, width, height, quality)
            return Observation(None, False, quality=quality, replay_pose_continuity=support)
        if self.side is None:
            sides = [side for side in ("left", "right") if geometry[f"{side}_knee_degrees"] is not None]
            if sides:
                self.side = max(sides, key=lambda side: geometry[f"{side}_visibility"])
        angle = geometry.get(f"{self.side}_knee_degrees")
        if self.direct_view and self.frontal_profile:
            if self.replay_near_edge:
                angle = self.angle_profile.angle(angle, self.front_metrics, points)
            else:
                angle = self.angle_profile.angle(angle, self.front_metrics)
            if angle is None and quality["landmarks"]["state"] == "green":
                quality["landmarks"] = check("unknown", ANGLE_SETUP)
        frontal = self.angle_profile.mode == "frontal"
        # All REQUIRED landmarks already passed the in-image gate above. An
        # isolated heel or border-buffer alert must not feed the counter, but
        # it need not invalidate a continuously visible hip–knee–ankle chain.
        edge_only = (frontal and angle is not None and quality["body"]["state"] == "red"
                     and all(quality[name]["state"] == "green" for name in ("center", "landmarks", "blur", "light")))
        whole_pose = self.direct_view and all_count_landmarks_inside(points)
        full_body = angle is not None and whole_pose
        near_edge = self.replay_near_edge and full_body and quality["body"]["state"] == "red"
        return Observation(angle, True, quality=quality, confirm_upright=frontal, edge_only=edge_only,
                           replay_clear_landmarks_near_edge=near_edge, full_body_landmarks_inside=full_body,
                           upper_body_occluded=shoulders_optional and angle is not None,
                           replay_pose_continuity=angle is None and self.replay_continuity_support(points, width, height, quality),
                           replay_two_feet_seen=self.replay_near_edge and whole_pose,
                           replay_setup_pose=self.phone_partial and angle is not None,
                           replay_view_changed=self.replay_near_edge and prior_view is not None and prior_view != self.angle_profile.mode)

    @property
    def counting_profile(self):
        return "partial" if self.partial_active else self.angle_profile.mode

    def view_diagnostics(self, points, world):
        """Measurement state for the Pi journal: no image data, rounded numbers only."""
        profile = self.angle_profile
        view = {"mode": profile.mode, "partial": bool(getattr(self, "partial_active", False))}
        fallback = getattr(self, "live_partial_profile", None)
        if fallback is not None:
            view["fallback"] = {"anchored": fallback.anchor is not None,
                                "rep": bool(getattr(self, "live_partial_rep", False))}
        evidence = frontal_evidence(points, world) if points and world else None
        if evidence:
            view.update(knee=round(sum(evidence["angles"]) / 2, 1), turn=round(evidence["turn"], 2),
                        agreement=round(evidence["agreement"], 1))
        if profile.mode == "frontal" and getattr(profile, "anchor", None) is not None:
            view["anchor"] = round(profile.anchor, 1)
            standing_span = getattr(profile, "span", None)
            if points and standing_span:
                span = (points[27][1] - points[23][1] + points[28][1] - points[24][1]) / 2
                view["span_ratio"] = round(span / standing_span, 3)
        return view

    def _holding_bottom(self):
        """A live partial reference measured a bottom and awaits the return."""
        primary = getattr(self, "partial_profile", None)
        fallback = getattr(self, "live_partial_profile", None)
        return bool((getattr(self, "partial_active", False) and primary is not None
                     and getattr(primary, "holding_bottom", False))
                    or (fallback is not None and getattr(fallback, "holding_bottom", False)))

    def recent_partial_setup(self):
        """The selected live partial profile measured standing within the live motion gap."""
        now = getattr(self, "frame_time", None)
        ready_at = getattr(self, "partial_ready_at", None)
        return bool(getattr(self, "live_continuity", False) and getattr(self, "partial_active", False)
                    and ready_at is not None and now is not None and 0 <= now - ready_at <= PHONE_MOTION_GAP)

    def observe_browser_partial(self, points, quality, aspect):
        if self.partial_active:
            return self.observe_partial_squat(points, quality, aspect)
        if self.full_view_depth_observed:
            return None
        # Build a standing reference before a foot disappears mid-squat.
        body_green = quality["body"]["state"] == "green"
        self.recent_body.append(body_green)
        partial = self.observe_partial_squat(points, quality.copy(), aspect)
        if body_green or not partial.framed or partial.angle < 174:
            self.full_view_wait = None
            return None
        has_ankle = any(all(inside_direct_view(points[i + side]) for i in (23, 25, 27)) for side in (0, 1))
        inconsistent = self.recent_body.count(True) >= 2 and self.recent_body.count(False) >= 2
        nose_x, nose_y = points[0][:2]
        head_cropped = not (.01 <= nose_x <= .99 and .01 <= nose_y <= .99)
        # A clipped or near-edge toe, or one missing foot, keeps the full-view
        # body check red and blocks calibration even when one ankle is
        # visible. With the head and one shoulder-hip-knee chain clearly in
        # view, start the partial profile rather than leave a live view with
        # no counting profile.
        full_view_blocked = (getattr(self, "live_continuity", False)
                             and not all(count_point_inside(points, i, direct=True) for i in ALL_COUNT_POINTS)
                             and inside_direct_view(points[0])
                             and any(all(inside_direct_view(points[i + side]) for i in (11, 23, 25))
                                     for side in (0, 1)))
        setup_fallback = (self.angle_profile.mode is None and has_ankle and not head_cropped and full_view_blocked)
        if not setup_fallback:
            self.full_view_wait = None
        if not inconsistent and (self.angle_profile.mode is not None or has_ankle and not head_cropped):
            if not setup_fallback or not self.full_view_wait_over(points):
                return None
        self.partial_active = True
        self.full_view_wait = None
        return replace(partial, replay_view_changed=True)

    def full_view_wait_over(self, points):
        """Whether a live setup blocked by a foot crop or border margin may use the partial profile.

        Without reliable ankle and world-landmark evidence the full view cannot
        calibrate, so the partial profile starts at once. With that evidence the
        full view keeps priority until a toe crop has lasted SETUP_CROP_WAIT or
        the view has waited SETUP_CALIBRATION_WAIT without calibrating.
        """
        now = getattr(self, "frame_time", None)
        if self.front_metrics is None or now is None:
            self.full_view_wait = None
            return True
        cropped = not all(inside_frame(points[i]) for i in REQUIRED)
        since, crop_since = self.full_view_wait or (now, None)
        crop_since = (now if crop_since is None else crop_since) if cropped else None
        self.full_view_wait = since, crop_since
        return ((crop_since is not None and now - crop_since >= SETUP_CROP_WAIT)
                or now - since >= SETUP_CALIBRATION_WAIT)

    def observe_partial_squat(self, points, quality, aspect, *, profile=None):
        if profile is None:
            profile = self.partial_profile
        # Independently calibrate the other side while both sides are visible.
        # It may take over a disappearing knee only after matching the locked
        # side in consecutive frames; never construct a baseline mid-squat.
        peers_enabled = getattr(self, "live_continuity", False)
        if peers_enabled and not hasattr(profile, "parallel_peer"):
            profile.parallel_peer = PartialSquatProfile(require_thigh_return=profile.require_thigh_return,
                                                        hold_after_bottom=profile.hold_after_bottom)
            profile.parallel_agreement = 0
        candidates = {}
        for side in (0, 1):
            chain = tuple(points[index + side] for index in (11, 23, 25))
            if all(inside_frame(point) for point in chain):
                candidates[side] = chain
        if any(quality[name]["state"] != "green" for name in ("blur", "light")):
            profile.miss()
            if peers_enabled:
                profile.parallel_peer.miss()
                profile.parallel_agreement = 0
            return Observation(None, False, quality=quality, confirm_upright=True,
                               replay_pose_continuity=profile.holding_bottom)
        width = shoulder_width(points, aspect)
        # Only a reference that is counting follows a turn; the setup
        # observation of the inactive partial profile keeps its original limits.
        follow = profile is getattr(self, "live_partial_profile", None) or bool(getattr(self, "partial_active", False))
        if (peers_enabled and profile.anchor is not None and profile.side not in candidates
                and profile.parallel_agreement >= 2):
            peer = profile.parallel_peer
            if peer.anchor is not None and peer.side in candidates:
                chain = tuple((x * aspect, y) for x, y, _, _ in candidates[peer.side])
                angle = peer.observe(peer.side, chain, width, follow)
                if angle is not None and peer.anchor is not None:
                    profile.side, profile.anchor, profile.facing = peer.side, peer.anchor, peer.facing
                    profile.upright_frames, profile.missing = peer.upright_frames, peer.missing
                    profile.bottom_seen = profile.bottom_seen or peer.bottom_seen
                    profile.standing, profile.standing_widths, profile.setup_adjustments = [], [], []
                    profile.parallel_peer = PartialSquatProfile(require_thigh_return=profile.require_thigh_return,
                                                                hold_after_bottom=profile.hold_after_bottom)
                    profile.parallel_agreement = 0
                    quality["center"] = check("green", "The tracked joints are inside camera view.")
                    quality["body"] = check("green", "A visible shoulder, hip and knee are enough for counting.")
                    quality["landmarks"] = check("green", "Tracking the previously observed opposite side.")
                    return Observation(angle, True, quality=quality, confirm_upright=True,
                                       replay_setup_pose=True)
        sides = (profile.side,) if profile.anchor is not None else (0, 1)
        selected_candidates = {side: candidates[side] for side in sides if side in candidates}
        if not selected_candidates:
            profile.miss()
            if peers_enabled:
                profile.parallel_agreement = 0
            if profile.holding_bottom:
                # Leaning over the knees can hide them from a front camera.
                # The measured bottom waits for an observed return.
                quality["body"] = check("green", "Holding the measured squat bottom.")
                quality["landmarks"] = check("unknown", "Knee hidden at the bottom. Stand back up to finish the rep.")
                return Observation(None, False, quality=quality, confirm_upright=True,
                                   replay_pose_continuity=True)
            quality["body"] = check("red", "Keep a shoulder, hip, and knee visible to count.")
            quality["landmarks"] = check("red", "No reliable shoulder, hip, and knee in this frame.")
            return Observation(None, False, quality=quality)

        was_locked = profile.anchor is not None
        side = profile.side if profile.side in selected_candidates else max(
            selected_candidates, key=lambda candidate: min(point[3] for point in selected_candidates[candidate]),
        )
        angle = profile.observe(side, tuple((x * aspect, y) for x, y, _, _ in candidates[side]), width, follow)
        if peers_enabled:
            peer = profile.parallel_peer
            other = 1 - side
            if angle is not None and other in candidates and (peer.anchor is not None or angle >= 174):
                peer_angle = peer.observe(other, tuple((x * aspect, y) for x, y, _, _ in candidates[other]), width,
                                          follow)
                if peer_angle is not None and peer.anchor is not None:
                    agrees = ((angle >= 174) == (peer_angle >= 174)
                              and (angle <= 90) == (peer_angle <= 90))
                    profile.parallel_agreement = min(2, profile.parallel_agreement + 1) if agrees else 0
            else:
                peer.miss()
                profile.parallel_agreement = 0
        quality["center"] = check("green", "The tracked joints are inside camera view.")
        quality["body"] = check("green", "A visible shoulder, hip and knee are enough for counting.")
        quality["landmarks"] = (check("green", "Tracking lowering and return on the same side.")
                                if angle is not None else check("unknown", "Finding your standing position."))
        return Observation(angle, angle is not None, quality=quality, confirm_upright=True,
                           replay_setup_pose=True, replay_view_changed=not was_locked and angle is not None,
                           replay_pose_continuity=angle is None and profile.holding_bottom)

    def observe_replay_view(self, points, world, geometry, quality, prior_view, aspect=1.):
        upper_visible = all(inside_direct_view(points[i]) for i in (0, *TORSO))
        if not upper_visible:
            self.replay_full_frames = 0
            self.replay_upper_loss += 1
            self.angle_profile.side_standing.clear()
            self.angle_profile.upper_leg_standing.clear()
            self.angle_profile.upper_leg_upright = 0
            if self.replay_upper_loss >= 4:
                self.reset()
            if prior_view in ("side", "upper-leg"):
                return Observation(None, False, quality=quality)
            return None
        self.replay_upper_loss = 0
        self.replay_full_frames = self.replay_full_frames + 1 if all_count_landmarks_inside(points) else 0
        self.replay_full_body_seen |= self.replay_full_frames >= 3
        turn = hip_turn(world) if world else None
        if prior_view == "upper-leg":
            return self.observe_replay_upper_leg(points, quality, prior_view, turn, aspect)
        if self.replay_ankle_view or not self.replay_full_body_seen:
            observation = self.observe_replay_ankle_view(points, geometry, quality, prior_view, turn)
            if observation is not None or self.replay_ankle_view:
                return observation
            return self.observe_replay_upper_leg(points, quality, prior_view, turn, aspect)
        candidates = {}
        for side, name in enumerate(("left", "right")):
            angle = geometry[f"{name}_knee_degrees"]
            if (angle is not None and all(inside_direct_view(points[i + side]) for i in (23, 25, 27, 29))
                    and inside_frame(points[31 + side])):
                indices = (23, 25, 27, 29, 31)
                candidates[side] = angle, min(points[i + side][3] for i in indices)
        visible = {side: value[0] for side, value in sorted(candidates.items(), key=lambda item: -item[1][1])}
        self.angle_profile.follow_turn(turn, visible, points, self.front_metrics)
        if self.angle_profile.mode != "side":
            return None
        angle = self.angle_profile.side_angle(turn, visible, points)
        if angle is None:
            return Observation(None, False, quality=quality)
        quality["body"] = check("green", "Head and the tracked profile leg and shoe are in view.")
        quality["landmarks"] = check("green", "Tracking one visible hip, knee, ankle and shoe in profile.")
        return Observation(angle, True, quality=quality, confirm_upright=True,
                           replay_view_changed=prior_view != self.angle_profile.mode)

    def observe_replay_upper_leg(self, points, quality, prior_view, turn, aspect):
        profile = self.angle_profile
        locked = prior_view == "upper-leg"
        good_view = turn is not None and turn >= (.55 if locked else .70)
        usable_image = all(quality[name]["state"] == "green" for name in ("center", "light", "blur"))
        sides = (profile.upper_leg_side,) if locked else (0, 1)
        candidates = [
            side for side in sides if usable_image and inside_direct_view(points[25 + side])
            and (locked or (good_view and points[27 + side][1] > .97 and not inside_direct_view(points[27 + side])))
        ]
        if not candidates:
            profile.upper_leg_standing.clear()
            profile.upper_leg_upright = 0
            return Observation(None, False, quality=quality) if locked else None
        side = max(candidates, key=lambda item: points[25 + item][3])
        measurement = profile.upper_leg_measurement(points, side, aspect)
        if not locked:
            profile.calibrate_upper_leg(side, measurement)
            if profile.mode != "upper-leg":
                return None
        signal = profile.upper_leg_signal(measurement)
        if signal is None:
            quality["landmarks"] = check("unknown", "The visible thigh measurements are inconsistent.")
            return Observation(None, False, quality=quality, replay_upper_leg=True,
                               replay_pose_continuity=True)
        if not good_view:
            profile.upper_leg_upright = 0
            return Observation(None, False, quality=quality)
        quality["body"] = check("green", "Head, torso and the tracked knee are in view.")
        quality["landmarks"] = check("green", "Tracking the visible hip and thigh for squat counting.")
        return Observation(signal, True, quality=quality, confirm_upright=True,
                           replay_setup_pose=True, replay_view_changed=not locked, replay_upper_leg=True)

    def observe_replay_ankle_view(self, points, geometry, quality, prior_view, turn):
        profile = self.angle_profile
        usable = all(quality[name]["state"] == "green" for name in ("center", "light", "blur"))
        if not usable or turn is None:
            profile.side_standing.clear()
            return Observation(None, False, quality=quality) if self.replay_ankle_view else None
        angles = {}
        for side, name in enumerate(("left", "right")):
            angle = geometry[f"{name}_knee_degrees"]
            if angle is not None and all(inside_direct_view(points[i + side]) for i in (23, 25, 27)):
                angles[side] = angle
        if self.replay_ankle_view and turn < .55:
            if self.replay_full_body_seen and all_count_landmarks_inside(points):
                profile.follow_turn(turn, angles, points, self.front_metrics)
                if profile.mode == "frontal":
                    self.replay_ankle_view = False
                    return None
            else:
                profile.standing.clear()
            return Observation(None, False, quality=quality)
        if not self.replay_ankle_view:
            if turn < .70 or prior_view not in (None, "projected"):
                profile.side_standing.clear()
                return None
            ordered = dict(sorted(angles.items(), key=lambda leg: -geometry[
                ("left", "right")[leg[0]] + "_visibility"]))
            profile.calibrate_side(ordered, points)
            if profile.mode != "side":
                return None
            self.replay_ankle_view = True
        angle = profile.side_angle(turn, angles, points)
        if angle is None:
            x, y = points[27 + profile.side][:2]
            within_frame = .03 <= x <= .97 and .025 <= y <= .97
            return Observation(None, False, quality=quality, replay_pose_continuity=within_frame, replay_profile_ankle=True)
        if not profile.side_ankle_planted(points):
            quality["landmarks"] = check("red", "The tracked ankle moved from the standing position.")
            # A small screen-vertical jump around standing is common when the
            # ankle detector refines its estimate. Do not use it as a motion sample.
            standing_jitter = angle >= 160 and profile.side_ankle_aligned(points)
            return Observation(None, False, quality=quality, confirm_upright=True,
                               replay_ankle_jitter=standing_jitter)
        quality["body"] = check("green", "Head and the tracked profile leg are in view through the ankle.")
        quality["landmarks"] = check("green", "Tracking one visible hip, knee and ankle in profile.")
        return Observation(angle, True, quality=quality, confirm_upright=True, replay_setup_pose=True, replay_profile_ankle=True,
                           replay_view_changed=prior_view != "side")

    def replay_continuity_support(self, points, width, height, quality):
        if not self.replay_near_edge or self.angle_profile.mode != "frontal":
            return False
        if (not all(quality[key]["state"] == "green" for key in ("center", "blur", "light"))
                or not all(inside_direct_view(points[i]) for i in (0, *TORSO))):
            return False
        # An interrupted angle estimate with two visible planted feet can
        # preserve the observed rep through ascent. This is not a stand signal.
        if all_count_landmarks_inside(points):
            return all(self.angle_profile.foot_still_planted(points, side) for side in (0, 1))
        # Ignore coordinates inferred for the occluded limb. A confidently
        # cropped landmark still terminates continuity.
        if confirmed_crop(points, (0., 0., 1., 1.)):
            return False
        geometry = self.features(points, width, height)
        return any(
            all(inside_direct_view(points[i + index]) for i in (25, 27, 31))
            and self.angle_profile.supports_bottom(points, index, geometry[f"{side}_knee_degrees"])
            for index, side in enumerate(("left", "right"))
        )
