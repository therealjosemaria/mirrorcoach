"""Exercise the public HTTP handlers and independent workout lifetimes."""

from http.client import HTTPResponse
import json
from time import monotonic
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from mirrorcoach.pi_squat_guided import FRAME_CHECKS
from mirrorcoach.pi_squat_session import Observation
from phone_workout import PiRejected
from public_workout import COOKIE, VOICE_OFFLINE, PublicPage, PublicSite, WorkoutResources
from test_preview_access import HttpBytes, UnusedVoiceWorker


ORIGIN = "https://pt-plus.example.test"
HOST = "127.0.0.1:48951"
REVISION = "01" * 20
FORWARD_KEY = "relay_example-" * 3
CLIENT_A = "a" * 64
CLIENT_B = "b" * 64


class Worker(UnusedVoiceWorker):
    online = True
    health_checks = 0

    def available(self):
        self.health_checks += 1
        return self.online


class Pose:
    def __init__(self, model, **configuration):
        self.model = model
        self.configuration = configuration
        self.resets = 0
        self.frames = 0
        self.closed = False
        self.angle_profile = SimpleNamespace(mode="side")

    def reset(self):
        self.resets += 1

    def __call__(self, encoded, **_):
        assert not self.closed
        assert encoded in {b"image-fixture", b"bottom-fixture"}
        self.frames += 1
        checks = {part: {"state": "green", "reason": "Fixture detected."} for part in FRAME_CHECKS}
        angle = 179. if encoded == b"image-fixture" else 65.
        return Observation(angle, True, quality=checks, full_body_landmarks_inside=True)

    def close(self):
        assert not self.closed
        self.closed = True


