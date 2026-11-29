"""Build a PT Plus preview for an already protected Vercel deployment."""

import argparse
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from mirrorcoach.pi_squat_browser import ASSETS, page

ROOT = Path(__file__).resolve().parents[1]
LIVE = ROOT / "apps" / "pt-plus-live"
PREVIEW = ROOT / "preview" / "pt-plus-live"
TAILSCALE_HOST = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.){2,}ts\.net")
GIT_REVISION = re.compile(r"[0-9a-f]{40}")

GATE = """<main id="preview-connect">
  <header><span class="brand">PT PLUS</span></header>
  <h1>Connect to PT Plus</h1>
  <p id="preview-connection" role="status">Checking the private connection to your Pi…</p>
  <button id="preview-retry" type="button" class="primary" hidden>Try again</button>
  <noscript>Turn on JavaScript to connect.</noscript>
</main>"""
SCRIPTS = '<script src="/preview-config.js" defer></script><script src="/preview-transport.js" defer></script>'
INITIAL_VIEW = {
    "stage": "initialized", "connected": False, "sets": 4, "reps": 6,
    "saved": None, "can_begin": False, "vision_ready": False, "elapsed": 0,
    "sets_done": 0, "current_reps": 0, "audio_available": False,
    "checks": [], "cue": None,
}


def pi_origin(value):
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as error:
        raise ValueError("Use the exact Tailscale HTTPS origin for the Pi.") from error
    host = parsed.hostname or ""
    if not TAILSCALE_HOST.fullmatch(host) or port in {0, 443}:
        raise ValueError("Use the exact Tailscale HTTPS origin for the Pi.")
    canonical = f"https://{host}{f':{port}' if port else ''}"
    if value != canonical:
        raise ValueError("Use the Pi origin without a path, credentials, query or fragment.")
    return canonical


def hosted_page(markup, token):
    if markup.count("<head>") != 1 or markup.count(token) != 1:
        raise ValueError("The layout or placeholder changed in the source page.")
    markup = markup.replace("<head>", "<head>" + SCRIPTS).replace(token, "")
    markup, replaced = re.subn(r"<main(?=\s|>)", "<main data-preview-app hidden", markup, count=1)
    if replaced != 1 or markup.count("</main>") != 1:
        raise ValueError("The workout controls could not be gated.")
    return markup.replace("</main>", "</main>\n" + GATE) + "\n"


def routed_javascript(path):
    source = path.read_text(encoding="utf-8").rstrip()
    return (
        "window.ptPlusPreview.ready.then(() => {\n"
        "  ((fetch) => {\n"
        f"{source}\n"
        "  })(window.ptPlusPreview.fetch);\n"
        "});\n"
    )


def build(destination, origin, revision):
    origin = pi_origin(origin)
    if not GIT_REVISION.fullmatch(revision):
        raise ValueError("Use a full lowercase Git commit SHA for the Pi revision.")
    destination.mkdir(parents=True, exist_ok=True)
    if any(destination.iterdir()):
        raise ValueError("Build to an empty directory to keep unrelated files out of the preview.")

    live = page(INITIAL_VIEW, phone_camera=True).replace(
        '<section class="camera-panel"',
        '<nav class="actions" aria-label="Video source"><a href="/replay">Upload video</a></nav>'
        '<section class="camera-panel"',
        1,
    )
    csp = (
        "default-src 'none'; script-src 'self'; style-src 'self'; "
        f"connect-src {origin}; media-src 'self' blob:; worker-src 'self' blob:; "
        "base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
    )
    headers = {
        "Cache-Control": "no-store",
        "Content-Security-Policy": csp,
        "Cross-Origin-Resource-Policy": "same-origin",
        "Referrer-Policy": "no-referrer",
        "X-Content-Type-Options": "nosniff",
    }
    vercel = {
        "$schema": "https://openapi.vercel.sh/vercel.json",
        "framework": None,
        "installCommand": "",
        "buildCommand": "",
        "headers": [
            {"source": "/(.*)", "headers": [{"key": key, "value": value} for key, value in headers.items()]},
            *(
                {"source": path, "headers": [{"key": "Permissions-Policy", "value": "camera=(), microphone=()"}]}
                for path in ("/replay", "/replay.html")
            ),
        ],
        "rewrites": [{"source": "/replay", "destination": "/replay.html"}],
    }
    files = {
        "index.html": hosted_page(live, "{{VOICE_KEY}}"),
        "replay.html": hosted_page((LIVE / "replay.html").read_text(encoding="utf-8"), "{{REPLAY_KEY}}"),
        "preview-config.js": "window.ptPlusPreviewConfig = Object.freeze(" + json.dumps(
            {"piOrigin": origin, "revision": revision}
        ) + ");\n",
        "vercel.json": json.dumps(vercel, indent=2) + "\n",
    }
    for source in (ASSETS / "workout.js", *(LIVE / name for name in ("camera.js", "voice-browser.js", "replay.js"))):
        files[source.name] = routed_javascript(source)
    for source in (
        ASSETS / "workout.css", PREVIEW / "preview-transport.js",
        *(LIVE / name for name in ("captions.js", "voice-worklet.js", "replay.css")),
    ):
        files[source.name] = source.read_bytes()
    for name, value in files.items():
        (destination / name).write_bytes(value.encode() if isinstance(value, str) else value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pi-origin", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        build(args.output, args.pi_origin, args.revision)
    except ValueError as error:
        parser.error(str(error))
    print(f"PT Plus assets written to {args.output}")


if __name__ == "__main__":
    main()
