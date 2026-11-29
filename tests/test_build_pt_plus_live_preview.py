"""Verify that the hosted workout export contains only the intended assets."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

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
            for control in ("source-link", "file", "start", "stop", "pause"):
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

    def test_rejects_stale_build_directory_and_missing_revision(self):
        with TemporaryDirectory() as tmp:
            output = Path(tmp)
            with self.assertRaisesRegex(ValueError, "commit SHA"):
                build(output, self.origin, "latest")
            (output / "unrelated.txt").touch()
            with self.assertRaisesRegex(ValueError, "empty directory"):
                build(output, self.origin, self.revision)
            self.assertEqual(list(output.iterdir()), [output / "unrelated.txt"])
