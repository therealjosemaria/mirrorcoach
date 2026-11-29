"""Mac-side PCM ingest for the isolated split-workout rehearsal."""

from dataclasses import dataclass
from time import monotonic

from mirrorcoach.pi_squat_intent import validate_intent
from mirrorcoach.pi_squat_split_voice import explicit_plan

PCM_RATE = 16_000
PCM_FRAME_SIZE = 2
MAX_PCM_BYTES = 5 * PCM_RATE * PCM_FRAME_SIZE
PLAN_ASR_CONTEXT = "My workout plan: set, sets, rep, reps, repetitions."


@dataclass(frozen=True)
class VoiceCapture:
    generation: str
    voice_epoch: str
    prompt_id: str
    revision: int
    pcm: bytes
    final: bool = True
    quality: str = "clean"
    reply_controlled: bool = False


class VoiceIngest:
    """Transcribes captured PCM and forwards only a scoped typed suggestion."""

    def __init__(self, status, send, transcribe, interpret, clock=monotonic, *, transcribe_plan=None):
        self.status = status
        self.send = send
        self.transcribe = transcribe
        self.transcribe_plan = transcribe_plan or transcribe
        self.interpret = interpret
        self.clock = clock
        self._last_prompt = None

    @staticmethod
    def matches(current, capture):
        workout = current["workout"]
        return (current["generation"] == capture.generation and workout["revision"] == capture.revision
                and workout["voice_epoch"] == capture.voice_epoch and workout["prompt_id"] == capture.prompt_id
                and (workout["stage"] in {"waiting_plan", "waiting_readiness"}
                     or workout.get("reply_purpose") in {"workout-request", "finish-confirmation"}))

    def accept(self, capture):
        started = self.clock()
        size = len(capture.pcm) if isinstance(capture.pcm, bytes) else 0
        trace = {"accepted_at": started, "bytes": size, "prompt_id": capture.prompt_id}
        if (size % PCM_FRAME_SIZE or not 0 < size <= MAX_PCM_BYTES or capture.final is not True or capture.quality != "clean"
                or not capture.prompt_id or capture.prompt_id == self._last_prompt):
            return {**trace, "dispatched": False, "reason": "The reply audio was incomplete or already used."}
        context = self.status()
        if not self.matches(context, capture):
            return {**trace, "dispatched": False, "reason": "The listening turn expired before the audio arrived."}
        self._last_prompt = capture.prompt_id
        workout = context["workout"]
        direct_plan_turn = workout.get("auto_start_voice_plan") and workout["stage"] == "waiting_plan"
        try:
            transcribe = self.transcribe_plan if direct_plan_turn else self.transcribe
            text = transcribe(capture.pcm)
        except (OSError, RuntimeError, ValueError):
            return {**trace, "dispatched": False, "reason": "Transcription unavailable. Use the web controls."}
        text = text.strip() if isinstance(text, str) else ""
        trace.update(transcript=text, asr_completed_at=self.clock())
        if not text or len(text) > 100:
            return {**trace, "dispatched": False, "reason": "The microphone audio did not contain a clear reply."}
        literal = explicit_plan(text, workout["reps"]) if direct_plan_turn else None
        try:
            if literal:
                intent = {"kind": "propose", "sets": literal[0], "reps": literal[1]}
            elif workout.get("reply_purpose") in {"ready", "workout-request", "finish-confirmation"}:
                # The Pi checks the entire utterance for these scoped turns.
                intent = {"kind": "clarify"}
            else:
                intent = validate_intent(self.interpret(text, workout))
        except (OSError, RuntimeError, ValueError, KeyError):
            return {**trace, "dispatched": False, "reason": "Voice interpretation unavailable. Use the web controls."}
        trace.update(intent=intent, intent_completed_at=self.clock())
        if intent is None:
            return {**trace, "dispatched": False, "reason": "The coach could not understand the reply."}
        if not self.matches(self.status(), capture):
            return {**trace, "dispatched": False, "reason": "The reply expired or the workout changed while it was being checked."}
        reply = self.send({"generation": capture.generation, "voice_epoch": capture.voice_epoch,
                           "prompt_id": capture.prompt_id, "revision": capture.revision, "text": text,
                           "intent": intent, "quality": capture.quality, "final": True,
                           "reply_controlled": capture.reply_controlled})
        return {**trace, "dispatched": True, "pi_received_reply_at": self.clock(), "result": reply}


class WhisperPCM:
    """Use the previously verified offline Mac Whisper checkpoint."""

    def __init__(self, checkpoint):
        from hashlib import sha256
        from pathlib import Path

        import numpy as np
        import torch
        import whisper

        path = Path(checkpoint).resolve(strict=True)
        if sha256(path.read_bytes()).hexdigest() != "d3dd57d32accea0b295c96e26691aa14d8822fac7d9d27d5dc00b4ca2826dd03":
            raise ValueError("Expected the pinned local Whisper tiny.en checkpoint")
        torch.set_num_threads(3)
        self.model = whisper.load_model(str(path), device="cpu")
        self.np = np

    def __call__(self, pcm, *, plan_reply=False):
        audio = self.np.frombuffer(pcm, dtype="<i2").astype(self.np.float32) / 32768
        result = self.model.transcribe(audio, language="en", fp16=False, temperature=0,
                                       condition_on_previous_text=False, verbose=None,
                                       initial_prompt=PLAN_ASR_CONTEXT if plan_reply else None)
        return result["text"]
