"""Deterministic readiness, workout consent and planned-set state."""

import math
import re
from uuid import uuid4

from .pi_squat_intent import validate_intent
from .pi_squat_session import FRAME_GAP

CHECKS = {
    "video": "Fresh video",
    "body": "Full body in frame",
    "center": "Centered in frame",
    "landmarks": "Body landmarks",
    "blur": "Image sharpness",
    "light": "Lighting and glare",
    "audio": "Glasses audio output",
    "microphone": "Microphone availability",
}
FRAME_CHECKS = ("body", "center", "landmarks", "blur", "light")
FRAMING_CHECKS = {"body", "center", "landmarks"}
YES = {"yes", "yes please", "yes i'm ready", "yes i am ready", "i agree", "start workout", "begin squatting",
       "that sounds good. let's do it"}
NO = {"no", "no thanks", "no thank you", "do not start", "stop", "cancel"}
READY = {"ready", "i am ready", "i'm ready", "start next set", "yes ready to continue"}
STOP = {"stop", "stop workout", "stop the workout", "end workout", "end the workout"}
PLAN_PREFIX = re.compile(r"^(?:no make it |actually let's do |make it |let's do |do )")
PLAN = re.compile(r"(\d{1,2})\s*(?:sets?\s+of\s+|[x×]\s*)(\d{1,2})(?:\s*reps?)?")
SETS_ONLY = re.compile(r"(\d{1,2})\s*sets?")
SMALL_NUMBERS = dict(zip(
    "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(),
    map(str, range(1, 21)),
))


def check(state, reason):
    return {"state": state, "reason": reason}


def framing_cue_current(event, state):
    requirement = event.get("framing")
    if requirement is None:
        return True
    if not state:
        return False
    condition, revision = requirement["condition"], requirement["revision"]
    if condition == "recovery":
        return state["ready"] and state["revision"] == revision
    if condition == "video":
        return state["has_video"] and not state["fresh"] and state["sequence"] == revision
    return state["fresh"] and state["red_checks"].get(condition) == revision


def normalize(text):
    text = " ".join(text.casefold().replace("’", "'").replace(",", " ").split()).strip(" .?!")
    text = re.sub(r"\btwenty[ -](one|two|three|four|five|six|seven|eight|nine)\b",
                  lambda m: str(20 + int(SMALL_NUMBERS[m[1]])), text)
    text = re.sub(r"\bthirty\b", "30", text)
    return " ".join(SMALL_NUMBERS.get(word, word) for word in text.split())


def witnessed_target(text, current_reps):
    """Check that the requested numbers and their roles actually occur in the reply."""
    request = PLAN_PREFIX.sub("", text)
    if re.search(r'\b(?:or|not|maybe|said|says|quote|quoted|instead of)\b|["“”]', request):
        return None
    pair = PLAN.fullmatch(request)
    if pair:
        return tuple(map(int, pair.groups()))
    sets = re.findall(r"\b(\d{1,2})\s+(?:sets?|rounds?)\b", request)
    reps = re.findall(r"\b(\d{1,2})\s+(?:reps?|repetitions?|squats?\s+each|each)\b", request)
    numbers = re.findall(r"\b\d+\b", request)
    if len(sets) == 1 and len(reps) <= 1 and len(numbers) == 1 + len(reps):
        return int(sets[0]), int(reps[0]) if reps else current_reps
    return None


