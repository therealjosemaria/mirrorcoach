"""Live torso reference comparison using the existing projected pose features."""

from itertools import product
import math
from statistics import mean

CONTEXT = "unloaded-bodyweight-nearside-bottom-v1"
CHAIN = {"left": (23, 25, 27, 29, 31), "right": (24, 26, 28, 30, 32)}
TORSO = (11, 12, 23, 24)
OFFER_INTERVAL_SECONDS = 1.0
LIVE_CHEST_CORRECTION = "As you squat, lift your chest and keep it facing forward."
REFERENCE_CHEST_CORRECTION = "Lift your chest a little."


def projected_features(points, size, facing, side, *, require_foot=True):
    """Calculate the frozen reference model's four features and torso angle."""
    if facing not in ("image_left", "image_right") or side not in CHAIN:
        raise ValueError("Visible side and facing are required")
    if points is None or len(points) != 33 or len(size) != 2 or min(size) <= 0:
        raise ValueError("Complete landmark array and image size required")
    # Feet establish facing, but heel/toe coordinates are not used by any of
    # the four frozen reference features or the torso inclination itself.
    required = set(CHAIN[side] if require_foot else CHAIN[side][:3]) | set(TORSO)
    for index in required:
        point = points[index]
        if (len(point) != 4 or not all(math.isfinite(value) for value in point)
                or point[3] < .8 or any(not 2 <= point[axis] * size[axis] <= size[axis] - 2
                                      for axis in (0, 1))):
            raise ValueError("Required landmark unavailable")
    def xy(index):
        return tuple(points[index][axis] * size[axis] for axis in (0, 1))
    hip, knee, ankle = [xy(index) for index in CHAIN[side][:3]]
    femur, shank = math.dist(hip, knee), math.dist(knee, ankle)
    if min(femur, shank) < 10:
        raise ValueError("Leg segment too small")
    a = tuple(hip[i] - knee[i] for i in (0, 1))
    b = tuple(ankle[i] - knee[i] for i in (0, 1))
    cosine = sum(x * y for x, y in zip(a, b)) / (femur * shank)
    internal = math.degrees(math.acos(max(-1., min(1., cosine))))
    shoulder = tuple(mean(xy(index)[axis] for index in (11, 12)) for axis in (0, 1))
    pelvis = tuple(mean(xy(index)[axis] for index in (23, 24)) for axis in (0, 1))
    if math.dist(shoulder, pelvis) < 10:
        raise ValueError("Torso segment too small")
    sign = -1 if facing == "image_left" else 1
    def angle(upper, lower):
        return math.degrees(math.atan2(sign * (upper[0] - lower[0]), lower[1] - upper[1]))
    torso = angle(shoulder, pelvis)
    sensitivity = max(abs(angle((shoulder[0] + a, shoulder[1] + b),
                                (pelvis[0] + c, pelvis[1] + d)) - torso)
                      for a, b, c, d in product((-1, 1), repeat=4))
    return {"features": [internal, (hip[1] - knee[1]) / (femur + shank),
                         -sign * (hip[0] - ankle[0]) / (femur + shank), femur / shank],
            "torso_degrees": torso, "sensitivity_degrees": sensitivity,
            "minimum_visibility": min(points[i][3] for i in required)}


def view_status(points, size):
    """Return True for side, False for a visible non-side view, None if unknown."""
    if not points or len(points) != 33:
        return None
    try:
        if (len(size) != 2 or min(size) <= 0 or any(
                len(points[i]) != 4 or points[i][3] < .8
                or not all(math.isfinite(v) for v in points[i])
                or any(not 2 <= points[i][axis] * size[axis] <= size[axis] - 2 for axis in (0, 1))
                for i in TORSO)):
            return None
        coords = [tuple(points[i][j] * size[j] for j in (0, 1)) for i in TORSO]
        shoulder = tuple(mean(point[j] for point in coords[:2]) for j in (0, 1))
        hip = tuple(mean(point[j] for point in coords[2:]) for j in (0, 1))
        length = math.dist(shoulder, hip)
        if length < 10:
            return None
        return (math.dist(coords[0], coords[1]) / length <= .27
                and math.dist(coords[2], coords[3]) / length <= .30)
    except (IndexError, TypeError, ValueError):
        return None


def side_view(points, size):
    """Apply the previously reviewed shoulder and hip projection screen."""
    return view_status(points, size) is True


