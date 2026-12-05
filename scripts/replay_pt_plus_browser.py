#!/usr/bin/env python3
"""Run the public PT Plus page end to end on the Pi with a recorded camera feed.

Builds the public bundle from --root, starts that checkout's Pi workout process
on loopback and serves the bundle through scripts/pt_plus_local_site.mjs, which
runs the same gateway Function and Worker relay as production. A phone-sized
Chromium opens the page, taps Begin squat workout, records the visible count,
coaching captions and activity log, then taps Finish workout.

Camera input is a local video and network delay is simulated. This is not an
iPhone, Safari, speaker or real-network test. Screenshots and the Pi journal
copy contain recorded video frames and landmark samples; they are written to a
private temporary directory and are not for Git.

Requires Playwright for Python and its Chromium, for example the existing
~/playwright-agent/venv on the Pi, plus node, ffmpeg and openssl.
"""

import argparse
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
POSE_DIR = Path.home() / ".local/share/pt-plus/pose-1.2.3.DBp7GS2t"
REVISION = "e2e0" + "0" * 36


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def prepare(work, root, video, start, seconds):
    feed = work / "camera.mjpeg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}", "-t", f"{seconds + 3:.3f}", "-i", str(video),
                    "-an", "-vf", "fps=30", "-q:v", "4", str(feed)], check=True)
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1", "-subj",
                    "/CN=pt-plus.test", "-addext", "subjectAltName=DNS:pt-plus.test",
                    "-keyout", str(work / "key.pem"), "-out", str(work / "cert.pem")],
                   check=True, capture_output=True)
    build = work / "build"
    subprocess.run([sys.executable, "-B", "scripts/build_pt_plus_live_preview.py", "--public", "--revision", REVISION,
                    "--output", str(build)], cwd=root, env={**os.environ, "PYTHONPATH": "."}, check=True,
                   capture_output=True)
    return feed, build


def page_state(page):
    return page.evaluate("""() => ({
      reps: document.querySelector('#reps-done')?.textContent?.trim(),
      status: document.querySelector('#camera-status')?.textContent?.trim(),
      readiness: document.querySelector('#camera-status')?.dataset.readiness,
      caption: document.querySelector('#live-coach-caption')?.hidden === false
        ? document.querySelector('#live-coach-caption').textContent : null})""")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=ROOT, help="Checkout to test (default: this one)")
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--start", type=float, default=0.)
    parser.add_argument("--seconds", type=float, default=60.)
    parser.add_argument("--one-way-ms", type=float, default=120.)
    parser.add_argument("--jitter-ms", type=float, default=30.)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--pose-dir", type=Path, default=POSE_DIR)
    parser.add_argument("--keep", type=Path, help="Copy screenshots here (private; not for Git)")
    args = parser.parse_args()
    from playwright.sync_api import sync_playwright

    root = args.root.resolve()
    with tempfile.TemporaryDirectory(prefix="pt-plus-browser-") as temporary:
        work = Path(temporary)
        os.chmod(work, 0o700)
        feed, build = prepare(work, root, args.video, args.start, args.seconds)
        pi_port, web_port = free_port(), free_port()
        key = secrets.token_urlsafe(32)
        origin = f"https://pt-plus.test:{web_port}"
        pi_output = open(work / "pi.jsonl", "w")
        pi = subprocess.Popen(
            ["nice", "-n", "5", str(args.pose_dir / "venv/bin/python"), "-uB", "apps/pt-plus-live/public_workout.py",
             "--origin", origin, "--gateway-host", f"127.0.0.1:{pi_port}", "--port", str(pi_port),
             "--revision", REVISION, "--model", str(args.pose_dir / "pose_landmarker_full.task")],
            cwd=root, env={**os.environ, "PYTHONPATH": "."}, stdin=subprocess.PIPE, stdout=pi_output,
            stderr=subprocess.DEVNULL, text=True)
        pi.stdin.write(json.dumps({"forward_key": key}) + "\n")
        pi.stdin.close()
        site = subprocess.Popen(
            ["node", str(ROOT / "scripts/pt_plus_local_site.mjs"), str(build),
             str(root / "preview/pt-plus-live/worker/relay.mjs"), str(pi_port), str(web_port), str(work),
             str(args.one_way_ms), str(args.jitter_ms), str(args.seed)],
            env={**os.environ, "PT_PLUS_FORWARD_KEY": key}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True)
        result = {"root": str(root), "network_one_way_ms": [args.one_way_ms, args.jitter_ms], "seed": args.seed}
        try:
            site.stdout.readline()
            time.sleep(3)
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(args=[
                    "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
                    f"--use-file-for-fake-video-capture={feed}",
                    "--host-resolver-rules=MAP pt-plus.test 127.0.0.1", "--autoplay-policy=no-user-gesture-required"])
                context = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                              has_touch=True, is_mobile=True, ignore_https_errors=True)
                page = context.new_page()
                page.goto(origin + "/", wait_until="load")
                page.wait_for_selector("main[data-preview-app]:not([hidden])", timeout=20000)
                page.click("#camera-on")
                started, samples, shots = time.monotonic(), [], [10., args.seconds - 2]
                while time.monotonic() - started < args.seconds:
                    samples.append({**page_state(page), "t": round(time.monotonic() - started, 1)})
                    if shots and samples[-1]["t"] >= shots[0]:
                        page.screenshot(path=str(work / f"active-{int(shots.pop(0))}s.png"))
                    time.sleep(.5)
                result["log"] = page.evaluate("""() => [...document.querySelectorAll('#coaching-log li')]
                    .map(li => [li.children[0]?.textContent, li.children[1]?.textContent]).reverse()""")
                result["first_screen"] = page.evaluate("""() => {
                    const box = s => { const r = document.querySelector(s)?.getBoundingClientRect();
                      return r ? [Math.round(r.top), Math.round(r.bottom)] : null; };
                    return {height: innerHeight, camera: box('#camera-view'), log: box('.coaching-log'),
                            stats: box('#workout-progress'), camera_select: box('#camera-facing'),
                            page_width: document.documentElement.scrollWidth}; }""")
                page.click("#finish-form button")
                page.wait_for_timeout(2500)
                result["after_finish"] = {**page_state(page),
                                          "camera_hidden": page.evaluate("document.querySelector('#camera-view').hidden"),
                                          "stream_attached": page.evaluate("!!document.querySelector('#camera-view').srcObject")}
                page.screenshot(path=str(work / "finished.png"))
                browser.close()
        finally:
            site.terminate()
            pi.terminate()
            pi.wait(15)
            pi_output.close()
        rows = [json.loads(line) for line in open(work / "pi.jsonl") if line.startswith('{"event"')]
        resets = [event for row in rows if row.get("started")
                  for event in (row.get("motion_diagnostics") or {}).get("events", []) if event["type"] == "motion_reset"]
        result.update({
            "reps_shown": samples[-1]["reps"] if samples else None,
            "pi_count": max((row["count"] for row in rows), default=None),
            "captions": sorted({sample["caption"] for sample in samples if sample["caption"]}),
            "reset_reasons": {reason: sum(e["reason"] == reason for e in resets)
                              for reason in sorted({e["reason"] for e in resets})},
            "sampled_delivery_gaps_s": [row.get("gaps_s") for row in rows if row.get("gaps_s")][-5:],
        })
        if args.keep:
            args.keep.mkdir(parents=True, exist_ok=True)
            os.chmod(args.keep, 0o700)
            for shot in work.glob("*.png"):
                (args.keep / shot.name).write_bytes(shot.read_bytes())
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
