"""One private, owner-authenticated phone camera workout. Frames stay in RAM."""

import argparse
from base64 import b64encode
from binascii import Error
from hashlib import sha256
from http.server import ThreadingHTTPServer
import hmac
import json
from pathlib import Path
import re
from struct import Struct
import subprocess
from threading import BoundedSemaphore, RLock
import sys
from time import monotonic
from urllib.parse import urlsplit
from uuid import uuid4

from mirrorcoach.pi_squat_browser import ACTIONS, ControlPage, PiRejected, display_state, page
from mirrorcoach.pi_squat_pose import PiSquatPose
from mirrorcoach.pi_squat_service import MAX_JPEG, SquatDevelopment
from browser_voice import VoiceLane
from split_workout_voice import MAX_PCM_BYTES


LIVE_FRAMES_TYPE = "application/vnd.ptplus.live-frames"
LIVE_MAX_FRAMES = 3
LIVE_FRAME_HEADER = Struct(">II")
CONTENT_TYPE = frozenset({"content-type"})
LIVE_CAMERA_KEYS = CONTENT_TYPE | {"x-pt-capture"}
LIVE_VOICE_KEYS = CONTENT_TYPE | {"x-voice-session"}
LIVE_PREVIEW_POST_HEADERS = {
    **dict.fromkeys(ACTIONS, CONTENT_TYPE),
    **dict.fromkeys(("/camera/switch", "/camera/close"), LIVE_CAMERA_KEYS),
    "/camera/open": CONTENT_TYPE,
    "/camera/frame": LIVE_CAMERA_KEYS | {"x-pt-sequence", "x-pt-frame-time", "x-pt-landmarks"},
    **dict.fromkeys(("/voice/" + action for action in (
        "enable", "mic", "mute", "count", "request", "retry-plan", "cue", "ended", "cancel",
    )), LIVE_VOICE_KEYS),
    "/voice/arm": LIVE_VOICE_KEYS | {"x-voice-prompt", "x-voice-mode"},
    "/voice/capture": LIVE_VOICE_KEYS | {"x-voice-prompt", "x-voice-turn"},
}
DNS_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
GIT_SHA = re.compile(r"[0-9a-f]{40}")


def exact_https_origin(value):
    """Accept the canonical HTTPS Origin a browser actually serializes."""
    try:
        parsed = urlsplit(value)
        host, port = parsed.hostname, parsed.port
    except ValueError as exc:
        raise ValueError("Expected one exact HTTPS DNS origin") from exc
    if (parsed.scheme != "https" or not host or "." not in host or len(host) > 253
            or not all(DNS_LABEL.fullmatch(label) for label in host.split("."))
            or not re.search(r"[a-z]", host.rsplit(".", 1)[-1])
            or port in {0, 443}
            or value != "https://" + host + (f":{port}" if port else "")):
        raise ValueError("Expected one exact HTTPS DNS origin")
    return value


def git_sha(value):
    if not GIT_SHA.fullmatch(value):
        raise ValueError("Expected a full lowercase Git SHA")
    return value


class LocalWorkout:
    def __init__(self, app):
        self.app = app
        self.lock = RLock()
        self.voice = None

    def status(self):
        with self.lock:
            return self.app.status()

    def request(self, path, body):
        try:
            with self.lock:
                result = self.app.dispatch(path, body)
                if self.voice is not None and "events" in result:
                    self.voice.observe_events(result)
                return result
        except (ValueError, TypeError, KeyError, OSError, Error) as exc:
            raise PiRejected() from exc

    def call(self, action, role, **body):
        # Private gateway method. The browser is still restricted to declared routes.
        with self.lock:
            return self.request("/v1/" + action, {"generation": self.app.session.generation, **body})


