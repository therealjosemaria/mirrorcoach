"""Opt-in Pi development adapter. Media never leaves this process or touches disk."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path

from .pi_squat_guided import check
from .pi_squat_session import Observation

MODEL_SHA = "5134a3aad27a58b93da0088d431f366da362b44e3ccfbe3462b3827a839011b1"
MODEL_NAME = "MediaPipe Pose Landmarker Full Tasks 1.2.3"
MAX_SIDE = 640
REQUIRED = (0, 11, 12, 23, 24, 25, 26, 27, 28, 31, 32)
PARTS = {
    0: "head", 11: "left shoulder", 12: "right shoulder", 13: "left elbow", 14: "right elbow",
    15: "left hand", 16: "right hand", 23: "left hip", 24: "right hip", 25: "left knee",
    26: "right knee", 27: "left ankle", 28: "right ankle", 31: "left foot", 32: "right foot",
}
TORSO = (11, 12, 23, 24)


def pixel_checks(rgb, np):
    height, width = rgb.shape[:2]
    if min(width, height) < 16:
        return {"blur": check("unknown", "Frame is too small to check sharpness."),
                "light": check("unknown", "Frame is too small to check lighting.")}
    sample = rgb[height // 6:5 * height // 6, width // 6:5 * width // 6].astype(np.float32)
    gray = sample[:, :, 0] * .299 + sample[:, :, 1] * .587 + sample[:, :, 2] * .114
    light = (check("red", "Turn toward more light.") if float(gray.mean()) < 48 else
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


def pose_checks(points, mirror_bounds=None):
    if not points:
        return {"body": check("red", "Step into the mirror so I can see your whole body."),
                "center": check("unknown", "Need visible shoulders and hips to check center."),
                "landmarks": check("unknown", "No reliable body landmarks in this frame.")}

    def visible(index):
        return inside_frame(points[index])

    if not all(visible(i) for i in REQUIRED):
        body = check("red", "Step back until I can see your head and both feet.")
    elif mirror_bounds is None:
        body = check("unknown", "Body landmarks are detected. Head and feet inside the mirror are unverified.")
    else:
        left, top, right, bottom = mirror_bounds
        margin_x, margin_y = .015 * (right - left), .015 * (bottom - top)
        clear = all(left + margin_x <= points[i][0] <= right - margin_x and
                    top + margin_y <= points[i][1] <= bottom - margin_y for i in REQUIRED)
        body = (check("unknown", "Landmarks clear the measured mirror edges. Shoe visibility is unverified.") if clear else
                check("red", "Step back so your head and feet clear the mirror edges."))
    if all(visible(i) for i in TORSO):
        x = sum(points[i][0] for i in TORSO) / len(TORSO)
        center = (check("green", "Your torso is near the center.") if .28 <= x <= .72 else
                  check("red", "Move toward the center of the mirror."))
    else:
        center = check("unknown", "Need visible shoulders and hips to check center.")
    missing = [name for i, name in PARTS.items() if not visible(i)]
    landmarks = (check("red", "Bring these into view: " + ", ".join(missing[:4]) + ".") if missing else
                 check("green", "Head, arms, torso, and leg landmarks are visible."))
    return {"body": body, "center": center, "landmarks": landmarks}


class PiSquatPose:
    def __init__(self, model_path, *, mirror_bounds=None):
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

    def close(self):
        self.detector.close()

    def __call__(self, encoded):
        with self.image.open(BytesIO(encoded)) as image:
            width, height = image.size
            if image.format != "JPEG" or not 0 < min(width, height) <= max(width, height) <= MAX_SIDE:
                raise ValueError("Expected an upright JPEG no larger than 640 pixels per side")
            rgb = self.np.asarray(image.convert("RGB"))
        quality = pixel_checks(rgb, self.np)
        result = self.detector.detect(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb))
        if len(result.pose_landmarks) != 1:
            return Observation(None, False, quality={**quality, **pose_checks(None)})
        points = [(p.x, p.y, p.z, p.visibility) for p in result.pose_landmarks[0]]
        quality.update(pose_checks(points, self.mirror_bounds))
        # Preserve legacy angle availability. Guided readiness separately requires measured coverage.
        framed = all(inside_frame(points[i]) for i in REQUIRED)
        if not framed:
            return Observation(None, False, quality=quality)
        geometry = self.features(points, width, height)
        if self.side is None:
            sides = [side for side in ("left", "right") if geometry[f"{side}_knee_degrees"] is not None]
            if sides:
                self.side = max(sides, key=lambda side: geometry[f"{side}_visibility"])
        return Observation(geometry.get(f"{self.side}_knee_degrees"), True, quality=quality)
