"""Private test-only replay mounted alongside the existing PT Plus camera."""
from pathlib import Path
import re
from time import monotonic
from uuid import uuid4

from browser_voice import VoiceLane
from mirrorcoach.pi_squat_pose import ANGLE_SETUP, PiSquatPose
from mirrorcoach.pi_squat_service import SquatDevelopment
from split_workout_voice import MAX_PCM_BYTES
from phone_workout import CONTENT_TYPE, LocalWorkout, PhonePage, PhoneServer, PiRejected

HERE = Path(__file__).resolve().parent
LEASE_SECONDS = 8
MAX_SECONDS = 180
REPLAY_OPENING = "Replay started. I'll count the squats once I can track the movement."
DVIDS = "https://www.dvidshub.net/video/551837/stationary-squat"
EMILY = "https://www.youtube.com/watch?v=AjS8ibRzTiU"
CATALOGUE = {
    DVIDS: {
        "path": "/replay/assets/marine.mp4",
        "name": "Stationary Squat · U.S. Marine Corps",
        "credit": "Stationary Squat by CPT Matthew Holfinger, U.S. Marine Corps, via DVIDS. Public domain in the United States.",
    },
    EMILY: {
        "path": "/replay/assets/emily.mp4",
        "name": "How to do a Bodyweight Squat · Get Strong with Emily",
        "credit": "How to do a Bodyweight Squat by Get Strong with Emily. Creative Commons Attribution, as recorded with the archived original.",
    },
}
ASSET_PATHS = frozenset(entry["path"] for entry in CATALOGUE.values())
REPLAY_KEYS = CONTENT_TYPE | {"x-pt-replay"}
REPLAY_LEASE_KEYS = REPLAY_KEYS | {"x-pt-capture"}
REPLAY_PREVIEW_POST_HEADERS = {
    "/replay/open": REPLAY_KEYS | {"x-pt-reps", "x-pt-sets", "x-pt-replay-mode"},
    "/replay/frame": REPLAY_LEASE_KEYS | {"x-pt-sequence", "x-pt-frame-time"},
    **dict.fromkeys(("/replay/" + action for action in (
        "close", "voice-state", "voice-cue", "voice-ended", "voice-cancel", "voice-request",
        "pause", "resume", "next-set", "save-plan", "begin", "finish",
    )), REPLAY_LEASE_KEYS),
    "/replay/voice-enable": REPLAY_LEASE_KEYS | {"x-pt-spoken-count"},
    "/replay/voice-arm": REPLAY_LEASE_KEYS | {"x-voice-prompt"},
    "/replay/voice-capture": REPLAY_LEASE_KEYS | {"x-voice-prompt", "x-voice-turn"},
}


