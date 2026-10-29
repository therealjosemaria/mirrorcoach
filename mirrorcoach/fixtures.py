"""Generated kinematics, not recordings and not evidence of vision accuracy."""
from math import sin, cos, radians


def curls(reps=10, mirrored=False, swing=False):
    timestamp = 0.0
    angles = [170]*8 + list(range(170, 39, -5)) + [40]*8 + list(range(40, 171, 5)) + [170]*8
    for _ in range(reps):
        for a in angles:
            timestamp += 0.05
            s = {"x": 400.0, "y": 200.0, "confidence": 0.99}
            e = {"x": 460.0 if swing else 400.0, "y": 300.0, "confidence": 0.99}
            # Rotate the shoulder-to-elbow vector to create an exact elbow angle.
            ux, uy = s["x"]-e["x"], s["y"]-e["y"]
            w = {"x": e["x"]+ux*cos(radians(a))-uy*sin(radians(a)),
                 "y": e["y"]+ux*sin(radians(a))+uy*cos(radians(a)), "confidence": 0.99}
            points = {"shoulder": s, "elbow": e, "wrist": w,
                      "hip": {"x": 400.0, "y": 450.0, "confidence": 0.99}}
            if mirrored:
                points = {k: {**p, "x": 1000-p["x"]} for k, p in points.items()}
            yield {"timestamp": round(timestamp, 6), "person_id": "synthetic-wearer", "points": points}
