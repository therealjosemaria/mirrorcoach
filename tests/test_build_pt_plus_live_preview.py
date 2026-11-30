"""Verify that the hosted workout export contains only the intended assets."""

import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts.build_pt_plus_live_preview import ASSETS, LIVE, build, pi_origin


class PtPlusLivePreviewBuildTests(unittest.TestCase):
    origin = "https://workout-pi.example-tailnet.ts.net:18471"
    revision = "a" * 40

    def test_build_contains_real_controls_and_session_gate(self):
        with TemporaryDirectory() as tmp:
            output = Path(tmp)
            build(output, self.origin, self.revision)
            self.assertEqual({path.name for path in output.iterdir()}, {
                "index.html", "replay.html", "preview-config.js", "preview-transport.js", "vercel.json",
                "workout.js", "camera.js", "voice-browser.js", "replay.js", "workout.css", "captions.js",
                "voice-worklet.js", "replay.css",
            })
            live = (output / "index.html").read_text(encoding="utf-8")
            replay = (output / "replay.html").read_text(encoding="utf-8")
            for html, client in ((live, "camera.js"), (replay, "replay.js")):
                self.assertIn('<main data-preview-app hidden', html)
                self.assertEqual(html.index('<main'), html.index('<main data-preview-app hidden'))
                self.assertIn('<button id="preview-retry"', html)
                self.assertLess(html.index('/preview-transport.js'), html.index(f'/{client}'))
                self.assertNotIn("{{", html)
            self.assertIn('name="voice-session" content=""', live)
            self.assertIn('name="replay-session" content=""', replay)
            for control in ("camera-on", "mic-enable", "coach-caption", "begin", "finish-form"):
                self.assertIn(f'id="{control}"', live)
            self.assertIn('id="reps-done-label">Reps this set', live)
            for control in ("source-link", "file", "full-workout", "start", "stop", "pause"):
                self.assertIn(f'id="{control}"', replay)
            self.assertIn('href="/replay"', live)
            self.assertIn('href="/"', replay)
            for name, source in {
                "workout.js": ASSETS / "workout.js", "camera.js": LIVE / "camera.js",
                "voice-browser.js": LIVE / "voice-browser.js", "replay.js": LIVE / "replay.js",
            }.items():
                hosted = (output / name).read_text(encoding="utf-8")
                self.assertIn(source.read_text(encoding="utf-8").rstrip(), hosted)
                self.assertIn("ptPlusPreview.ready.then", hosted)
            self.assertEqual((output / "voice-worklet.js").read_bytes(), (LIVE / "voice-worklet.js").read_bytes())
            self.assertIn(self.revision, (output / "preview-config.js").read_text(encoding="utf-8"))
            config = json.loads((output / "vercel.json").read_text(encoding="utf-8"))
            headers = {item["key"]: item["value"] for item in config["headers"][0]["headers"]}
            self.assertIn(f"connect-src {self.origin};", headers["Content-Security-Policy"])
            self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
            self.assertNotIn("Permissions-Policy", headers)
            for route in ("/replay", "/replay.html"):
                self.assertIn({"source": route, "headers": [
                    {"key": "Permissions-Policy", "value": "camera=(), microphone=()"},
                ]}, config["headers"])
            self.assertEqual(config["rewrites"], [{"source": "/replay", "destination": "/replay.html"}])

    def test_rejects_noncanonical_or_non_tailnet_origins(self):
        for origin in (
            "http://workout-pi.example-tailnet.ts.net", "https://public.example.com",
            "https://example-tailnet.ts.net", "https://user@workout-pi.example-tailnet.ts.net",
            "https://workout-pi.example-tailnet.ts.net:443", self.origin + "/",
            self.origin + "/api/status", self.origin + "?q=1", self.origin + "#fragment",
            "https://127.0.0.1", "https://pi.tail.ts.net;connect-src *", self.origin.replace(":18471", ":0"),
        ):
            with self.subTest(origin=origin), self.assertRaises(ValueError):
                pi_origin(origin)
        self.assertEqual(pi_origin(self.origin), self.origin)
        self.assertEqual(pi_origin(self.origin.split(":18471")[0]), self.origin.split(":18471")[0])

    def test_public_bundle_limits_remote_media_to_replay_and_keeps_the_same_origin_gateway(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            gateway = root / "gateway.mjs"
            gateway.write_text("export default async function gateway() {}\n", encoding="utf-8")
            output = root / "build"
            with patch("scripts.build_pt_plus_live_preview.PUBLIC_GATEWAY", gateway):
                build(output, None, self.revision, public=True)
            self.assertEqual((output / "api/pt-plus-gateway.mjs").read_bytes(), gateway.read_bytes())
            config = json.loads((output / "vercel.json").read_text(encoding="utf-8"))
            self.assertEqual(config["regions"], ["syd1"])
            self.assertIn({"source": "/api/pt-plus/:route*", "destination": "/api/pt-plus-gateway?route=:route*"}, config["rewrites"])
            def headers_for(path):
                matches = [item for route in config["headers"] if re.fullmatch(route["source"], path)
                           for item in route["headers"]]
                self.assertEqual(len(matches), len({item["key"] for item in matches}))
                return {item["key"]: item["value"] for item in matches}

            for route in ("/", "/index.html", "/api/pt-plus/status"):
                self.assertIn("connect-src 'self';", headers_for(route)["Content-Security-Policy"])
            for route in ("/replay", "/replay.html"):
                headers = headers_for(route)
                self.assertEqual(headers["Permissions-Policy"], "camera=(), microphone=()")
                self.assertIn("connect-src 'self' https://d34w7g4gy10iej.cloudfront.net/video/ "
                              "https://commons.wikimedia.org/w/api.php "
                              "https://upload.wikimedia.org/wikipedia/commons/;",
                              headers["Content-Security-Policy"])
            self.assertIn(self.revision, (output / "preview-config.js").read_text(encoding="utf-8"))
            self.assertNotIn("piOrigin", (output / "preview-config.js").read_text(encoding="utf-8"))
            live = (output / "index.html").read_text(encoding="utf-8")
            self.assertIn("PT Plus streams camera frames and short voice replies", live)
            replay = (output / "replay.html").read_text(encoding="utf-8")
            self.assertIn('id="source-link"', replay)
            self.assertNotIn('id="load-sample"', replay)
            self.assertNotIn('id="file" type="file"', replay)
            self.assertIn('id="full-workout"', replay)
            self.assertRegex(replay, r'</section>\n<dl[^\n]*id="replay-count"[^\n]*\n  <dt>Reps counted</dt><dd id="count">0</dd>')
            self.assertIn('id="set-reps-label">Current set reps', replay)
            for html in (live, replay):
                self.assertLess(html.index("/public-transport.js"), html.index("/preview-transport.js"))
                self.assertEqual(html.index('<main'), html.index('<main data-preview-app hidden'))
                self.assertNotIn("Tailscale", html)
                self.assertNotIn("{{", html)

    def test_public_rejects_a_tailnet_destination(self):
        with TemporaryDirectory() as tmp, self.assertRaisesRegex(ValueError, "same-origin"):
            build(Path(tmp), self.origin, self.revision, public=True)

    def test_rejects_stale_build_directory_and_missing_revision(self):
        with TemporaryDirectory() as tmp:
            output = Path(tmp)
            with self.assertRaisesRegex(ValueError, "commit SHA"):
                build(output, self.origin, "latest")
            (output / "unrelated.txt").touch()
            with self.assertRaisesRegex(ValueError, "empty directory"):
                build(output, self.origin, self.revision)
            self.assertEqual(list(output.iterdir()), [output / "unrelated.txt"])
