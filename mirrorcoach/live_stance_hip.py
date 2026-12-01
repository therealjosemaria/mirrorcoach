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
CANDIDATE_INTERVAL = 1.0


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
        self.stance_clear_run = 0
        self.last_stance_offer = None
        self.last_hip_offer = None
        self.last_evidence = {"stance": "unknown", "hips": "unknown"}
        self.hip_leg = None
        self.hip_anchor = None
        self.hip_side = None
        self.hip_rep = None
        self.hip_done = False
        self.hip_lowest_knee = None

    def reset_workout(self):
        self.reset()

    def observe(self, timestamp, coaching_input, session):
        if self.last_time is not None and (timestamp <= self.last_time or timestamp - self.last_time > .8):
            self.reset()
        self.last_time = timestamp
        self.last_evidence = {"stance": "unknown", "hips": "unknown"}
        if not coaching_input or not getattr(session, "started", False):
            self.stance_run = self.stance_clear_run = 0
            return []
        points, world, size, quality = coaching_input
        if not points or not world or len(points) != 33 or len(world) != 33:
            self.stance_run = self.stance_clear_run = 0
            return []
        if any(quality.get(key, {}).get("state") != "green" for key in ("light", "blur")):
            self.stance_run = self.stance_clear_run = 0
            return []
        try:
            turn = hip_turn(world)
        except (TypeError, IndexError, ValueError):
            self.stance_run = self.stance_clear_run = 0
            return []
        if turn is None or not math.isfinite(turn):
            self.stance_run = self.stance_clear_run = 0
            return []
        output = []
        # A projected front stance remains an approximate single-reference
        # comparison, so require a face-on view and consecutive observations.
        if (turn <= .38 and not getattr(session, "lowered", False)
                and self.stance_reference is not None):
            try:
                current = measure(points, size, STANCE_RULES)
                # A visibly over-wide stance is outside the existing action
                # scope, but it is evidence that a prior "widen" cue no longer
                # applies. It is not an overall correctness judgement.
                if (current.get("observable") and self.stance_reference.get("observable")
                        and current["ratio"] > self.stance_reference["ratio"] * 1.1):
                    result = {"relationship": "wider"}
                else:
                    result = compare(self.stance_reference, current, .1)
            except (ValueError, TypeError, KeyError):
                result = {"relationship": "unobservable"}
            self.stance_run = self.stance_run + 1 if result["relationship"] == "narrower" else 0
            self.stance_clear_run = self.stance_clear_run + 1 if result["relationship"] in ("matches", "wider") else 0
            if self.stance_run >= 3:
                self.last_evidence["stance"] = "warranted"
                # Wait for the first completed squat in this workout; camera
                # tracking resets must not reset the workout's rep history.
                completed = getattr(session, "current", 0) + sum(getattr(session, "previous_sets", ()))
                if (completed >= 1 and (self.last_stance_offer is None
                        or timestamp - self.last_stance_offer >= CANDIDATE_INTERVAL - 1e-9)):
                    output.append({"component": "stance", "text": STANCE_LIVE_CUE})
                    self.last_stance_offer = timestamp
            elif self.stance_clear_run >= 3:
                self.last_evidence["stance"] = "cleared"
        else:
            self.stance_run = self.stance_clear_run = 0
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
        rep = getattr(session, "current", 0) + sum(getattr(session, "previous_sets", ()))
        if self.hip_rep != rep:
            self.hip_rep, self.hip_done, self.hip_anchor, self.hip_side = rep, False, None, None
            self.hip_lowest_knee = None
        if current["knee_internal_degrees"] >= 165:
            self.hip_anchor, self.hip_side = current, facing
            self.hip_lowest_knee = current["knee_internal_degrees"]
            return output
        if self.hip_done or self.hip_anchor is None or self.hip_side != facing:
            return output
        knee = current["knee_internal_degrees"]
        if self.hip_lowest_knee is not None and knee > self.hip_lowest_knee + 2:
            self.hip_done = True
            return output
        self.hip_lowest_knee = knee if self.hip_lowest_knee is None else min(self.hip_lowest_knee, knee)
        result = assess(self.hip_anchor, current, facing=facing, phase="initiation",
                        reference_id="hip-back-source-demonstrations", evidence_id="live-frame",
                        context_compatible=True)
        if result["relation"] != "unavailable":
            if result["correction"]:
                self.last_evidence["hips"] = "warranted"
                if self.last_hip_offer is None or timestamp - self.last_hip_offer >= CANDIDATE_INTERVAL - 1e-9:
                    output.append({"component": "hips", "text": result["correction"]})
                    self.last_hip_offer = timestamp
            else:
                self.last_evidence["hips"] = "cleared"
                self.hip_done = True
        return output
