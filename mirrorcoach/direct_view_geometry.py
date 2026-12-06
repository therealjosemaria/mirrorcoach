"""Compute an independent frontal signal from MediaPipe world landmarks."""
from math import acos, atan2, degrees, dist, hypot, isfinite
from statistics import median

CHAINS = ((23, 25, 27), (24, 26, 28))
# Leaning toward a front camera shortens the projected shoulder-hip segment.
# In the 6 December 2026 live session, forward-lean squats reached 0.32-0.45
# of the standing length while the hips were 44-54% lowered; the previous 0.55
# limit discarded those reps. Below 0.30 the segment is treated as unreliable.
MIN_TORSO_RATIO = .30
MAX_TORSO_RATIO = 1.45
# After a measured bottom, keep the standing reference through brief tracking
# loss, such as a knee hidden behind the torso or a frame without a pose. The
# session's time limit decides whether the unfinished rep survives the gap.
BOTTOM_HOLD_MISSES = 24
# Finishing a measured squat by body shape rather than image position. In a
# 6 December 2026 live session, after one squat every landmark, including the
# planted ankles, sat about 5% of the image height lower than before it. Back
# at standing, the tracked hip and shoulder stayed 0.11-0.26 of the
# shoulder-to-knee span below the standing reference, so the rep never
# finished. The thigh vector was 0.07-0.09 of the span from its standing
# vector and the torso 0.76-0.81 of its standing length; in the squat's two
# deepest logged frames they were 0.21-0.24 and 0.47-0.49.
STANDING_THIGH_CHANGE = .10
STANDING_TORSO_RATIO = .75
# Whether a shoulder-hip-knee reference and the current frame face the camera
# or show a side view: the projected shoulder width as a fraction of the
# reference's shoulder-to-knee height. In recorded squat videos replayed on
# the Pi in December 2026 it was 0.35-0.39 facing the camera and at most 0.15
# for 90% of side-view frames.
FRONT_FACING = .25
SIDE_FACING = .18
# After a turn between those views, the 2D landmarks of a standing person
# shift against the earlier reference. In the same replays, side-view standing
# placed the tracked shoulder 0.12-0.17 and the hip up to 0.14 of the
# shoulder-to-knee height above a front-view reference while frame review
# showed the person standing, and the session could not arm for the first
# side-view squat. After such a turn a reference that is counting and has
# measured standing accepts a hip or shoulder raised by up to
# TURNED_STANDING_RAISE as standing. A lowered hip or shoulder keeps the
# original limits, and without a turn both directions keep them.
TURNED_STANDING_RAISE = .25


def facing_view(width):
    """'front', 'side' or None (in between, or unmeasured) for a relative shoulder width."""
    if width is None:
        return None
    return "front" if width >= FRONT_FACING else "side" if width <= SIDE_FACING else None


def hip_turn(world):
    """Side-on evidence independent of knees and ankles."""
    x, z = (world[23][j] - world[24][j] for j in (0, 2))
    length = hypot(x, z)
    return abs(z) / length if length >= .035 and isfinite(length) else None


def frontal_evidence(points, world, *, shoulders_optional=False):
    required = {23, 24, 25, 26, 27, 28}
    if not shoulders_optional:
        required.update((11, 12))
    if len(world) != 33 or len(points) != 33:
        return None
    for i in required:
        if points[i][3] < .6 or not all(isfinite(v) for v in world[i]):
            return None
    angles = []
    for hip, knee, ankle in CHAINS:
        a, b = [tuple(world[j][i] - world[knee][i] for i in range(3)) for j in (hip, ankle)]
        denominator = dist(a, (0., 0., 0.)) * dist(b, (0., 0., 0.))
        if denominator < 1e-6:
            return None
        cosine = sum(x * y for x, y in zip(a, b)) / denominator
        angles.append(degrees(acos(max(-1., min(1., cosine)))))
    orientation = []
    torso_axes = [(23, 24)]
    if not shoulders_optional:
        torso_axes.append((11, 12))
    for left, right in torso_axes:
        x, z = (world[left][j] - world[right][j] for j in (0, 2))
        length = hypot(x, z)
        if length < .035:
            return None
        orientation.append(abs(z) / length)
    return {"angles": angles, "turn": max(orientation), "agreement": abs(angles[0] - angles[1])}