class PublicWorkoutTests(unittest.TestCase):
    def start_site(self, *, max_sessions=8, max_models=2, ttl=200, idle=30):
        self.time = 101.
        self.poses = []
        self.worker = Worker()

        def pose_factory(*args, **args_map):
            pose = Pose(*args, **args_map)
            self.poses.append(pose)
            return pose

        # Parsed handlers are tested without requiring a loopback bind.
        with patch.object(PublicSite, "server_bind"), patch.object(PublicSite, "server_activate"):
            self.site = PublicSite("test-model", self.worker, origin=ORIGIN, gateway_host=HOST,
                                   revision=REVISION, forward_key=FORWARD_KEY, max_sessions=max_sessions,
                                   max_models=max_models, idle_seconds=idle, ttl=ttl, clock=lambda: self.time,
                                   pose_factory=pose_factory)
        self.addCleanup(self.site.server_close)

    def request(self, method, path, *, client=CLIENT_A, cookie=None, extra=(), body=b"", override=None):
        defaults = {"Host": HOST, "X-PT-Client": client, "X-PT-Forward-Key": FORWARD_KEY,
                    "Origin": ORIGIN if method == "POST" else None, "Sec-Fetch-Site": "same-origin"}
        if method == "POST":
            defaults["Content-Length"] = str(len(body))
        if cookie is not None:
            defaults["Cookie"] = cookie
        defaults.update(override or {})
        headers = [(key, value) for key, value in defaults.items() if value is not None] + list(extra)
        lines = [f"{method} {path} HTTP/1.1", *(f"{name}: {value}" for name, value in headers)]
        wire = HttpBytes(("\r\n".join(lines) + "\r\n\r\n").encode() + body)
        PublicPage(wire, ("127.0.0.1", 1), self.site)
        with HTTPResponse(HttpBytes(wire.output.getvalue())) as response:
            response.begin()
            return response.status, dict(response.getheaders()), response.read()

    def start(self, client=CLIENT_A, cookie=None):
        status, headers, body = self.request("POST", "/sessions", client=client, cookie=cookie)
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertNotIn("Access-Control-Allow-Origin", headers)
        candidate = headers.get("Set-Cookie", "")
        if candidate:
            self.assertRegex(candidate, rf"^{COOKIE}=[A-Za-z0-9_-]{{43}}; Path=/; Secure; HttpOnly; SameSite=Strict$")
        return (candidate.split(";", 1)[0] or cookie), json.loads(body), headers

    def capture_open(self, cookie, client=CLIENT_A):
        return self.request("POST", "/camera/open", cookie=cookie, client=client)

    def test_authority_and_cors_are_fail_closed_before_allocation(self):
        self.start_site()
        for override in ({"Host": "bad.example.test"}, {"X-PT-Forward-Key": None},
                         {"X-PT-Forward-Key": "A" * 32}, {"X-PT-Client": "no"},
                         {"Origin": None}, {"Origin": "https://bad.example.test"},
                         {"Sec-Fetch-Site": "same-site"}, {"Sec-Fetch-Site": "cross-site"}):
            with self.subTest(override=override):
                status, headers, _ = self.request("POST", "/sessions", override=override)
                self.assertEqual(status, 403)
                self.assertNotIn("Set-Cookie", headers)
                self.assertNotIn("Access-Control-Allow-Origin", headers)
        for head in (("X-PT-Forward-Key", FORWARD_KEY), ("Host", HOST), ("Origin", ORIGIN), ("X-PT-Client", CLIENT_A)):
            self.assertEqual(self.request("POST", "/sessions", extra=(head,))[0], 403)
        self.assertEqual(self.request("OPTIONS", "/camera/frame")[0], 403)
        self.assertEqual(self.request("POST", "/sessions", body=b"bad")[0], 400)
        self.assertEqual(len(self.site.registry.sessions), 0)

    def test_cookies_are_rotated_and_bucket_limit_does_not_merely_match_address(self):
        self.start_site()
        cookie_a, boot_a, _ = self.start(cookie=f"{COOKIE}={'x' * 43}")
        self.assertNotEqual(cookie_a, f"{COOKIE}={'x' * 43}")
        self.assertEqual(boot_a["revision"], REVISION)
        cookie_b, boot_b, _ = self.start()
        self.assertNotEqual(cookie_a, cookie_b)
        self.assertNotEqual(boot_a["voice_session"], boot_b["voice_session"])
        self.assertNotEqual(boot_a["replay_session"], boot_b["replay_session"])
        resumed, boot, headers = self.start(cookie=cookie_a)
        self.assertNotIn("Set-Cookie", headers)
        self.assertEqual((resumed, boot), (cookie_a, boot_a))
        limited = self.request("POST", "/sessions")
        self.assertEqual(limited[0], 429)
        self.assertEqual(limited[1]["Retry-After"], "10")
        self.assertEqual(self.request("POST", "/sessions", cookie=f"{cookie_a}; {cookie_b}")[0], 400)
        self.assertEqual(self.request("GET", "/api/status", cookie=cookie_a, client=CLIENT_B)[0], 401)
        self.assertEqual(self.request("GET", "/api/status")[0], 401)
        self.assertEqual(self.request("GET", "/voice/state")[0], 401)
        self.assertEqual(self.poses, [])

    def test_two_visitors_keep_separate_pose_camera_workout_and_voice_state(self):
        self.start_site()
        a, boot_a, _ = self.start()
        b, boot_b, _ = self.start(CLIENT_B)
        opened_a = self.capture_open(a)
        opened_b = self.capture_open(b, CLIENT_B)
        self.assertEqual((opened_a[0], opened_b[0]), (200, 200))
        self.assertEqual(len(self.poses), 2)
        data_a, data_b = json.loads(opened_a[2]), json.loads(opened_b[2])
        lease_a, lease_b = data_a["capture"], data_b["capture"]
        self.assertNotEqual(lease_a, lease_b)
        self.assertNotEqual(data_a["workout"]["ticket"], data_b["workout"]["ticket"])
        self.assertEqual(self.request("POST", "/voice/enable", client=CLIENT_B, cookie=b,
                                      extra=(("X-Voice-Session", boot_a["voice_session"]),))[0], 403)
        reply_a = self.request("POST", "/voice/enable", cookie=a, extra=(("X-Voice-Session", boot_a["voice_session"]),))
        self.assertEqual(reply_a[0], 200)
        self.assertFalse(json.loads(self.request("GET", "/voice/state", cookie=b, client=CLIENT_B)[2])["enabled"])
        self.assertTrue(json.loads(self.request("GET", "/voice/state", cookie=a)[2])["enabled"])
        action = (("Content-Type", "application/x-www-form-urlencoded"),)
        form_a = urlencode({"ticket": data_a["workout"]["ticket"]}).encode()
        self.assertEqual(self.request("POST", "/squats", client=CLIENT_B, cookie=b, extra=action, body=form_a)[0], 409)
        self.assertEqual(self.request("POST", "/squats", cookie=a, extra=action, body=form_a)[0], 200)
        self.assertEqual(json.loads(self.request("GET", "/api/status", cookie=a)[2])["stage"], "waiting_plan")
        self.assertEqual(json.loads(self.request("GET", "/api/status", cookie=b, client=CLIENT_B)[2])["stage"], "initialized")
        frame = (("Content-Type", "image/jpeg"), ("X-PT-Sequence", "1"), ("X-PT-Frame-Time", "1.000"))
        self.assertEqual(self.request("POST", "/camera/frame", client=CLIENT_B, cookie=b,
                                      extra=frame + (("X-PT-Capture", lease_a),), body=b"image-fixture")[0], 409)
        self.assertEqual(self.request("POST", "/camera/frame", cookie=a,
                                      extra=frame + (("X-PT-Capture", lease_a),), body=b"image-fixture")[0], 200)
        self.assertEqual([pose.frames for pose in self.poses], [1, 0])
        self.assertEqual(self.request("POST", "/camera/close", client=CLIENT_B, cookie=b,
                                      extra=(("X-PT-Capture", lease_b),))[0], 200)
        self.assertEqual([pose.closed for pose in self.poses], [False, True])
        self.assertTrue(json.loads(self.request("GET", "/api/status", cookie=a)[2])["connected"])
        self.assertFalse(json.loads(self.request("GET", "/api/status", cookie=b, client=CLIENT_B)[2])["connected"])
        self.assertNotEqual(boot_a["voice_session"], boot_b["voice_session"])

    def test_capacity_preserves_source_until_owner_stops_and_replay_has_own_pose(self):
        self.start_site(max_models=1)
        a, _, _ = self.start()
        b, boot_b, _ = self.start(CLIENT_B)
        active = self.capture_open(a)
        capture = json.loads(active[2])["capture"]
        self.assertEqual(self.capture_open(b, CLIENT_B)[0], 409)
        self.assertEqual(len(self.poses), 1)
        replay = (("X-PT-Replay", boot_b["replay_session"]), ("X-PT-Reps", "2"))
        self.assertEqual(self.request("POST", "/replay/open", cookie=b, client=CLIENT_B, extra=replay)[0], 409)
        self.assertEqual(self.request("POST", "/camera/close", cookie=a, extra=(("X-PT-Capture", capture),))[0], 200)
        opened = self.request("POST", "/replay/open", cookie=b, client=CLIENT_B, extra=replay)
        self.assertEqual(opened[0], 200)
        self.assertTrue(self.poses[1].configuration["replay_near_edge"])
        self.assertTrue(self.poses[0].closed)
        current = json.loads(opened[2])["capture"]
        self.assertEqual(self.request("POST", "/replay/close", cookie=b, client=CLIENT_B,
                                      extra=replay + (("X-PT-Capture", current),))[0], 200)
        self.assertTrue(self.poses[1].closed)
        self.assertFalse(json.loads(self.request("GET", "/api/status", cookie=a)[2])["connected"])

    def test_failed_pose_reset_releases_capture_and_model_capacity(self):
        self.start_site(max_models=1)
        a, _, _ = self.start()
        b, _, _ = self.start(CLIENT_B)
        with patch.object(Pose, "reset", side_effect=ValueError("Fixture init failure")):
            self.assertEqual(self.capture_open(a)[0], 409)
        self.assertTrue(self.poses[0].closed)
        self.assertFalse(json.loads(self.request("GET", "/api/status", cookie=a)[2])["connected"])
        self.assertEqual(self.capture_open(b, CLIENT_B)[0], 200)

    def test_expiry_never_disposes_borrowed_source_or_revives_a_capability(self):
        self.start_site(max_sessions=1, max_models=1, idle=10, ttl=12)
        a, _, _ = self.start()
        token = a.split("=", 1)[1]
        self.assertEqual(self.capture_open(a)[0], 200)
        with self.site.registry.borrow(token, CLIENT_A):
            self.time += 9
            self.assertEqual(self.request("GET", "/api/status", cookie=a)[0], 200)
            self.time += 2
            self.site.registry.sweep()
            self.assertFalse(self.poses[0].closed)
            self.assertEqual(self.request("GET", "/api/status", cookie=a)[0], 401)
            self.assertEqual(self.request("POST", "/sessions", client=CLIENT_B)[0], 429)
        self.site.registry.sweep()
        self.assertTrue(self.poses[0].closed)
        new, _, _ = self.start(CLIENT_B)
        self.assertNotEqual(a, new)
        self.time += 9
        self.assertEqual(self.capture_open(new, CLIENT_B)[0], 200)
        self.time += 4
        self.assertEqual(self.request("GET", "/api/status", client=CLIENT_B, cookie=new)[0], 401)

    def test_routes_keep_private_controls_catalogue_files_and_proxy_destinations_out(self):
        self.start_site()
        cookie, _, _ = self.start()
        for path in ("/", "/api/preview-bootstrap", "/replay/assets/marine.mp4", "/api/status?query=1",
                     "/v1/status", "http://example.net/api/status", "/replay/../api/status"):
            with self.subTest(path=path):
                self.assertEqual(self.request("GET", path, cookie=cookie)[0], 404)
        self.assertEqual(json.loads(self.request("GET", "/replay/catalogue", cookie=cookie)[2]), {})
        self.assertEqual(self.request("GET", "/api/status", cookie=cookie, override={"Origin": "null"})[0], 403)

    def test_unavailable_mac_and_recovery_leave_manual_plan_and_camera_intact(self):
        self.start_site()
        cookie, boot, _ = self.start()
        camera = json.loads(self.capture_open(cookie)[2])
        lease = camera["capture"]
        voice = (("X-Voice-Session", boot["voice_session"]),)
        self.worker.online = False
        unreachable = self.request("POST", "/voice/enable", cookie=cookie, extra=voice)
        self.assertEqual(unreachable[0], 503)
        self.assertEqual(json.loads(unreachable[2])["message"], VOICE_OFFLINE)
        self.assertEqual(self.request("POST", "/voice/enable", cookie=cookie, extra=voice)[0], 503)
        self.assertEqual(self.worker.health_checks, 1)

        form = (("Content-Type", "application/x-www-form-urlencoded"),)
        selected = self.request("POST", "/squats", cookie=cookie, extra=form,
                                body=urlencode({"ticket": camera["workout"]["ticket"]}).encode())
        self.assertEqual(selected[0], 200)
        view = json.loads(selected[2])["view"]
        begin = self.request("POST", "/begin", cookie=cookie, extra=form,
                             body=urlencode({"ticket": view["ticket"], "sets": 1, "reps": 3}).encode())
        self.assertEqual(begin[0], 200)
        view = json.loads(begin[2])["view"]
        self.assertEqual(view["saved"], [1, 3])
        self.assertTrue(view["manual_start_pending"])

        sequence = 0

        def frames(count, image=b"image-fixture"):
            nonlocal sequence
            events = []
            for _ in range(count):
                sequence += 1
                headers = (("Content-Type", "image/jpeg"), ("X-PT-Sequence", str(sequence)),
                           ("X-PT-Frame-Time", f"{sequence / 12:.3f}"), ("X-PT-Capture", lease))
                frame = self.request("POST", "/camera/frame", cookie=cookie, extra=headers, body=image)
                self.assertEqual(frame[0], 200)
                events.extend(json.loads(frame[2])["events"])
            return [e["text"] for e in events if e["kind"] == "count"]

        self.assertEqual(frames(15), [])
        self.assertEqual(frames(18, b"bottom-fixture"), [])
        self.assertEqual(frames(19), ["1"])
        self.time += 4
        self.worker.online = True
        self.assertEqual(self.request("POST", "/voice/enable", cookie=cookie, extra=voice)[0], 200)
        active = json.loads(self.request("GET", "/api/status", cookie=cookie)[2])
        self.assertEqual((active["stage"], active["current_reps"], active["saved"]), ("active", 1, [1, 3]))
        self.assertTrue(active["connected"])
        self.time += 4
        self.worker.online = False
        self.assertEqual(self.request("GET", "/voice/state", cookie=cookie)[0], 503)
        active = json.loads(self.request("GET", "/api/status", cookie=cookie)[2])
        self.assertEqual((active["stage"], active["current_reps"], active["saved"]), ("active", 1, [1, 3]))
        self.assertFalse(active["audio_available"])
        self.assertTrue(active["connected"])
        self.assertEqual(frames(18, b"bottom-fixture"), [])
        self.assertEqual(frames(19), ["2"])
        current = json.loads(self.request("GET", "/api/status", cookie=cookie)[2])
        finished = self.request("POST", "/finish", cookie=cookie, extra=form,
                                body=urlencode({"ticket": current["ticket"]}).encode())
        self.assertEqual(json.loads(finished[2])["view"]["stage"], "stopped")

    def test_optional_replay_audio_outage_preserves_independent_replay(self):
        self.start_site()
        cookie, boot, _ = self.start()
        replay = (("X-PT-Replay", boot["replay_session"]), ("X-PT-Reps", "2"))
        opened = self.request("POST", "/replay/open", cookie=cookie, extra=replay)
        lease = replay + (("X-PT-Capture", json.loads(opened[2])["capture"]),)
        self.worker.online = False
        self.assertEqual(self.request("POST", "/replay/voice-enable", cookie=cookie, extra=lease)[0], 503)
        frames = lease + (("Content-Type", "image/jpeg"), ("X-PT-Sequence", "1"), ("X-PT-Frame-Time", "1.000"))
        self.assertEqual(self.request("POST", "/replay/frame", cookie=cookie, extra=frames, body=b"image-fixture")[0], 200)
        self.time += 4
        self.worker.online = True
        self.assertEqual(self.request("POST", "/replay/voice-enable", cookie=cookie, extra=lease)[0], 200)
        self.time += 4
        self.worker.online = False
        self.assertEqual(self.request("POST", "/replay/voice-state", cookie=cookie, extra=lease)[0], 503)
        self.assertEqual(self.request("POST", "/replay/close", cookie=cookie, extra=lease)[0], 200)
        self.assertTrue(self.poses[0].closed)

    def test_replay_rejects_source_time_past_three_minutes_before_pose(self):
        self.start_site()
        cookie, boot, _ = self.start()
        replay = (("X-PT-Replay", boot["replay_session"]), ("X-PT-Reps", "2"))
        opened = self.request("POST", "/replay/open", cookie=cookie, extra=replay)
        lease = replay + (("X-PT-Capture", json.loads(opened[2])["capture"]),)
        headers = lease + (("Content-Type", "image/jpeg"), ("X-PT-Sequence", "1"))

        def send(seconds):
            return self.request("POST", "/replay/frame", cookie=cookie, body=b"image-fixture",
                                extra=headers + (("X-PT-Frame-Time", seconds),))[0]

        self.assertEqual(send("180.001"), 409)
        self.assertEqual(self.poses[0].frames, 0)
        self.assertEqual(send("180.000"), 200)
        self.assertEqual(self.poses[0].frames, 1)

    def test_replay_wall_deadline_releases_its_pose_even_while_paused(self):
        self.start_site()
        cookie, boot, _ = self.start()
        replay = (("X-PT-Replay", boot["replay_session"]), ("X-PT-Reps", "2"))
        now = monotonic()
        with patch("replay_workout.monotonic", return_value=now) as clock:
            self.assertEqual(self.request("POST", "/replay/open", cookie=cookie, extra=replay)[0], 200)
            token = cookie.split("=", 1)[1]
            with self.site.registry.borrow(token, CLIENT_A) as context:
                lane = context.replay
                self.assertEqual(lane.deadline, now + 720)
                self.assertFalse(lane.expired(now + 7.99))
                self.assertTrue(lane.expired(now + 8))
                lane.paused_at = now
                context.tick_replay(lane.deadline - .01)
                self.assertFalse(self.poses[0].closed)
                clock.return_value = lane.deadline
                with self.assertRaises(PiRejected):
                    lane.authorize_frame()
                context.tick_replay(now + 720)
                self.assertTrue(self.poses[0].closed)

    def test_busy_voice_worker_is_not_reported_offline(self):
        self.start_site()
        resources = WorkoutResources(1, self.worker, Pose, lambda: self.time)
        self.assertTrue(resources.voice_available())
        self.time += 4
        self.worker.online = False
        seen = resources._voice(lambda: resources.voice_available())
        self.assertTrue(seen)
        self.assertEqual(self.worker.health_checks, 1)
        self.assertFalse(resources.voice_available())


if __name__ == "__main__":
    unittest.main()
