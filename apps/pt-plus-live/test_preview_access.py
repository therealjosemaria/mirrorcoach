"""HTTP access and route guards for the optional hosted frontend."""

from http.client import HTTPResponse
from io import BytesIO
import json
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from mirrorcoach.pi_squat_service import SquatDevelopment
from phone_workout import exact_https_origin, git_sha
from replay_workout import ReplayPage, ReplaySite


HOST = "pi.example.test:18478"
OWNER = "owner@example.test"
LOCAL = "https://" + HOST
PREVIEW = "https://workout-review.example.test"
REVISION = "0123456789abcdef0123456789abcdef01234567"
AUTHORITY_HEADERS = [("Host", HOST), ("Tailscale-User-Login", OWNER)]
PREVIEW_HEADERS = AUTHORITY_HEADERS + [("Origin", PREVIEW), ("Sec-Fetch-Site", "cross-site")]


class UnusedVoiceWorker:
    def transcribe(self, *_):
        raise AssertionError("This access test sends no audio")

    transcribe_plan = interpret = synthesize = transcribe


class HttpBytes:
    def __init__(self, value):
        self.reader = BytesIO(value)
        self.output = BytesIO()

    def makefile(self, *_):
        return self.reader

    def sendall(self, data):
        self.output.write(data)


class PreviewAccessTest(unittest.TestCase):
    def start_site(self, *, preview=PREVIEW, revision=REVISION):
        app = SquatDevelopment(reps=6, sets=4, split_voice=True, phone_tracking=True,
                               auto_start_voice_plan=True)
        # Exercise the actual HTTP handlers without requiring permission to bind a port.
        with patch.object(ReplaySite, "server_bind"), patch.object(ReplaySite, "server_activate"):
            self.site = ReplaySite(app, None, HOST, OWNER, 60, UnusedVoiceWorker(), {},
                                   browser_preview_origin=preview, revision=revision)
        self.addCleanup(self.site.server_close)

    def request(self, method, path, headers=PREVIEW_HEADERS, *, body=b""):
        lines = [f"{method} {path} HTTP/1.1", *(f"{name}: {value}" for name, value in headers)]
        if method == "POST":
            lines.append(f"Content-Length: {len(body)}")
        wire = HttpBytes(("\r\n".join(lines) + "\r\n\r\n").encode() + body)
        ReplayPage(wire, ("127.0.0.1", 1), self.site)
        with HTTPResponse(HttpBytes(wire.output.getvalue())) as response:
            response.begin()
            return response.status, dict(response.getheaders()), response.read()

    def assert_preview_headers(self, response):
        self.assertEqual(response[1]["Access-Control-Allow-Origin"], PREVIEW)
        self.assertIn("Origin", response[1]["Vary"].split(", "))
        self.assertNotIn("Access-Control-Allow-Credentials", response[1])
        self.assertEqual(response[1]["Cache-Control"], "no-store")

    def test_bootstrap_and_status_for_exact_owner(self):
        self.start_site()
        bootstrap = self.request("GET", "/api/preview-bootstrap")
        self.assertEqual(bootstrap[0], 200)
        self.assert_preview_headers(bootstrap)
        self.assertEqual(json.loads(bootstrap[2]), {
            "voice_session": self.site.nonce.hex(),
            "replay_session": self.site.replay.nonce.hex(),
            "revision": REVISION,
        })
        status = self.request("GET", "/api/status")
        self.assertEqual(status[0], 200)
        self.assert_preview_headers(status)
        view = json.loads(status[2])
        self.assertEqual(view["git_revision"], REVISION)
        self.assertFalse(view["connected"])
        self.assertFalse(view["audio_available"])
        self.assertEqual(self.request("GET", "/voice/state")[0], 200)
        catalogue = self.request("GET", "/replay/catalogue")
        self.assertEqual(json.loads(catalogue[2]), {})
        self.assert_preview_headers(catalogue)

    def test_bad_authority_origin_and_unlisted_routes(self):
        self.start_site()
        for headers in (
            PREVIEW_HEADERS[0:1] + PREVIEW_HEADERS[2:],
            [("Tailscale-User-Login", "someone@example.test")] + PREVIEW_HEADERS[0:1] + PREVIEW_HEADERS[2:],
            PREVIEW_HEADERS + [("Tailscale-User-Login", OWNER)],
            PREVIEW_HEADERS + [("Host", HOST)],
            [("Host", "other.example.test")] + PREVIEW_HEADERS[1:],
            PREVIEW_HEADERS + [("Origin", PREVIEW)],
            AUTHORITY_HEADERS + [("Origin", "https://evil.example.test")],
            AUTHORITY_HEADERS + [("Origin", "null")],
            AUTHORITY_HEADERS,
            AUTHORITY_HEADERS + [("Origin", LOCAL)],
        ):
            with self.subTest(headers=headers):
                response = self.request("GET", "/api/preview-bootstrap", headers)
                self.assertEqual(response[0], 403)
                self.assertNotIn("Access-Control-Allow-Origin", response[1])
                self.assertEqual(json.loads(response[2]), {})
        for path in ("/", "/replay", "/camera.js", "/replay/assets/unlisted.mp4", "/api/status?extra=1"):
            with self.subTest(path=path):
                response = self.request("GET", path)
                self.assertEqual(response[0], 403)
                self.assertNotIn("Access-Control-Allow-Origin", response[1])

    def test_route_specific_preflight_and_private_network(self):
        self.start_site()
        request_headers = [("Access-Control-Request-Method", "POST"), ("Access-Control-Request-Headers",
                            "X-PT-Capture,Content-Type,X-PT-Sequence,X-PT-Frame-Time")]
        private = [("Access-Control-Request-Private-Network", "true")]
        for private_network in (False, True):
            request = request_headers + (private if private_network else [])
            preflight = self.request("OPTIONS", "/camera/frame", PREVIEW_HEADERS + request)
            self.assertEqual(preflight[0], 204)
            self.assertEqual(preflight[2], b"")
            self.assert_preview_headers(preflight)
            self.assertEqual(preflight[1]["Access-Control-Allow-Methods"], "POST")
            self.assertEqual(preflight[1]["Access-Control-Allow-Headers"],
                             "content-type, x-pt-capture, x-pt-frame-time, x-pt-sequence")
            self.assertEqual(preflight[1].get("Access-Control-Allow-Private-Network"),
                             "true" if private_network else None)
        overlay_request = [request_headers[0], ("Access-Control-Request-Headers",
                           "X-PT-Capture,Content-Type,X-PT-Sequence,X-PT-Landmarks")]
        preflight = self.request("OPTIONS", "/camera/frame", PREVIEW_HEADERS + overlay_request)
        self.assertEqual(preflight[0], 204)
        self.assertEqual(preflight[1]["Access-Control-Allow-Headers"],
                         "content-type, x-pt-capture, x-pt-landmarks, x-pt-sequence")
        self.assertEqual(self.request("OPTIONS", "/replay/frame", PREVIEW_HEADERS + overlay_request)[0], 403)
        self.assertEqual(self.request("OPTIONS", "/camera/open", PREVIEW_HEADERS + overlay_request)[0], 403)
        rejected_method = [("Access-Control-Request-Method", "DELETE")]
        rejected_private = [("Access-Control-Request-Private-Network", "false")]
        forbidden_header = [("Access-Control-Request-Headers", "authorization")]
        for path, headers in (
            ("/camera/frame", PREVIEW_HEADERS + rejected_method),
            ("/camera/frame", PREVIEW_HEADERS + request_headers + rejected_private),
            ("/camera/frame", PREVIEW_HEADERS + request_headers[:1] + forbidden_header),
            ("/camera/frame", PREVIEW_HEADERS + request_headers + request_headers),
            ("/camera/frame", PREVIEW_HEADERS[0:1] + PREVIEW_HEADERS[2:] + request_headers),
            ("/camera/open", PREVIEW_HEADERS + request_headers),
            ("/unknown", PREVIEW_HEADERS + request_headers),
        ):
            with self.subTest(path=path, headers=headers):
                response = self.request("OPTIONS", path, headers)
                self.assertEqual(response[0], 403)
                self.assertNotIn("Access-Control-Allow-Origin", response[1])
                self.assertNotIn("Access-Control-Allow-Private-Network", response[1])

    def test_live_and_replay_still_require_route_credentials(self):
        self.start_site()
        for headers in (AUTHORITY_HEADERS + [("Origin", "https://other.example.test")],
                        PREVIEW_HEADERS[0:1] + PREVIEW_HEADERS[2:]):
            blocked = self.request("POST", "/camera/open", headers)
            self.assertEqual(blocked[0], 403)
            self.assertNotIn("Access-Control-Allow-Origin", blocked[1])
        self.assertIsNone(self.site.lease)
        opened = self.request("POST", "/camera/open")
        self.assertEqual(opened[0], 200)
        self.assert_preview_headers(opened)
        data = json.loads(opened[2])
        self.assertTrue(data["workout"]["connected"])
        capture = data["capture"]
        form = [("Content-Type", "application/x-www-form-urlencoded")]
        rejected_form = self.request("POST", "/squats", PREVIEW_HEADERS + form, body=b"ticket=invalid")
        self.assertEqual(rejected_form[0], 409)
        ticket = urlencode({"ticket": data["workout"]["ticket"]}).encode()
        selected = self.request("POST", "/squats", PREVIEW_HEADERS + form, body=ticket)
        self.assertEqual(selected[0], 200)
        self.assert_preview_headers(selected)
        no_lease = self.request("POST", "/camera/close")
        self.assertEqual(no_lease[0], 409)
        self.assert_preview_headers(no_lease)
        frame_headers = [("X-PT-Capture", capture), ("Content-Type", "text/plain")]
        bad_frame = self.request("POST", "/camera/frame", PREVIEW_HEADERS + frame_headers, body=b"bad payload")
        self.assertEqual(bad_frame[0], 409)
        self.assert_preview_headers(bad_frame)
        wrong_voice = self.request("POST", "/voice/mute", PREVIEW_HEADERS + [("X-Voice-Session", "wrong")])
        self.assertEqual(wrong_voice[0], 403)
        self.assert_preview_headers(wrong_voice)
        wrong_replay = self.request("POST", "/replay/frame", PREVIEW_HEADERS + [("X-PT-Replay", "wrong")])
        self.assertEqual(wrong_replay[0], 403)
        self.assert_preview_headers(wrong_replay)
        no_replay_lease = self.request("POST", "/replay/frame", PREVIEW_HEADERS + [
            ("X-PT-Replay", self.site.replay.nonce.hex()),
        ])
        self.assertEqual(no_replay_lease[0], 409)
        self.assert_preview_headers(no_replay_lease)
        closed = self.request("POST", "/camera/close", PREVIEW_HEADERS + [("X-PT-Capture", capture)])
        self.assertEqual(closed[0], 200)
        self.assertIsNone(self.site.lease)

    def test_disabled_preview_preserves_existing_local_flow(self):
        self.start_site(preview=None, revision=None)
        local_post = AUTHORITY_HEADERS + [("Origin", LOCAL), ("Sec-Fetch-Site", "same-origin")]
        status = self.request("GET", "/api/status", AUTHORITY_HEADERS)
        self.assertEqual(status[0], 200)
        self.assertNotIn("git_revision", json.loads(status[2]))
        self.assertNotIn("Access-Control-Allow-Origin", status[1])
        self.assertEqual(self.request("GET", "/api/status")[0], 403)
        self.assertEqual(self.request("GET", "/api/preview-bootstrap", AUTHORITY_HEADERS)[0], 403)
        opened = self.request("POST", "/camera/open", local_post)
        self.assertEqual(opened[0], 200)
        capture = json.loads(opened[2])["capture"]
        self.assertEqual(self.request("POST", "/camera/close", local_post + [("X-PT-Capture", capture)])[0], 200)

    def test_canonical_preview_configuration(self):
        self.assertEqual(exact_https_origin(PREVIEW), PREVIEW)
        self.assertEqual(exact_https_origin(LOCAL), LOCAL)
        self.assertEqual(git_sha(REVISION), REVISION)
        for value in ("http://preview.example.test", "https://*.example.test", "https://[::1]",
                      "https://127.0.0.1", "https://user@preview.example.test", PREVIEW + "/path",
                      PREVIEW + "/", PREVIEW + ":443", PREVIEW + "?", PREVIEW + "\n"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                exact_https_origin(value)
        for value in ("abc1234", REVISION.upper()):
            with self.subTest(value=value), self.assertRaises(ValueError):
                git_sha(value)


if __name__ == "__main__":
    unittest.main()
