"""Verify that the hosted workout export contains only the intended assets."""

import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from mirrorcoach.pi_squat_browser import page
from scripts.build_pt_plus_live_preview import ASSETS, INITIAL_VIEW, LIVE, build, pi_origin


class PtPlusLivePreviewBuildTests(unittest.TestCase):
    origin = "https://workout-pi.example-tailnet.ts.net:18471"
    revision = "a" * 40

    def test_build_contains_real_controls_and_session_gate(self):
        with TemporaryDirectory() as tmp:
            output = Path(tmp)
            build(output, self.origin, self.revision)
            self.assertEqual({path.name for path in output.iterdir()}, {
                "index.html", "replay.html", "preview-config.js", "preview-transport.js", "vercel.json",
                "workout.js", "camera.js", "replay.js", "workout.css", "captions.js", "replay.css",
                "live-count.js", "squat-counts.mp3", "coach-transition-also.mp3", "coach-correction-stance.mp3",
                "coach-correction-hip.mp3", "coach-correction-torso.mp3",
            })
            live = (output / "index.html").read_text(encoding="utf-8")
            replay = (output / "replay.html").read_text(encoding="utf-8")
            for html, client in ((live, "camera.js"), (replay, "replay.js")):
                self.assertNotIn("/_vercel/insights/", html)
                self.assertIn('<main data-preview-app hidden', html)
                self.assertEqual(html.index('<main'), html.index('<main data-preview-app hidden'))
                self.assertIn('<button id="preview-retry"', html)
                self.assertLess(html.index('/preview-transport.js'), html.index(f'/{client}'))
                self.assertNotIn("{{", html)
            self.assertIn('name="replay-session" content=""', replay)
            self.assertIn('data-manual-camera', live)
            self.assertIn('>Begin squat workout</button>', live)
            self.assertRegex(live, r'<details id="live-audio-checks" hidden><summary>Audio checks</summary>'
                             r'<button[^>]+id="live-audio-retry"[^>]*>Enable count audio</button></details>')
            self.assertLess(live.index('id="readiness-panel"'), live.index('id="live-audio-checks"'))
            self.assertRegex(live, r'id="readiness-panel"[^>]*><summary>Camera checks</summary>'
                             r'<label><input type="checkbox" id="show-pose-landmarks" autocomplete="off">')
            self.assertIn('<canvas id="pose-landmarks" aria-hidden="true" hidden>', live)
            self.assertNotIn('id="show-pose-landmarks"', replay)
            self.assertNotIn('>Enable camera</button>', live)
            self.assertNotIn('id="plan-form"', live)
            self.assertLess(live.index('/live-count.js'), live.index('/camera.js'))
            self.assertNotIn('/live-count.js', replay)
            self.assertEqual((output / "squat-counts.mp3").read_bytes(), (LIVE / "squat-counts.mp3").read_bytes())
            self.assertEqual((output / "coach-transition-also.mp3").read_bytes(),
                             (LIVE / "coach-transition-also.mp3").read_bytes())
            for component in ("stance", "hip", "torso"):
                name = f"coach-correction-{component}.mp3"
                self.assertEqual((output / name).read_bytes(), (LIVE / name).read_bytes())
            for control in ("camera-on", "camera-facing", "finish-form", "new-form"):
                self.assertIn(f'id="{control}"', live)
            for control in ("select-form", "sets", "reps", "sets-done", "next-form", "begin", "camera-off",
                            "mic-enable", "coach-caption", "voice-panel", "listening-indicator"):
                self.assertNotIn(f'id="{control}"', live)
            self.assertNotIn('/voice-browser.js', live)
            self.assertNotIn('name="voice-session"', live)
            self.assertIn('id="reps-done-label">Reps counted', live)
            for control in ("source-link", "file", "start", "stop", "coach-caption", "speech"):
                self.assertIn(f'id="{control}"', replay)
            self.assertIn('href="/replay"', live)
            self.assertIn('href="/"', replay)
            for name, source in {
                "workout.js": ASSETS / "workout.js", "camera.js": LIVE / "camera.js", "replay.js": LIVE / "replay.js",
            }.items():
                hosted = (output / name).read_text(encoding="utf-8")
                self.assertIn(source.read_text(encoding="utf-8").rstrip(), hosted)
                self.assertIn("ptPlusPreview.ready.then", hosted)
            self.assertEqual((output / "captions.js").read_bytes(), (LIVE / "captions.js").read_bytes())
            self.assertIn(self.revision, (output / "preview-config.js").read_text(encoding="utf-8"))
            config = json.loads((output / "vercel.json").read_text(encoding="utf-8"))
            headers = {item["key"]: item["value"] for item in config["headers"][0]["headers"]}
            self.assertIn(f"connect-src 'self' {self.origin};", headers["Content-Security-Policy"])
            self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
            self.assertNotIn("Permissions-Policy", headers)
            for route in ("/", "/index.html"):
                self.assertIn({"source": route, "headers": [{"key": "Permissions-Policy", "value": "microphone=()"}]},
                              config["headers"])
            for route in ("/replay", "/replay.html"):
                self.assertIn({"source": route, "headers": [
                    {"key": "Permissions-Policy", "value": "camera=(), microphone=()"},
                ]}, config["headers"])
            self.assertEqual(config["rewrites"], [{"source": "/replay", "destination": "/replay.html"}])
            self.assertNotIn("redirects", config)

    def test_live_manual_controls_do_not_depend_on_perfect_framing(self):
        view = {**INITIAL_VIEW, "connected": True, "vision_ready": False, "can_begin": False}
        setup = page(view, phone_camera=True, manual_camera=True)
        self.assertIn('id="camera-on" class="primary">Begin squat workout</button>', setup)
        self.assertNotIn('id="plan-form"', setup)
        self.assertIn('id="live-audio-retry" hidden', setup)
        active = page({**view, "stage": "active", "current_reps": 31}, phone_camera=True, manual_camera=True)
        self.assertIn('<strong id="reps-done">31</strong>', active)
        self.assertIn('>Finish workout</button>', active)
        self.assertIn('>Resume camera</button>', active)
        complete = page({**view, "stage": "stopped"}, phone_camera=True, manual_camera=True)
        self.assertIn('id="camera-on" class="primary" hidden', complete)
        for control in ("sets", "reps", "sets-done", "next-form", "plan-form"):
            self.assertNotIn(f'id="{control}"', active)
        guided = page(view, phone_camera=True)
        self.assertNotIn("Stop camera", active)
        self.assertIn("Stop camera", guided)
        self.assertIn("Continue without voice", guided)
        self.assertIn('/voice-browser.js', guided)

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

    def test_public_bundle_exposes_only_live_camera_and_the_same_origin_gateway(self):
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
            self.assertEqual(config["rewrites"], [{
                "source": "/api/pt-plus/:route*", "destination": "/api/pt-plus-gateway?route=:route*",
            }])
            self.assertEqual(config["redirects"], [{"source": "/replay", "destination": "/", "permanent": False}])
            self.assertEqual({path.name for path in output.iterdir()}, {
                "api", "index.html", "preview-config.js", "preview-transport.js",
                "public-transport.js", "vercel.json", "workout.js", "camera.js", "coaching-log.js", "workout.css",
                "live-count.js", "squat-counts.mp3", "coach-transition-also.mp3", "coach-correction-stance.mp3",
                "coach-correction-hip.mp3", "coach-correction-torso.mp3",
            })

            def headers_for(path):
                matches = [item for route in config["headers"] if re.fullmatch(route["source"], path)
                           for item in route["headers"]]
                self.assertEqual(len(matches), len({item["key"] for item in matches}))
                return {item["key"]: item["value"] for item in matches}

            for route in ("/", "/index.html", "/api/pt-plus/status"):
                self.assertIn("connect-src 'self';", headers_for(route)["Content-Security-Policy"])
            for route in ("/", "/index.html"):
                headers = headers_for(route)
                self.assertEqual(headers["Permissions-Policy"], "microphone=()")
                self.assertIn("media-src 'self' blob:;", headers["Content-Security-Policy"])
            self.assertNotIn("upload.wikimedia.org", json.dumps(config))
            self.assertIn(self.revision, (output / "preview-config.js").read_text(encoding="utf-8"))
            self.assertNotIn("piOrigin", (output / "preview-config.js").read_text(encoding="utf-8"))
            live = (output / "index.html").read_text(encoding="utf-8")
            self.assertIn("PT Plus streams camera frames to count reps", live)
            self.assertEqual(live.count('<script src="/_vercel/insights/script.js" defer></script>'), 1)
            self.assertIn("script-src 'self';", headers_for("/")["Content-Security-Policy"])
            self.assertNotIn("short voice replies", live)
            self.assertNotIn('id="public-session-reload"', live)
            self.assertIn('>Begin squat workout</button>', live)
            self.assertNotIn('href="/replay"', live)
            self.assertIn("data-live-layout", live)
            self.assertNotIn('id="show-pose-landmarks"', live)
            self.assertEqual(live.count('id="live-coach-caption"'), 1)
            self.assertLess(live.index('aria-label="Coach activity"'), live.index('id="live-coach-caption"'))
            self.assertLess(live.index('id="live-coach-caption"'), live.index('id="coaching-log"'))
            self.assertLess(live.index('id="camera-view"'), live.index('id="workout-progress"'))
            self.assertLess(live.index('id="workout-progress"'), live.index('id="camera-facing"'))
            self.assertLess(live.index("/public-transport.js"), live.index("/preview-transport.js"))
            self.assertEqual(live.index('<main'), live.index('<main data-preview-app hidden'))
            self.assertNotIn("Tailscale", live)
            self.assertNotIn("{{", live)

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
