"""Acquire up to two poses, then follow the selected region efficiently.

The crop uses only transient landmark coordinates and stores no image. A later
full-frame scan is used after tracking loss; it is not a person-ID guarantee.
"""
from types import SimpleNamespace


def focus_bounds(points):
    """Return a padded normalized box around the visible landmarks."""
    visible = [p for p in points if len(p) == 4 and p[3] is not None and p[3] >= .6
               and 0 <= p[0] <= 1 and 0 <= p[1] <= 1]
    if len(visible) < 8:
        return None
    left, right = min(p[0] for p in visible), max(p[0] for p in visible)
    top, bottom = min(p[1] for p in visible), max(p[1] for p in visible)
    width, height = max(right - left, .10), max(bottom - top, .20)
    return (max(0., left - .25 * width), max(0., top - .16 * height),
            min(1., right + .25 * width), min(1., bottom + .16 * height))


class FocusedPoseDetector:
    """Use a multi-pose detector for acquisition, then a single-person crop."""

    def __init__(self, multi, single, mediapipe, numpy):
        self.multi, self.single, self.mp, self.np = multi, single, mediapipe, numpy
        self.reset()

    def reset(self):
        self.bounds = None
        self.misses = 0
        self.focused = None
        self.last_multi_count = None
        self.last_was_multi = False

    def note_selection(self, points):
        if points:
            if self.last_was_multi:
                self.focused = self.last_multi_count > 1
            if self.focused:
                box = focus_bounds(points)
                if box:
                    self.bounds = box
            self.misses = 0
        else:
            self.misses += 1

    def detect(self, image):
        if self.focused is None or self.misses >= 2:
            self.misses = 0
            result = self.multi.detect(image)
            self.last_was_multi = True
            self.last_multi_count = len(result.pose_landmarks)
            return result
        self.last_was_multi = False
        if not self.focused:
            return self.single.detect(image)
        if self.bounds is None:
            self.reset()
            return self.detect(image)
        pixels = image.numpy_view()
        height, width = pixels.shape[:2]
        left, top, right, bottom = self.bounds
        x0, y0 = max(0, int(left * width)), max(0, int(top * height))
        x1, y1 = min(width, int(right * width + .5)), min(height, int(bottom * height + .5))
        if x1 - x0 < 32 or y1 - y0 < 32:
            self.reset()
            return self.detect(image)
        crop = self.np.ascontiguousarray(pixels[y0:y1, x0:x1])
        cropped_image = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=crop)
        result = self.single.detect(cropped_image)
        # Preserve index alignment with world coordinates while converting
        # image landmarks back to the original frame's coordinate system.
        poses = [[SimpleNamespace(x=(point.x * (x1 - x0) + x0) / width,
                                  y=(point.y * (y1 - y0) + y0) / height,
                                  z=point.z, visibility=point.visibility)
                  for point in pose] for pose in result.pose_landmarks]
        return SimpleNamespace(pose_landmarks=poses, pose_world_landmarks=result.pose_world_landmarks)

    def close(self):
        try:
            self.single.close()
        finally:
            self.multi.close()