class PhoneServer(ThreadingHTTPServer):
    request_queue_size = 3
    daemon_threads = True

    def __init__(self, app, host, owner, lifetime, worker, *, browser_preview_origin=None, revision=None):
        self.origin = "https://" + host
        self.browser_preview_origin = (exact_https_origin(browser_preview_origin)
                                       if browser_preview_origin is not None else None)
        self.git_revision = git_sha(revision) if revision is not None else None
        if self.browser_preview_origin and (not self.git_revision or self.browser_preview_origin == self.origin):
            raise ValueError("Preview access requires a distinct HTTPS origin and full Git SHA")
        self.pi = LocalWorkout(app)
        self.voice = None
        if not app.manual_counting:
            self.voice = self.pi.voice = VoiceLane(self.pi, worker.transcribe, worker.interpret, worker.synthesize,
                                                  plan_asr=worker.transcribe_plan)
        self.slots = BoundedSemaphore(8)
        self.host = host
        self.owner = owner
        self.nonce = uuid4().bytes
        self.lease = None
        self.last_frame = None
        self.expires = monotonic() + lifetime
        self.last_view = None
        super().__init__(("127.0.0.1", 0), PhonePage)
        self.timeout = .5

    def process_request(self, request, client_address):
        if self.slots.acquire(blocking=False):
            super().process_request(request, client_address)
        else:
            self.shutdown_request(request)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(2)
        return connection, address

    def token(self, status):
        state = f"{status['generation']}:{status['workout']['revision']}"
        return hmac.new(self.nonce, state.encode(), sha256).hexdigest()

    def view(self, status):
        data = display_state(status)
        data["workout_id"] = status["workout"]["workout_id"]
        data["total_reps"] = sum(status["completed_sets"]) + status["current_reps"]
        data["connected"] = self.lease is not None
        data["ticket"] = self.token(status)
        if getattr(self, "git_revision", None):
            data["git_revision"] = self.git_revision
        data["continuous_counting"] = self.pi.app.continuous_counting
        if data["continuous_counting"]:
            data["can_begin"] = data["can_begin"] and data["connected"]
            data["count_ready"] = data["connected"] and status["count_armed"]
        if self.pi.app.manual_counting:
            data["counting_status"] = (
                "Camera off" if not data["connected"]
                else "Looking for visible squat movement." if not data["motion_ready"]
                else "Counting squats." if data["stage"] == "active"
                else "Squat tracking ready."
            )
            if data["continuous_counting"] and data["connected"] and data["stage"] == "active":
                data["counting_status"] = "" if data["count_ready"] else "Stand upright in view to start counting."
            data["checks"] = data["checks"][:6]
            for item in data["checks"]:
                if item["label"] == "Full body in frame":
                    item["label"] = "Person in view"
        elif not data["connected"]:
            data["counting_status"] = "Camera off"
        elif data["camera_reacquiring"]:
            data["counting_status"] = "Stand upright with your head and shoes in view to resume counting."
        elif data["stage"] == "active" and data["motion_ready"]:
            data["counting_status"] = "Counting. Stand fully upright between reps."
        elif not data["vision_ready"]:
            checks = [item["label"] for item in data["checks"][:6] if item["state"] != "green"]
            data["counting_status"] = ("Waiting for " + ", ".join(checks).lower()) if checks else "Checking the squat view"
        elif data["voice_start_pending"]:
            data["counting_status"] = "Plan saved. Starting automatically."
        elif data["stage"] == "waiting_readiness":
            data["counting_status"] = "Framing ready. Confirm start before squatting."
        else:
            data["counting_status"] = "Framing ready. Watch the workout status above."
        for item in data["checks"]:
            if item["label"] == "Body landmarks":
                item["label"] = "Squat tracking landmarks"
            elif item["label"] == "Glasses audio output":
                item["label"] = "Audio playback"
                if item["state"] != "green":
                    item["reason"] = "Enable coach audio for speaker playback, or read the on-screen cues."
            elif item["label"] == "Microphone availability" and item["state"] != "green":
                item["reason"] = "Enable the microphone when you want to reply."
            item["reason"] = (item["reason"].replace("frames from the glasses", "frames from the camera")
                              .replace("Hold the glasses steady", "Keep the camera steady")
                              .replace("Keep the phone on its stand", "Keep the camera steady"))
        return data

    def open_camera(self):
        if self.lease and monotonic() - self.last_frame < 8:
            raise PiRejected()
        self.lease = str(uuid4())
        self.last_frame = monotonic()
        self.pi.request("/v1/preview", {"generation": self.lease})
        return {"capture": self.lease, "workout": self.view(self.pi.status())}

    def switch_camera(self):
        self.lease = str(uuid4())
        self.last_frame = monotonic()
        self.pi.request("/v1/preview", {"generation": self.lease})
        self.pi.app.session.settle_after_lens_switch()
        if self.voice and self.voice.epoch:
            self.pi.call("phone-checks", "relay", checks={"audio": {
                "state": "green", "reason": "Phone playback is enabled.",
            }})
        return {"capture": self.lease, "workout": self.view(self.pi.status())}

    def close_camera(self):
        self.lease = self.last_frame = None
        self.pi.app.session.suspend_camera()
        self.pi.app.guided.checks.reset_camera()
        guided = self.pi.app.guided
        if guided.voice_start_pending:
            guided.camera_replaced("Camera stopped. Choose a plan after reconnecting.")
        else:
            guided.clear_start_request("Camera stopped. Tap Continue without voice again after reconnecting.")