class ReplayLane:
    token = PhoneServer.token

    def __init__(self, model, host, owner, worker, *, fixture_voice=False, pose_factory=None):
        self.source_model = model
        self.host, self.owner = host, owner
        self.origin = "https://" + host
        self.worker = worker
        self.fixture_voice = fixture_voice
        self.pose_factory = pose_factory
        self.nonce = uuid4().bytes
        self.pi = LocalWorkout(SquatDevelopment(reps=30, sets=1, split_voice=True))
        self.model = None
        self.start_requested = self.dialogue = False
        self.lease = self.last_frame = self.deadline = None

    def clock(self):
        return (self.paused_at if self.paused_at is not None else monotonic()) - self.pause_elapsed

    def open(self, reps, full=False, *, sets=4):
        if self.lease and monotonic() - self.last_frame < LEASE_SECONDS:
            raise PiRejected()
        self.release()
        if self.model is None:
            factory = self.pose_factory or PiSquatPose
            self.model = factory(self.source_model, direct_view=True, frontal_profile=True, replay_near_edge=True)
        self.full, self.paused_at, self.pause_elapsed = full, None, 0.0
        self.dialogue = full and self.fixture_voice
        self.start_requested = not self.dialogue
        sets = sets if full else 1
        app = SquatDevelopment(self.model, reps=reps, sets=sets, clock=self.clock, split_voice=True, replay_tracking=True)
        capture = str(uuid4())
        app.dispatch("/v1/preview", {"generation": capture})
        app.dispatch("/v1/squatting", {"generation": capture})
        if self.start_requested:
            app.dispatch("/v1/control/save-plan", {"generation": capture, "sets": sets, "reps": reps,
                         "revision": app.status()["workout"]["revision"]})
        self.pi.app = app
        self.pi.voice = self.voice = VoiceLane(self.pi, self.worker.transcribe,
                                             self.worker.interpret, self.worker.synthesize)
        self.lease, self.last_frame = capture, monotonic()
        self.deadline = self.last_frame + MAX_SECONDS + LEASE_SECONDS
        return {"capture": capture, "dialogue": self.dialogue}

    def authorize_frame(self):
        if not self.lease or self.deadline <= monotonic():
            raise PiRejected()

    def progress(self, frame):
        status = self.pi.status()
        workout = status["workout"]
        if workout["can_begin"] and self.start_requested and workout["accepted_plan"]:
            sets, reps = workout["accepted_plan"]
            status = self.pi.call("control/begin", "manual", sets=sets, reps=reps, revision=workout["revision"])
        return {**frame, **self.summary(status)}

    def summary(self, status=None):
        status = self.pi.status() if status is None else status
        return {"workout": self.view(status), "total_reps": sum(status["completed_sets"]) + status["current_reps"],
                "completed_sets": status["completed_sets"], "paused": self.paused_at is not None,
                "start_requested": self.start_requested and status["workout"]["stage"] in
                {"waiting_plan", "waiting_readiness"}}

    def view(self, status):
        data = PhoneServer.view(self, status)
        data["replay_view"] = self.model.angle_profile.mode if self.model and hasattr(self.model, "angle_profile") else None
        if data["connected"] and not data["vision_ready"]:
            checks = status["workout"]["checks"]
            for name in ("video", "body", "center", "light", "blur", "landmarks"):
                row = checks[name]
                if row["state"] == "green":
                    continue
                if name == "landmarks" and row["reason"] == ANGLE_SETUP:
                    data["counting_status"] = "Person detected. Checking the standing angle before counting."
                else:
                    data["counting_status"] = (row["reason"].replace("frames from the glasses", "video frames")
                                               .replace("Step into the camera view", "The replay needs a clear view")
                                               .replace("your head and shoes", "the person's head and shoes"))
                break
            else:
                data["counting_status"] = "Waiting for a few consecutive usable video frames."
        return data

    def enable_audio(self, spoken_count):
        status = self.pi.status()
        stage = status["workout"]["stage"]
        if self.voice.suspended or stage not in {"waiting_plan", "waiting_readiness", "active", "rest"}:
            raise PiRejected()
        self.voice.spoken_count = spoken_count
        if self.voice.epoch is None:
            self.voice.enable(playback_only=not self.dialogue)
            if not self.dialogue:
                event = self.pi.app.session.event("setup", REPLAY_OPENING)
                self.voice.queue_comment(status, event, replay_opening=True)
        return self.voice.state()

    def request_start(self, sets, reps, revision):
        workout = self.pi.status()["workout"]
        if workout["manual_start_pending"] and workout["accepted_plan"] == (sets, reps):
            self.pi.app.guided.check_revision(revision)
        else:
            self.pi.call("control/begin", "control", revision=revision, sets=sets, reps=reps, when_framed=True)
        self.start_requested = True
        self.dialogue = False

    def set_paused(self, pause):
        if not self.full or self.pi.app.guided.stage not in {"active", "rest"}:
            raise PiRejected()
        if pause and self.paused_at is None:
            self.paused_at = monotonic()
            self.voice.suspended = True
            self.voice.comments.clear()
            self.pi.app.guided.suspend_replay()
        elif not pause and self.paused_at is not None:
            self.pause_elapsed += monotonic() - self.paused_at
            self.paused_at = None
            self.voice.suspended = False
            self.last_frame = monotonic()
        return self.summary()

    def release(self):
        # Callers hold replay.pi.lock. Leases and queued audio are discarded
        # together with the test workout. Keep only final counts for this reply.
        count = None
        if self.lease:
            status = self.pi.status()
            count = sum(status["completed_sets"]) + status["current_reps"]
        self.lease = self.last_frame = self.deadline = self.paused_at = None
        self.start_requested = self.dialogue = False
        self.pi.app = SquatDevelopment(reps=30, sets=1, split_voice=True)
        self.pi.voice = self.voice = None
        if self.model:
            self.model.reset()
        return count


