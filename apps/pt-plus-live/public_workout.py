"""Loopback workout service for an authenticated PT Plus browser relay."""

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
from http.server import ThreadingHTTPServer
import json
import os
from math import ceil
from pathlib import Path
import re
import secrets
from threading import BoundedSemaphore, Lock
import sys
from time import monotonic
from urllib.parse import urlsplit

from browser_voice import VoiceLane
from mac_worker import MacClient
from mirrorcoach.pi_squat_pose import PiSquatPose
from mirrorcoach.pi_squat_service import SquatDevelopment
from mirrorcoach.live_stance_hip import LiveStanceHip
from mirrorcoach.live_torso_coaching import LiveTorsoCoach
from mirrorcoach.reference_posture import ReferencePostureModel
from phone_workout import LocalWorkout, PhoneServer, PiRejected, exact_https_origin, git_sha
from replay_workout import ASSET_PATHS, LEASE_SECONDS, ReplayCountAudio, ReplayLane, ReplayPage


COOKIE = "__Host-pt-workout"
CAPABILITY = re.compile(r"[A-Za-z0-9_-]{43,64}")
CLIENT_BUCKET = re.compile(r"[0-9a-f]{64}")
RELAY_KEY = re.compile(r"[A-Za-z0-9_-]{32,128}")
PUBLIC_GET = ReplayPage.preview_get_paths - ASSET_PATHS - {"/api/preview-bootstrap"}
PUBLIC_POST = frozenset(ReplayPage.preview_post_headers)
VOICE_OFFLINE = "Voice is unavailable right now. Use the workout buttons."
VOICE_RECHECK_SECONDS = 3.
SESSIONS_PER_NETWORK = 6


class PoseReservation:
    def __init__(self, pose, capacity):
        self.pose = pose
        self.capacity = capacity

    def __getattr__(self, name):
        return getattr(self.pose, name)

    def __call__(self, *args, **kwargs):
        return self.pose(*args, **kwargs)

    def close(self):
        try:
            self.pose.close()
        finally:
            self.capacity.release()


class WorkoutResources:
    def __init__(self, max_models, worker, pose_factory, clock):
        self._pose_slots = BoundedSemaphore(max_models)
        self._voice_slot = Lock()
        self._voice_probe_lock = Lock()
        self.count_audio = ReplayCountAudio()
        self._worker = worker
        self._pose_factory = pose_factory
        self._clock = clock
        self._probe_after = float("-inf")
        self._worker_available = False

    def pose(self, model, **settings):
        if not self._pose_slots.acquire(blocking=False):
            raise PiRejected()
        try:
            return PoseReservation(self._pose_factory(model, **settings), self._pose_slots)
        except BaseException:
            self._pose_slots.release()
            raise

    def _voice(self, method, *args):
        if not self._voice_slot.acquire(blocking=False):
            raise OSError("Voice worker is busy")
        try:
            return method(*args)
        finally:
            self._voice_slot.release()

    def voice_available(self):
        with self._voice_probe_lock:
            if self._clock() < self._probe_after:
                return self._worker_available
            # The worker runs one request at a time. A health request queued
            # behind active speech would miss its short deadline unnecessarily.
            if not self._voice_slot.acquire(blocking=False):
                return True
            try:
                self._worker_available = bool(self._worker.available())
            except OSError:
                self._worker_available = False
            finally:
                self._probe_after = self._clock() + VOICE_RECHECK_SECONDS
                self._voice_slot.release()
            return self._worker_available

    def transcribe(self, pcm):
        return self._voice(self._worker.transcribe, pcm)

    def transcribe_plan(self, pcm):
        return self._voice(self._worker.transcribe_plan, pcm)

    def interpret(self, text, workout):
        return self._voice(self._worker.interpret, text, workout)

    def synthesize(self, text):
        return self._voice(self._worker.synthesize, text)


