"""Pi-owned split voice negotiation for the isolated workout bridge."""

import re
from uuid import uuid4

from .finish_intent import FINISH_QUESTION, approval, requests_finish
from .pi_squat_guided import (
    GuidedSquat, NO, PLAN, PLAN_PREFIX, SETS_ONLY, YES, framing_cue_current, normalize, witnessed_target,
)
from .pi_squat_intent import validate_intent

REPLY_SECONDS = 5
ARMED_REPLY_SECONDS = 8
MANUAL_START_SECONDS = 45
PLAYBACK_SECONDS = 12
PLAN_YES = YES - {"start workout", "begin squatting"}
READINESS_PHRASE = (
    r"(?:yes|yeah|yep|okay|ok|sure|(?:i'm |i am )?ready(?: to (?:start|begin|continue))?|"
    r"continue|go ahead|go for it|(?:come on )?let(?:'s|s| us) (?:go|start|begin)|"
    r"move on|start(?: (?:the )?workout| squatting| next set)?|begin(?: now)?)"
)
READINESS_YES = re.compile(rf"(?:please )?{READINESS_PHRASE}(?: {READINESS_PHRASE})*(?: please)?")
READINESS_PAUSE = re.compile(r"\b(?:no|not|wait|hold on|don't|do not|dont|can't|cannot|never)\b")
SETUP_STAGES = {"waiting_plan", "waiting_readiness"}
RUNNING_STAGES = {"active", "rest"}
TERMINAL_STAGES = {"complete", "stopped", "refused"}
PLAN_REPLY_PREFIX = re.compile(r"^(?:just |i want |i'd like |i'll do |can we do |could we do )")
SETS_AND_REPS = re.compile(r"(\d{1,2})\s+sets? (?:and )?(\d{1,2})\s+(?:reps?|repetitions?)(?: each| per set)?")
REPS_AND_SETS = re.compile(r"(\d{1,2})\s+(?:reps?|repetitions?)(?: per set)? (?:and )?(\d{1,2})\s+sets?")


def readiness_text(text):
    return " ".join(re.sub(r"[,!.;]+", " ", text.casefold().replace("’", "'")).split())


def explicit_plan(text, current_reps):
    """Read a complete direct plan reply or a clearly labeled change to sets."""
    request = normalize(re.sub(r"[,.!;]+", " ", text)).removesuffix(" please")
    request = PLAN_REPLY_PREFIX.sub("", PLAN_PREFIX.sub("", request))
    pair = PLAN.fullmatch(request) or SETS_AND_REPS.fullmatch(request)
    reverse = REPS_AND_SETS.fullmatch(request)
    sets_only = SETS_ONLY.fullmatch(request)
    if pair:
        sets, reps = map(int, pair.groups())
    elif reverse:
        reps, sets = map(int, reverse.groups())
    elif sets_only:
        sets, reps = int(sets_only[1]), current_reps
    else:
        return None
    if 1 <= sets <= 8 and 1 <= reps <= 30:
        return sets, reps
    return None