class ReadinessChecks:
    def __init__(self):
        self.rows = {name: check("unknown", f"{label} has not been checked.") for name, label in CHECKS.items()}
        self.latest = {}
        self.streaks = {}
        self.problem = None
        self.warned_at = -math.inf
        self.once_per_set = False
        self.spoken_framing = set()
        self.framing_revision = 0
        self.check_revisions = dict.fromkeys(FRAME_CHECKS, 0)
        self.cropped_frames = 0
        self.crop_revision = self.warned_crop_revision = None

    def reset_camera(self):
        for name in ("video", *FRAME_CHECKS):
            self.rows[name] = check("unknown", f"{CHECKS[name]} awaits a fresh frame.")
            self.latest.pop(name, None)
            self.streaks.pop(name, None)
        self.problem = None
        self.spoken_framing.clear()
        self.framing_revision += 1
        self.check_revisions = dict.fromkeys(FRAME_CHECKS, self.framing_revision)
        self.cropped_frames = 0

    def update_phone(self, facts):
        for name in ("audio", "microphone"):
            if name in facts:
                self.rows[name] = facts[name]

    def update_frame(self, measurements, *, confirmed_crop=False):
        if confirmed_crop:
            if self.cropped_frames == 0:
                self.framing_revision += 1
                self.crop_revision = self.framing_revision
            self.cropped_frames += 1
        else:
            self.cropped_frames = 0
        problems = []
        for name in FRAME_CHECKS:
            measured = measurements.get(name, check("unknown", f"{CHECKS[name]} is unavailable."))
            state = measured["state"]
            if state != self.latest.get(name, {}).get("state"):
                self.framing_revision += 1
                self.check_revisions[name] = self.framing_revision
            self.latest[name] = measured
            previous, length = self.streaks.get(name, (None, 0))
            length = length + 1 if previous == state else 1
            self.streaks[name] = state, length
            if (state == "unknown" or length >= (3 if state == "green" else 2)
                    or self.rows[name]["state"] == state):
                self.rows[name] = measured
            if state == "red":
                problems.append(name)
        self.problem = next((name for name in ("light", "body", "center", "landmarks", "blur") if name in problems), None)

    def framing_state(self, now, session, ready):
        red_checks = {name: self.check_revisions[name] for name, row in self.latest.items()
                      if row["state"] == "red"}
        if self.cropped_frames:
            red_checks["crop"] = self.crop_revision
        return {"has_video": session.arrival is not None,
                "fresh": session.arrival is not None and now - session.arrival <= FRAME_GAP,
                "ready": ready, "revision": self.framing_revision, "sequence": session.sequence,
                "red_checks": red_checks}

    def snapshot(self, now, arrival):
        rows = self.rows.copy()
        if arrival is not None:
            fresh = now - arrival <= FRAME_GAP
            rows["video"] = check("green" if fresh else "red",
                                  "Receiving fresh decoded frames." if fresh else "Waiting for new frames from the glasses.")
            if not fresh:
                for name in FRAME_CHECKS:
                    rows[name] = check("unknown", f"{CHECKS[name]} awaits a fresh frame.")
        return {name: {"label": CHECKS[name], **row} for name, row in rows.items()}

    def motion_allowed(self, *, replay_clear_landmarks_near_edge=False, center_is_advice=False):
        return all(self.latest.get(name, {}).get("state") == "green"
                   or ((name == "body" and replay_clear_landmarks_near_edge
                        or name == "center" and center_is_advice)
                       and self.latest.get(name, {}).get("state") == "red")
                   for name in FRAME_CHECKS)

    def vision_qualified(self, now, session):
        rows = self.snapshot(now, session.arrival)
        return self.motion_allowed() and all(
            rows[name]["state"] == "green" for name in ("video", *FRAME_CHECKS)
        ) and session.ready(now)

    def qualified(self, now, session):
        return self.vision_qualified(now, session) and self.rows["audio"]["state"] == "green"

    def quality_cue(self, now, event):
        if self.problem is None or now - self.warned_at < 8:
            return None
        row = self.rows[self.problem]
        if row["state"] != "red" or self.streaks[self.problem][1] < 2:
            return None
        if self.once_per_set and self.problem in FRAMING_CHECKS:
            if self.problem in self.spoken_framing:
                return None
            self.spoken_framing.add(self.problem)
        self.warned_at = now
        return {**event("quality", row["reason"]),
                "framing": {"condition": self.problem, "revision": self.check_revisions[self.problem]}}

    def crop_cue(self, now, event):
        if self.cropped_frames < 3 or self.warned_crop_revision == self.crop_revision or now - self.warned_at < 8:
            return None
        self.warned_crop_revision = self.crop_revision
        self.warned_at = now
        return {**event("quality", "You're out of frame. Please step back into view."),
                "framing": {"condition": "crop", "revision": self.crop_revision}}