class PublicReplayLane(ReplayLane):
    def open(self, *args, **kwargs):
        try:
            return super().open(*args, **kwargs)
        except BaseException:
            if self.lease is None:
                self.release()
            raise

    def release(self):
        try:
            return super().release()
        finally:
            pose, self.model = self.model, None
            if pose is not None:
                pose.close()


class WorkoutContext:
    # These handlers depend on session data only, so they can serve either one
    # owner-owned context or one anonymous context borrowed for a request.
    token = PhoneServer.token
    view = PhoneServer.view
    switch_camera = PhoneServer.switch_camera
    browser_preview_origin = None
    assets = {}

    def __init__(self, origin, host, revision, model, resources, *, manual_live=False, continuous_live=False):
        self.origin = origin
        self.host = host
        self.git_revision = revision
        self.model_path = model
        self.resources = resources
        self.count_audio = resources.count_audio
        self.pi = LocalWorkout(SquatDevelopment(reps=6, sets=4, split_voice=True, phone_tracking=True,
                                                 auto_start_voice_plan=not manual_live, manual_counting=manual_live,
                                                 continuous_counting=continuous_live))
        if continuous_live:
            self.pi.app.live_stance_hip = LiveStanceHip()
            bank_path = Path(os.environ.get("PT_PLUS_REFERENCE_BANK") or
                             Path(model).with_name("reference-posture.json"))
            if bank_path.is_file():
                bank = ReferencePostureModel.load(
                    bank_path, expected_sha256="6950ba79483915c595fdfe214e1b6e1afa794e8774febc16e18f7ccbd4764a74")
                self.pi.app.live_torso_coach = LiveTorsoCoach(bank)
        self.voice = None
        if not manual_live:
            self.voice = self.pi.voice = VoiceLane(self.pi, resources.transcribe, resources.interpret,
                                                  resources.synthesize, plan_asr=resources.transcribe_plan)
        self.replay = PublicReplayLane(model, host, None, resources, pose_factory=resources.pose)
        self.nonce = secrets.token_bytes(16)
        self.lease = self.last_frame = self.last_view = None

    def open_camera(self):
        with self.replay.pi.lock:
            if self.replay.lease:
                self.replay.release()
            if self.pi.app.pose is None:
                options = {"browser_counting": True} if self.pi.app.manual_counting else {}
                if self.pi.app.continuous_counting:
                    options["live_continuity"] = True
                self.pi.app.pose = self.resources.pose(self.model_path, direct_view=True, frontal_profile=True, **options)
            prior_lease = self.lease
            try:
                return PhoneServer.open_camera(self)
            except Exception:
                if self.lease != prior_lease:
                    self.close_camera()
                elif prior_lease is None:
                    self.free_pose()
                raise

    def free_pose(self):
        pose, self.pi.app.pose = self.pi.app.pose, None
        if pose is not None:
            pose.close()

    def close_camera(self):
        try:
            PhoneServer.close_camera(self)
        finally:
            self.free_pose()

    def tick(self, now):
        # Camera and replay requests take these same locks. A slow request must
        # not hold up the accept loop or another visitor's expiry check.
        for lock, check in ((self.pi.lock, self.tick_camera), (self.replay.pi.lock, self.tick_replay)):
            if lock.acquire(blocking=False):
                try:
                    check(now)
                finally:
                    lock.release()

    def tick_camera(self, now):
        if self.lease and now - self.last_frame >= LEASE_SECONDS:
            self.close_camera()

    def tick_replay(self, now):
        lane = self.replay
        if lane.lease and lane.expired(now):
            lane.release()

    def close(self):
        with self.pi.lock, self.replay.pi.lock:
            try:
                self.free_pose()
            finally:
                self.replay.release()


@dataclass
class Session:
    context: WorkoutContext
    bucket: str
    admission_bucket: str
    idle_at: float
    expires: float
    borrowers: int = 0
    retired: bool = False


class SessionNetworkChanged(Exception):
    pass


class SessionCapacity(Exception):
    def __init__(self, message, retry_after):
        super().__init__(message)
        self.retry_after = retry_after