class SplitVoiceSquat(GuidedSquat):
    """Validate spoken plans and start only when the Pi has fresh framing."""

    def __init__(self, sets=4, reps=6, *, auto_start_voice_plan=False, manual_counting=False,
                 continuous_counting=False):
        self.auto_start_voice_plan = auto_start_voice_plan
        self.manual_counting = manual_counting
        self.continuous_counting = continuous_counting
        super().__init__(sets, reps)

    def reset(self):
        super().reset()
        self.accepted = None
        self.readback_confirmed = False
        self.readiness_retry_used = False
        self.pending_playback = None
        self.speech_due = None
        self.voice_epoch = None
        self.started_at = None
        self.ended_at = None
        self.guidance = None
        self.reply_purpose = None
        self.reserved_reply = None
        self.manual_start_until = None
        self.voice_start_pending = False
        self.finish_offer_until = None

    @property
    def start_pending(self):
        return self.voice_start_pending or self.manual_start_until is not None

    def reset_workout(self, session):
        if self.stage not in TERMINAL_STAGES:
            raise ValueError("Finish this workout before selecting another")
        revision, voice_epoch = self.revision, self.voice_epoch
        phone = {name: self.checks.rows[name] for name in ("audio", "microphone")}
        self.reset()
        self.revision, self.voice_epoch = revision + 1, voice_epoch
        self.checks.update_phone(phone)
        session.clear_workout()

    def select_workout(self, now, session):
        if self.enabled:
            raise ValueError("End the current workout before selecting another")
        self.stage = "waiting_plan"
        self.revision += 1
        if self.manual_counting:
            self.message = "Start workout when you're ready." if self.continuous_counting else "Choose sets and reps, then save setup."
            return []
        self.message = "Choose the recommended plan or say your target."
        return [self._prompt_cue(now, session, "offer")]

    def check_revision(self, revision):
        if type(revision) is not int or revision != self.revision:
            raise ValueError("The plan changed. Review it and try again")

    def browser_target(self, sets, reps, revision):
        if self.continuous_counting:
            raise ValueError("Continuous workouts count without a set or rep target")
        self.check_revision(revision)
        stages = SETUP_STAGES | {"initialized"} if self.manual_counting else SETUP_STAGES
        if self.stage not in stages or type(sets) is not int or type(reps) is not int:
            raise ValueError("The workout plan cannot be changed now")
        if not 1 <= sets <= 8 or not 1 <= reps <= 30:
            raise ValueError("Choose 1–8 sets and 1–30 reps per set")
        return sets, reps

    def save_browser_plan(self, sets, reps, revision, now, session):
        target = self.browser_target(sets, reps, revision)
        if self.manual_counting:
            self.sets, self.reps = self.accepted = target
            self.revision += 1
            return self._start(now, session)
        return self._commit_plan(target, now, session)

    def start_continuous_from_browser(self, revision, now, session):
        self.check_revision(revision)
        if self.stage not in SETUP_STAGES | {"initialized"}:
            raise ValueError("Finish this workout before starting another")
        self.revision += 1
        return self._start(now, session)

    def begin_from_browser(self, sets, reps, revision, now, session, *, when_framed=False):
        if self.manual_counting:
            return self.save_browser_plan(sets, reps, revision, now, session)
        target = self.browser_target(sets, reps, revision)
        if self.start_pending:
            raise ValueError("A start is already queued")
        vision_ready = self.checks.vision_qualified(now, session)
        if not vision_ready and not when_framed:
            raise ValueError("Wait for a clear camera view before beginning")
        # The tap confirms the submitted plan and invalidates earlier voice turns.
        self.sets, self.reps = self.accepted = target
        self.revision += 1
        self.readback_confirmed = False
        self.pending_playback = self.prompt_window = self.speech_due = self.reply_purpose = None
        if vision_ready:
            return self._start(now, session)
        self.stage = "waiting_readiness"
        self.manual_start_until = now + MANUAL_START_SECONDS
        self.message = "Start requested. Counting begins when you are clearly in frame."
        return []

    def clear_start_request(self, message):
        if self.start_pending:
            self.manual_start_until = None
            self.voice_start_pending = False
            self.message = message

    def expire_manual_start(self, now):
        if self.manual_start_until is not None and now >= self.manual_start_until:
            self.clear_start_request("The start request expired. Tap Continue without voice to try again.")

    def next_set_from_browser(self, revision, now, session):
        if self.continuous_counting:
            raise ValueError("Continuous workouts do not use sets")
        self.check_revision(revision)
        if self.stage != "rest" or not (self.manual_counting or self.checks.vision_qualified(now, session)):
            raise ValueError("Wait for a clear camera view before the next set")
        self.resume(session)
        return []

    def advance_set_from_replay(self, revision, now, session):
        self.check_revision(revision)
        if (self.stage != "active" or session.sets_completed + 1 >= self.sets
                or not self.checks.vision_qualified(now, session)):
            raise ValueError("An unfinished set and a clear view are required")
        session.finish_set(now, suggest_rest=False)
        self.revision += 1
        self._clear_finish_offer()
        self.resume(session)
        return [session.event("setup", "Next set.")]

    def suspend_replay(self):
        self._clear_finish_offer()
        self.prompt_window = self.reply_purpose = self.pending_playback = None

    def finish_from_browser(self, revision, now, session):
        self.check_revision(revision)
        if self.stage not in SETUP_STAGES | RUNNING_STAGES:
            raise ValueError("There is no workout to finish")
        return self._finish(now, session)

    def _finish(self, now, session):
        started = self.started_at is not None
        self.stage = "stopped" if started else "refused"
        self.message = "Workout ended." if started else "Setup canceled."
        if self.continuous_counting:
            self.revision += 1
            if started:
                self.message = "Workout complete."
        self.ended_at = now if started else None
        self.finish_offer_until = None
        self.manual_start_until = None
        self.voice_start_pending = False
        self.reply_purpose = None
        self.pending_playback = self.prompt_window = self.speech_due = self.rest_at = None
        session.started = session.resting = False
        return [session.event("completion", self.message)]

    def open_workout_reply(self, epoch, now, session):
        self.reconcile_prompt(now, session)
        if (self.stage not in RUNNING_STAGES or epoch is None or epoch != self.voice_epoch
                or self.pending_playback is not None or self.prompt_id(now) is not None
                or self.finish_offer_until is not None or self.checks.rows["audio"]["state"] != "green"):
            raise ValueError("There is no new listening turn")
        self._open_reply(now, "workout-request")
        return []

    def retry_plan_from_browser(self, epoch, now, session):
        self.reconcile_prompt(now, session)
        if (self.stage != "waiting_plan" or not epoch or epoch != self.voice_epoch
                or self.pending_playback is not None or any(self.checks.rows[name]["state"] != "green"
                    for name in ("audio", "microphone"))):
            raise ValueError("Voice setup is not ready to retry")
        return [self._prompt_cue(now, session, "clarify")]

    def reserve_browser_reply(self, epoch, prompt, now, session):
        self.reconcile_prompt(now, session)
        if (epoch != self.voice_epoch or not prompt or prompt != self.prompt_id(now)
                or prompt == self.reserved_reply):
            raise ValueError("The reply window is no longer available")
        self.reserved_reply = prompt
        deadline = now + ARMED_REPLY_SECONDS
        self.prompt_window = (prompt, self.revision, self.stage, deadline)
        if self.reply_purpose == "finish-confirmation":
            self.finish_offer_until = deadline
        return []

    def _open_reply(self, now, purpose):
        self.reply_purpose = purpose
        self.prompt_window = (uuid4().hex, self.revision, self.stage, now + REPLY_SECONDS)

    def _clear_finish_offer(self):
        self.finish_offer_until = None
        if self.reply_purpose == "finish-confirmation":
            self.reply_purpose = self.prompt_window = None
        if self.pending_playback and self.pending_playback["purpose"] == "finish-confirmation":
            self.pending_playback = None


    def _start(self, now, session):
        session.begin(now, require_ready=not self.manual_counting)
        self.stage = "active"
        self.manual_start_until = None
        self.voice_start_pending = False
        self.started_at = now
        self.pending_playback = self.prompt_window = self.speech_due = self.reply_purpose = None
        self.message = "Begin squatting."
        if self.manual_counting:
            return []
        return [{**session.event("setup", self.message), "origin": "pi", "purpose": "start"}]

    def _prompt_cue(self, now, session, purpose):
        self.prompt_window = self.speech_due = None
        sets_label = "set" if self.sets == 1 else "sets"
        reps_label = "squat" if self.reps == 1 else "squats"
        text = {
            "offer": f"Let's do squats. How about {self.sets} {sets_label} of {self.reps}?",
            "clarify": "Please say how many sets and how many reps per set.",
            "readback": f"That's {self.sets} {sets_label} of {self.reps} {reps_label}.",
            "ready": "Are you ready?",
            "finish-confirmation": FINISH_QUESTION,
        }[purpose]
        event = session.event("setup", text)
        self.pending_playback = {"cue_id": event["id"], "revision": self.revision, "purpose": purpose, "text": text,
                                 "expires_at": now + PLAYBACK_SECONDS}
        return {**event, "origin": "pi", "purpose": purpose, "revision": self.revision}

    def change_voice_epoch(self, epoch, now, session):
        """The Mac connection identity can reopen a question, never answer it."""
        if epoch == self.voice_epoch:
            return []
        self.voice_epoch = epoch
        self._clear_finish_offer()
        self.prompt_window = self.reply_purpose = None
        if self.stage in SETUP_STAGES and not self.start_pending:
            # Opening voice after a permissions dialog must get a full cue window.
            self.speech_due = self._question_needed()
            self.pending_playback = None
        return self._next_question(now, session)

    def _question_needed(self):
        if self.stage == "waiting_plan":
            return "offer"
        return "ready" if self.readback_confirmed else "readback"

    def _next_question(self, now, session):
        if self.voice_epoch is None or self.speech_due is None or self.checks.rows["audio"]["state"] != "green":
            return []
        if self.speech_due == "ready" and not self.checks.qualified(now, session):
            return []
        return [self._prompt_cue(now, session, self.speech_due)]

    def acknowledge_playback(self, data, now, session):
        pending = self.pending_playback
        if (pending is None or self.voice_epoch is None or data.get("voice_epoch") != self.voice_epoch
                or type(data.get("cue_id")) is not int or data["cue_id"] != pending["cue_id"]
                or type(data.get("revision")) is not int or data["revision"] != self.revision
                or data.get("played") is not True or now > pending["expires_at"]
                or self.checks.rows["audio"]["state"] != "green"):
            return []
        self.pending_playback = None
        purpose = pending["purpose"]
        if purpose == "readback":
            self.readback_confirmed = True
            self.speech_due = "ready"
            return self._next_question(now, session)
        if purpose == "ready" and not self.checks.qualified(now, session):
            self.speech_due = "ready"
            return []
        if purpose == "finish-confirmation":
            self.finish_offer_until = now + REPLY_SECONDS
        self._open_reply(now, purpose)
        return []

    def reconcile_prompt(self, now, session):
        if self.finish_offer_until is not None and (now > self.finish_offer_until
                or self.stage not in RUNNING_STAGES or self.checks.rows["audio"]["state"] != "green"):
            self._clear_finish_offer()
        if self.pending_playback and now > self.pending_playback["expires_at"]:
            if self.pending_playback["purpose"] != "finish-confirmation":
                self.speech_due = self.pending_playback["purpose"]
            self.pending_playback = None
        if self.prompt_window is not None and not self._window_qualified(now, session):
            # Loss of view, route or the voice lease revokes the old reply token.
            if self.stage == "waiting_readiness" and self.prompt_id(now) is not None:
                self.speech_due = "ready"
            self.prompt_window = None

    def _window_qualified(self, now, session):
        if self.prompt_id(now) is None or self.voice_epoch is None or self.checks.rows["audio"]["state"] != "green":
            return False
        return self.stage in RUNNING_STAGES | {"waiting_plan"} or self.checks.qualified(now, session)

    def camera_replaced(self, message="Camera changed. Tap Continue without voice again to start."):
        if self.voice_start_pending:
            self.stage = "waiting_plan"
            self.accepted = None
            self.revision += 1
        self.clear_start_request(message)
        self._clear_finish_offer()
        if self.stage in SETUP_STAGES:
            self.speech_due = self._question_needed()
        self.pending_playback = self.prompt_window = self.reply_purpose = None

    def voice_reply(self, data, now, session):
        self.reconcile_prompt(now, session)
        prompt = self.prompt_id(now)
        text = data.get("text")
        if (prompt is None or data.get("prompt_id") != prompt or data.get("voice_epoch") != self.voice_epoch
                or type(data.get("revision")) is not int or data["revision"] != self.revision
                or data.get("final") is not True or data.get("quality") != "clean"
                or not isinstance(text, str) or not 0 < len(text) <= 100):
            return []
        purpose = self.reply_purpose
        self.prompt_window = self.reply_purpose = None
        if self.stage in RUNNING_STAGES:
            if purpose == "workout-request" and requests_finish(text):
                self.finish_offer_until = now + PLAYBACK_SECONDS
                return [self._prompt_cue(now, session, "finish-confirmation")]
            if purpose == "finish-confirmation" and data.get("reply_controlled") is True:
                answer = approval(text)
                if answer is True:
                    return self._finish(now, session)
                if answer is False:
                    self._clear_finish_offer()
            return []
        if purpose == "ready" and self.stage == "waiting_readiness":
            answer = readiness_text(text)
            if self.readback_confirmed and READINESS_YES.fullmatch(answer) and self.checks.qualified(now, session):
                return self._start(now, session)
            if READINESS_PAUSE.search(answer):
                self.message = "Start paused. Tap Continue without voice when you're ready."
            else:
                self.message = "I didn't catch a clear readiness reply. You can use Continue without voice."
                if not self.readiness_retry_used:
                    self.readiness_retry_used = True
                    self.speech_due = "ready"
            return []
        intent = validate_intent(data.get("intent"))
        if intent is None:
            return []
        text = normalize(text)
        if self.stage == "waiting_plan":
            return self._choose_plan(text, intent, now, session)
        return []

    def _choose_plan(self, text, intent, now, session):
        kind = intent["kind"]
        target = None
        if kind == "propose":
            candidate = intent["sets"], intent["reps"]
            literal = explicit_plan(text, self.reps) if self.auto_start_voice_plan else None
            excludes_plan = self.auto_start_voice_plan and re.search(r"\b(?:don't|dont|did|already|told|hold on|wait)\b", text)
            if not excludes_plan and (literal or witnessed_target(text, None)) == candidate:
                target = candidate
        elif kind == "confirm":
            named = PLAN.fullmatch(text.removeprefix("yes ")) if text.startswith("yes ") else None
            if text in PLAN_YES or named and tuple(map(int, named.groups())) == (self.sets, self.reps):
                target = self.sets, self.reps
        elif kind == "decline" and text in NO:
            self.stage = "refused"
            self.message = "Workout declined."
            return []
        if target is None:
            return [self._prompt_cue(now, session, "clarify")]
        return self._commit_plan(target, now, session, auto_start=self.auto_start_voice_plan)

    def _commit_plan(self, target, now, session, *, auto_start=False):
        self.manual_start_until = None
        self.voice_start_pending = auto_start
        self.sets, self.reps = self.accepted = target
        self.readback_confirmed = False
        self.readiness_retry_used = False
        self.revision += 1
        self.stage = "waiting_readiness"
        if auto_start:
            self.pending_playback = self.prompt_window = self.speech_due = self.reply_purpose = None
            self.message = "Plan saved. Starting when you're in view."
            return self._start_voice_plan(now, session) if self.checks.vision_qualified(now, session) else []
        self.message = "Plan saved. Waiting for a separate readiness reply."
        return [self._prompt_cue(now, session, "readback")]

    def _start_voice_plan(self, now, session):
        sets_label = "set" if self.sets == 1 else "sets"
        return [session.event("plan", f"{self.sets} {sets_label} of {self.reps}. Let's go."),
                *self._start(now, session)]

    def process(self, now, session, events):
        if self.continuous_counting:
            warning = self.frame_warning(now, session) if self.stage == "active" else None
            return [*events, warning] if warning else events
        self.expire_manual_start(now)
        if self.start_pending and self.checks.vision_qualified(now, session):
            return self._start_voice_plan(now, session) if self.voice_start_pending else self._start(now, session)
        events = super().process(now, session, events)
        if self.stage == "complete" and self.ended_at is None:
            self.ended_at = now
        return [*events, *self._next_question(now, session)]

    def frame_warning(self, now, session):
        return self.checks.crop_cue(now, session.event)

    def lost_feed_warning(self, now, session):
        # Missing video cannot establish the person's position.
        return []

    def record_guidance(self, now, events):
        for event in events:
            if event["kind"] in {"quality", "correction", "affirmation", "rest", "completion"}:
                self.guidance = event, self.stage, now

    def current_guidance(self, now, vision_ready, framing):
        if self.guidance is not None:
            event, stage, issued = self.guidance
            if stage == self.stage and now - issued < 10 and framing_cue_current(event, framing):
                if event["kind"] not in {"correction", "affirmation"} or vision_ready:
                    return event
        return None

    def status(self, now, session):
        self.expire_manual_start(now)
        vision_ready = self.checks.vision_qualified(now, session)
        framing = self.checks.framing_state(now, session, vision_ready)
        timer_running = self.started_at is not None and self.ended_at is None
        elapsed = 0
        if self.started_at is not None:
            elapsed = (self.ended_at if self.ended_at is not None else now) - self.started_at
        can_begin = (self.stage in SETUP_STAGES | {"initialized"} if self.continuous_counting
                     else self.stage in SETUP_STAGES and vision_ready)
        return {**super().status(now, session), "accepted_plan": self.accepted,
                "continuous_counting": self.continuous_counting,
                "readback_confirmed": self.readback_confirmed, "pending_playback": self.pending_playback,
                "reply_purpose": self.reply_purpose if self.prompt_id(now) else None,
                "finish_pending": self.finish_offer_until is not None,
                "can_request_reply": self.stage in RUNNING_STAGES and self.voice_epoch is not None
                    and self.finish_offer_until is None and self.pending_playback is None
                    and self.prompt_id(now) is None and self.checks.rows["audio"]["state"] == "green",
                "voice_epoch": self.voice_epoch, "vision_ready": vision_ready,
                "readiness_waits_for_view": self.stage == "waiting_readiness" and self.speech_due == "ready" and not vision_ready,
                "can_begin": can_begin,
                "manual_start_pending": self.manual_start_until is not None,
                "voice_start_pending": self.voice_start_pending,
                "auto_start_voice_plan": self.auto_start_voice_plan,
                "elapsed_seconds": int(max(0, elapsed)), "timer_running": timer_running,
                "guidance": self.current_guidance(now, vision_ready, framing), "framing": framing}
