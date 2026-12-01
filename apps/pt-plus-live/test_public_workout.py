"""Exercise the public HTTP handlers and independent workout lifetimes."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from http.client import HTTPResponse
from io import BytesIO
import json
from struct import pack
from threading import Event
from time import monotonic
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode
import wave

from mirrorcoach.pi_squat_guided import FRAME_CHECKS
from mirrorcoach.pi_squat_session import Observation
from phone_workout import LIVE_FRAMES_TYPE, PiRejected
from public_workout import COOKIE, SESSIONS_PER_NETWORK, VOICE_OFFLINE, PublicPage, PublicSite, WorkoutResources
from replay_workout import TIMED_REPLAY_TYPE
from test_preview_access import HttpBytes, UnusedVoiceWorker


ORIGIN = "https://pt-plus.example.test"
HOST = "127.0.0.1:48951"
REVISION = "01" * 20
FORWARD_KEY = "relay_example-" * 3
CLIENT_A = "a" * 64
CLIENT_B = "b" * 64
STANDING_JPEG = b"\xff\xd8image-fixture\xff\xd9"
BOTTOM_JPEG = b"\xff\xd8bottom-fixture\xff\xd9"


def frame_packet(*images):
    return b"".join(pack(">I", len(image)) + image for image in images)


def live_frame_packet(*frames):
    return b"".join(pack(">II", timestamp, len(image)) + image for timestamp, image in frames)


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
        if encoded in {STANDING_JPEG, BOTTOM_JPEG}:
            encoded = encoded[2:-2]
        assert encoded in {b"image-fixture", b"bottom-fixture"}
        self.frames += 1
        checks = {part: {"state": "green", "reason": "Fixture detected."} for part in FRAME_CHECKS}
        angle = 179. if encoded == b"image-fixture" else 65.
        return Observation(angle, True, quality=checks, full_body_landmarks_inside=True)

    def close(self):
        assert not self.closed
        self.closed = True


class PublicWorkoutTests(unittest.TestCase):
    def start_site(self, *, max_sessions=8, max_models=2, ttl=200, idle=30, manual_live=False,
                   continuous_live=False):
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
                                   pose_factory=pose_factory, manual_live=manual_live,
                                   continuous_live=continuous_live)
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
        # Different browsers on a phone may share the network address and no cookie.
        fresh_cookies = {cookie_a, cookie_b}
        for _ in range(SESSIONS_PER_NETWORK - 2):
            fresh_cookies.add(self.start()[0])
        self.assertEqual(len(fresh_cookies), 6)
        self.time += 12.5
        resumed, boot, headers = self.start(cookie=cookie_a)
        self.assertNotIn("Set-Cookie", headers)
        self.assertEqual((resumed, boot), (cookie_a, boot_a))
        limited = self.request("POST", "/sessions")
        self.assertEqual(limited[0], 429)
        self.assertEqual(limited[1]["Retry-After"], "18")
        self.assertIn("This connection", json.loads(limited[2])["message"])
        self.start(CLIENT_B)
        self.start(CLIENT_B)
        all_full = self.request("POST", "/sessions", client=CLIENT_B)
        self.assertEqual(all_full[0], 429)
        self.assertIn("All PT Plus session slots", json.loads(all_full[2])["message"])
        self.assertEqual(self.request("POST", "/sessions", cookie=f"{cookie_a}; {cookie_b}")[0], 400)
        self.assertEqual(self.request("GET", "/api/status", cookie=cookie_a, client=CLIENT_B)[0], 401)
        self.assertEqual(self.request("GET", "/api/status")[0], 401)
        self.assertEqual(self.request("GET", "/voice/state")[0], 401)
        self.assertEqual(self.poses, [])

    def test_network_change_resumes_the_same_workout_without_using_a_new_slot(self):
        self.start_site(max_sessions=2)
        cookie, boot, _ = self.start()
        self.start()
        token = cookie.split("=", 1)[1]
        camera = json.loads(self.capture_open(cookie)[2])
        self.assertEqual(self.request("GET", "/api/status", cookie=cookie, client=CLIENT_B)[0], 401)
        self.assertEqual(self.request("POST", "/sessions", cookie=cookie, client=CLIENT_B)[0], 409)
        proof = (("X-Voice-Session", boot["voice_session"]),)
        for invalid_cookie, invalid_proof in ((None, proof), (cookie, (("X-Voice-Session", "f" * 32),))):
            self.assertEqual(self.request("POST", "/sessions", cookie=invalid_cookie,
                                          client=CLIENT_B, extra=invalid_proof)[0], 401)
        with self.site.registry.borrow(token, CLIENT_A):
            self.assertEqual(self.request("POST", "/sessions", cookie=cookie, client=CLIENT_B, extra=proof)[0], 409)

        form = (("Content-Type", "application/x-www-form-urlencoded"),)
        selected = self.request("POST", "/squats", cookie=cookie, extra=form,
                                body=urlencode({"ticket": camera["workout"]["ticket"]}).encode())
        selected_view = json.loads(selected[2])["view"]
        plan = self.request("POST", "/begin", cookie=cookie, extra=form,
                            body=urlencode({"ticket": selected_view["ticket"], "sets": 2, "reps": 5}).encode())
        self.assertEqual(plan[0], 200)
        images = [STANDING_JPEG] * 15 + [BOTTOM_JPEG] * 18 + [STANDING_JPEG] * 19
        for sequence, image in enumerate(images, start=1):
            headers = (("Content-Type", "image/jpeg"), ("X-PT-Capture", camera["capture"]),
                       ("X-PT-Sequence", str(sequence)), ("X-PT-Frame-Time", f"{sequence / 12:.3f}"))
            self.assertEqual(self.request("POST", "/camera/frame", cookie=cookie, body=image, extra=headers)[0], 200)
        before = json.loads(self.request("GET", "/api/status", cookie=cookie)[2])
        self.assertEqual((before["current_reps"], before["saved"]), (1, [2, 5]))

        code, headers, response = self.request("POST", "/sessions", cookie=cookie, client=CLIENT_B, extra=proof)
        self.assertEqual(code, 200)
        self.assertNotIn("Set-Cookie", headers)
        self.assertEqual(json.loads(response), boot)
        self.assertEqual(len(self.site.registry.sessions), 2)
        self.assertEqual(self.request("GET", "/api/status", cookie=cookie)[0], 401)
        after = json.loads(self.request("GET", "/api/status", cookie=cookie, client=CLIENT_B)[2])
        self.assertEqual((after["stage"], after["current_reps"], after["saved"], after["ticket"]),
                         ("active", 1, [2, 5], before["ticket"]))
        self.assertEqual(self.request("POST", "/sessions")[0], 429)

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
        self.start_site(max_models=1, manual_live=True)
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
        self.assertTrue(self.poses[1].configuration["browser_counting"])
        self.assertEqual(self.poses[1].configuration, self.poses[0].configuration)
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

    def test_continuous_live_counts_beyond_plan_limits_until_explicit_finish(self):
        self.start_site(manual_live=True, continuous_live=True)
        self.worker.online = False
        cookie, _, _ = self.start()
        form = (("Content-Type", "application/x-www-form-urlencoded"),)

        def control(action, ticket, **fields):
            return self.request("POST", action, cookie=cookie, extra=form,
                                body=urlencode({"ticket": ticket, **fields}).encode())

        def status():
            return json.loads(self.request("GET", "/api/status", cookie=cookie)[2])

        disconnected = status()
        self.assertFalse(disconnected["can_begin"])
        self.assertEqual(control("/begin", disconnected["ticket"])[0], 409)
        camera = json.loads(self.capture_open(cookie)[2])
        view, lease = camera["workout"], camera["capture"]
        self.assertTrue(view["continuous_counting"] and view["can_begin"])
        self.assertFalse(view["vision_ready"])
        pre_start = view["ticket"]
        self.assertEqual(control("/save-plan", pre_start, sets=2, reps=1)[0], 409)
        self.assertEqual(control("/begin", pre_start, sets=2, reps=1)[0], 409)
        started = control("/begin", pre_start)
        self.assertEqual(started[0], 200)
        view = json.loads(started[2])["view"]
        self.assertEqual((view["stage"], view["saved"], view["current_reps"]), ("active", None, 0))
        self.assertTrue(view["running"])
        self.assertFalse(view["manual_start_pending"] or view["voice_start_pending"])
        self.assertEqual(control("/finish", pre_start)[0], 409)
        self.assertEqual(control("/begin", view["ticket"])[0], 409)
        self.assertEqual(control("/next-set", view["ticket"])[0], 409)

        sequence, media_time = 0, 0.
        count_lines = []

        def frames(image, amount):
            nonlocal sequence, media_time, view
            for _ in range(amount):
                sequence += 1
                media_time += 1 / 12
                headers = (("Content-Type", "image/jpeg"), ("X-PT-Sequence", str(sequence)),
                           ("X-PT-Frame-Time", f"{media_time:.3f}"), ("X-PT-Capture", lease))
                response = self.request("POST", "/camera/frame", cookie=cookie, extra=headers, body=image)
                self.assertEqual(response[0], 200)
                state = json.loads(response[2])
                for event in state["events"]:
                    self.assertEqual(event["kind"], "count")
                    count_lines.append(event["text"])
                view = state["workout"]

        def reps(amount):
            for _ in range(amount):
                frames(BOTTOM_JPEG, 12)
                frames(STANDING_JPEG, 12)

        frames(STANDING_JPEG, 12)
        reps(2)
        frames(STANDING_JPEG, 48)
        self.assertEqual((view["stage"], view["current_reps"], view["sets_done"]), ("active", 2, 0))
        # Reconnecting a stream must discard a descent on the prior lens.
        frames(BOTTOM_JPEG, 12)
        old_capture = (("X-PT-Capture", lease),)
        switched = self.request("POST", "/camera/switch", cookie=cookie, extra=old_capture)
        self.assertEqual(switched[0], 200)
        camera = json.loads(switched[2])
        lease, sequence = camera["capture"], 0
        self.assertEqual(camera["workout"]["current_reps"], 2)
        self.assertEqual(self.request("POST", "/camera/switch", cookie=cookie, extra=old_capture)[0], 409)
        frames(STANDING_JPEG, 17)
        self.assertEqual(view["current_reps"], 2)
        reps(4)
        self.assertEqual((view["stage"], view["current_reps"]), ("active", 6))

        self.assertEqual(self.request("POST", "/camera/close", cookie=cookie,
                                      extra=(("X-PT-Capture", lease),))[0], 200)
        paused = status()
        self.assertEqual((paused["stage"], paused["current_reps"]), ("active", 6))
        self.assertFalse(paused["connected"])
        for _ in range(SESSIONS_PER_NETWORK - 1):
            self.start()
        self.assertEqual(self.request("POST", "/sessions")[0], 429)
        self.assertEqual(status(), paused)
        camera = json.loads(self.capture_open(cookie)[2])
        lease, sequence = camera["capture"], 0
        frames(STANDING_JPEG, 12)
        reps(27)
        self.assertEqual((view["stage"], view["current_reps"], view["sets_done"]), ("active", 33, 0))
        self.assertEqual(count_lines, [str(i) for i in range(1, 34)])
        active_ticket = view["ticket"]
        closing = (("X-PT-Capture", lease),)
        self.assertEqual(self.request("POST", "/camera/close", cookie=cookie, extra=closing)[0], 200)
        self.assertEqual(status()["ticket"], active_ticket)
        completed = control("/finish", active_ticket)
        self.assertEqual(completed[0], 200)
        view = json.loads(completed[2])["view"]
        self.assertEqual((view["stage"], view["current_reps"], view["message"]), ("stopped", 33, "Workout complete."))
        self.assertFalse(view["running"] or view["connected"])
        stale_frame = (*closing, ("Content-Type", "image/jpeg"), ("X-PT-Sequence", str(sequence + 1)),
                       ("X-PT-Frame-Time", f"{media_time + 1 / 12:.3f}"))
        self.assertEqual(self.request("POST", "/camera/frame", cookie=cookie, extra=stale_frame, body=STANDING_JPEG)[0], 409)
        self.assertEqual(status()["current_reps"], 33)
        self.assertEqual(control("/new-workout", active_ticket)[0], 409)
        new = control("/new-workout", view["ticket"])
        self.assertEqual(new[0], 200)
        view = json.loads(new[2])["view"]
        self.assertEqual((view["stage"], view["current_reps"], view["sets_done"]), ("initialized", 0, 0))
        camera = json.loads(self.capture_open(cookie)[2])
        lease, sequence = camera["capture"], 0
        self.assertEqual(control("/begin", camera["workout"]["ticket"])[0], 200)
        frames(STANDING_JPEG, 12)
        reps(1)
        self.assertEqual((view["stage"], view["current_reps"]), ("active", 1))
        self.assertEqual(self.worker.health_checks, 0)

    def test_live_batches_emit_ordered_counts_with_original_capture_timestamps(self):
        self.start_site(manual_live=True, continuous_live=True, max_models=1)
        cookie, _, _ = self.start()
        camera = json.loads(self.capture_open(cookie)[2])
        lease, ticket = camera["capture"], camera["workout"]["ticket"]
        form = urlencode({"ticket": ticket}).encode()
        response = self.request("POST", "/begin", cookie=cookie,
                                extra=(("Content-Type", "application/x-www-form-urlencoded"),), body=form)
        self.assertEqual(response[0], 200)
        images = [STANDING_JPEG] * 13 + [BOTTOM_JPEG] * 12 + [STANDING_JPEG] * 12
        images += [BOTTOM_JPEG] * 12 + [STANDING_JPEG] * 12
        results = []
        for first in range(0, len(images), 3):
            packet = live_frame_packet(*((index * 83 + 1, image)
                                       for index, image in enumerate(images[first:first + 3], start=first)))
            headers = (("Content-Type", LIVE_FRAMES_TYPE), ("X-PT-Capture", lease), ("X-PT-Sequence", str(first)))
            reply = self.request("POST", "/camera/frame", cookie=cookie, extra=headers, body=packet)
            self.assertEqual(reply[0], 200)
            self.assertNotIn(b"image-fixture", reply[2])
            results.extend(json.loads(reply[2])["frames"])
        self.assertEqual([frame["sequence"] for frame in results], list(range(len(images))))
        self.assertTrue(all(set(frame) == {"sequence", "workout", "events", "correction_evidence"} for frame in results))
        self.assertTrue(all(frame["correction_evidence"] == {"stance": "unknown", "hips": "unknown", "torso": "unknown"} for frame in results))
        self.assertEqual([e["text"] for frame in results for e in frame["events"] if e["kind"] == "count"], ["1", "2"])
        self.assertEqual(results[-1]["workout"]["current_reps"], 2)
        self.assertEqual(results[-1]["workout"]["total_reps"], 2)
        self.assertEqual(self.poses[0].frames, len(images))
        with self.site.registry.borrow(cookie.split("=", 1)[1], CLIENT_A) as ctx:
            self.assertEqual(ctx.pi.app.session.frame_time, ((len(images) - 1) * 83 + 1) / 1_000)

    def test_landmarks_are_optional_on_live_frame_receipts_and_never_session_state(self):
        self.start_site(manual_live=True, continuous_live=True)
        cookie, _, _ = self.start()
        camera = json.loads(self.capture_open(cookie)[2])
        capture, ticket = camera["capture"], camera["workout"]["ticket"]
        configured = (("Content-Type", "application/x-www-form-urlencoded"),)
        self.assertEqual(self.request("POST", "/begin", cookie=cookie, extra=configured,
                                      body=urlencode({"ticket": ticket}).encode())[0], 200)
        points = ((.5, .2),) + (None,) * 32
        original_pose = Pose.__call__
        requested = []

        def pose(model, image, **options):
            observation = original_pose(model, image, **options)
            if options.get("include_landmarks"):
                requested.append(image)
                return replace(observation, landmarks=points if image == STANDING_JPEG else None)
            return observation

        def send(first, *images, extra=(), client=CLIENT_A):
            headers = (("Content-Type", LIVE_FRAMES_TYPE), ("X-PT-Capture", capture), ("X-PT-Sequence", str(first)))
            packet = live_frame_packet(*((i * 83 + 1, image) for i, image in enumerate(images, start=first)))
            return self.request("POST", "/camera/frame", cookie=cookie, client=client, extra=headers + extra, body=packet)

        asked = (("X-PT-Landmarks", "1"),)
        with patch.object(Pose, "__call__", pose):
            self.assertEqual(send(0, STANDING_JPEG, extra=(("X-PT-Landmarks", "0"),))[0], 409)
            self.assertEqual(send(0, STANDING_JPEG, extra=asked * 2)[0], 409)
            self.assertEqual(send(0, STANDING_JPEG, extra=asked, client=CLIENT_B)[0], 401)
            self.assertEqual(self.poses[0].frames, 0)
            reply = send(0, STANDING_JPEG, BOTTOM_JPEG, extra=asked)
            self.assertEqual(reply[0], 200)
            enabled = json.loads(reply[2])["frames"]
            self.assertEqual([(row["sequence"], row["landmarks"]) for row in enabled],
                             [(0, [[.5, .2]] + [None] * 32), (1, None)])
            self.assertEqual(send(0, STANDING_JPEG, extra=asked)[0], 409)
            plain = send(2, STANDING_JPEG, BOTTOM_JPEG)
            self.assertEqual(plain[0], 200)
            self.assertEqual([row["sequence"] for row in json.loads(plain[2])["frames"]], [2, 3])
            for row in json.loads(plain[2])["frames"]:
                self.assertEqual(set(row), {"sequence", "workout", "events", "correction_evidence"})
        self.assertEqual(self.poses[0].frames, 4)
        self.assertEqual(requested, [STANDING_JPEG, BOTTOM_JPEG])
        for row in enabled:
            self.assertNotIn("landmarks", row["workout"])
        status = json.loads(self.request("GET", "/api/status", cookie=cookie)[2])
        self.assertNotIn("landmarks", status)
        with self.site.registry.borrow(cookie.split("=", 1)[1], CLIENT_A) as ctx:
            self.assertNotIn("landmarks", ctx.pi.status())

    def test_live_batch_rejects_invalid_packets_before_any_pose_update(self):
        self.start_site(manual_live=True, continuous_live=True)
        cookie, _, _ = self.start()
        camera = json.loads(self.capture_open(cookie)[2])
        lease = camera["capture"]
        good = live_frame_packet((100, STANDING_JPEG), (183, BOTTOM_JPEG))

        def send(body=good, *, seq="0", capture=lease, extra=(), override=None, client=CLIENT_A):
            headers = (("Content-Type", LIVE_FRAMES_TYPE), ("X-PT-Capture", capture), ("X-PT-Sequence", seq))
            return self.request("POST", "/camera/frame", cookie=cookie, client=client, extra=headers + extra,
                                body=body, override=override)

        malformed = (
            b"", good[:7], good[:-1], good + b"x", b"x" * 140_001,
            live_frame_packet(*((100 * index, STANDING_JPEG) for index in range(1, 5))),
            live_frame_packet((100, STANDING_JPEG), (100, BOTTOM_JPEG)),
            live_frame_packet((183, STANDING_JPEG), (100, BOTTOM_JPEG)),
            live_frame_packet((100, STANDING_JPEG), (183, b"not a jpeg")),
            live_frame_packet((100, STANDING_JPEG), (183, BOTTOM_JPEG[:-2])),
            live_frame_packet((100, STANDING_JPEG)) + pack(">II", 183, 0xFFFFFFFF),
        )
        for packet in malformed:
            self.assertEqual(send(packet)[0], 409)
        self.assertEqual(send(seq="1")[0], 409)
        self.assertEqual(send(capture="wrong-capture")[0], 409)
        self.assertEqual(send(extra=(("X-PT-Sequence", "0"),))[0], 409)
        self.assertEqual(send(extra=(("X-PT-Frame-Time", "0.100"),))[0], 409)
        self.assertEqual(send(extra=(("Content-Encoding", "gzip"),))[0], 409)
        self.assertEqual(send(override={"Origin": "https://bad.example.test"})[0], 403)
        self.assertEqual(send(client=CLIENT_B)[0], 401)
        self.assertEqual(self.poses[0].frames, 0)
        self.assertEqual(send()[0], 200)
        self.assertEqual(send()[0], 409)
        self.assertEqual(send(live_frame_packet((183, STANDING_JPEG)), seq="2")[0], 409)
        self.assertEqual(self.poses[0].frames, 2)
        self.assertEqual(send(live_frame_packet((266, STANDING_JPEG)), seq="2")[0], 200)

    def test_live_batch_does_not_change_legacy_camera_or_replay_ingest(self):
        self.start_site(manual_live=True)
        cookie, boot, _ = self.start()
        camera = json.loads(self.capture_open(cookie)[2])
        capture = (("X-PT-Capture", camera["capture"]),)
        sequence = (("X-PT-Sequence", "0"),)
        packet = live_frame_packet((100, STANDING_JPEG))
        grouped = (("Content-Type", LIVE_FRAMES_TYPE),)
        jpeg = (("Content-Type", "image/jpeg"), ("X-PT-Frame-Time", "0.100"))
        self.assertEqual(self.request("POST", "/camera/frame", cookie=cookie, body=packet,
                                      extra=capture + sequence + grouped)[0], 409)
        self.assertEqual(self.poses[0].frames, 0)
        self.assertEqual(self.request("POST", "/camera/frame", cookie=cookie, body=STANDING_JPEG,
                                      extra=capture + sequence + jpeg)[0], 200)
        self.assertEqual(self.request("POST", "/camera/close", cookie=cookie, extra=capture)[0], 200)
        replay = (("X-PT-Replay", boot["replay_session"]), ("X-PT-Reps", "2"))
        opened = self.request("POST", "/replay/open", cookie=cookie, extra=replay)
        self.assertEqual(opened[0], 200)
        capture = (("X-PT-Capture", json.loads(opened[2])["capture"]),)
        self.assertEqual(self.request("POST", "/replay/frame", cookie=cookie, body=packet,
                                      extra=replay + capture + sequence + grouped)[0], 409)
        self.assertEqual(self.poses[1].frames, 0)
        self.assertEqual(self.request("POST", "/replay/frame", cookie=cookie, body=STANDING_JPEG,
                                      extra=replay + capture + sequence + jpeg)[0], 200)

    def test_live_readiness_distinguishes_a_bent_pose_from_a_standing_start(self):
        self.start_site(manual_live=True, continuous_live=True)
        cookie, _, _ = self.start()
        opened = json.loads(self.capture_open(cookie)[2])
        start = self.request("POST", "/begin", cookie=cookie,
                             extra=(("Content-Type", "application/x-www-form-urlencoded"),),
                             body=urlencode({"ticket": opened["workout"]["ticket"]}).encode())
        self.assertEqual(start[0], 200)
        view = json.loads(start[2])["view"]
        self.assertEqual(view["stage"], "active")
        self.assertFalse(view["count_ready"])
        self.assertIn("Stand upright", view["counting_status"])

        sequence = 0
        events = []

        def feed(image, frames):
            nonlocal sequence
            for _ in range(frames):
                headers = (("Content-Type", "image/jpeg"), ("X-PT-Capture", opened["capture"]),
                           ("X-PT-Sequence", str(sequence)), ("X-PT-Frame-Time", f"{sequence / 12:.3f}"))
                status, _, body = self.request("POST", "/camera/frame", cookie=cookie, extra=headers, body=image)
                self.assertEqual(status, 200)
                result = json.loads(body)
                events.extend(row["text"] for row in result["events"] if row["kind"] == "count")
                sequence += 1
            return result["workout"]

        bent = feed(BOTTOM_JPEG, 12)
        self.assertTrue(bent["motion_ready"])
        self.assertFalse(bent["count_ready"])
        self.assertEqual(events, [])
        standing = feed(STANDING_JPEG, 12)
        self.assertTrue(standing["count_ready"])
        self.assertEqual(standing["counting_status"], "")
        self.assertEqual(events, [])
        feed(BOTTOM_JPEG, 12)
        after = feed(STANDING_JPEG, 12)
        self.assertEqual(after["current_reps"], 1)
        self.assertTrue(after["count_ready"])
        self.assertEqual(events, ["1"])

    def test_manual_live_start_button_uses_current_targets_without_readiness(self):
        self.start_site(manual_live=True)
        self.worker.online = False
        cookie, _, _ = self.start()
        camera = json.loads(self.capture_open(cookie)[2])
        result = self.request("POST", "/begin", cookie=cookie,
                              extra=(("Content-Type", "application/x-www-form-urlencoded"),),
                              body=urlencode({"ticket": camera["workout"]["ticket"], "sets": 3, "reps": 8}).encode())
        self.assertEqual(result[0], 200)
        view = json.loads(result[2])["view"]
        self.assertEqual((view["stage"], view["saved"]), ("active", [3, 8]))
        self.assertFalse(view["vision_ready"] or view["manual_start_pending"])
        self.assertEqual(self.worker.health_checks, 0)

    def test_manual_live_save_starts_without_frames_or_a_worker(self):
        self.start_site(manual_live=True)
        self.worker.online = False
        cookie, boot, _ = self.start()
        opened = self.capture_open(cookie)
        camera = json.loads(opened[2])
        lease = camera["capture"]
        self.assertEqual(opened[1]["Permissions-Policy"], "camera=(self), microphone=()")
        self.assertTrue(self.poses[0].configuration["browser_counting"])
        self.assertEqual(camera["workout"]["stage"], "initialized")

        form = (("Content-Type", "application/x-www-form-urlencoded"),)
        save_data = urlencode({"ticket": camera["workout"]["ticket"], "sets": 2, "reps": 1}).encode()
        saved = self.request("POST", "/save-plan", cookie=cookie, extra=form, body=save_data)
        self.assertEqual(saved[0], 200)
        view = json.loads(saved[2])["view"]
        self.assertEqual((view["stage"], view["saved"]), ("active", [2, 1]))
        self.assertTrue(view["running"])
        self.assertFalse(view["motion_ready"] or view["manual_start_pending"] or view["voice_start_pending"])
        self.assertEqual(view["counting_status"], "Looking for visible squat movement.")
        self.assertEqual(self.request("POST", "/save-plan", cookie=cookie, extra=form, body=save_data)[0], 409)
        voice = (("X-Voice-Session", boot["voice_session"]),)
        self.assertEqual(self.request("POST", "/voice/enable", cookie=cookie, extra=voice)[0], 404)
        self.assertEqual(self.request("GET", "/voice/state", cookie=cookie)[0], 404)
        self.assertEqual(self.worker.health_checks, 0)

        sequence = 0

        def frames(image, amount):
            nonlocal sequence, view
            events = []
            for _ in range(amount):
                sequence += 1
                headers = (("Content-Type", "image/jpeg"), ("X-PT-Sequence", str(sequence)),
                           ("X-PT-Frame-Time", f"{sequence / 12:.3f}"), ("X-PT-Capture", lease))
                response = self.request("POST", "/camera/frame", cookie=cookie, extra=headers, body=image)
                self.assertEqual(response[0], 200)
                state = json.loads(response[2])
                events.extend(state["events"])
                view = state["workout"]
            return [event["text"] for event in events if event["kind"] == "count"]

        self.assertEqual(frames(STANDING_JPEG, 12), [])
        self.assertEqual(frames(BOTTOM_JPEG, 18), [])
        self.assertEqual(frames(STANDING_JPEG, 12), ["1"])
        self.assertEqual((view["stage"], view["sets_done"]), ("rest", 1))
        switched = self.request("POST", "/camera/switch", cookie=cookie, extra=(("X-PT-Capture", lease),))
        self.assertEqual(switched[0], 200)
        camera = json.loads(switched[2])
        lease = camera["capture"]
        self.assertEqual((camera["workout"]["stage"], camera["workout"]["sets_done"]), ("rest", 1))
        manual = self.request("POST", "/next-set", cookie=cookie, extra=form,
                              body=urlencode({"ticket": camera["workout"]["ticket"]}).encode())
        self.assertEqual(manual[0], 200)
        self.assertEqual(json.loads(manual[2])["view"]["stage"], "active")
        sequence = 0
        self.assertEqual(frames(STANDING_JPEG, 14), [])
        self.assertEqual(frames(BOTTOM_JPEG, 18), [])
        self.assertEqual(frames(STANDING_JPEG, 12), ["1"])
        self.assertEqual((view["stage"], view["sets_done"]), ("complete", 2))
        self.assertEqual(self.worker.health_checks, 0)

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

    def test_timed_replay_returns_each_result_and_preserves_ordered_count_events(self):
        self.start_site()
        cookie, boot, _ = self.start()
        replay = (("X-PT-Replay", boot["replay_session"]), ("X-PT-Reps", "2"))
        opened = self.request("POST", "/replay/open", cookie=cookie,
                              extra=replay + (("X-PT-Replay-Mode", "timed-count"),))
        self.assertEqual(opened[0], 200)
        capture = json.loads(opened[2])["capture"]
        frames = (("X-PT-Replay", boot["replay_session"]), ("X-PT-Capture", capture),
                  ("Content-Type", TIMED_REPLAY_TYPE))
        trajectory = (STANDING_JPEG,) * 15 + ((BOTTOM_JPEG,) * 16 + (STANDING_JPEG,) * 15) * 2
        results = []
        for first in range(0, len(trajectory), 6):
            headers = frames + (("X-PT-Sequence", str(first)), ("X-PT-Frame-Time", f"{(first + .5) / 10:.3f}"))
            response = self.request("POST", "/replay/frame", cookie=cookie, extra=headers,
                                    body=frame_packet(*trajectory[first:first + 6]))
            self.assertEqual(response[0], 200)
            results.extend(json.loads(response[2])["frames"])
        events = [(row["sequence"], event["text"]) for row in results for event in row["events"]
                  if event["kind"] == "count"]
        self.assertEqual([row["sequence"] for row in results], list(range(len(trajectory))))
        self.assertEqual([text for _, text in events], ["1", "2"])
        self.assertGreaterEqual(events[0][0], 31)
        self.assertGreaterEqual(events[1][0], 62)
        self.assertEqual(results[-1]["total_reps"], 2)
        self.assertEqual(results[-1]["workout"]["stage"], "complete")
        self.assertEqual(self.poses[0].frames, len(trajectory))

    def test_timed_replay_validates_entire_packet_and_requires_its_own_mode(self):
        self.start_site()
        cookie, boot, _ = self.start()
        replay = (("X-PT-Replay", boot["replay_session"]), ("X-PT-Reps", "2"))

        def open_mode(mode):
            opened = self.request("POST", "/replay/open", cookie=cookie,
                                  extra=replay + (("X-PT-Replay-Mode", mode),))
            self.assertEqual(opened[0], 200)
            return replay + (("X-PT-Capture", json.loads(opened[2])["capture"]),)

        def send(lease, packet, *, seq="0", timestamp="0.050", content_type=TIMED_REPLAY_TYPE, extra=()):
            return self.request("POST", "/replay/frame", cookie=cookie, body=packet,
                                extra=lease + (("Content-Type", content_type), ("X-PT-Sequence", seq),
                                               ("X-PT-Frame-Time", timestamp)) + extra)[0]

        good = frame_packet(STANDING_JPEG, BOTTOM_JPEG)
        legacy = open_mode("count")
        self.assertEqual(send(legacy, good), 409)
        self.assertEqual(self.poses[0].frames, 0)
        self.assertEqual(self.request("POST", "/replay/close", cookie=cookie, extra=legacy)[0], 200)
        timed = open_mode("timed-count")
        for bad_body in (b"", good[:-1], good + b"x", frame_packet(*((STANDING_JPEG,) * 7)),
                         frame_packet(STANDING_JPEG, b"invalid"), b"x" * 140001):
            with self.subTest(length=len(bad_body), tail=bad_body[-4:]):
                self.assertEqual(send(timed, bad_body), 409)
        self.assertEqual(send(timed, good, seq="1"), 409)
        self.assertEqual(send(timed, good, timestamp="179.950"), 409)
        self.assertEqual(send(timed, good, extra=(("X-PT-Sequence", "0"),)), 409)
        self.assertEqual(send(timed, STANDING_JPEG, content_type="image/jpeg"), 409)
        self.assertEqual(self.poses[1].frames, 0)
        self.assertEqual(send(timed, good), 200)
        self.assertEqual(send(timed, good, seq="2", timestamp="0.350"), 409)
        self.assertEqual(send(timed, good), 409)
        self.assertEqual(self.poses[1].frames, 2)
        self.assertEqual(send(timed, good, seq="2", timestamp="0.250"), 200)
        self.assertEqual(self.poses[1].frames, 4)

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

    @staticmethod
    def synthetic_count_clip():
        output = BytesIO()
        with wave.open(output, "wb") as audio:
            audio.setparams((1, 2, 16_000, 0, "NONE", "not compressed"))
            audio.writeframes(b"\x01\x02\x00\x00" * 20)
        return output.getvalue()

    def test_count_audio_requires_timed_lease_and_exact_plan_scope(self):
        self.start_site()
        cookie, boot, _ = self.start()
        replay = (("X-PT-Replay", boot["replay_session"]), ("X-PT-Reps", "2"))
        audio = self.synthetic_count_clip()

        def open_mode(mode):
            response = self.request("POST", "/replay/open", cookie=cookie,
                                    extra=replay + (("X-PT-Replay-Mode", mode),))
            self.assertEqual(response[0], 200)
            return replay + (("X-PT-Capture", json.loads(response[2])["capture"]),)

        def preload(body, lease):
            return self.request("POST", "/replay/voice-cue", cookie=cookie, extra=lease, body=body)

        with patch.object(self.worker, "synthesize", return_value=(audio, .0025)) as synthesize:
            legacy = open_mode("count")
            self.assertEqual(preload(b"count:1", legacy)[0], 409)
            self.assertEqual(self.request("POST", "/replay/close", cookie=cookie, extra=legacy)[0], 200)
            lease = open_mode("timed-count")
            self.assertEqual(preload(b"count:1", legacy)[0], 409)
            self.assertEqual(preload(b"count:1", lease[1:])[0], 403)
            self.assertEqual(preload(b"count:1", lease[:-1])[0], 409)
            for body in (b"count:0", b"count:01", b"count:3", b"count:31", b"count:-1", b"count:1\n", b"1"):
                self.assertEqual(preload(body, lease)[0], 409, body)
            self.assertEqual(self.request("POST", "/replay/voice-ended", cookie=cookie, extra=lease,
                                          body=b"count:1")[0], 409)
            synthesize.assert_not_called()
            status, headers, samples = preload(b"count:1", lease)
            self.assertEqual((status, headers["Content-Type"], samples), (200, "audio/wav", audio))
            self.assertEqual(headers["Cache-Control"], "no-store")
            synthesize.assert_called_once_with("1")
            self.assertEqual(self.worker.health_checks, 1)  # The legacy numeric cue checked health.
            token = cookie.split("=", 1)[1]
            with self.site.registry.borrow(token, CLIENT_A) as context:
                lane = context.replay
                self.assertIsNone(lane.voice.epoch)
                self.assertIsNone(lane.voice.played)
                self.assertFalse(lane.voice.comments)
                self.assertEqual(lane.summary()["total_reps"], 0)
                self.assertEqual(self.poses[-1].frames, 0)
            self.assertEqual(self.request("POST", "/replay/close", cookie=cookie, extra=lease)[0], 200)
            self.worker.online = False
            synthesize.side_effect = OSError("Voice offline")
            lease = open_mode("timed-count")
            self.assertEqual(preload(b"count:1", lease)[2], audio)
            self.assertEqual(preload(b"count:2", lease)[0], 503)
            self.assertEqual([row.args for row in synthesize.call_args_list], [("1",), ("2",)])
            self.assertEqual(self.worker.health_checks, 1)

    def test_count_audio_preloads_without_locking_replay_or_repeating_synthesis(self):
        self.start_site()
        cookie, boot, _ = self.start()
        replay = (("X-PT-Replay", boot["replay_session"]), ("X-PT-Reps", "2"), ("X-PT-Replay-Mode", "timed-count"))
        opened = self.request("POST", "/replay/open", cookie=cookie, extra=replay)
        self.assertEqual(opened[0], 200)
        lease = replay + (("X-PT-Capture", json.loads(opened[2])["capture"]),)
        start, release = Event(), Event()

        def synthesize_count(text):
            if text == "2":
                start.set()
                if not release.wait(3):
                    raise TimeoutError("Count audio fixture was never released")
            return self.synthetic_count_clip(), .0025

        def preload(number):
            return self.request("POST", "/replay/voice-cue", cookie=cookie, extra=lease, body=b"count:" + number)

        with patch.object(self.worker, "synthesize", side_effect=synthesize_count) as synthesize, ThreadPoolExecutor() as pool:
            self.assertEqual(preload(b"1")[0], 200)
            pending = pool.submit(preload, b"2")
            try:
                self.assertTrue(start.wait(1))
                self.assertEqual(preload(b"1")[0], 200)
                self.assertEqual(preload(b"2")[0], 503)
                closed = self.request("POST", "/replay/close", cookie=cookie, extra=lease)
                self.assertEqual(closed[0], 200)
                self.assertEqual(json.loads(closed[2])["total_reps"], 0)
            finally:
                release.set()
            self.assertEqual(pending.result(timeout=1)[0], 409)
            self.assertEqual([row.args for row in synthesize.call_args_list], [("1",), ("2",)])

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
