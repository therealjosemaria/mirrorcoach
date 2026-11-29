"""Exercise browser control, Mac typed voice and the Pi logic over loopback HTTP."""

from contextlib import contextmanager
from http.client import HTTPConnection
import json
import re
import secrets
from threading import Thread
from urllib.parse import urlencode
from uuid import uuid4

from mirrorcoach.pi_squat_browser import PiControl, WorkoutBrowser
from mirrorcoach.pi_squat_guided import FRAME_CHECKS, check
from mirrorcoach.pi_squat_service import DevelopmentServer, SquatDevelopment
from run_pi_squat_smoke import assert_status, request
from split_workout_voice import VoiceCapture, VoiceIngest


@contextmanager
def serve(server):
    with server:
        thread = Thread(target=lambda: server.serve_forever(poll_interval=.05), daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join(timeout=2)


class Exercise:
    def __init__(self, port, tokens, clock):
        self.port, self.tokens, self.clock = port, tokens, clock
        self.generation = str(uuid4())
        self.epoch = str(uuid4())
        self.sequence = 0
        self.events = []

    def call(self, path, role, *, method="POST", code=200, **fields):
        if method == "POST":
            fields = {"generation": self.generation, **fields}
        else:
            fields = None
        raw = assert_status(request(self.port, method, "/v1/" + path, fields, self.tokens[role]), code)
        value = json.loads(raw)
        self.events.extend(value.get("events", []))
        return value

    def status(self):
        return self.call("status", "voice", method="GET")

    def begin_bridge(self):
        self.call("preview", "relay")
        self.call("phone-checks", "relay", checks={"audio": check("green", "Loopback playback sink.")})
        self.call("voice-connection", "voice", voice_epoch=self.epoch)

    def frames(self, angle, count, *, fault=None, cue=None):
        evidence = {part: check("green", "Synthetic frame evidence.") for part in FRAME_CHECKS}
        if fault:
            evidence[fault] = check("red", "Move back into frame.")
        for _ in range(count):
            self.clock[0] += 1/12
            self.sequence += 1
            body = {"seconds": self.clock[0], "sequence": self.sequence, "angle": angle, "framed": not fault,
                    "quality": evidence}
            if cue is not None:
                body["cue"] = cue
            status = self.call("frame", "relay", **body)
        return status

    def rep(self):
        self.frames(179, 8)
        self.frames(66, 17)
        return self.frames(179, 12)

    def listen(self, purpose):
        state = self.status()["workout"]
        pending = state["pending_playback"]
        assert pending and pending["purpose"] == purpose, (purpose, pending)
        payload = {"cue_id": pending["cue_id"], "revision": pending["revision"], "voice_epoch": self.epoch, "played": True}
        self.call("voice-played", "voice", code=401, **payload)
        return self.call("voice-played", "relay", **payload)["workout"]

    def reply(self, text, intent, state=None, **override):
        state = state or self.status()["workout"]
        data = {"prompt_id": state["prompt_id"], "revision": state["revision"], "voice_epoch": self.epoch,
                "final": True, "quality": "clean", "text": text, "intent": intent, **override}
        return self.call("voice-reply", "voice", **data)


def browser_request(browser, method="GET", path="/", body=None, origin=None):
    conn = HTTPConnection("127.0.0.1", browser.server_port, timeout=2)
    headers = {"Content-Type": "application/x-www-form-urlencoded"} if body is not None else {}
    if origin:
        headers["Origin"] = origin
    try:
        conn.request(method, path, body, headers)
        reply = conn.getresponse()
        return reply.status, reply.read().decode()
    finally:
        conn.close()


def browser_select(exercise):
    with serve(WorkoutBrowser(PiControl(exercise.port, exercise.tokens["control"]))) as browser:
        code, page = browser_request(browser)
        assert code == 200 and ">Select Squats</button>" in page
        ticket = re.search(r'value="([0-9a-f]{64})"', page)[1]
        body = urlencode({"ticket": ticket})
        assert browser_request(browser, "POST", "/squats", body, "https://unrelated.invalid")[0] == 403
        assert browser_request(browser, "POST", "/squats", body, browser.origin)[0] == 303
        assert 'data-stage="waiting_plan"' in browser_request(browser)[1]


@contextmanager
def exercise():
    clock = [0.0]
    tokens = {role: secrets.token_urlsafe(32) for role in ("control", "relay", "voice")}
    with serve(DevelopmentServer(0, tokens, SquatDevelopment(clock=lambda: clock[0], split_voice=True))) as server:
        runner = Exercise(server.server_port, tokens, clock)
        runner.begin_bridge()
        # The media and voice credentials cannot select the exercise.
        for role in ("relay", "voice"):
            runner.call("squatting", role, code=401)
        browser_select(runner)
        yield runner


def default_path():
    with exercise() as x:
        confirm = {"kind": "confirm"}
        assert not x.reply("yes", confirm)["started"]
        offer = x.listen("offer")
        accepted = x.reply("yes", confirm)
        assert not accepted["started"] and accepted["workout"]["accepted_plan"] == [4, 6]
        assert accepted["events"][0]["text"] == "That's 4 sets of 6 squats."
        assert not x.reply("yes", confirm, offer)["started"]
        assert x.listen("readback")["prompt_id"] is None
        unframed = x.status()["workout"]
        assert unframed["pending_playback"] is None and unframed["readiness_waits_for_view"]
        x.frames(179, 4)
        readiness = x.listen("ready")
        assert readiness["prompt_id"] != offer["prompt_id"]
        x.clock[0] += 5.1
        x.frames(179, 4)
        assert not x.reply("yes", confirm, readiness)["started"]
        x.call("voice-connection", "voice", voice_epoch=None, previous_epoch=x.epoch)
        x.epoch = str(uuid4())
        x.call("voice-connection", "voice", voice_epoch=x.epoch)
        assert x.listen("ready")["prompt_id"] != readiness["prompt_id"]
        assert x.reply("yes i'm ready", confirm)["started"]
        assert not x.reply("yes", confirm, readiness)["events"]
        assert x.status()["current_reps"] == 0
        print("PASS browser -> default acceptance -> exact readback -> separate played readiness -> start")


def custom_path():
    with exercise() as x:
        confirm = {"kind": "confirm"}
        propose = {"kind": "propose", "sets": 2, "reps": 5}
        x.listen("offer")
        x.reply("Maybe six. I'm not sure.", propose)
        assert x.status()["workout"]["accepted_plan"] is None
        x.listen("clarify")
        # Diagnostic path only. The PCM boundary is real and the ASR/model outputs are injected here.
        state = x.status()["workout"]
        capture = VoiceCapture(x.generation, x.epoch, state["prompt_id"], state["revision"], b"\x11\x00" * 1600)
        def unavailable(_):
            raise OSError("Test ASR outage")

        broken = VoiceIngest(x.status, lambda data: x.call("voice-reply", "voice", **data),
                             unavailable, lambda text, workout: propose)
        assert "Use the web controls" in broken.accept(capture)["reason"]
        assert x.status()["workout"]["accepted_plan"] is None
        ingest = VoiceIngest(x.status, lambda data: x.call("voice-reply", "voice", **data),
                             lambda pcm: "No, make it two sets of five.", lambda text, workout: propose)
        assert not ingest.accept(VoiceCapture(x.generation, x.epoch, "old", state["revision"], capture.pcm))["dispatched"]
        decoded = ingest.accept(capture)
        assert decoded["dispatched"] and decoded["result"]["workout"]["accepted_plan"] == [2, 5]
        assert decoded["result"]["events"][0]["text"] == "That's 2 sets of 5 squats."
        assert not ingest.accept(capture)["dispatched"]
        old_readback = x.status()["workout"]["pending_playback"]
        old_epoch = x.epoch
        x.call("voice-connection", "voice", voice_epoch=None, previous_epoch=x.epoch)
        x.epoch = str(uuid4())
        x.call("voice-connection", "voice", voice_epoch=x.epoch)
        new_readback = x.status()["workout"]["pending_playback"]
        assert old_readback["cue_id"] != new_readback["cue_id"] and new_readback["purpose"] == "readback"
        assert not x.call("voice-played", "relay", cue_id=old_readback["cue_id"], revision=old_readback["revision"],
                          voice_epoch=old_epoch, played=True)["events"]
        x.listen("readback")
        x.frames(179, 4)
        revoked = x.listen("ready")
        x.frames(179, 3, fault="body")
        x.frames(179, 4)
        assert not x.reply("yes", confirm, revoked)["started"]
        x.listen("ready")
        assert x.reply("yes I'm ready", confirm)["started"]
        x.rep()
        x.frames(179, 36)
        assert x.status()["current_reps"] == 1 and x.status()["completed_sets"] == []
        x.call("voice-connection", "voice", voice_epoch=None, previous_epoch=x.epoch)
        for _ in range(4):
            x.rep()
        assert x.status()["completed_sets"] == [5]
        x.epoch = str(uuid4())
        assert not x.call("voice-connection", "voice", voice_epoch=x.epoch)["events"]
        assert not x.reply("yes", confirm, revoked, voice_epoch=old_epoch)["events"]
        for _ in range(5):
            result = x.rep()
        assert result["completed_sets"] == [5, 5] and result["workout"]["stage"] == "complete"
        assert sum(event.get("purpose") == "start" for event in x.events) == 1
        print("PASS ambiguity -> explicit 2x5 -> readback replay protection -> framing recovery -> counts 5+5 across voice outage")


def browser_supersedes_voice():
    with exercise() as x:
        voice_offer = x.listen("offer")
        typed = x.call("control/save-plan", "control", revision=voice_offer["revision"], sets=3, reps=6)
        assert typed["workout"]["accepted_plan"] == [3, 6]
        overdue = x.reply("No, make it two sets of five.", {"kind": "propose", "sets": 2, "reps": 5}, voice_offer)
        assert overdue["workout"]["accepted_plan"] == [3, 6] and not overdue["started"] and not overdue["events"]
        print("PASS saving a web plan revokes the open voice reply")


if __name__ == "__main__":
    default_path()
    custom_path()
    browser_supersedes_voice()
