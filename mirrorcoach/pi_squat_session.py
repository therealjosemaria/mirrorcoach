"""Live-development squat state from one fresh observation stream."""

from collections import deque
from dataclasses import dataclass
import math
from numbers import Real

from .vendor.rep_counter import HysteresisRepCounter

FRAME_GAP = .25
READY_FRAMES = 3
UPRIGHT_ANGLE = 175.
REPLAY_MOTION_GAP = .45
# Live phone frames reach the Pi in batches, one request per network round
# trip, so the gap between batches includes that round trip. Journal samples
# from live sessions on 1-2 December (about one per request) were up to 0.59 s
# apart at the 90th percentile and 0.72-0.87 s at the 99th. Replaying recorded
# video at those intervals, a 0.45 s limit discarded measured descents.
PHONE_MOTION_GAP = .9
LENS_SWITCH_UPRIGHT_SECONDS = .5
REPLAY_POSE_GAP_LIMIT = 1.25
REPLAY_OBSERVED_HOLD_LIMIT = 1.75
REPLAY_PROFILE_ANKLE_GAP = .55
PAUSE_CANDIDATE = 2.5
MAX_SETS = 64
COUNTER_SETTINGS = dict(upper_threshold=175., lower_threshold=90., min_rep_duration=.6, max_rep_duration=30.)
CUES = {
    "widen_stance": ("correction", "Move your feet a little farther apart."),
    "stance_match": ("affirmation", "Good stance."),
}


@dataclass(frozen=True)
class Observation:
    angle: float | None
    framed: bool
    rest_confirmed: bool = False
    cue: str | None = None
    quality: dict | None = None
    confirm_upright: bool = False
    edge_only: bool = False
    replay_clear_landmarks_near_edge: bool = False
    full_body_landmarks_inside: bool = False
    upper_body_occluded: bool = False
    replay_pose_continuity: bool = False
    replay_two_feet_seen: bool = False
    replay_view_changed: bool = False
    confirmed_crop: bool = False
    replay_setup_pose: bool = False
    replay_profile_ankle: bool = False
    replay_ankle_jitter: bool = False
    replay_upper_leg: bool = False
    landmarks: tuple[tuple[float, float] | None, ...] | None = None
    missing_count_landmarks: tuple[str, ...] | None = None
    diagnostic_sample: dict | None = None
    coaching_input: tuple | None = None


