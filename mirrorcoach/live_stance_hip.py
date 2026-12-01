"""Live projected stance and hip-start observations for the squat coach."""

import math

from .direct_view_geometry import hip_turn
from .hip_response import assess
from .locked_hip_leg import LockedHipLeg
from .stance_reference import compare, measure

# UCLA trainer demonstration, selected reference at 17.217 seconds.
STANCE_REFERENCE = {"observable": True, "ratio": 0.9877949635824306}
STANCE_RULES = {"minimum_visibility": .6, "minimum_shoulder_span_pixels": 10,
                "minimum_ankle_span_pixels": 10}
HIP_RULES = {"minimum_visibility": .8, "image_margin_pixels": 2,
             "minimum_segment_pixels": 10}
FACING_MIN_PIXELS = 8
STANCE_LIVE_CUE = "Place your feet about shoulder-width apart."


class LiveStanceHip:
    """Assess each visible component independently on an ordered camera stream.

    The stance target is the previously selected UCLA reference; its
    cross-person and camera transfer are not established. Hip coaching is an
    observed initiation cue, not a verdict about the full repetition.
    """

    def __init__(self, stance_reference=STANCE_REFERENCE):
        self.stance_reference = stance_reference
        self.reset()

    def reset(self):
        self.last_time = None
        self.stance_run = 0
        self.stance_said = False
        self.hip_leg = None
        self.hip_anchor = None
        self.hip_side = None
        self.hip_rep = None
        self.hip_done = False

    def observe(self, timestamp, coaching_input, session):
        if self.last_time is not None and (timestamp <= self.last_time or timestamp - self.last_time > .8):
            self.reset()
        self.last_time = timestamp
        if not coaching_input or not getattr(session, "started", False):
            return []
        points, world, size, quality = coaching_input
        if not points or not world or len(points) != 33 or len(world) != 33:
            return []
        if any(quality.get(key, {}).get("state") != "green" for key in ("light", "blur")):
            return []
        try:
            turn = hip_turn(world)
        except (TypeError, IndexError, ValueError):
            return []
        if turn is None or not math.isfinite(turn):
            return []
        output = []
        # A projected front stance remains an approximate single-reference
        # comparison, so require a face-on view and consecutive observations.
        if (turn <= .38 and not getattr(session, "lowered", False)
                and not self.stance_said and self.stance_reference is not None):
            try:
                current = measure(points, size, STANCE_RULES)
                result = compare(self.stance_reference, current, .1)
            except (ValueError, TypeError, KeyError):
                result = {"relationship": "unobservable"}
            self.stance_run = self.stance_run + 1 if result["relationship"] == "narrower" else 0
            if self.stance_run >= 3:
                output.append({"component": "stance", "text": STANCE_LIVE_CUE})
                self.stance_said = True
        else:
            self.stance_run = 0
        # Lock one visible leg for a side-view bout. A view change cancels the
        # initiation evidence; an unchanged repetition cannot be re-advised.
        if turn < .70:
            self.hip_leg = self.hip_anchor = self.hip_side = None
            return output
        if self.hip_leg is None:
            try:
                self.hip_leg = LockedHipLeg(points, size, HIP_RULES)
            except ValueError:
                return output
        if tuple(size) != self.hip_leg._size:
            self.hip_leg = self.hip_anchor = self.hip_side = None
            return output
        try:
            current = self.hip_leg.measure(points, size)
        except ValueError:
            self.hip_leg = self.hip_anchor = self.hip_side = None
            return output
        side = self.hip_leg.side
        index = 0 if side == "left" else 1
        heel, toe = points[29 + index], points[31 + index]
        if not current["observable"] or min(heel[3], toe[3]) < .8:
            self.hip_anchor = None
            return output
        delta = (toe[0] - heel[0]) * size[0]
        if abs(delta) < FACING_MIN_PIXELS:
            self.hip_anchor = None
            return output
        facing = "image_right" if delta > 0 else "image_left"
        rep = getattr(session, "current", 0)
        if self.hip_rep != rep:
            self.hip_rep, self.hip_done, self.hip_anchor, self.hip_side = rep, False, None, None
        if current["knee_internal_degrees"] >= 165:
            self.hip_anchor, self.hip_side = current, facing
            return output
        if self.hip_done or self.hip_anchor is None or self.hip_side != facing:
            return output
        result = assess(self.hip_anchor, current, facing=facing, phase="initiation",
                        reference_id="hip-back-source-demonstrations", evidence_id="live-frame",
                        context_compatible=True)
        if result["relation"] != "unavailable":
            self.hip_done = True
            if result["correction"]:
                output.append({"component": "hips", "text": result["correction"]})
        return output