class DirectViewProfile:
    """Lock the measurement view during setup, and reset on a new capture."""

    def __init__(self):
        self.mode = None
        self.anchor = None
        self.upright = []

    def angle(self, projected, signals):
        if self.mode == "projected":
            return projected
        if not signals:
            if self.mode is None:
                self.upright.clear()
            return None
        angle = sum(signals["angles"]) / 2
        if self.mode == "frontal":
            if signals["turn"] <= .38 and signals["agreement"] <= 24:
                return min(180., max(0., 180 + angle - self.anchor))
            return None
        if signals["turn"] >= .50:
            self.mode = "projected"
            return projected
        if (projected is None or projected < 175 or signals["turn"] > .25 or
                signals["agreement"] > 12 or not 150 <= angle <= 180):
            self.upright.clear()
            return None
        self.upright.append(angle)
        self.upright = self.upright[-6:]
        if len(self.upright) < 6 or max(self.upright) - min(self.upright) > 4:
            return None
        self.anchor, self.mode = median(self.upright), "frontal"
        return min(180., 180 + angle - self.anchor)


class PartialSquatProfile:
    """Track a visible shoulder, hip and knee from a short standing reference."""

    def __init__(self, *, require_thigh_return=False, hold_after_bottom=False, recover_setup_anchor=False):
        self.require_thigh_return = require_thigh_return
        self.hold_after_bottom = hold_after_bottom
        self.recover_setup_anchor = recover_setup_anchor
        self.side = None
        self.standing = []
        self.standing_widths = []
        self.anchor = None
        # 'front' or 'side' when the reference was set, or None if unknown.
        self.facing = None
        # A reference is confirmed once it measures standing (returns 180).
        self.anchor_confirmed = False
        self.setup_adjustments = []
        self.upright_frames = 0
        self.missing = 0
        self.bottom_seen = False

    def miss(self):
        self.standing.clear()
        self.standing_widths.clear()
        self.setup_adjustments.clear()
        self.upright_frames = 0
        self.missing += 1
        if self.missing >= (BOTTOM_HOLD_MISSES if self.hold_after_bottom and self.bottom_seen else 3):
            self.side = self.anchor = None
            self.missing = 0
            self.bottom_seen = False
            self.anchor_confirmed = False

    def adjust_unconfirmed_anchor(self, points, span):
        """Move a tentative reference to a steady standing posture during setup.

        Before a reference has ever measured standing, the person may step
        back or the phone may shift after its first three frames. Such a
        stale reference matches a 6 December 2026 live session in which a
        valid cropped view stayed unarmed for about 18 seconds. Only the same
        standing shape is accepted: the thigh-to-torso length ratio within 10%
        and both segment tilts within 8 degrees of the tentative reference,
        steady for three frames. A held half squat changes that shape, and a
        measured bottom never moves the reference.
        """
        shoulder, hip, knee = points
        upper, pelvis, lower = self.anchor

        def tilt(a, b):
            return degrees(atan2(b[0] - a[0], b[1] - a[1]))

        torso, thigh = dist(shoulder, hip), dist(hip, knee)
        standing_ratio = dist(pelvis, lower) / dist(upper, pelvis)
        if (hip[1] <= shoulder[1] or knee[1] <= hip[1] or torso <= 0
                or not .90 <= (thigh / torso) / standing_ratio <= 1.10
                or abs(tilt(shoulder, hip) - tilt(upper, pelvis)) > 8
                or abs(tilt(hip, knee) - tilt(pelvis, lower)) > 8):
            self.setup_adjustments.clear()
            return False
        self.setup_adjustments = (self.setup_adjustments + [points])[-3:]
        if len(self.setup_adjustments) < 3:
            return False
        adjusted = tuple(tuple(map(median, zip(*part))) for part in zip(*self.setup_adjustments))
        if any(max(dist(p, reference) for p in group) > .07 * span
               for group, reference in zip(zip(*self.setup_adjustments), adjusted)):
            return False
        self.anchor = adjusted
        self.setup_adjustments.clear()
        self.upright_frames = 1
        return True

    @property
    def holding_bottom(self):
        """A measured bottom is waiting for its return on the same reference."""
        return self.hold_after_bottom and self.bottom_seen and self.anchor is not None

    def observe(self, side, points, shoulder_width=None, follow_turns=False):
        """Count signal for one shoulder-hip-knee chain.

        shoulder_width is the projected distance between both shoulders in
        the chain's units, when both are in the image; it shows whether the
        person faces the camera or stands side-on. follow_turns applies the
        turned-view standing limits; callers set it only for a reference that
        is counting, so setup observations keep the original limits.
        """
        shoulder, hip, knee = points
        if self.anchor is None:
            if self.side != side:
                self.standing.clear()
                self.standing_widths.clear()
                self.side = side
            thigh = knee[1] - hip[1]
            torso = hip[1] - shoulder[1]
            if (torso < .06 or not max(.055, .45 * torso) <= thigh <= 1.8 * torso
                    or abs(knee[0] - hip[0]) > .60 * thigh):
                self.standing.clear()
                self.standing_widths.clear()
                return None
            self.standing.append(points)
            self.standing_widths.append(shoulder_width)
            if len(self.standing) > 3:
                self.standing.pop(0)
                self.standing_widths.pop(0)
            if len(self.standing) < 3:
                return None
            candidate = tuple(tuple(map(median, zip(*part))) for part in zip(*self.standing))
            span = candidate[2][1] - candidate[0][1]
            if any(max(dist(p, reference) for p in part) > .07 * span
                   for part, reference in zip(zip(*self.standing), candidate)):
                return None
            self.anchor = candidate
            self.anchor_confirmed = False
            widths = [width for width in self.standing_widths if width is not None]
            self.facing = facing_view(median(widths) / span) if len(widths) == 3 else None
            self.standing.clear()
            self.standing_widths.clear()
            self.setup_adjustments.clear()
            self.upright_frames = 1
            self.missing = 0
            return 174.

        upper, pelvis, lower = self.anchor
        span = lower[1] - upper[1]
        standing_torso = dist(upper, pelvis)
        if (abs(hip[0] - pelvis[0]) > .70 * span
                or not MIN_TORSO_RATIO * standing_torso <= dist(shoulder, hip) <= MAX_TORSO_RATIO * standing_torso):
            self.miss()
            return None
        self.missing = 0
        hip_drop = (hip[1] - pelvis[1]) / span
        shoulder_drop = (shoulder[1] - upper[1]) / span
        thigh_compression = ((lower[1] - pelvis[1]) - (knee[1] - hip[1])) / span
        current_thigh = (knee[0] - hip[0], knee[1] - hip[1])
        standing_thigh = (lower[0] - pelvis[0], lower[1] - pelvis[1])
        thigh_change = dist(current_thigh, standing_thigh) / span
        view = facing_view(None if shoulder_width is None else shoulder_width / span)
        turned = (follow_turns and self.anchor_confirmed and None not in (self.facing, view)
                  and view != self.facing)
        hip_raise, shoulder_raise = (TURNED_STANDING_RAISE,) * 2 if turned else (.09, .12)
        upright = (-hip_raise <= hip_drop <= .09 and -shoulder_raise <= shoulder_drop <= .12
                   and abs(thigh_compression) <= .09)
        if upright and self.require_thigh_return and not turned:
            # The hip can return to its starting height before the thigh is
            # back under it. Match the standing thigh's direction as well.
            # After a turn the thigh direction measured in the other view no
            # longer applies; the hip, shoulder and thigh-length limits do.
            upright = thigh_change <= .07
        if not upright and self.bottom_seen:
            # Finishing a measured squat: the thigh is back under the hip near
            # its standing length and the torso near its standing length.
            # These hold when a tilting phone, or a person settling closer,
            # moves every landmark together. Before a measured bottom the
            # absolute reference still decides, so a stale reference cannot
            # pass for standing.
            limit = .07 if self.require_thigh_return else STANDING_THIGH_CHANGE
            upright = (thigh_change <= limit and abs(thigh_compression) <= .09
                       and dist(shoulder, hip) >= STANDING_TORSO_RATIO * standing_torso)
        if upright:
            self.setup_adjustments.clear()
        elif (self.recover_setup_anchor and not self.anchor_confirmed and not self.bottom_seen
              and self.adjust_unconfirmed_anchor(points, span)):
            self.facing = view
            return 174.
        self.upright_frames = min(2, self.upright_frames + 1) if upright else 0
        if self.upright_frames == 2:
            self.anchor_confirmed = True
            self.bottom_seen = False
            return 180.
        # Both the torso lowering and the hip–knee separation corroborate a
        # 20% hip drop. A pure camera pan or a head bob cannot supply depth.
        if hip_drop >= .20 and shoulder_drop >= .10 and thigh_compression >= .08:
            self.bottom_seen = True
            return 75.
        return 174. if upright else 145.


