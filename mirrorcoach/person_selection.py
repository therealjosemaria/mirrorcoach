"""Experimental selection of a single person from detected 2-D poses.

Coverage is a proxy based on landmark confidence and frame bounds; it does not
prove that a body part is visible or identify the person who is exercising.
"""

from dataclasses import dataclass
import math


# Body landmarks rather than the many face landmarks in MediaPipe's 33 points.
COVERAGE = (0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32)


@dataclass(frozen=True)
class PersonChoice:
    index: int | None
    reason: str


def _point(points, index):
    try:
        x, y, _z, visibility = points[index]
        values = (x, y, visibility)
        if (not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values)
                or visibility < .6 or not 0.01 <= x <= .99 or not .01 <= y <= .99):
            return None
        return (x, y, visibility)
    except (TypeError, ValueError, IndexError):
        return None


def _candidate(points, index):
    if points is None or len(points) != 33:
        return None
    visible = [_point(points, i) for i in COVERAGE]
    visible = [p for p in visible if p is not None]
    hips = [_point(points, i) for i in (23, 24)]
    shoulders = [_point(points, i) for i in (11, 12)]
    # Either pair can anchor tracking during a temporary partial-body view.
    # An isolated limb or face cannot associate a person.
    hip = tuple(sum(p[a] for p in hips) / 2 for a in (0, 1)) if all(hips) else None
    shoulder = tuple(sum(p[a] for p in shoulders) / 2 for a in (0, 1)) if all(shoulders) else None
    if hip is None and shoulder is None:
        return None
    torso = math.dist(hip, shoulder) if hip is not None and shoulder is not None else None
    if torso is not None and torso < .025:
        return None
    # Extent is just a deterministic tie-breaker after coverage and confidence.
    extent = ((max(p[0] for p in visible) - min(p[0] for p in visible)) *
              (max(p[1] for p in visible) - min(p[1] for p in visible)))
    return {"index": index, "anchors": {"hip": hip, "shoulder": shoulder}, "torso": torso,
            "coverage": len(visible), "confidence": sum(p[2] for p in visible), "extent": extent}


class CoveragePersonSelector:
    """Choose maximum coverage once, then match the same pose conservatively.

    A failed or ambiguous match returns no selection and retains the lock. The
    owner must explicitly reset at a new workout/camera identity boundary. This
    is geometric association, not biometric or guaranteed person recognition.
    """

    def __init__(self):
        self.reset()

    def reset(self):
        self._anchors = None
        self._torso = None
        self._provisional = None
        self._provisional_count = 0

    @staticmethod
    def _best(candidates):
        return max(candidates, key=lambda c: (c["coverage"], c["confidence"], c["extent"], -c["index"]))

    @staticmethod
    def _matches(candidates, anchors, torso):
        matches = []
        for candidate in candidates:
            # Compare like-for-like anchors only. Preserve a prior scale
            # across a temporarily missing shoulder or hip pair.
            distances = [math.dist(candidate["anchors"][key], prior)
                         for key, prior in anchors.items()
                         if prior is not None and candidate["anchors"][key] is not None]
            if not distances:
                continue
            scale = torso or candidate["torso"] or .1
            ratio = candidate["torso"] / scale if candidate["torso"] is not None else 1.
            # If both anchors are visible, neither may jump to an
            # unrelated body even if the other happens to overlap.
            distance = max(distances)
            if .5 <= ratio <= 2.0 and distance <= max(.12, 1.1 * scale):
                matches.append((distance / max(scale, .025), candidate))
        matches.sort(key=lambda row: row[0])
        return matches

    def choose(self, poses):
        if poses is None:
            if self._anchors is None:
                self._provisional = None
                self._provisional_count = 0
            return PersonChoice(None, "no detections")
        candidates = [c for i, pose in enumerate(poses) if (c := _candidate(pose, i)) is not None]
        if not candidates:
            if self._anchors is None:
                self._provisional = None
                self._provisional_count = 0
            return PersonChoice(None, "no usable person")
        if self._anchors is None:
            best = self._best(candidates)
            matches = (self._matches(candidates, self._provisional["anchors"], self._provisional["torso"])
                       if self._provisional is not None else [])
            unique = matches and (len(matches) == 1 or matches[1][0] - matches[0][0] >= .15)
            matched = matches[0][1] if unique else None
            if matched is None or best["coverage"] > matched["coverage"] + 2:
                self._provisional = best
                self._provisional_count = 1
                return PersonChoice(None, "person selection settling")
            merged = matched.copy()
            merged["anchors"] = {key: matched["anchors"][key] or self._provisional["anchors"][key]
                                 for key in ("hip", "shoulder")}
            merged["torso"] = matched["torso"] or self._provisional["torso"]
            self._provisional = merged
            self._provisional_count += 1
            if self._provisional_count < 3:
                return PersonChoice(None, "person selection settling")
            selected = merged
            self._provisional = None
            self._provisional_count = 0
            reason = "best visible landmark coverage"
        else:
            matches = self._matches(candidates, self._anchors, self._torso)
            if not matches:
                return PersonChoice(None, "tracked person not matched")
            if len(matches) > 1 and matches[1][0] - matches[0][0] < .15:
                return PersonChoice(None, "person match ambiguous")
            selected = matches[0][1]
            reason = "matched prior person"
        if self._anchors is None:
            self._anchors = selected["anchors"].copy()
        else:
            for key, point in selected["anchors"].items():
                if point is not None:
                    self._anchors[key] = point
        if selected["torso"] is not None:
            self._torso = selected["torso"]
        return PersonChoice(selected["index"], reason)
