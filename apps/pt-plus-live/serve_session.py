"""Start a foreground Tailscale Serve route without changing existing settings."""

import argparse
import json
from pathlib import Path
import re
import signal
import subprocess
import sys
import time


def command(*args):
    return subprocess.check_output(args, timeout=4)


def status():
    return json.loads(command("tailscale", "serve", "status", "--json"))


def port_in_use(config, port):
    if not isinstance(config, dict):
        return False
    return any(str(key) == str(port) or re.search(rf":{port}$", str(key))
               or port_in_use(value, port) for key, value in config.items())


def terminate(_signal, _frame):
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--port", default=18443, type=int)
    parser.add_argument("--duration", default=1800, type=int)
    parser.add_argument("--fixture-voice", action="store_true")
    parser.add_argument("--media-dir")
    parser.add_argument("--browser-preview-origin")
    parser.add_argument("--revision")
    args = parser.parse_args()
    if args.browser_preview_origin and not args.revision:
        parser.error("--browser-preview-origin requires --revision")
    if port_in_use(status(), args.port):
        raise SystemExit("This private Serve port is already in use.")
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, terminate)
    script = Path(__file__).with_name("replay_entry.py")
    with subprocess.Popen(
        [args.runtime, "-uB", str(script), "--model", args.model, "--port", str(args.port), "--duration",
         str(args.duration), *(["--media-dir", args.media_dir] if args.media_dir else []),
         *(["--browser-preview-origin", args.browser_preview_origin] if args.browser_preview_origin else []),
         *(["--revision", args.revision] if args.revision else []),
         *(["--fixture-voice"] if args.fixture_voice else [])], stdin=sys.stdin, stdout=subprocess.PIPE, text=True,
    ) as workout:
        try:
            info = json.loads(workout.stdout.readline())
            target = f"http://127.0.0.1:{info['loopback']}"
            with subprocess.Popen(
                ["sudo", "-n", "/usr/bin/tailscale", "serve", f"--https={args.port}", target],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            ) as route:
                try:
                    for _ in range(24):
                        current = json.dumps(status())
                        if target in current and info["origin"].removeprefix("https://") in current:
                            print("PT Plus private workout " + info["origin"] + "/", flush=True)
                            break
                        if route.poll() is not None:
                            raise SystemExit("Private Serve could not start")
                        time.sleep(.25)
                    else:
                        raise SystemExit("Timeout awaiting private Serve registration")
                    while workout.poll() is None and route.poll() is None:
                        time.sleep(.25)
                finally:
                    if route.poll() is None:
                        route.terminate()
                        route.wait(timeout=4)
        finally:
            if workout.poll() is None:
                workout.terminate()
                workout.wait(timeout=4)
            print("Temporary route absent: " + str(not port_in_use(status(), args.port)), flush=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