class SessionRegistry:
    def __init__(self, factory, max_sessions, idle_seconds, ttl, clock):
        self.factory = factory
        self.max_sessions = max_sessions
        self.idle_seconds = idle_seconds
        self.ttl = ttl
        self.clock = clock
        self.lock = Lock()
        self.sessions = {}

    def sweep(self, *, close_all=False):
        now = self.clock()
        disposable = []
        with self.lock:
            for token, row in list(self.sessions.items()):
                row.retired |= close_all or now >= row.expires or now >= row.idle_at
                if row.retired and row.borrowers == 0:
                    disposable.append(self.sessions.pop(token).context)
        for context in disposable:
            context.close()

    def available(self, token):
        now = self.clock()
        row = self.sessions.get(token)
        if row is None or row.retired or now >= row.expires or now >= row.idle_at:
            return None
        return row

    def open(self, token, bucket):
        self.sweep()
        with self.lock:
            existing = self.available(token)
            if existing is not None:
                if existing.bucket != bucket:
                    raise SessionNetworkChanged()
                return token, existing.context
            # Existing sessions retain their workout and consume no new slot.
            # Expired in-flight requests retain their slot until they finish.
            sessions = self.sessions.values()
            same_network = [row for row in sessions if row.admission_bucket == bucket]
            now = self.clock()
            capacity_checks = []
            if len(sessions) >= self.max_sessions:
                capacity_checks.append(sessions)
            network_full = len(same_network) >= SESSIONS_PER_NETWORK
            if network_full:
                capacity_checks.append(same_network)
            if capacity_checks:
                next_expiry = max(min(min(row.idle_at, row.expires) for row in group)
                                  for group in capacity_checks)
                message = ("This connection has too many PT Plus sessions open. You can return to an existing tab."
                           if network_full else "All PT Plus session slots are currently in use.")
                raise SessionCapacity(message, max(1, ceil(next_expiry - now)))
            token = secrets.token_urlsafe(32)
            context = self.factory()
            self.sessions[token] = Session(context, bucket, bucket, now + self.idle_seconds, now + self.ttl)
            return token, context

    def resume(self, token, bucket, proof):
        """Move an existing browser session without changing its allocation or hard expiry."""
        with self.lock:
            row = self.available(token)
            if row is None or not secrets.compare_digest(row.context.nonce.hex(), proof):
                return 401, None
            if row.bucket != bucket:
                if row.borrowers:
                    return 409, None
                row.bucket = bucket
            row.idle_at = self.clock() + self.idle_seconds
            return 200, row.context

    @contextmanager
    def borrow(self, token, bucket, *, update=False):
        with self.lock:
            row = self.available(token)
            if row is not None and row.bucket != bucket:
                row = None
            if row is not None:
                row.borrowers += 1
                if update:
                    row.idle_at = self.clock() + self.idle_seconds
        try:
            yield row.context if row is not None else None
        finally:
            if row is not None:
                with self.lock:
                    row.borrowers -= 1

    def tick(self):
        self.sweep()
        with self.lock:
            identities = [(token, row.bucket) for token, row in self.sessions.items()]
        now = monotonic()
        for token, bucket in identities:
            with self.borrow(token, bucket) as context:
                if context is not None:
                    context.tick(now)


