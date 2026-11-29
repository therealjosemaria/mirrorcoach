"""Isolated loopback browser audio gateway for the split workout controller."""

from collections import deque
from io import BytesIO
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from threading import Lock
from time import monotonic
from uuid import uuid4
import wave

from mirrorcoach.pi_squat_guided import check, framing_cue_current
from split_workout_voice import VoiceCapture, VoiceIngest, MAX_PCM_BYTES

PERFORMANCE_CUES = {"correction", "affirmation"}
AUTOMATIC_REPLY_PURPOSES = {"offer", "clarify", "ready"}


def cue_wave(text):
    """Return synthesized Pi-authorized cue bytes. Trainee audio never enters this function."""
    with TemporaryDirectory(prefix="pt-plus-cue-") as directory:
        path = str(Path(directory) / "cue.aiff")
        subprocess.run(["/usr/bin/say", "-v", "Alex", "-o", path, text], check=True, timeout=7)
        pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000",
                                       "-f", "s16le", "-"], timeout=4)
    if not pcm or max(abs(i) for i in memoryview(pcm).cast("h")) < 300:
        raise ValueError("Synthesized cue is silent")
    sink = BytesIO()
    with wave.open(sink, "wb") as file:
        file.setparams((1, 2, 16_000, 0, "NONE", "not compressed"))
        file.writeframes(pcm)
    return sink.getvalue(), len(pcm) / 32_000