class ReplayPage(PhonePage):
    preview_get_paths = PhonePage.preview_get_paths | {"/api/preview-bootstrap", "/replay/catalogue"} | ASSET_PATHS
    preview_post_headers = PhonePage.preview_post_headers | REPLAY_PREVIEW_POST_HEADERS

    def end_headers(self):
        if getattr(self, "is_replay", False):
            self.add_preview_cors()
            self.send_header("Permissions-Policy", "camera=(), microphone=()")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-PT-Revision", "pt-plus-short-finish-1")
            super(PhonePage, self).end_headers()
        else:
            super().end_headers()

    def respond(self, code, body, media="text/html; charset=utf-8"):
        if getattr(self, "replay_document", False):
            # Limit blob video to this page. Reuse the base headers for the live UI.
            self.send_response(code)
            for name, value in {
                "Content-Type": media,
                "Content-Length": str(len(body)),
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Cross-Origin-Resource-Policy": "same-origin",
                "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; "
                                           "connect-src 'self'; media-src blob:; frame-ancestors 'none'; base-uri 'none'",
            }.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)
        else:
            super().respond(code, body, media)

    def html(self, code, view, message="", draft=None):
        if self.command != "GET":
            return super().html(code, view, message, draft)
        # Reuse the live HTML exactly, adding only the optional source navigation.
        from mirrorcoach.pi_squat_browser import page
        markup = page(view, message, draft, phone_camera=True).replace(
            "{{VOICE_KEY}}", self.server.nonce.hex())
        markup = markup.replace('<section class="camera-panel"', '<nav class="actions" aria-label="Video source">'
                                '<a href="/replay">Upload video</a></nav><section class="camera-panel"', 1)
        self.respond(code, markup.encode())

    def do_GET(self):
        if self.path == "/api/preview-bootstrap":
            if not self.preview_request():
                return self.json_response(403, {})
            return self.json_response(200, {
                "voice_session": self.server.nonce.hex(),
                "replay_session": self.server.replay.nonce.hex(),
                "revision": self.server.git_revision,
            })
        if self.path not in {"/replay", "/replay/", "/replay.js", "/replay.css", "/replay/catalogue"} | ASSET_PATHS:
            return super().do_GET()
        self.is_replay = True
        if not self.host_valid():
            return self.json_response(403, {})
        if self.path in {"/replay", "/replay/"}:
            self.replay_document = True
            return self.respond(200, (HERE / "replay.html").read_text().replace(
                "{{REPLAY_KEY}}", self.server.replay.nonce.hex()).encode())
        if self.path == "/replay.js":
            return self.respond(200, (HERE / "replay.js").read_bytes(), "text/javascript; charset=utf-8")
        if self.path == "/replay.css":
            return self.respond(200, (HERE / "replay.css").read_bytes(), "text/css; charset=utf-8")
        if self.path == "/replay/catalogue":
            return self.json_response(200, {url: item for url, item in CATALOGUE.items()
                                            if item["path"] in self.server.assets})
        movie = self.server.assets.get(self.path)
        if movie:
            return self.respond(200, movie, "video/mp4")
        return self.json_response(404, {})

    def do_POST(self):
        if not self.path.startswith("/replay/"):
            return super().do_POST()
        self.is_replay = True
        parent = self.server
        lane = parent.replay
        if (not self.host_valid() or not self.post_origin_valid()
                or self.headers.get_all("X-PT-Replay") != [lane.nonce.hex()]):
            return self.json_response(403, {})
        action = self.path.removeprefix("/replay/")
        if action == "open":
            return self.open_replay(parent, lane)
        if action not in {"frame", "close", "voice-enable", "voice-state", "voice-cue", "voice-ended", "voice-cancel",
                           "voice-request", "voice-arm", "voice-capture", "pause", "resume", "next-set",
                           "save-plan", "begin", "finish"}:
            return self.json_response(404, {})
        try:
            if action.startswith("voice-"):
                return self.replay_voice(lane, action)
            with lane.pi.lock:
                lane.authorize_frame()
                if self.headers.get_all("X-PT-Capture") != [lane.lease]:
                    raise PiRejected()
                if action == "close":
                    if self.headers.get_all("Content-Length") != ["0"] or self.headers.get("Transfer-Encoding"):
                        raise PiRejected()
                    return self.json_response(200, {"total_reps": lane.release()})
                if action != "frame":
                    return self.replay_control(lane, action)
                if lane.paused_at is not None:
                    raise PiRejected()
                replay_path = self.path
                self.server, self.path = lane, "/camera/frame"
                try:
                    result = lane.progress(super().handle_camera())
                finally:
                    self.server, self.path = parent, replay_path
                return self.json_response(200, result)
        except (OSError, PiRejected, ValueError):
            return self.json_response(409, {"message": "The test capture ended or the Pi rejected the frame. Start a new replay."})

    def open_replay(self, parent, lane):
        reps = self.headers.get_all("X-PT-Reps")
        mode = self.headers.get_all("X-PT-Replay-Mode", ["count"])
        sets = self.headers.get_all("X-PT-Sets", ["4" if mode == ["workout"] else "1"])
        if (self.headers.get_all("Content-Length") != ["0"] or self.headers.get("Transfer-Encoding")
                or mode not in (["count"], ["workout"]) or len(sets) != 1 or re.fullmatch(r"[1-8]", sets[0]) is None
                or len(reps) != 1 or re.fullmatch(r"(?:[1-9]|[12][0-9]|30)", reps[0]) is None):
            return self.json_response(400, {"message": "Choose 1–8 sets and 1–30 reps per set."})
        try:
            with parent.pi.lock, lane.pi.lock:
                if parent.lease:
                    raise PiRejected()
                result = lane.open(int(reps[0]), full=mode == ["workout"], sets=int(sets[0]))
            return self.json_response(200, result)
        except (OSError, PiRejected, ValueError):
            return self.json_response(409, {"message": "A source is already running or the Pi is unavailable."})

    def replay_control(self, lane, action):
        if not lane.full or self.headers.get("Transfer-Encoding") is not None:
            raise PiRejected()
        if action in {"pause", "resume"} and self.headers.get_all("Content-Length") == ["0"]:
            return self.json_response(200, lane.set_paused(action == "pause"))
        if lane.paused_at is not None:
            raise PiRejected()
        sizes = self.headers.get_all("Content-Length", [])
        if len(sizes) != 1 or re.fullmatch(r"[1-9][0-9]?", sizes[0]) is None:
            raise PiRejected()
        transform = re.fullmatch(rb"([0-9]+)(?: ([1-8]) ([0-9]{1,2}))?", self.rfile.read(int(sizes[0])))
        if transform is None:
            raise PiRejected()
        revision = int(transform[1])
        if action == "begin" and transform[2] is not None:
            lane.request_start(int(transform[2]), int(transform[3]), revision)
        elif action == "save-plan" and transform[2] is not None:
            lane.pi.call("control/save-plan", "control", revision=revision,
                         sets=int(transform[2]), reps=int(transform[3]))
        elif action == "next-set" and transform[2] is None:
            app = lane.pi.app
            events = app.guided.advance_set_from_replay(revision, app.clock(), app.session)
            lane.voice.observe_events(app.snapshot(app.clock(), events))
        elif action == "finish" and transform[2] is None:
            lane.pi.call("control/finish", "control", revision=revision)
        else:
            raise PiRejected()
        return self.json_response(200, lane.summary())

    def replay_voice(self, lane, action):
        # Snapshot this lease; never let stale audio actions reach a newer run.
        with lane.pi.lock:
            lane.authorize_frame()
            voice = lane.voice
            if self.headers.get_all("X-PT-Capture") != [lane.lease]:
                raise PiRejected()
            if action == "voice-state":
                if self.headers.get_all("Content-Length") != ["0"] or self.headers.get("Transfer-Encoding"):
                    raise PiRejected()
                return self.json_response(200, voice.state())
        size = self.headers.get_all("Content-Length")
        if len(size) != 1 or re.fullmatch(r"[0-9]{1,6}", size[0]) is None or self.headers.get("Transfer-Encoding"):
            raise PiRejected()
        length = int(size[0])
        if action in {"voice-request", "voice-arm", "voice-capture"}:
            if not lane.full or not lane.fixture_voice:
                raise PiRejected()
            prompt = self.headers.get("X-Voice-Prompt")
            if action == "voice-request" and not length:
                return self.json_response(200, voice.open_request())
            if action == "voice-arm" and not length:
                return self.json_response(200, voice.arm_reply(prompt))
            if (action != "voice-capture" or not 0 < length <= MAX_PCM_BYTES
                    or self.headers.get_all("Content-Type") != ["application/octet-stream"]):
                raise PiRejected()
            pcm = self.rfile.read(length)
            if len(pcm) != length:
                raise PiRejected()
            return self.json_response(200, voice.capture(prompt, pcm, self.headers.get("X-Voice-Turn")))
        if action == "voice-enable" and length == 0:
            with lane.pi.lock:
                if voice is not lane.voice:
                    raise PiRejected()
                state = lane.enable_audio(self.headers.get_all("X-PT-Spoken-Count", ["yes"]) == ["yes"])
            return self.json_response(200, state)
        if not 1 <= length <= 12:
            raise PiRejected()
        raw = self.rfile.read(length)
        if len(raw) != length or not raw.isdigit():
            raise PiRejected()
        cue = int(raw)
        if action == "voice-cue":
            audio = voice.fetch_cue(cue)
            with lane.pi.lock:
                if voice is not lane.voice:
                    raise PiRejected()
            return self.respond(200, audio, "audio/wav")
        if action == "voice-ended":
            return self.json_response(200, voice.ended(cue))
        return self.json_response(200, voice.cancel(cue))


class ReplaySite(PhoneServer):
    def __init__(self, app, model, host, owner, lifetime, worker, assets, *, fixture_voice=False,
                 browser_preview_origin=None, revision=None):
        self.replay = ReplayLane(model, host, owner, worker, fixture_voice=fixture_voice)
        super().__init__(app, host, owner, lifetime, worker, browser_preview_origin=browser_preview_origin,
                         revision=revision)
        self.RequestHandlerClass = ReplayPage
        self.assets = assets

    def open_camera(self):
        with self.replay.pi.lock:
            if self.replay.lease:
                self.replay.release()
            return super().open_camera()

    def tick_sources(self):
        with self.pi.lock:
            if self.lease and monotonic() - self.last_frame >= LEASE_SECONDS:
                self.close_camera()
        with self.replay.pi.lock:
            if self.replay.lease and (monotonic() >= self.replay.deadline
                    or self.replay.paused_at is None and monotonic() - self.replay.last_frame >= LEASE_SECONDS):
                self.replay.release()

    def server_close(self):
        super().server_close()
        with self.replay.pi.lock:
            if self.replay.model:
                self.replay.model.close()