class PublicPage(ReplayPage):
    def host_valid(self):
        return getattr(self, "relay_verified", False)

    def get_origin_valid(self):
        return self.host_valid()

    def post_origin_valid(self):
        return self.host_valid()

    def relay_identity(self):
        keys = self.headers.get_all("X-PT-Forward-Key", [])
        buckets = self.headers.get_all("X-PT-Client", [])
        origins = self.headers.get_all("Origin")
        sites = self.headers.get_all("Sec-Fetch-Site")
        origin = [self.server.origin]
        if (self.headers.get_all("Host") != [self.server.host] or len(keys) != 1 or len(buckets) != 1
                or not RELAY_KEY.fullmatch(keys[0]) or not secrets.compare_digest(keys[0], self.server.key)
                or not CLIENT_BUCKET.fullmatch(buckets[0])
                or origins != origin and (self.command != "GET" or origins is not None)
                or sites not in (None, ["same-origin"])):
            return None
        return buckets[0]

    def session_cookie(self):
        matches = []
        for cookies in self.headers.get_all("Cookie", []):
            for item in cookies.split(";"):
                name, separator, value = item.strip().partition("=")
                if name == COOKIE:
                    matches.append(value if separator else "")
        if len(matches) > 1 or matches and not CAPABILITY.fullmatch(matches[0]):
            raise ValueError("Invalid workout cookie")
        return next(iter(matches), None)

    def end_headers(self):
        if getattr(self, "new_cookie", None) is not None:
            self.send_header("Set-Cookie", f"{COOKIE}={self.new_cookie}; Path=/; Secure; HttpOnly; SameSite=Strict")
        if getattr(self, "retry_after", None) is not None:
            self.send_header("Retry-After", str(self.retry_after))
        super().end_headers()

    def do_OPTIONS(self):
        self.json_response(403, {"message": "Open PT Plus directly to start a workout."})

    def do_GET(self):
        self.relay_request(PUBLIC_GET, self.workout_get)

    def do_POST(self):
        self.relay_request(PUBLIC_POST | {"/sessions"}, super().do_POST)

    def relay_request(self, routes, handler):
        bucket = self.relay_identity()
        if bucket is None:
            return self.json_response(403, {"message": "Open PT Plus directly to start a workout."})
        if self.path not in routes:
            return self.json_response(404, {})
        try:
            token = self.session_cookie()
        except ValueError:
            return self.json_response(400, {"message": "The workout cookie is invalid."})
        if self.path == "/sessions":
            return self.start_session(token, bucket)
        transport = self.server
        with transport.registry.borrow(token, bucket, update=self.command == "POST") as context:
            if context is None:
                return self.json_response(401, {"message": "The workout session ended. Reopen the app to start again."})
            self.server = context
            self.relay_verified = True
            try:
                return handler()
            finally:
                self.server = transport

    def start_session(self, token, bucket):
        if self.headers.get_all("Content-Length") != ["0"] or self.headers.get_all("Transfer-Encoding") is not None:
            return self.json_response(400, {"message": "The workout start request must be empty."})
        proof = self.headers.get_all("X-Voice-Session")
        if proof is not None:
            if len(proof) != 1 or re.fullmatch(r"[a-f0-9]{32}", proof[0]) is None:
                return self.json_response(400, {"message": "Invalid workout reconnect request."})
            status, context = self.server.registry.resume(token, bucket, proof[0])
            if status == 401:
                return self.json_response(401, {"message": "The workout could not be resumed."})
            if status == 409:
                return self.json_response(409, {"message": "The previous connection is finishing. Try again in a moment."})
        else:
            try:
                allocated, context = self.server.registry.open(token, bucket)
            except SessionNetworkChanged:
                return self.json_response(409, {"message": "The network changed. Return to the tab where this workout started."})
            except SessionCapacity as error:
                self.retry_after = error.retry_after
                return self.json_response(429, {"message": str(error)})
            if allocated != token:
                self.new_cookie = allocated
        return self.json_response(200, {"voice_session": context.nonce.hex(), "replay_session": context.replay.nonce.hex(),
                                        "revision": context.git_revision})

    def workout_get(self):
        lane = self.server.voice
        if self.path == "/voice/state" and lane and lane.epoch and not self.server.resources.voice_available():
            return self.voice_offline(lane)
        return super().do_GET()

    def handle_voice(self):
        lane = self.server.voice
        if (lane and self.path != "/voice/mute" and (self.path == "/voice/enable" or lane.epoch)
                and self.headers.get_all("X-Voice-Session") == [self.server.nonce.hex()]
                and not self.server.resources.voice_available()):
            return self.voice_offline(lane)
        return super().handle_voice()

    def replay_voice(self, lane, action):
        if action in {"voice-enable", "voice-state"}:
            with lane.pi.lock:
                lane.authorize_frame()
                if self.headers.get_all("X-PT-Capture") != [lane.lease]:
                    raise PiRejected()
                voice = lane.voice
            if not self.server.resources.voice_available():
                return self.voice_offline(voice)
        return super().replay_voice(lane, action)

    def replay_queued_audio(self, lane, voice, cue):
        if not self.server.resources.voice_available():
            return self.voice_offline(voice)
        return super().replay_queued_audio(lane, voice, cue)

    def voice_offline(self, voice):
        if voice.epoch:
            try:
                voice.mute()
            except PiRejected:
                # Playback-only replay lanes have no guided voice epoch. Their
                # local audio queue is still cleared by mute before the check.
                pass
        return self.json_response(503, {"message": VOICE_OFFLINE})