class VoiceLane:
    def __init__(self, pi, asr, intent, synth=cue_wave, *, plan_asr=None):
        self.pi = pi
        self.ingest = VoiceIngest(pi.status, lambda body: pi.call("voice-reply", "voice", **body),
                                  asr, intent, transcribe_plan=plan_asr)
        self.synth = synth
        self.comments = deque(maxlen=6)
        self.suspended = False
        self.spoken_count = False
        self.epoch = self.played = self.armed = None
        self.lock = Lock()
        self.busy = Lock()
        self.metrics = deque(maxlen=24)

    @staticmethod
    def comment_is_current(note, live):
        workout = live["workout"]
        stage = workout["stage"]
        if note.get("replay_opening"):
            # This acknowledgement carries no plan values and is valid through first readiness.
            current = stage in {"waiting_plan", "waiting_readiness", "active"}
        else:
            current = stage == note["stage"] and workout["revision"] == note["revision"]
        return (live["generation"] == note["generation"] and current and monotonic() < note["valid_to"]
                and (note["kind"] not in PERFORMANCE_CUES or workout["vision_ready"])
                and framing_cue_current(note, workout.get("framing", {})))

    def state(self):
        with self.pi.lock:
            return self._state_locked()

    def _state_locked(self):
        live = self.pi.status()
        workout = live["workout"]
        prompt = workout["prompt_id"] if self.epoch and self.epoch == workout["voice_epoch"] else None
        cue = workout["pending_playback"] if self.epoch and self.epoch == workout["voice_epoch"] else None
        next_count = None
        if self.epoch and not self.suspended:
            self.comments = deque((note for note in self.comments if self.comment_is_current(note, live)),
                                  maxlen=self.comments.maxlen)
            next_count = next((note for note in self.comments if note["kind"] == "count"), None)
            cue = next_count or cue or next(iter(self.comments), None)
        if self.suspended:
            cue = None
        framing_playback = None
        if self.played and not self.suspended and self.played[2] == self.epoch:
            note = self.played[5]
            if next_count is None and "framing" in note and self.comment_is_current(note, live):
                framing_playback = note["cue_id"]
        return {"enabled": self.epoch is not None, "stage": workout["stage"],
                "plan": workout["accepted_plan"], "started": live["started"],
                "cue": cue, "framing_playback": framing_playback,
                "can_request_reply": bool(self.epoch and not self.suspended and not self.played and workout.get("can_request_reply")),
                "finish_pending": workout.get("finish_pending", False), "reply_purpose": workout.get("reply_purpose"),
                "prompt": prompt,
                "automatic_reply": bool(prompt and not self.suspended and not self.played
                                        and workout["reply_purpose"] in AUTOMATIC_REPLY_PURPOSES
                                        and workout["checks"]["microphone"]["state"] == "green")}

    def observe_events(self, status):
        if not self.epoch or self.suspended:
            return
        for event in status["events"]:
            kind = event["kind"]
            if kind not in {"count", "rest", "completion", "quality", "plan"} | PERFORMANCE_CUES or (
                kind == "count" and not self.spoken_count
            ):
                continue
            self.queue_comment(status, event)

    def queue_comment(self, status, event, *, replay_opening=False):
        workout = status["workout"]
        kind = event["kind"]
        note = {"cue_id": event["id"], "revision": workout["revision"], "purpose": "information",
                "kind": kind, "text": event["text"], "generation": status["generation"], "stage": workout["stage"],
                "valid_to": monotonic() + (4 if kind in PERFORMANCE_CUES | {"count"} else 12)}
        if "framing" in event:
            note["framing"] = event["framing"]
        if replay_opening:
            note["replay_opening"] = True
            note["stage"] = None
        if len(self.comments) == self.comments.maxlen:
            lower_priority = next((row for row in self.comments if row["kind"] != "count"), None)
            if lower_priority is not None:
                self.comments.remove(lower_priority)
            elif kind != "count":
                return
        self.comments.append(note)

    def enable(self, *, playback_only=False):
        with self.lock:
            if self.epoch is not None:
                raise ValueError("Voice is already enabled")
            epoch = str(uuid4())
            self.pi.call("phone-checks", "relay", checks={"audio": check("green", "Phone playback is enabled.")})
            if not playback_only:
                self.pi.call("voice-connection", "voice", voice_epoch=epoch)
            self.epoch = epoch
        return self.state()

    def mute(self):
        with self.lock:
            epoch = self.epoch
            self.epoch = self.played = self.armed = None
            self.comments.clear()
            if epoch:
                self.pi.call("voice-connection", "voice", voice_epoch=None, previous_epoch=epoch)
                self.pi.call("phone-checks", "relay", checks={"audio": check("unknown", "Voice muted."),
                                                                  "microphone": check("unknown", "Microphone is off.")})
        return self.state()

    def fetch_cue(self, cue_id):
        with self.lock:
            state = self.state()
            cue = state["cue"]
            epoch = self.epoch
            if not epoch or not cue or cue["cue_id"] != cue_id or self.played:
                raise ValueError("Cue is no longer authorized")
        data, duration = self.synth(cue["text"])
        with self.lock, self.pi.lock:
            if epoch != self.epoch or self.played or self._state_locked()["cue"] != cue:
                raise ValueError("Cue changed before playback")
            if cue["purpose"] == "information":
                self.comments.remove(cue)
            self.played = (cue_id, cue["revision"], epoch, monotonic() + duration, cue["purpose"], cue)
        return data

    def ended(self, cue_id):
        with self.lock:
            if not self.played:
                raise ValueError("No authorized playback")
            expected, revision, epoch, earliest, purpose, _ = self.played
            if cue_id != expected or monotonic() < earliest or epoch != self.epoch:
                raise ValueError("Playback could not be confirmed")
            self.played = None
            if purpose == "information":
                return self.state()
            before = self.pi.status()["workout"]["pending_playback"]
            if not before or before["cue_id"] != cue_id or before["revision"] != revision:
                raise ValueError("Playback became stale")
            self.pi.call("voice-played", "relay", voice_epoch=epoch, revision=revision, cue_id=cue_id, played=True)
        return self.state()

    def cancel(self, cue_id):
        with self.lock:
            if self.played and self.played[0] == cue_id:
                self.played = None
        return self.state()

    def open_request(self):
        with self.lock:
            if not self.state()["can_request_reply"]:
                raise ValueError("A new reply is not available")
            self.pi.call("voice-request", "relay", voice_epoch=self.epoch)
            return self.state()

    def arm_reply(self, prompt, *, automatic=False):
        with self.lock:
            state = self.state()
            if self.suspended or self.played is not None or not prompt or state["prompt"] != prompt:
                raise ValueError("No fresh listening window")
            if automatic and not state["automatic_reply"]:
                raise ValueError("This reply requires the workout controls")
            if self.armed is not None and self.armed[0] == prompt:
                raise ValueError("This reply was already opened")
            self.pi.call("voice-reserve", "relay", voice_epoch=self.epoch, prompt_id=prompt)
            token = uuid4().hex
            self.armed = prompt, token, monotonic() + 4.5, not automatic
            return {"reply_turn": token}

    def retry_plan(self):
        with self.lock:
            if not self.epoch or self.suspended or self.played is not None or self.busy.locked():
                raise ValueError("Voice setup is not ready to retry")
            self.pi.call("voice-retry-plan", "relay", voice_epoch=self.epoch)
            self.armed = None
            return self.state()

    def capture(self, prompt, pcm, turn=None):
        if not self.busy.acquire(blocking=False):
            raise ValueError("Only one voice capture can be processed")
        try:
            with self.lock:
                status = self.pi.status()
                workout = status["workout"]
                if (self.suspended or not prompt or not self.epoch or self.played is not None or
                        workout["prompt_id"] != prompt or workout["voice_epoch"] != self.epoch):
                    raise ValueError("No fresh listening window")
                if not 0 < len(pcm) <= MAX_PCM_BYTES or len(pcm) % 2:
                    raise ValueError("Invalid audio length")
                bound = self.armed is not None and self.armed[:2] == (prompt, turn)
                controlled = bound and self.armed[3]
                if workout.get("reply_purpose") == "finish-confirmation" and not controlled:
                    raise ValueError("Tap Reply before confirming")
                if turn is not None and (not bound or monotonic() > self.armed[2]):
                    raise ValueError("This recording turn expired")
                if bound:
                    self.armed = None
                capture = VoiceCapture(status["generation"], self.epoch, prompt, workout["revision"], pcm,
                                       reply_controlled=controlled)
            result = self.ingest.accept(capture)
            # Keep timing and intent only. Transcripts and PCM are not stored by the gateway.
            self.metrics.append({key: value for key, value in result.items()
                                 if key in {"bytes", "accepted_at", "asr_completed_at", "intent_completed_at",
                                            "pi_received_reply_at", "intent", "dispatched", "reason"}})
            state = self.state()
            heard = result.get("transcript")
            if isinstance(heard, str) and 0 < len(heard) <= 100:
                state["heard"] = heard
            if not result["dispatched"]:
                state["warning"] = result["reason"] + " Use the workout buttons if needed."
            return state
        finally:
            self.busy.release()