class PhonePage(ControlPage):
    allow_queued_start = True
    protocol_version = "HTTP/1.0"

    @property
    def media_policy(self):
        pi = getattr(self.server, "pi", None)
        return "media-src 'self' blob:; " if pi and pi.app.manual_counting else ""

    def setup(self):
        super().setup()
        self.close_connection = True

    preview_get_paths = frozenset({"/api/status", "/voice/state"})
    preview_post_headers = LIVE_PREVIEW_POST_HEADERS

    def owner_host_valid(self):
        return (self.headers.get_all("Host") == [self.server.host]
                and self.headers.get_all("Tailscale-User-Login") == [self.server.owner])

    def preview_headers(self, method):
        if method == "GET" and self.path in self.preview_get_paths:
            return frozenset()
        if method == "POST":
            return self.preview_post_headers.get(self.path)
        return None

    def preview_request(self, method=None):
        origin = self.server.browser_preview_origin
        return bool(origin and self.owner_host_valid()
                    and self.headers.get_all("Origin") == [origin]
                    and self.preview_headers(method or self.command) is not None)

    def host_valid(self):
        if self.preview_request():
            return True
        return (self.owner_host_valid()
                and self.headers.get_all("Origin") in (None, [self.server.origin])
                and self.headers.get("Sec-Fetch-Site") not in {"cross-site", "same-site"})

    def get_origin_valid(self):
        return self.preview_request() or super().get_origin_valid()

    def post_origin_valid(self):
        return self.preview_request() or super().post_origin_valid()

    def add_preview_cors(self):
        if not self.server.browser_preview_origin:
            return
        if self.command == "OPTIONS":
            self.send_header("Vary", "Origin, Access-Control-Request-Method, Access-Control-Request-Headers, "
                             "Access-Control-Request-Private-Network")
            if getattr(self, "preview_preflight_accepted", False):
                self.send_header("Access-Control-Allow-Origin", self.server.browser_preview_origin)
        elif self.preview_headers(self.command) is not None:
            self.send_header("Vary", "Origin")
            if self.preview_request():
                self.send_header("Access-Control-Allow-Origin", self.server.browser_preview_origin)

    def do_OPTIONS(self):
        methods = self.headers.get_all("Access-Control-Request-Method", [])
        requested = self.headers.get_all("Access-Control-Request-Headers", [])
        private = self.headers.get_all("Access-Control-Request-Private-Network")
        if (len(methods) != 1 or not self.preview_request(methods[0])
                or len(requested) > 1 or private not in (None, ["true"])):
            return self.json_response(403, {})
        headers = [name.strip().lower() for name in requested[0].split(",")] if requested else []
        if len(headers) != len(set(headers)) or not set(headers) <= self.preview_headers(methods[0]):
            return self.json_response(403, {})
        self.preview_preflight_accepted = True
        self.send_response(204)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Methods", methods[0])
        if headers:
            self.send_header("Access-Control-Allow-Headers", ", ".join(sorted(headers)))
        if private:
            self.send_header("Access-Control-Allow-Private-Network", "true")
        self.end_headers()

    def end_headers(self):
        self.add_preview_cors()
        pi = getattr(self.server, "pi", None)
        microphone = "()" if pi and pi.app.manual_counting and not getattr(self, "is_replay", False) else "(self)"
        self.send_header("Permissions-Policy", f"camera=(self), microphone={microphone}")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-PT-Revision", "pt-plus-voice-setup-recovery-1")
        super().end_headers()

    def html(self, code, view, message="", draft=None):
        if self.command == "POST":
            self.json_response(code, {"view": view, "message": message})
        else:
            self.respond(code, page(view, message, draft, phone_camera=True,
                                    manual_camera=self.server.pi.app.manual_counting).replace(
                "{{VOICE_KEY}}", self.server.nonce.hex()).encode())

    def action_success(self):
        self.json_response(200, {"view": self.server.view(self.server.pi.status()), "message": ""})

    def json_response(self, code, value):
        self.respond(code, json.dumps(value).encode(), "application/json")

    def do_GET(self):
        if not self.host_valid():
            return self.json_response(403, {"message": "Open the private link while connected to your Tailscale account."})
        if self.path in {"/camera.js", "/voice-browser.js", "/voice-worklet.js", "/captions.js", "/live-count.js"}:
            return self.respond(200, Path(__file__).with_name(self.path[1:]).read_bytes(), "text/javascript; charset=utf-8")
        if self.path in {"/squat-counts.mp3", "/coach-transition-also.mp3", "/coach-correction-stance.mp3",
                         "/coach-correction-hip.mp3", "/coach-correction-torso.mp3"}:
            return self.respond(200, Path(__file__).with_name(self.path[1:]).read_bytes(), "audio/mpeg")
        if self.path == "/voice/state":
            if self.server.voice is None:
                return self.json_response(404, {"message": "Live workouts use the on-screen controls."})
            return self.json_response(200, self.server.voice.state())
        return super().do_GET()

    def do_POST(self):
        if not self.host_valid() or not self.post_origin_valid():
            return self.json_response(403, {"message": "Open the workout from its private page."})
        if self.path.startswith("/voice/"):
            return self.handle_voice()
        if self.path not in {"/camera/open", "/camera/frame", "/camera/close", "/camera/switch"}:
            with self.server.pi.lock:
                if (self.path in {"/save-plan", "/begin"} and self.server.pi.app.manual_counting
                        and self.server.lease is None):
                    message = ("Enable the camera first." if self.server.pi.app.continuous_counting
                               else "Enable the camera first, then save setup.")
                    return self.json_response(409, {"view": self.server.view(self.server.pi.status()),
                                                    "message": message})
                return super().do_POST()
        try:
            with self.server.pi.lock:
                result = self.handle_camera()
        except (ValueError, PiRejected, OSError):
            return self.json_response(409, {"message": "The camera request was rejected. Stop and enable the camera again."})
        self.json_response(200, result)

    def handle_voice(self):
        lane = self.server.voice
        if lane is None:
            return self.json_response(404, {"message": "Live workouts use the on-screen controls."})
        try:
            if (self.headers.get_all("X-Voice-Session") != [self.server.nonce.hex()]
                    or self.headers.get("Transfer-Encoding") is not None):
                return self.json_response(403, {})
            sizes = self.headers.get_all("Content-Length", [])
            if len(sizes) != 1 or re.fullmatch(r"[0-9]{1,6}", sizes[0]) is None or int(sizes[0]) > MAX_PCM_BYTES:
                raise ValueError()
            size = int(sizes[0])
            body = self.rfile.read(size)
            if len(body) != size:
                raise ValueError()
            action = self.path.removeprefix("/voice/")
            if action != "mute" and self.server.lease is None:
                return self.json_response(409, {"message": "Enable the camera to connect the coach. You can use Test speaker now."})
            if action == "enable" and not body:
                return self.json_response(200, lane.enable())
            if action == "mic" and body in (b"on", b"off") and lane.epoch is not None:
                self.server.pi.call("phone-checks", "relay", checks={"microphone": {
                    "state": "green" if body == b"on" else "unknown",
                    "reason": "Microphone is enabled for replies." if body == b"on" else "Microphone is off.",
                }})
                return self.json_response(200, {})
            if action == "mute" and not body:
                return self.json_response(200, lane.mute())
            if action == "count" and body in (b"on", b"off"):
                lane.spoken_count = body == b"on"
                return self.json_response(200, {})
            if action == "request" and not body:
                return self.json_response(200, lane.open_request())
            if action == "retry-plan" and not body:
                return self.json_response(200, lane.retry_plan())
            if action == "arm" and not body:
                mode = self.headers.get_all("X-Voice-Mode", ["manual"])
                if mode not in (["manual"], ["automatic"]):
                    raise ValueError()
                return self.json_response(200, lane.arm_reply(self.headers.get("X-Voice-Prompt"),
                                                               automatic=mode == ["automatic"]))
            if action == "capture" and self.headers.get_all("Content-Type") == ["application/octet-stream"]:
                return self.json_response(200, lane.capture(self.headers.get("X-Voice-Prompt"), body,
                                                            self.headers.get("X-Voice-Turn")))
            if action in {"cue", "ended", "cancel"} and 0 < size <= 16 and body.isdigit():
                cue = int(body)
                if action == "cue":
                    return self.respond(200, lane.fetch_cue(cue), "audio/wav")
                if action == "cancel":
                    return self.json_response(200, lane.cancel(cue))
                return self.json_response(200, lane.ended(cue))
            raise ValueError()
        except OSError:
            self.json_response(503, {"message": "Mac voice worker did not respond."})
        except (ValueError, PiRejected, RuntimeError) as error:
            detail = str(error)
            permitted = {"This recording turn expired", "No fresh listening window", "Tap Reply before confirming"}
            self.json_response(409, {"message": detail + "." if detail in permitted else "Voice could not confirm this step."})

    def handle_camera(self, *, maximum_frame_seconds=None):
        lengths = self.headers.get_all("Content-Length", [])
        if self.headers.get("Transfer-Encoding") or len(lengths) != 1 or re.fullmatch(r"\d{1,6}", lengths[0]) is None:
            raise ValueError()
        length = int(lengths[0])
        if self.path == "/camera/open" and length == 0:
            return self.server.open_camera()
        lease = self.headers.get_all("X-PT-Capture")
        if self.server.lease is None or lease != [self.server.lease]:
            raise ValueError()
        if self.path == "/camera/switch" and length == 0:
            return self.server.switch_camera()
        if self.path == "/camera/close" and length == 0:
            self.server.close_camera()
            return {}
        if (self.path != "/camera/frame" or not 0 < length <= MAX_JPEG
                or monotonic() - self.server.last_frame >= 8):
            raise ValueError()
        content_type = self.headers.get_all("Content-Type")
        if (content_type == [LIVE_FRAMES_TYPE] and maximum_frame_seconds is None
                and self.server.pi.app.continuous_counting):
            return self.handle_live_frames(length)
        if content_type != ["image/jpeg"] or self.headers.get_all("X-PT-Landmarks") is not None:
            raise ValueError()
        sequence = self.headers.get("X-PT-Sequence", "")
        clock = self.headers.get("X-PT-Frame-Time", "")
        if re.fullmatch(r"[0-9]{1,8}", sequence) is None or re.fullmatch(r"[0-9]{1,8}\.[0-9]{3}", clock) is None:
            raise ValueError()
        seconds = float(clock)
        if maximum_frame_seconds is not None and seconds > maximum_frame_seconds:
            raise ValueError()
        image = self.rfile.read(length)
        if len(image) != length:
            raise ValueError()
        return self.process_jpeg_frame(self.server, int(sequence), seconds, image)

    def handle_live_frames(self, length):
        sequences = self.headers.get_all("X-PT-Sequence", [])
        landmarks = self.headers.get_all("X-PT-Landmarks")
        if (landmarks not in (None, ["1"])
                or len(sequences) != 1 or re.fullmatch(r"[0-9]{1,8}", sequences[0]) is None
                or self.headers.get_all("X-PT-Frame-Time") is not None
                or self.headers.get_all("Content-Encoding") is not None):
            raise ValueError()
        first_sequence = int(sequences[0])
        session = self.server.pi.app.session
        if first_sequence != session.sequence + 1:
            raise ValueError()
        packet = self.rfile.read(length)
        if len(packet) != length:
            raise ValueError()

        frames = []
        offset = 0
        last_seconds = session.frame_time
        # Validate every boundary and timestamp before any image affects the workout.
        while offset < length:
            if len(frames) == LIVE_MAX_FRAMES or length - offset < LIVE_FRAME_HEADER.size:
                raise ValueError()
            capture_ms, size = LIVE_FRAME_HEADER.unpack_from(packet, offset)
            offset += LIVE_FRAME_HEADER.size
            seconds = capture_ms / 1000
            end = offset + size
            if size < 4 or end > length or last_seconds is not None and seconds <= last_seconds:
                raise ValueError()
            image = packet[offset:end]
            if not image.startswith(b"\xff\xd8") or not image.endswith(b"\xff\xd9"):
                raise ValueError()
            frames.append((seconds, image))
            offset, last_seconds = end, seconds
        if first_sequence + len(frames) - 1 > 99_999_999:
            raise ValueError()
        session.check_frame(self.server.lease, first_sequence, frames[0][0])
        return {"frames": [self.process_jpeg_frame(self.server, first_sequence + index, seconds, image,
                                                  include_landmarks=landmarks is not None)
                           for index, (seconds, image) in enumerate(frames)]}

    @staticmethod
    def process_jpeg_frame(server, sequence, seconds, image, *, include_landmarks=False):
        payload = {"generation": server.lease, "sequence": sequence,
                   "seconds": seconds, "jpeg": b64encode(image).decode()}
        if include_landmarks:
            payload["include_landmarks"] = True
        status = server.pi.request("/v1/frame", payload)
        server.last_frame = monotonic()
        row = {"sequence": status["sequence"], "workout": server.view(status), "events": status["events"]}
        if "correction_evidence" in status:
            row["correction_evidence"] = status["correction_evidence"]
        if include_landmarks:
            row["landmarks"] = status["landmarks"]
        return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--duration", type=int, default=1200)
    args = parser.parse_args()
    tailnet = json.loads(subprocess.check_output(["tailscale", "status", "--json"], timeout=3))
    host = tailnet["Self"]["DNSName"].rstrip(".")
    owner = tailnet["User"][str(tailnet["Self"]["UserID"])]["LoginName"]
    if host not in tailnet.get("CertDomains", []) or not owner:
        raise SystemExit("A private Pi certificate and owner identity are required")
    model = PiSquatPose(args.model, direct_view=True, frontal_profile=True, browser_counting=True)
    try:
        app = SquatDevelopment(model, split_voice=True, phone_tracking=True,
                               manual_counting=True, continuous_counting=True)
        with PhoneServer(app, f"{host}:{args.port}", owner, args.duration, worker=None) as server:
            print(json.dumps({"origin": server.origin, "loopback": server.server_port}), flush=True)
            while monotonic() < server.expires:
                with server.pi.lock:
                    if server.lease and monotonic() - server.last_frame >= 8:
                        server.close_camera()
                server.handle_request()
    finally:
        model.close()


if __name__ == "__main__":
    main()
