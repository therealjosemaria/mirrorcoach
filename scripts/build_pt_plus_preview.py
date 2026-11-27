"""Generate or check the self-contained static PT Plus preview."""

import argparse
from pathlib import Path

from mirrorcoach.pi_squat_browser import ASSETS, page


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    destination = Path(__file__).resolve().parents[1] / "preview" / "pt-plus"
    files = {name: (ASSETS / name).read_bytes() for name in ("workout.css", "workout.js")}
    view = {
        "stage": "initialized", "connected": True, "sets": 4, "reps": 6,
        "saved": None, "can_begin": False, "vision_ready": True, "elapsed": 0,
        "sets_done": 0, "current_reps": 0, "audio_available": False,
        "checks": [{"label": "Simulated input", "state": "unknown",
                    "reason": "This demo generates counts on a timer."}],
        "cue": None,
    }
    files["index.html"] = (page(view, demo=True) + "\n").encode()
    for name, content in files.items():
        path = destination / name
        if args.check:
            if not path.is_file() or path.read_bytes() != content:
                parser.exit(1, f"Regenerate stale preview file: {name}\n")
        else:
            path.write_bytes(content)
    print("PT Plus preview assets verified." if args.check else "PT Plus preview generated.")


if __name__ == "__main__":
    main()