class GuidedSquat:
    def __init__(self, sets=4, reps=6):
        if type(sets) is not int or type(reps) is not int or not 1 <= sets <= 8 or not 1 <= reps <= 30:
            raise ValueError("Target must be 1–8 sets and 1–30 reps")
        self.default = sets, reps
        self.reset()

    def reset(self):
        self.stage = "initialized"
        self.sets, self.reps = self.default
        self.revision = 0
        self.alternatives = 0
        self.prompt_window = None
        self.rest_at = None
        self.nudged = False
        self.message = "Tap Squatting to check your setup."
        self.checks = ReadinessChecks()

    @property
    def enabled(self):
        return self.stage != "initialized"

    def select(self):
        if self.stage != "initialized":
            raise ValueError("End the current workout before selecting another")
        self.stage = "checking"
        self.message = "Checking the glasses and your framing."

    def propose(self, session):
        self.stage = "waiting_consent"
        self.revision += 1
        self.prompt_window = None
        self.message = f"How about {self.sets} sets of {self.reps} squats?"
        return [session.event("setup", self.message)]

    def open_prompt(self, now, session):
        if self.stage not in {"waiting_consent", "active", "rest"} or not self.checks.qualified(now, session):
            raise ValueError("No reply is expected")
        self.prompt_window = (uuid4().hex, self.revision, self.stage, now + 5)

    def prompt_id(self, now):
        window = self.prompt_window
        if window and (window[1], window[2]) == (self.revision, self.stage) and now <= window[3]:
            return window[0]
        return None

    def reconcile_prompt(self, now, session):
        if self.prompt_window is not None and (self.prompt_id(now) is None or not self.checks.qualified(now, session)):
            self.prompt_window = None

    def reply(self, data, now, session):
        source, text = data.get("source"), data.get("text")
        if source == "typed":
            self.prompt_window = None
        else:
            self.reconcile_prompt(now, session)
        if (source not in {"typed", "injected", "on_device"} or not isinstance(text, str) or len(text) > 100
                or type(data.get("revision")) is not int or data["revision"] != self.revision
                or data.get("quality", "clean") != "clean"):
            return []
        intent = None
        if source == "on_device":
            prompt = self.prompt_id(now)
            if prompt is None or data.get("prompt_id") != prompt or data.get("final") is not True:
                return []
            self.prompt_window = None
            intent = validate_intent(data.get("intent"))
            if intent is None or intent["kind"] in {"clarify", "defer"}:
                return []
        kind = intent["kind"] if intent else None
        text = normalize(text)
        if self.stage in {"active", "rest"} and kind in {None, "stop"} and text in STOP:
            self.stage = "stopped"
            self.rest_at = self.prompt_window = None
            session.started = session.resting = False
            self.message = "Workout stopped."
            return []
        if self.stage == "rest":
            if kind in {None, "ready"} and text in READY:
                self.resume(session)
            return []
        if self.stage != "waiting_consent":
            return []
        if kind in {None, "decline"} and text in NO:
            self.prompt_window = None
            self.stage = "refused"
            self.message = "Workout declined."
            return []
        confirmed_target = PLAN.fullmatch(text.removeprefix("yes ")) if text.startswith("yes ") else None
        if kind in {None, "confirm"} and (text in YES or confirmed_target and
                                          tuple(map(int, confirmed_target.groups())) == (self.sets, self.reps)):
            if not self.checks.qualified(now, session):
                self.message = "Get back in view and confirm the plan again."
                return []
            session.begin(now)
            self.stage = "active"
            self.prompt_window = None
            self.message = "Begin squatting."
            return [session.event("setup", self.message)]
        target = None
        if kind == "propose":
            candidate = intent["sets"], intent["reps"]
            if witnessed_target(text, self.reps) == candidate:
                target = candidate
        elif kind is None:
            request = PLAN_PREFIX.sub("", text)
            match = PLAN.fullmatch(request)
            sets_only = SETS_ONLY.fullmatch(request)
            if match or sets_only:
                target = tuple(map(int, match.groups())) if match else (int(sets_only[1]), self.reps)
        if target and 1 <= target[0] <= 8 and 1 <= target[1] <= 30 and self.alternatives < 3:
            self.sets, self.reps = target
            self.alternatives += 1
            return self.propose(session)
        return []

    def resume(self, session):
        self.stage = "active"
        self.rest_at = self.prompt_window = None
        self.nudged = False
        self.message = "Next set."
        if session.resting:
            session.resume_set()

    def process(self, now, session, events):
        self.reconcile_prompt(now, session)
        if self.stage in {"checking", "ready"} and self.checks.qualified(now, session):
            if self.stage == "ready":
                return self.propose(session)
            self.stage = "ready"
            self.message = "Setup ready."
            return []
        if self.stage == "ready":
            self.stage = "checking"
        if self.stage == "rest" and not session.resting:
            self.resume(session)
        if self.stage == "rest":
            return [*events, *self.tick(now, session)]
        if self.stage != "active":
            return events
        if session.current == self.reps:
            session.finish_set(now, suggest_rest=False)
            if session.sets_completed == self.sets:
                session.started = session.resting = False
                self.stage = "complete"
                self.rest_at = self.prompt_window = None
                self.message = "Workout complete."
                return [*events, session.event("completion", self.message)]
            self.stage = "rest"
            self.prompt_window = None
            self.rest_at, self.nudged = now, False
            self.message = "Take about 30 seconds, or start when ready."
            return [*events, session.event("rest", self.message)]
        warning = self.frame_warning(now, session)
        return [*events, warning] if warning else events

    def frame_warning(self, now, session):
        return self.checks.quality_cue(now, session.event)

    def tick(self, now, session):
        if self.stage == "rest" and not self.nudged and self.rest_at is not None and now - self.rest_at >= 30:
            self.nudged = True
            return [session.event("rest", "Ready for the next set?")]
        return self.lost_feed_warning(now, session)

    def lost_feed_warning(self, now, session):
        if (self.stage == "active" and session.arrival is not None and now - session.arrival > FRAME_GAP
                and now - self.checks.warned_at >= 8):
            self.checks.warned_at = now
            return [{**session.event("quality", "I lost the view. Face the mirror so I can see you."),
                     "framing": {"condition": "video", "revision": session.sequence}}]
        return []

    def status(self, now, session):
        self.reconcile_prompt(now, session)
        return {"stage": self.stage, "sets": self.sets, "reps": self.reps, "revision": self.revision,
                "prompt_id": self.prompt_id(now), "message": self.message,
                "checks": self.checks.snapshot(now, session.arrival)}