class LiveTorsoCoach:
    """Return a reference-directed correction when current pose supports it."""

    def __init__(self, bank):
        self.bank = bank
        self.generation = None
        self.reset()

    def reset(self):
        self.selected = None
        self.selected_size = None
        self.previous = None
        self.last_timestamp = None
        self.last_view_time = None
        self.last_offer_time = None

    def reset_workout(self):
        """Start a new workout with fresh tracking and offer state."""
        self.reset()

    def observe(self, points, world, size, quality, timestamp, generation, rep, *, active=True):
        if generation != self.generation:
            self.reset()
            self.generation = generation
        empty = {"correction": None, "status": "unknown", "reason": "no comparable torso evidence"}
        if not active or not math.isfinite(timestamp) or type(rep) is not int or rep < 0:
            self.selected = None
            self.selected_size = None
            self.last_view_time = None
            self.previous = None
            return empty
        if self.last_timestamp is not None and (timestamp <= self.last_timestamp or timestamp - self.last_timestamp > .75):
            if timestamp <= self.last_timestamp:
                self.last_offer_time = None
            self.selected = None
            self.selected_size = None
            self.last_view_time = None
            self.previous = None
        self.last_timestamp = timestamp
        if self.last_view_time is not None and timestamp - self.last_view_time > .75:
            self.selected = None
            self.selected_size = None
            self.last_view_time = None
        if any(quality.get(k, {}).get("state") != "green" for k in ("light", "blur")):
            self.previous = None
            return empty
        view = view_status(points, size)
        if view is not True:
            if view is False:
                self.selected = None
                self.selected_size = None
                self.last_view_time = None
            self.previous = None
            return empty
        self.last_view_time = timestamp
        if self.selected is not None and tuple(size) != self.selected_size:
            self.selected = None
            self.selected_size = None
            self.last_view_time = None
            self.previous = None
            return empty
        candidates = {}
        for side, chain in CHAIN.items():
            heel, toe = points[chain[-2]][0], points[chain[-1]][0]
            if abs(toe - heel) < .005:
                continue
            facing = "image_right" if toe > heel else "image_left"
            try:
                measured = projected_features(points, size, facing, side)
            except (ValueError, TypeError):
                continue
            candidates[side] = (facing, measured)
        directions = {value[0] for value in candidates.values()}
        if self.selected is None and len(directions) == 1:
            standing = [side for side, value in candidates.items() if value[1]["features"][0] >= 175]
            if standing:
                side = max(standing, key=lambda name: candidates[name][1]["minimum_visibility"])
                self.selected = (side, candidates[side][0])
                self.selected_size = tuple(size)
        if not self.selected:
            self.previous = None
            return empty
        side, facing = self.selected
        # A visible conflicting foot orientation is evidence that the selected
        # view may have changed, so require a fresh standing selection.
        if directions and directions != {facing}:
            self.selected = None
            self.selected_size = None
            self.last_view_time = None
            self.previous = None
            return empty
        if side in candidates:
            measured = candidates[side][1]
        else:
            # Preserve facing only through a continuous compatible side view.
            # A visible reversed selected foot must not be treated as missing.
            heel, toe = (points[index] for index in CHAIN[side][-2:])
            try:
                visible_foot = all(len(p) == 4 and all(math.isfinite(v) for v in p)
                                   and p[3] >= .8 and all(2 <= p[axis] * size[axis] <= size[axis] - 2
                                                          for axis in (0, 1)) for p in (heel, toe))
                delta = toe[0] - heel[0]
                if visible_foot and (abs(delta) < .005 or ("image_right" if delta > 0 else "image_left") != facing):
                    self.selected = None
                    self.selected_size = None
                    self.last_view_time = None
                    self.previous = None
                    return empty
                measured = projected_features(points, size, facing, side, require_foot=False)
            except (ValueError, TypeError, IndexError):
                self.previous = None
                return empty
        if measured["features"][0] > 124:
            self.previous = None
            return empty
        try:
            result = self.bank.assess_bottom({**measured, "context": CONTEXT})
        except ValueError:
            self.previous = None
            return empty
        message = result.get("message") if result.get("outcome") == "adjustment" else None
        # Keep the fitted reference model's historical result unchanged while
        # giving the live coach a clearer instruction for this same direction.
        if message == REFERENCE_CHEST_CORRECTION:
            message = LIVE_CHEST_CORRECTION
        key = (rep, message)
        previous, self.previous = self.previous, (timestamp, key) if message else None
        stable = previous and previous[1] == key and 0 < timestamp - previous[0] <= .75
        eligible = self.last_offer_time is None or timestamp - self.last_offer_time >= OFFER_INTERVAL_SECONDS
        correction = message if stable and eligible else None
        if correction:
            self.last_offer_time = timestamp
        status = "warranted" if message and stable else "cleared" if result.get("outcome") == "affirmation" else "unknown"
        return {"correction": correction, "status": status, "reason": result["reason"],
                "torso_degrees": measured["torso_degrees"], "side": self.selected[0],
                "facing": self.selected[1]}
