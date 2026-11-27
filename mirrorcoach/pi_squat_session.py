"""Live-development squat state from one fresh observation stream."""

from collections import deque
from dataclasses import dataclass
import math
from numbers import Real

from .vendor.rep_counter import HysteresisRepCounter

FRAME_GAP = .25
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


class PiSquatSession:
    def __init__(self):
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
        self._reset_motion()

    def _reset_motion(self):
        self.counter = HysteresisRepCounter(**COUNTER_SETTINGS)
        self.upright_since = None
        self.armed = False
        self.lowered = False

    def preview(self, generation):
        if generation == self.generation:
            return
        if generation in self.retired_generations:
            raise ValueError("An old preview cannot replace the current stream")
        if self.generation is not None:
            self.retired_generations.append(self.generation)
        self.generation = generation
        self.sequence = -1
        self.frame_time = self.arrival = None
        self.framed = False
        self.ready_frames = 0
        self.last_cue = None
        self._reset_motion()

    def ready(self, now):
        return self.ready_frames >= 3 and self.framed and self.arrival is not None and now - self.arrival <= FRAME_GAP

    def clear_workout(self):
        self.started = self.resting = False
        self.current = self.sets_completed = 0
        self.previous_sets.clear()
        self.ready_frames = 0
        self.last_cue = None
        self._reset_motion()

    def begin(self, now):
        if self.started or not self.ready(now):
            raise ValueError("Begin Squatting requires fresh framed observations and a ready Pi")
        self.started = True
        self._reset_motion()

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
        self._reset_motion()
        return self.event("rest", "Take about 30 seconds.") if suggest_rest else None

    def resume_set(self):
        self.resting = False
        self._reset_motion()

    def check_frame(self, generation, sequence, seconds):
        if (isinstance(seconds, bool) or not isinstance(seconds, Real) or not math.isfinite(seconds)
                or seconds < 0 or type(sequence) is not int or sequence < 0):
            raise ValueError("Invalid frame identity")
        if generation != self.generation or sequence <= self.sequence or (
            self.frame_time is not None and seconds <= self.frame_time
        ):
            raise ValueError("Frame is stale or belongs to an old stream")

    def receive(self, generation, sequence, seconds, now, observation):
        self.check_frame(generation, sequence, seconds)
        angle = observation.angle
        framed = observation.framed and not isinstance(angle, bool) and isinstance(angle, Real) and (
            math.isfinite(angle) and 0 <= angle <= 180
        )
        disconnected = self.frame_time is None or seconds - self.frame_time > FRAME_GAP or (
            self.arrival is not None and now - self.arrival > FRAME_GAP
        )
        self.sequence, self.frame_time, self.arrival = sequence, seconds, now
        if disconnected or not framed:
            self._reset_motion()
            self.ready_frames = 0
            self.last_cue = None
        self.framed = framed
        if not framed:
            return []
        self.ready_frames = min(3, self.ready_frames + 1)
        if not self.started:
            return []
        if observation.rest_confirmed and angle >= 175 and self.current and not self.resting and self.ready(now):
            return [self.finish_set(now)]
        if angle >= 175:
            self.armed = True
            if self.upright_since is None:
                self.upright_since = seconds
        else:
            self.upright_since = None
        if self.armed and angle <= 150:
            if self.resting:
                self.resting = False
            self.lowered = True
        _, completed = self.counter.update(angle, timestamp=seconds)
        events = []
        if completed and self.lowered:
            self.current += 1
            self.lowered = False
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
            "started": self.started,
            "resting": self.resting,
            "current_reps": self.current,
            "completed_sets": list(self.previous_sets),
            "sets_completed": self.sets_completed,
            "candidate_pause": ready and self.started and not self.resting and self.upright_since is not None
                               and self.frame_time - self.upright_since >= PAUSE_CANDIDATE,
            "events": list(events),
        }
