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
import subprocess
from threading import BoundedSemaphore, RLock
import sys
from time import monotonic
from uuid import uuid4

from mirrorcoach.pi_squat_browser import ControlPage, PiRejected, display_state, page
from mirrorcoach.pi_squat_pose import PiSquatPose
from mirrorcoach.pi_squat_service import MAX_JPEG, SquatDevelopment
from browser_voice import VoiceLane
from mac_worker import MacClient
from split_workout_voice import MAX_PCM_BYTES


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

    def __init__(self, app, host, owner, lifetime, worker):
        self.pi = LocalWorkout(app)
        self.voice = self.pi.voice = VoiceLane(self.pi, worker.transcribe, worker.interpret, worker.synthesize,
                                              plan_asr=worker.transcribe_plan)
        self.slots = BoundedSemaphore(8)
        self.host, self.origin = host, "https://" + host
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
        data["connected"] = self.lease is not None
        data["ticket"] = self.token(status)
        if not data["connected"]:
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
        if self.voice.epoch:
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

    def setup(self):
        super().setup()
        self.close_connection = True

    def host_valid(self):
        return (self.headers.get_all("Host") == [self.server.host]
                and self.headers.get_all("Tailscale-User-Login") == [self.server.owner]
                and self.headers.get("Sec-Fetch-Site") not in {"cross-site", "same-site"})

    def end_headers(self):
        self.send_header("Permissions-Policy", "camera=(self), microphone=(self)")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-PT-Revision", "pt-plus-voice-setup-recovery-1")
        super().end_headers()

    def html(self, code, view, message="", draft=None):
        if self.command == "POST":
            self.json_response(code, {"view": view, "message": message})
        else:
            self.respond(code, page(view, message, draft, phone_camera=True).replace(
                "{{VOICE_KEY}}", self.server.nonce.hex()).encode())

    def action_success(self):
        self.json_response(200, {"view": self.server.view(self.server.pi.status()), "message": ""})

    def json_response(self, code, value):
        self.respond(code, json.dumps(value).encode(), "application/json")

    def do_GET(self):
        if not self.host_valid():
            return self.json_response(403, {"message": "Open the private link while connected to your Tailscale account."})
        if self.path in {"/camera.js", "/voice-browser.js", "/voice-worklet.js", "/captions.js"}:
            return self.respond(200, Path(__file__).with_name(self.path[1:]).read_bytes(), "text/javascript; charset=utf-8")
        if self.path == "/voice/state":
            return self.json_response(200, self.server.voice.state())
        return super().do_GET()

    def do_POST(self):
        if not self.host_valid() or self.headers.get_all("Origin") != [self.server.origin]:
            return self.json_response(403, {"message": "Open the workout from its private page."})
        if self.path.startswith("/voice/"):
            return self.handle_voice()
        if self.path not in {"/camera/open", "/camera/frame", "/camera/close", "/camera/switch"}:
            with self.server.pi.lock:
                return super().do_POST()
        try:
            with self.server.pi.lock:
                result = self.handle_camera()
        except (ValueError, PiRejected, OSError):
            return self.json_response(409, {"message": "The camera request was rejected. Stop and enable the camera again."})
        self.json_response(200, result)

    def handle_voice(self):
        lane = self.server.voice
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

    def handle_camera(self):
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
                or self.headers.get_all("Content-Type") != ["image/jpeg"]):
            raise ValueError()
        sequence = self.headers.get("X-PT-Sequence", "")
        clock = self.headers.get("X-PT-Frame-Time", "")
        if (re.fullmatch(r"[0-9]{1,8}", sequence) is None or re.fullmatch(r"[0-9]{1,8}\.[0-9]{3}", clock) is None
                or monotonic() - self.server.last_frame >= 8):
            raise ValueError()
        image = self.rfile.read(length)
        if len(image) != length:
            raise ValueError()
        status = self.server.pi.request("/v1/frame", {"generation": lease[0], "sequence": int(sequence),
                                                      "seconds": float(clock), "jpeg": b64encode(image).decode()})
        self.server.last_frame = monotonic()
        return {"sequence": status["sequence"], "workout": self.server.view(status), "events": status["events"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--duration", type=int, default=1200)
    args = parser.parse_args()
    voice = json.loads(sys.stdin.readline())
    tailnet = json.loads(subprocess.check_output(["tailscale", "status", "--json"], timeout=3))
    host = tailnet["Self"]["DNSName"].rstrip(".")
    owner = tailnet["User"][str(tailnet["Self"]["UserID"])]["LoginName"]
    if host not in tailnet.get("CertDomains", []) or not owner:
        raise SystemExit("A private Pi certificate and owner identity are required")
    model = PiSquatPose(args.model, direct_view=True, frontal_profile=True)
    try:
        app = SquatDevelopment(model, reps=6, sets=4, split_voice=True, phone_tracking=True,
                               auto_start_voice_plan=True)
        worker = MacClient(voice["port"], voice["token"])
        with PhoneServer(app, f"{host}:{args.port}", owner, args.duration, worker) as server:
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