class PiSquatSession:
    def __init__(self, *, phone_tracking=False, replay_tracking=False):
        self.phone_tracking = phone_tracking
        self.replay_tracking = replay_tracking
        self.active_frame_gap = (REPLAY_MOTION_GAP if replay_tracking else
                                 PHONE_MOTION_GAP if phone_tracking else FRAME_GAP)
        self.delivery_gaps = (None, None)
        self.generation = None
        self.retired_generations = deque(maxlen=64)
        self.sequence = -1
        self.frame_time = None
        self.arrival = None
        self.ready_frames = 0
        self.framed = False
        self.started = False
        self.resting = False
        self.current = 0
        self.previous_sets = deque(maxlen=MAX_SETS)
        self.sets_completed = 0
        self.last_cue = None
        self.cue_id = 0
        self.camera_upright_frames = None
        self.lens_switch_settling = False
        self.lens_upright_since = None
        self.tracking = dict(center_only_frames=0, bridged_gaps=0, lost_motion_gaps=0,
                             rejected_active_frames=0, upper_body_occluded_frames=0)
        self._diagnostic_events = deque(maxlen=128)
        self._diagnostic_dropped = 0
        self._diagnostic_enabled = False
        self._reset_motion()
        self._diagnostic_enabled = True

    def _diagnostic_record(self, item):
        if len(self._diagnostic_events) == self._diagnostic_events.maxlen:
            self._diagnostic_dropped += 1
        self._diagnostic_events.append(item)

    def take_motion_diagnostics(self):
        result = {"events": list(self._diagnostic_events), "dropped": self._diagnostic_dropped}
        self._diagnostic_events.clear()
        self._diagnostic_dropped = 0
        return result

    def _reset_motion(self, reason="unspecified", *, timing=None):
        if self._diagnostic_enabled:
            event = {"type": "motion_reset", "time_s": self.frame_time, "reason": reason}
            if timing is not None:
                event["timing"] = timing
            self._diagnostic_record(event)
        self.counter = HysteresisRepCounter(**COUNTER_SETTINGS)
        self.upright_since = None
        self.armed = False
        self.lowered = False
        self.pending_upright = False
        self.frontal_descent_at = None
        self.trusted_motion = None
        self.replay_pose_gap_started = None
        self.replay_profile_ankle_gap = False
        self.replay_upper_leg_gap_started = None
        self.setup_angles = deque(maxlen=READY_FRAMES)

    def preview(self, generation):
        if generation == self.generation:
            return
        if generation in self.retired_generations:
            raise ValueError("An old preview cannot replace the current stream")
        if self.generation is not None:
            self.retired_generations.append(self.generation)
        self.generation = generation
        self.sequence = -1
        self.suspend_camera()

    def suspend_camera(self):
        """Discard this camera's pose history and keep completed workout progress."""
        self.frame_time = self.arrival = None
        self.framed = False
        self.ready_frames = 0
        self.last_cue = None
        self.camera_upright_frames = 0 if self.phone_tracking and self.started else None
        self.lens_switch_settling = False
        self.lens_upright_since = None
        self._reset_motion("camera_suspended")

    def settle_after_lens_switch(self):
        if self.camera_reacquiring:
            self.lens_switch_settling = True
            self.lens_upright_since = None

    def ready(self, now):
        return self.ready_frames >= READY_FRAMES and self.framed and self.arrival is not None and now - self.arrival <= FRAME_GAP

    def clear_workout(self):
        self.started = self.resting = False
        self.current = self.sets_completed = 0
        self.previous_sets.clear()
        self.tracking = dict.fromkeys(self.tracking, 0)
        self.ready_frames = 0
        self.last_cue = None
        self.camera_upright_frames = None
        self.lens_switch_settling = False
        self.lens_upright_since = None
        self._reset_motion("workout_cleared")

    @property
    def camera_reacquiring(self):
        return self.camera_upright_frames is not None

    def begin(self, now, *, require_ready=True):
        ready = self.ready(now)
        if self.started or require_ready and not ready:
            raise ValueError("Begin Squatting requires fresh framed observations and a ready Pi")
        observed_stand = ((self.replay_tracking or self.phone_tracking and not require_ready) and ready
                          and len(self.setup_angles) == READY_FRAMES
                          and min(self.setup_angles) >= 174 and max(self.setup_angles) >= UPRIGHT_ANGLE)
        self.started = True
        self._reset_motion("workout_begun")
        if observed_stand:
            self.armed = True
            self.upright_since = self.frame_time
            self.trusted_motion = (self.frame_time,) if self.replay_tracking else (self.frame_time, self.arrival)

    def event(self, kind, text):
        self.cue_id += 1
        return {"id": self.cue_id, "kind": kind, "text": text}

    def finish_set(self, now, *, suggest_rest=True):
        if not self.started or self.resting or not self.current or not self.ready(now):
            raise ValueError("Finish Set requires a current, visible set with completed reps")
        self.previous_sets.append(self.current)
        self.sets_completed += 1
        self.current = 0
        self.resting = True
        self.last_cue = None
        self._reset_motion("set_finished")
        return self.event("rest", "Take about 30 seconds.") if suggest_rest else None

    def resume_set(self):
        self.resting = False
        self._reset_motion("set_resumed")

    def check_frame(self, generation, sequence, seconds):
        if (isinstance(seconds, bool) or not isinstance(seconds, Real) or not math.isfinite(seconds)
                or seconds < 0 or type(sequence) is not int or sequence < 0):
            raise ValueError("Invalid frame identity")
        if generation != self.generation or sequence <= self.sequence or (
            self.frame_time is not None and seconds <= self.frame_time
        ):
            raise ValueError("Frame is stale or belongs to an old stream")

    def receive(self, generation, sequence, seconds, now, observation):
        before = self._diagnostic_state(now)
        result = self._receive(generation, sequence, seconds, now, observation)
        after = self._diagnostic_state(now)
        changes = {key: value for key, value in after.items() if before[key] != value}
        if changes:
            self._diagnostic_record({"type": "state_change", "time_s": seconds, "changes": changes})
        return result

    def _diagnostic_state(self, now):
        return {"ready": self.ready(now), "framed": self.framed, "armed": self.armed,
                "lowered": self.lowered, "count": self.current}

    def _receive(self, generation, sequence, seconds, now, observation):
        self.check_frame(generation, sequence, seconds)
        angle = observation.angle
        framed = observation.framed and not isinstance(angle, bool) and isinstance(angle, Real) and (
            math.isfinite(angle) and 0 <= angle <= 180
        )
        limit = self.active_frame_gap if self.started else FRAME_GAP
        # A replay may wait for transport without advancing the source video.
        # Keep that wait out of motion continuity while retaining real arrival
        # time for readiness and enforcing the replay's transport lease.
        motion_time = (seconds,) if self.replay_tracking else (seconds, now)
        capture_gap = seconds - self.frame_time if self.frame_time is not None else None
        arrival_gap = now - self.arrival if self.arrival is not None else None
        self.delivery_gaps = (capture_gap, arrival_gap)
        gap = capture_gap if capture_gap is not None else math.inf
        if not self.replay_tracking and self.arrival is not None:
            gap = max(gap, now - self.arrival)
        disconnected = gap > limit
        fresh_motion = self.trusted_motion is not None and all(
            0 <= current - prior <= limit for current, prior in zip(motion_time, self.trusted_motion)
        )
        if self.started:
            if not framed:
                self.tracking["rejected_active_frames"] += 1
            elif fresh_motion and FRAME_GAP < gap <= limit:
                self.tracking["bridged_gaps"] += 1
            if disconnected and self.lowered:
                self.tracking["lost_motion_gaps"] += 1
        self.sequence, self.frame_time, self.arrival = sequence, seconds, now
        if observation.replay_view_changed:
            self._reset_motion("view_changed")
            self.ready_frames = 0
            fresh_motion = False
        # Keep a measured squat bottom through one brief, implausible thigh
        # estimate. Do not use that estimate to arm or complete a repetition.
        upper_leg = self.replay_tracking and observation.replay_upper_leg
        upper_gap = self.replay_upper_leg_gap_started
        if (upper_leg and not framed and observation.replay_pose_continuity
                and not observation.confirmed_crop and self.started and not self.resting
                and self.pending_upright and fresh_motion and not disconnected):
            last_good = self.trusted_motion[0] if upper_gap is None else upper_gap
            if seconds - last_good <= FRAME_GAP:
                self.replay_upper_leg_gap_started = last_good
                self.ready_frames = 0
                self.framed = False
                return []
        if upper_gap is not None:
            self.replay_upper_leg_gap_started = None
            if not (upper_leg and framed and seconds - upper_gap <= FRAME_GAP):
                self._reset_motion("upper_leg_gap")
                fresh_motion = False
        if (not upper_leg and not framed and observation.replay_pose_continuity and self.started and not self.resting
                and (self.pending_upright or self.armed and observation.replay_two_feet_seen)
                and fresh_motion and not disconnected):
            if self.replay_pose_gap_started is None:
                self.replay_pose_gap_started = self.trusted_motion
                self.replay_profile_ankle_gap = observation.replay_profile_ankle
            pose_limit = REPLAY_POSE_GAP_LIMIT if observation.replay_two_feet_seen else REPLAY_OBSERVED_HOLD_LIMIT
            if self.replay_profile_ankle_gap:
                pose_limit = REPLAY_PROFILE_ANKLE_GAP
            if all(current - previous <= pose_limit
                   for current, previous in zip(motion_time, self.replay_pose_gap_started)):
                self.trusted_motion = motion_time
                self.ready_frames = 0
                self.framed = False
                return []
        # A confirmed return on the same planted ankle can finish an already
        # measured rep. A missing frame can neither count nor qualify setup.
        recovered_upright = False
        if self.replay_profile_ankle_gap:
            if (not observation.replay_profile_ankle
                    or seconds - self.replay_pose_gap_started[0] > REPLAY_PROFILE_ANKLE_GAP):
                self._reset_motion("ankle_gap")
                fresh_motion = False
            else:
                recovered_upright = (framed and fresh_motion and not disconnected
                                     and self.pending_upright and angle >= UPRIGHT_ANGLE)
        self.replay_pose_gap_started = None
        self.replay_profile_ankle_gap = False
        retain = (observation.confirm_upright and fresh_motion and not disconnected
                  and (observation.edge_only or observation.replay_ankle_jitter and not self.lowered))
        if disconnected or not framed and not retain:
            timing = {"capture_gap_s": round(capture_gap, 3) if capture_gap is not None else None,
                      "arrival_gap_s": round(arrival_gap, 3) if arrival_gap is not None else None,
                      "limit_s": limit}
            self._reset_motion("frame_gap" if disconnected else "not_framed", timing=timing)
        if disconnected or not framed:
            self.ready_frames = 0
            self.last_cue = None
            if self.camera_reacquiring:
                self.camera_upright_frames = 0
                self.lens_upright_since = None
        self.framed = framed
        if not framed:
            return []
        if observation.confirm_upright and not fresh_motion:
            self._reset_motion("upright_not_fresh")
        self.trusted_motion = motion_time
        self.ready_frames = READY_FRAMES if recovered_upright else min(READY_FRAMES, self.ready_frames + 1)
        if not self.started:
            if observation.replay_setup_pose:
                self.setup_angles.append(angle)
            else:
                self.setup_angles.clear()
            return []
        if self.camera_reacquiring:
            if angle < UPRIGHT_ANGLE:
                self.camera_upright_frames = 0
                self.lens_upright_since = None
                return []
            self.camera_upright_frames += 1
            if self.lens_switch_settling:
                if self.lens_upright_since is None:
                    self.lens_upright_since = seconds
                if seconds - self.lens_upright_since < LENS_SWITCH_UPRIGHT_SECONDS:
                    return []
            if self.camera_upright_frames < READY_FRAMES:
                return []
            self.camera_upright_frames = None
            self.lens_switch_settling = False
            self.lens_upright_since = None
        if observation.rest_confirmed and angle >= UPRIGHT_ANGLE and self.current and not self.resting and self.ready(now):
            return [self.finish_set(now)]
        if angle >= UPRIGHT_ANGLE:
            self.armed = True
            if self.upright_since is None:
                self.upright_since = seconds
        else:
            self.upright_since = None
        if self.armed and angle <= 150:
            if self.resting:
                self.resting = False
            self.lowered = True
            if observation.confirm_upright and self.frontal_descent_at is None:
                self.frontal_descent_at = seconds
        _, completed = self.counter.update(angle, timestamp=seconds)
        events = []
        valid_completion = completed and self.lowered and (not self.phone_tracking or self.ready(now))
        if observation.confirm_upright:
            if self.frontal_descent_at is not None and self.counter.smoothed_angle <= self.counter._flex_zone_max:
                self.pending_upright = True
            valid_completion = False
            if self.frontal_descent_at is not None and angle >= UPRIGHT_ANGLE and self.ready(now):
                duration = seconds - self.frontal_descent_at
                valid_completion = self.pending_upright and self.counter.min_rep_duration <= duration <= self.counter.max_rep_duration
                self.frontal_descent_at = None
                self.pending_upright = False
        if valid_completion:
            self.current += 1
            self.lowered = False
            self.pending_upright = False
            events.append(self.event("count", str(self.current)))
        code = observation.cue
        if not self.resting and code in CUES and self.last_cue != code:
            events.append(self.event(*CUES[code]))
            self.last_cue = code
        return events

    def status(self, now, events=()):
        ready = self.ready(now)
        return {
            "generation": self.generation,
            "sequence": self.sequence,
            "ready": ready,
            "count_armed": self.started and self.armed and not self.camera_reacquiring,
            "camera_reacquiring": self.camera_reacquiring,
            "started": self.started,
            "resting": self.resting,
            "current_reps": self.current,
            "completed_sets": list(self.previous_sets),
            "sets_completed": self.sets_completed,
            "tracking": self.tracking.copy(),
            "candidate_pause": ready and self.started and not self.resting and self.upright_since is not None
                               and self.frame_time - self.upright_since >= PAUSE_CANDIDATE,
            # A measured bottom is waiting through a short tracking gap.
            "holding_rep": self.started and self.replay_pose_gap_started is not None,
            "events": list(events),
        }
