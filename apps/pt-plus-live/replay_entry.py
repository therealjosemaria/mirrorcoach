"""Serve the candidate under the existing authenticated private Pi route."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from time import monotonic

from mac_worker import MacClient
from mirrorcoach.pi_squat_pose import PiSquatPose
from mirrorcoach.pi_squat_service import SquatDevelopment
from phone_workout import exact_https_origin, git_sha
from replay_workout import ReplaySite


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--port", required=True, type=int)
    parser.add_argument("--duration", required=True, type=int)
    parser.add_argument("--fixture-voice", action="store_true")
    parser.add_argument("--media-dir", type=Path, help="Optional local directory for hash-pinned replay videos")
    parser.add_argument("--browser-preview-origin", type=exact_https_origin)
    parser.add_argument("--revision", type=git_sha)
    args = parser.parse_args()
    if args.browser_preview_origin and not args.revision:
        parser.error("--browser-preview-origin requires --revision")
    voice = json.loads(sys.stdin.readline() or "{}")
    tailnet = json.loads(subprocess.check_output(["tailscale", "status", "--json"], timeout=3))
    host = tailnet["Self"]["DNSName"].rstrip(".")
    owner = tailnet["User"][str(tailnet["Self"]["UserID"])]["LoginName"]
    if host not in tailnet.get("CertDomains", []) or not owner:
        raise SystemExit("A private Pi certificate and owner identity are required")
    assets = {}
    for name, filename, expected in (
        ("marine", "551837.mp4", "cd930f1e2397e7cae28bc338860623948851be111ad444d6379f69c92311f572"),
        ("emily", "AjS8ibRzTiU-480p.mp4", "bde2da53eedb24228db76bb24c76cc64af4c307cdf5de7642bc7dda209765d40"),
    ):
        if args.media_dir is None:
            break
        path = args.media_dir / filename
        if path.is_file() and path.stat().st_size <= 16 * 1024 * 1024:
            movie = path.read_bytes()
            if sha256(movie).hexdigest() == expected:
                assets["/replay/assets/" + name + ".mp4"] = movie
    pose = PiSquatPose(args.model, direct_view=True, frontal_profile=True, browser_counting=True)
    try:
        app = SquatDevelopment(pose, split_voice=True, phone_tracking=True,
                               manual_counting=True, continuous_counting=True)
        worker = MacClient(voice.get("port"), voice.get("token"))
        with ReplaySite(app, args.model, f"{host}:{args.port}", owner, args.duration, worker, assets,
                        fixture_voice=args.fixture_voice, browser_preview_origin=args.browser_preview_origin,
                        revision=args.revision) as server:
            print(json.dumps({"origin": server.origin, "loopback": server.server_port}), flush=True)
            while monotonic() < server.expires:
                server.tick_sources()
                server.handle_request()
    finally:
        pose.close()


if __name__ == "__main__":
    main()
