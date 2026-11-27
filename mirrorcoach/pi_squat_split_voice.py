"""Pi-owned split voice negotiation for the isolated workout bridge."""

from uuid import uuid4

from .pi_squat_guided import GuidedSquat, NO, PLAN, READY, YES, normalize, witnessed_target
from .pi_squat_intent import validate_intent

REPLY_SECONDS = 5
PLAYBACK_SECONDS = 12
PLAN_YES = YES - {"start workout", "begin squatting"}
READY_YES = READY | {"yes", "yes i'm ready", "yes i am ready"}
SETUP_STAGES = {"waiting_plan", "waiting_readiness"}
RUNNING_STAGES = {"active", "rest"}
TERMINAL_STAGES = {"complete", "stopped", "refused"}


class SplitVoiceSquat(GuidedSquat):
    """A Mac proposal cannot start a session or acknowledge its own playback."""

    def reset(self):
        super().reset()
        self.accepted = None
        self.readback_confirmed = False
        self.pending_playback = None
        self.speech_due = None
        self.voice_epoch = None
        self.started_at = None
        self.ended_at = None
        self.guidance = None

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
        self.message = "Choose the recommended plan or say your target."
        return [self._prompt_cue(now, session, "offer")]

    def check_revision(self, revision):
        if type(revision) is not int or revision != self.revision:
            raise ValueError("The plan changed. Review it and try again")

    def save_browser_plan(self, sets, reps, revision, now, session):
        self.check_revision(revision)
        if self.stage not in SETUP_STAGES or type(sets) is not int or type(reps) is not int:
            raise ValueError("The workout plan cannot be changed now")
        if not 1 <= sets <= 8 or not 1 <= reps <= 30:
            raise ValueError("Choose 1–8 sets and 1–30 reps per set")
        return self._commit_plan((sets, reps), now, session)

    def begin_from_browser(self, sets, reps, revision, now, session):
        self.check_revision(revision)
        if (self.stage != "waiting_readiness" or type(sets) is not int or type(reps) is not int
                or self.accepted != (sets, reps) or not self.checks.vision_qualified(now, session)):
            raise ValueError("Review the saved plan and wait for a clear camera view")
        return self._start(now, session)

    def next_set_from_browser(self, revision, now, session):
        self.check_revision(revision)
        if self.stage != "rest" or not self.checks.vision_qualified(now, session):
            raise ValueError("Wait for a clear camera view before the next set")
        self.resume(session)
        return []

    def finish_from_browser(self, revision, now, session):
        self.check_revision(revision)
        if self.stage not in SETUP_STAGES | RUNNING_STAGES:
            raise ValueError("There is no workout to finish")
        started = self.started_at is not None
        self.stage = "stopped" if started else "refused"
        self.message = "Workout ended." if started else "Setup canceled."
        self.ended_at = now if started else None
        self.pending_playback = self.prompt_window = self.speech_due = self.rest_at = None
        session.started = session.resting = False
        return [session.event("completion", self.message)]

    def _start(self, now, session):
        session.begin(now)
        self.stage = "active"
        self.started_at = now
        self.pending_playback = self.prompt_window = self.speech_due = None
        self.message = "Begin squatting."
        return [{**session.event("setup", self.message), "origin": "pi", "purpose": "start"}]

    def _prompt_cue(self, now, session, purpose):
        self.prompt_window = self.speech_due = None
        text = {
            "offer": f"Let's do squats. How about {self.sets} sets of {self.reps}?",
            "clarify": "Please say how many sets and how many reps per set.",
            "readback": f"That's {self.sets} sets of {self.reps} squats.",
            "ready": "Are you ready?",
        }[purpose]
        event = session.event("setup", text)
        self.pending_playback = {"cue_id": event["id"], "revision": self.revision, "purpose": purpose, "text": text,
                                 "expires_at": now + PLAYBACK_SECONDS}
        return {**event, "origin": "pi", "purpose": purpose, "revision": self.revision}

    def change_voice_epoch(self, epoch, now, session):
        """The Mac connection identity can reopen a question, never answer it."""
        if epoch == self.voice_epoch:
            return []
        previously_connected = self.voice_epoch is not None
        self.voice_epoch = epoch
        self.prompt_window = None
        if self.stage in {"waiting_plan", "waiting_readiness"}:
            if previously_connected or self.pending_playback is None:
                # An actual worker reconnect must use a fresh cue ID and nonce.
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
            return [self._prompt_cue(now, session, "ready")]
        if purpose == "ready" and not self.checks.qualified(now, session):
            self.speech_due = "ready"
            return []
        self.prompt_window = (uuid4().hex, self.revision, self.stage, now + REPLY_SECONDS)
        return []

    def reconcile_prompt(self, now, session):
        if self.pending_playback and now > self.pending_playback["expires_at"]:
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
        return self.stage == "waiting_plan" or self.checks.qualified(now, session)

    def camera_replaced(self):
        if self.stage in {"waiting_plan", "waiting_readiness"}:
            self.speech_due = self._question_needed()
        self.pending_playback = self.prompt_window = None

    def voice_reply(self, data, now, session):
        self.reconcile_prompt(now, session)
        prompt = self.prompt_id(now)
        text = data.get("text")
        if (prompt is None or data.get("prompt_id") != prompt or data.get("voice_epoch") != self.voice_epoch
                or type(data.get("revision")) is not int or data["revision"] != self.revision
                or data.get("final") is not True or data.get("quality") != "clean"
                or not isinstance(text, str) or not 0 < len(text) <= 100):
            return []
        self.prompt_window = None
        intent = validate_intent(data.get("intent"))
        if intent is None:
            return []
        text = normalize(text)
        if self.stage == "waiting_plan":
            return self._choose_plan(text, intent, now, session)
        if self.stage == "waiting_readiness":
            if (self.readback_confirmed and intent["kind"] in {"confirm", "ready"} and text in READY_YES
                    and self.checks.qualified(now, session)):
                return self._start(now, session)
            if intent["kind"] in {"defer", "decline", "clarify"}:
                self.speech_due = "ready"
                self.message = "Waiting for a fresh readiness reply."
        return []

    def _choose_plan(self, text, intent, now, session):
        kind = intent["kind"]
        target = None
        if kind == "propose":
            candidate = intent["sets"], intent["reps"]
            if witnessed_target(text, None) == candidate:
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
        return self._commit_plan(target, now, session)

    def _commit_plan(self, target, now, session):
        self.sets, self.reps = self.accepted = target
        self.readback_confirmed = False
        self.revision += 1
        self.stage = "waiting_readiness"
        self.message = "Plan saved. Waiting for a separate readiness reply."
        return [self._prompt_cue(now, session, "readback")]

    def process(self, now, session, events):
        events = super().process(now, session, events)
        if self.stage == "complete" and self.ended_at is None:
            self.ended_at = now
        return [*events, *self._next_question(now, session)]

    def record_guidance(self, now, events):
        for event in events:
            if event["kind"] in {"quality", "correction", "affirmation", "rest", "completion"}:
                self.guidance = event, self.stage, now

    def current_guidance(self, now, vision_ready):
        if self.guidance is not None:
            event, stage, issued = self.guidance
            if stage == self.stage and now - issued < 10:
                if event["kind"] not in {"correction", "affirmation"} or vision_ready:
                    return event
        return None

    def status(self, now, session):
        vision_ready = self.checks.vision_qualified(now, session)
        timer_running = self.started_at is not None and self.ended_at is None
        elapsed = 0
        if self.started_at is not None:
            elapsed = (self.ended_at if self.ended_at is not None else now) - self.started_at
        return {**super().status(now, session), "accepted_plan": self.accepted,
                "readback_confirmed": self.readback_confirmed, "pending_playback": self.pending_playback,
                "voice_epoch": self.voice_epoch, "vision_ready": vision_ready,
                "can_begin": self.stage == "waiting_readiness" and self.accepted is not None and vision_ready,
                "elapsed_seconds": int(max(0, elapsed)), "timer_running": timer_running,
                "guidance": self.current_guidance(now, vision_ready)}
