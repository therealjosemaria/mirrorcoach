"""Exercise the Swift split relay through bounded, authenticated loopback."""

import argparse
import os
from pathlib import Path
import secrets
import subprocess
from tempfile import TemporaryDirectory

from mirrorcoach.pi_squat_guided import FRAME_CHECKS, check
from mirrorcoach.pi_squat_service import DevelopmentServer, SquatDevelopment
from mirrorcoach.pi_squat_session import Observation
from run_split_workout_smoke import Exercise, browser_select, serve


class EvidencePose:
    def reset(self):
        pass

    def __call__(self, payload):
        assert payload.startswith(b"\xff\xd8") and payload.endswith(b"\xff\xd9")
        return Observation(179, True, quality={name: check("green", "Test-only frame") for name in FRAME_CHECKS})


def main():
    from PIL import Image

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wire", type=Path, required=True)
    args = p.parse_args()
    tokens = {role: secrets.token_urlsafe(32) for role in ("control", "relay", "voice")}
    with TemporaryDirectory(prefix="mirrorcoach-relay-wire-") as out:
        image = Path(out) / "frame.jpg"
        Image.new("RGB", (320, 180), (12, 16, 18)).save(image, format="JPEG")
        with serve(DevelopmentServer(0, tokens, SquatDevelopment(EvidencePose(), split_voice=True))) as pi:
            x = Exercise(pi.server_port, tokens, [0.0])
            x.begin_bridge()
            browser_select(x)
            env = {**os.environ, "MIRROR_PT_TEST_URL": f"http://127.0.0.1:{pi.server_port}",
                   "MIRROR_PT_TEST_TOKEN": tokens["relay"], "MIRROR_PT_TEST_GENERATION": x.generation,
                   "MIRROR_PT_TEST_IMAGE": str(image)}
            subprocess.run([str(args.wire)], env=env, check=True, timeout=8)
            assert x.status()["workout"]["stage"] == "waiting_plan"


if __name__ == "__main__":
    main()
