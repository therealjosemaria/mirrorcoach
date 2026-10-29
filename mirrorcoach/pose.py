"""Explicit image geometry contract shared by replay and native capture."""
from dataclasses import dataclass
from math import acos, degrees, hypot, isfinite

JOINTS = ("shoulder", "elbow", "wrist", "hip")


@dataclass(frozen=True)
class Point:
    x: float
    y: float
    confidence: float


@dataclass(frozen=True)
class Pose:
    timestamp: float
    person_id: str
    points: dict[str, Point]

    @classmethod
    def parse(cls, data: dict):
        """Coordinates are isotropic image units (x*w, y*h), top-left origin.

        Only a single explicitly selected person's arm is accepted. Mirroring
        means reflecting x about image width; it never means guessing identity
        or swapping anatomical joint labels.
        """
        if not isinstance(data, dict):
            raise ValueError("frame must be an object")
        t = data.get("timestamp")
        if isinstance(t, bool) or not isinstance(t, (int, float)) or not isfinite(t) or t < 0:
            raise ValueError("timestamp must be finite monotonic seconds >= 0")
        person = data.get("person_id")
        if not isinstance(person, str) or not 1 <= len(person) <= 80:
            raise ValueError("person_id is required")
        raw = data.get("points")
        if not isinstance(raw, dict) or set(raw) != set(JOINTS):
            raise ValueError("points must contain shoulder, elbow, wrist, hip")
        points = {}
        for name, p in raw.items():
            if not isinstance(p, dict):
                raise ValueError("each joint must be an object")
            vals = [p.get(k) for k in ("x", "y", "confidence")]
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v) for v in vals):
                raise ValueError("joint values must be finite numbers")
            if not 0 <= vals[2] <= 1:
                raise ValueError("confidence must be between 0 and 1")
            if any(abs(v) > 1_000_000 for v in vals[:2]):
                raise ValueError("joint coordinates exceed image-space limits")
            points[name] = Point(*vals)
        return cls(float(t), person, points)


def angle(a: Point, b: Point, c: Point) -> float:
    u, v = (a.x-b.x, a.y-b.y), (c.x-b.x, c.y-b.y)
    scale = hypot(*u)*hypot(*v)
    if scale < 1e-8:
        raise ValueError("degenerate limb geometry")
    return degrees(acos(max(-1, min(1, (u[0]*v[0]+u[1]*v[1])/scale))))
