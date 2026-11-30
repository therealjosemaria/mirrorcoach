"""Run a committed PT Plus revision on the private Pi and local Mac."""

import argparse
import json
import os
from pathlib import Path
import re
import secrets
from shlex import join
from socket import socket
import subprocess
import sys
from tempfile import TemporaryDirectory

APP = Path(__file__).resolve().parent
ROOT = APP.parents[1]
RUNTIME_PATHS = ("apps/pt-plus-live", "mirrorcoach", "scripts/audit_squat_motion.py")


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pi", required=True, help="SSH alias for the Pi")
    parser.add_argument("--pi-python", required=True, help="Verified Python interpreter on the Pi")
    parser.add_argument("--pose-model", required=True, help="Verified pose bundle on the Pi")
    parser.add_argument("--port", required=True, type=int, help="Unused Tailscale HTTPS port on the Pi")
    parser.add_argument("--duration", type=int, default=7200, help="Session lifetime in seconds")
    parser.add_argument("--whisper-model", type=Path, help="Pinned Whisper tiny.en checkpoint on the Mac")
    parser.add_argument("--llama-server", type=Path, help="Local llama-server on the Mac")
    parser.add_argument("--intent-model", type=Path, help="Local intent GGUF on the Mac")
    parser.add_argument("--media-dir", help="Optional pinned replay video directory on the Pi")
    parser.add_argument("--browser-preview-origin", help="Exact approved HTTPS origin of the protected workout preview")
    args = parser.parse_args()
    voice = (args.whisper_model, args.llama_server, args.intent_model)
    if any(voice) and not all(voice):
        parser.error("Supply all three optional replay voice paths, or omit them for camera-only live workouts")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.pi):
        parser.error("--pi must be an SSH host alias")
    if not 1024 <= args.port <= 65535 or args.duration <= 0:
        parser.error("Choose an HTTPS port from 1024 to 65535 and a positive session duration")
    return args


def stage_revision(ssh, revision):
    directory = subprocess.check_output(
        [*ssh, "mktemp -d /tmp/pt-plus-live.XXXXXXXX"], text=True, timeout=15,
    ).strip()
    if not re.fullmatch(r"/tmp/pt-plus-live\.[A-Za-z0-9]+", directory):
        raise RuntimeError("Pi did not create an isolated release directory")
    with subprocess.Popen(["git", "archive", revision, *RUNTIME_PATHS], cwd=ROOT,
                          stdout=subprocess.PIPE) as archive:
        subprocess.run([*ssh, join(["tar", "-xf", "-", "-C", directory])],
                       stdin=archive.stdout, timeout=30, check=True)
        archive.stdout.close()
        if archive.wait(timeout=5):
            raise RuntimeError("The committed source could not be archived")
    return directory


def run_route(args, ssh, directory, revision, voice=None):
    command = ["env", "PYTHONPATH=.", "python3", "-uB", "apps/pt-plus-live/serve_session.py",
               "--runtime", args.pi_python, "--model", args.pose_model,
               "--port", str(args.port), "--duration", str(args.duration), "--revision", revision]
    if args.browser_preview_origin:
        command.extend(("--browser-preview-origin", args.browser_preview_origin))
    if args.media_dir:
        command.extend(("--media-dir", args.media_dir))
    target = join(["cd", directory]) + " && exec " + join(command)
    relay_command = ssh.copy()
    if voice:
        forwarding = f"127.0.0.1:{voice['port']}:127.0.0.1:{voice['port']}"
        relay_command.extend(("-o", "ExitOnForwardFailure=yes", "-R", forwarding))
    with subprocess.Popen([*relay_command, args.pi, target], stdin=subprocess.PIPE, text=True) as relay:
        try:
            relay.stdin.write(json.dumps(voice or {}) + "\n")
            relay.stdin.flush()
            if relay.wait():
                raise SystemExit("The private Pi route exited.")
        finally:
            if relay.poll() is None:
                relay.terminate()
                relay.wait(timeout=5)


def main():
    args = arguments()
    changes = subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=normal",
                                       "--", *RUNTIME_PATHS], cwd=ROOT)
    if changes:
        raise SystemExit("Commit the app source before running it on the Pi.")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    ssh = ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=8"]
    directory = stage_revision([*ssh, args.pi], revision)
    print("PT Plus Git revision " + revision, flush=True)
    if args.whisper_model is None:
        run_route(args, ssh, directory, revision)
        return

    with socket() as probe:
        probe.bind(("127.0.0.1", 0))
        voice_port = probe.getsockname()[1]
    token = secrets.token_urlsafe(32)
    paths = os.pathsep.join(filter(None, (str(ROOT), os.environ.get("PYTHONPATH"))))
    with TemporaryDirectory(prefix="pt-plus-mac-voice.") as logs:
        config = {
            "port": voice_port, "token": token,
            "llama": str(args.llama_server.resolve(strict=True)),
            "checkpoint": str(args.intent_model.resolve(strict=True)),
            "whisper": str(args.whisper_model.resolve(strict=True)),
            "log": str(Path(logs) / "intent.log"),
        }
        with subprocess.Popen([sys.executable, "-uB", str(APP / "mac_worker.py")], cwd=ROOT,
                              env={**os.environ, "PYTHONPATH": paths},
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as worker:
            try:
                worker.stdin.write(json.dumps(config) + "\n")
                worker.stdin.flush()
                if worker.stdout.readline().strip() != "Mac voice worker ready":
                    raise SystemExit("The Mac voice worker did not become ready.")
                run_route(args, ssh, directory, revision, {"port": voice_port, "token": token})
            finally:
                if worker.poll() is None:
                    worker.terminate()
                    worker.wait(timeout=5)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
