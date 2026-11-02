"""Curl-only adapter around the MIT-licensed upstream counter."""
from .pose import Pose, angle
from .vendor.rep_counter import HysteresisRepCounter


class CurlSession:
    def __init__(self, target=10, counts_only=False):
        if isinstance(target, bool) or not isinstance(target, int) or not 1 <= target <= 100:
            raise ValueError("target must be an integer between 1 and 100")
        self.target = target
        if not isinstance(counts_only, bool):
            raise ValueError("counts_only must be a boolean")
        self.counts_only = counts_only
        self.reps = 0
        self.counter = self._counter()
        self.last_timestamp = None
        self.person_id = None
        self.last_correction = -float("inf")
        self.fault_since = None
        self.done = False

    @staticmethod
    def _counter():
        # Conservative full-range zones; upstream's broad bands are narrowed
        # without rewriting its state machine. Not personalised thresholds.
        c = HysteresisRepCounter(150, 60, min_rep_duration=0.4, max_rep_duration=8)
        c._extend_zone_min = 150
        c._flex_zone_max = 60
        return c

    def _lose_tracking(self):
        # Preserve completed reps; never complete a cycle across occlusion,
        # person switches, or capture pauses.
        self.counter = self._counter()
        self.fault_since = None

    def process(self, pose: Pose) -> dict:
        t = pose.timestamp
        if self.last_timestamp is not None and t <= self.last_timestamp:
            raise ValueError("timestamps must strictly increase")
        if self.done:
            return self._result("complete")
        if (self.last_timestamp is not None and t-self.last_timestamp > 0.5) or (
            self.person_id is not None and self.person_id != pose.person_id
        ):
            self._lose_tracking()
        self.last_timestamp = t
        self.person_id = pose.person_id
        required = ("shoulder", "elbow", "wrist") if self.counts_only else pose.points
        confidence = min(pose.points[name].confidence for name in required)
        if confidence < 0.6:
            self._lose_tracking()
            return self._result("tracking_lost")
        p = pose.points
        try:
            elbow = angle(p["shoulder"], p["elbow"], p["wrist"])
            upper_arm = 0 if self.counts_only else angle(p["hip"], p["shoulder"], p["elbow"])
        except ValueError:
            self._lose_tracking()
            return self._result("tracking_lost")
        phase, completed = self.counter.update(elbow, visibility=confidence, timestamp=t)
        # Upstream phase names describe decreasing/increasing angle. For curls,
        # decreasing angle is lifting, increasing is lowering.
        phase_name = {"eccentric": "lifting", "concentric": "lowering"}.get(phase.value, phase.value)
        observations, cue = [], None
        if upper_arm > 25:
            if self.fault_since is None:
                self.fault_since = t
            if t-self.fault_since >= 0.3:
                observations.append({"type": "upper_arm_displacement", "confidence": confidence,
                                     "angle_degrees": round(upper_arm, 1)})
        else:
            self.fault_since = None
        correction = bool(observations) and t-self.last_correction >= 6
        if completed:
            self.reps += 1
            cue = f"{self.reps}."
            if self.reps >= self.target:
                self.done = True
                cue = f"{self.reps}. Set complete. Rest for ninety seconds."
            elif correction:
                cue += " Keep your upper arm close to your torso."
                self.last_correction = t
        elif correction:
            cue = "Keep your upper arm close to your torso."
            self.last_correction = t
        return self._result("complete" if self.done else "tracking", phase_name, cue, observations, elbow)

    def _result(self, status, phase="setup", cue=None, observations=None, elbow=None):
        return {"exercise": "dumbbell_curl", "status": status, "phase": phase,
                "reps": self.reps, "target": self.target, "cue": cue,
                "observations": observations or [], "elbow_degrees": elbow}