class ReplayViewProfile:
    """Calibrate a stable frontal or oblique replay from observed standing geometry."""

    def __init__(self):
        self.mode = None
        self.standing = []
        self.side_frames = 0
        self.side_standing = []
        self.oblique_standing = []
        self.oblique_upright = 0
        self.upper_leg_standing = []
        self.upper_leg_upright = 0

    @staticmethod
    def upper_leg_measurement(points, side, aspect):
        shoulder, hip, knee = (points[index + side] for index in (11, 23, 25))
        dx, dy = (knee[0] - hip[0]) * aspect, knee[1] - hip[1]
        ux, uy = (hip[0] - shoulder[0]) * aspect, hip[1] - shoulder[1]
        tilt = degrees(atan2(abs(dx), dy))
        flexion = degrees(atan2(abs(ux * dy - uy * dx), ux * dx + uy * dy))
        return hip[1], tilt, hypot(dx, dy), flexion

    def calibrate_upper_leg(self, side, measurement):
        hip, tilt, length, flexion = measurement
        if tilt > 18 or flexion > 30 or length < .12:
            self.upper_leg_standing.clear()
            return
        if self.upper_leg_standing and self.upper_leg_standing[-1][0] != side:
            self.upper_leg_standing.clear()
        self.upper_leg_standing = (self.upper_leg_standing + [(side, hip, tilt, length, flexion)])[-4:]
        _, hips, tilts, lengths, flexions = zip(*self.upper_leg_standing)
        scale = median(lengths)
        if (len(hips) == 4 and max(hips) - min(hips) <= .12 * scale
                and max(tilts) - min(tilts) <= 10 and max(lengths) - min(lengths) <= .15 * scale):
            self.mode = "upper-leg"
            self.upper_leg_side = side
            self.upper_leg_anchor = median(hips), median(tilts), scale, median(flexions)
            self.upper_leg_standing.clear()

    def upper_leg_signal(self, measurement):
        hip, tilt, length, flexion = measurement
        height, standing_tilt, scale, standing_flexion = self.upper_leg_anchor
        if not .45 * scale <= length <= 1.40 * scale:
            self.upper_leg_upright = 0
            return None
        drop = (hip - height) / scale
        upright = (abs(drop) <= .15 and abs(tilt - standing_tilt) <= 10
                   and abs(flexion - standing_flexion) <= 18)
        self.upper_leg_upright = min(2, self.upper_leg_upright + 1) if upright else 0
        if self.upper_leg_upright == 2:
            return 180.
        # Encode depth for the existing counter. Relative torso/thigh flexion
        # prevents movement of the whole image from supplying the bend.
        if drop >= .55 and tilt - standing_tilt >= 45 and flexion - standing_flexion >= 35:
            return 80.
        return 174. if upright else 145.

    def calibrate_oblique(self, turn, knees, points):
        if self.mode is not None:
            return
        spans = tuple(self.leg_span(points, side) for side in (0, 1))
        if turn is None or not .28 <= turn <= .65 or None in knees or min(knees) < 168 or min(spans) < .15:
            self.oblique_standing.clear()
            return
        feet = tuple(points[i][:2] for i in (27, 28))
        self.oblique_standing = (self.oblique_standing + [(knees, spans, feet)])[-3:]
        angles, heights, ankles = zip(*self.oblique_standing)
        if (len(angles) == 3 and all(max(v) - min(v) <= 7 for v in zip(*angles))
                and all(max(v) - min(v) <= .025 for v in zip(*heights))
                and all(dist(earlier, later) <= .025 for earlier, later in zip(ankles[0], ankles[-1]))):
            self.oblique_knees = tuple(map(median, zip(*angles)))
            self.oblique_spans = tuple(map(median, zip(*heights)))
            self.oblique_feet = ankles[1]
            self.mode = "oblique"

    def oblique_feet_planted(self, points):
        return all(dist(points[27 + side][:2], self.oblique_feet[side]) <= .10 * self.oblique_spans[side]
                   for side in (0, 1))

    def oblique_angle(self, knees, points):
        if None in knees:
            return None
        spans = tuple(self.leg_span(points, side) / self.oblique_spans[side] for side in (0, 1))
        bends = tuple(reference - angle for reference, angle in zip(self.oblique_knees, knees))
        near_standing = min(spans) >= .94 and max(bends) <= 5
        self.oblique_upright = min(2, self.oblique_upright + 1) if near_standing else 0
        if near_standing:
            return 180. if self.oblique_upright == 2 else 174.
        signal = 180 - 1.3 * max(bends)
        if max(spans) > .79 or min(bends) < 25:
            signal = max(125., signal)
        return min(174., max(0., signal))

    def follow_turn(self, turn, candidates, points, signals):
        if self.mode in {"projected", "side"}:
            if turn is not None and turn <= .40 and signals is not None and candidates:
                self.calibrate_front(max(candidates.values()), signals, points)
            else:
                self.standing.clear()
            return

        if self.mode != "frontal" or turn is None or turn < .70:
            self.side_standing.clear()
            return
        self.calibrate_side(candidates, points)

    def calibrate_side(self, candidates, points):
        """Lock one stable standing leg for a measured profile view."""
        side = next((side for side in candidates if candidates[side] >= 160), None)
        if side is None:
            self.side_standing.clear()
            return
        if self.side_standing and self.side_standing[-1][0] != side:
            self.side_standing.clear()
        span = self.leg_span(points, side)
        foot = points[27 + side][:2]
        self.side_standing = (self.side_standing + [(side, candidates[side], span, foot)])[-4:]
        _, angles, spans, feet = zip(*self.side_standing)
        if (len(spans) == 4 and min(spans) >= .13 and max(spans) - min(spans) <= .025
                and max(angles) - min(angles) <= 9 and max(dist(f, feet[0]) for f in feet) <= .025):
            self.mode = "side"
            self.side = side
            self.side_span = median(spans)
            self.side_anchor = median(angles)
            self.side_ankle = tuple(map(median, zip(*feet)))
            self.side_standing.clear()

    def side_angle(self, turn, candidates, points):
        if turn is None or turn < .55 or self.side not in candidates:
            return None
        span = self.leg_span(points, self.side) / self.side_span
        return self.count_signal(candidates[self.side] - self.side_anchor, span)

    def side_ankle_planted(self, points):
        return dist(points[27 + self.side][:2], self.side_ankle) <= .08 * self.side_span

    def side_ankle_aligned(self, points):
        return abs(points[27 + self.side][0] - self.side_ankle[0]) <= .08 * self.side_span

    @staticmethod
    def count_signal(change_from_standing, span):
        angle = 180 + 1.5 * change_from_standing
        # Calibrated count signal. Bottom needs both knee bend and lower hips.
        if span > .79:
            angle = max(95., angle)
        return min(180. if span >= .91 else 174., max(0., angle))

    def angle(self, projected, signals, points):
        if self.mode == "projected":
            return projected
        if signals is None:
            self.standing.clear()
            self.side_frames = 0
            return None
        turn, agreement = signals["turn"], signals["agreement"]
        angle = sum(signals["angles"]) / 2
        hip_to_ankle = self.leg_span(points, 0), self.leg_span(points, 1)
        span = sum(hip_to_ankle) / 2
        if self.mode is None:
            self.side_frames = self.side_frames + 1 if turn >= .55 and projected is not None else 0
            if self.side_frames >= 4:
                self.mode = "projected"
                return projected
            if not self.calibrate_front(projected, signals, points):
                return None

        if turn >= .60 or agreement > 30:
            return None
        return self.count_signal(angle - self.anchor, span / self.span)

    def calibrate_front(self, projected, signals, points):
        angle = sum(signals["angles"]) / 2
        span = (self.leg_span(points, 0) + self.leg_span(points, 1)) / 2
        if (signals["turn"] >= .55 or signals["agreement"] > 12 or angle < 150 or span < .13
                or projected is None or projected < 165):
            self.standing.clear()
            return False
        feet = [points[index][:2] for index in (27, 28)]
        self.standing = (self.standing + [(angle, span, *feet)])[-6:]
        angles, spans, left, right = zip(*self.standing)
        if len(spans) < 6 or max(angles) - min(angles) > 6 or max(spans) - min(spans) > .025:
            return False
        self.anchor = median(angles)
        self.span = median(spans)
        self.anchors = [tuple(map(median, zip(*foot))) for foot in (left, right)]
        self.mode = "frontal"
        self.standing.clear()
        return True

    @staticmethod
    def leg_span(points, side):
        return points[27 + side][1] - points[23 + side][1]

    def supports_bottom(self, points, side, angle):
        return (self.mode == "frontal" and angle is not None and angle <= 115
                and .0 < self.leg_span(points, side) <= .75 * self.span
                and self.foot_still_planted(points, side))

    def foot_still_planted(self, points, side):
        return dist(points[27 + side][:2], self.anchors[side]) <= .08 * self.span