class PublicSite(ThreadingHTTPServer):
    request_queue_size = 8
    daemon_threads = False
    browser_preview_origin = None

    def __init__(self, model, worker, *, origin, gateway_host, revision, forward_key, port=0, max_sessions=16,
                 max_models=1, idle_seconds=120, ttl=2700, clock=monotonic, pose_factory=PiSquatPose,
                 manual_live=False, continuous_live=False):
        self.origin = exact_https_origin(origin)
        parsed = urlsplit("https://" + gateway_host)
        if (not parsed.hostname or re.fullmatch(r"[a-z0-9.-]+", parsed.hostname) is None
                or gateway_host != parsed.hostname + (f":{parsed.port}" if parsed.port else "")
                or parsed.port == 0):
            raise ValueError("Use the exact host forwarded by the gateway")
        self.host = gateway_host
        if not RELAY_KEY.fullmatch(forward_key):
            raise ValueError("A random relay key of at least 32 characters is required")
        self.key = forward_key
        self.git_revision = git_sha(revision)
        if not 1 <= max_models <= max_sessions <= 64 or not 0 < idle_seconds <= ttl <= 7200:
            raise ValueError("Invalid workout limits")
        resource = WorkoutResources(max_models, worker, pose_factory, clock)
        self.registry = SessionRegistry(
            lambda: WorkoutContext(self.origin, self.host, self.git_revision, model, resource,
                                   manual_live=manual_live, continuous_live=continuous_live),
            max_sessions, idle_seconds, ttl, clock,
        )
        self.slots = BoundedSemaphore(12)
        super().__init__(("127.0.0.1", port), PublicPage)
        self.timeout = .5

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(2)
        return connection, address

    def server_close(self):
        super().server_close()
        self.registry.sweep(close_all=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", required=True, type=exact_https_origin)
    parser.add_argument("--gateway-host", required=True)
    parser.add_argument("--revision", required=True, type=git_sha)
    parser.add_argument("--model", required=True)
    parser.add_argument("--port", default=0, type=int)
    parser.add_argument("--max-models", default=1, type=int)
    args = parser.parse_args()
    config = json.loads(sys.stdin.readline(4096))
    mac_port, mac_token = config.get("port"), config.get("token")
    if (mac_port is not None or mac_token is not None) and (
        type(mac_port) is not int or not 1 <= mac_port <= 65535
        or not isinstance(mac_token, str) or not RELAY_KEY.fullmatch(mac_token)
    ):
        raise SystemExit("Invalid optional replay voice worker configuration")
    worker = MacClient(mac_port, mac_token)
    with PublicSite(args.model, worker, origin=args.origin, gateway_host=args.gateway_host, revision=args.revision,
                    forward_key=config["forward_key"], port=args.port, max_models=args.max_models,
                    manual_live=True, continuous_live=True) as site:
        print(json.dumps({"loopback": site.server_port, "revision": site.git_revision}), flush=True)
        try:
            while True:
                site.registry.tick()
                site.handle_request()
        except KeyboardInterrupt:
            return


if __name__ == "__main__":
    main()
