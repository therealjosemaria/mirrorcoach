"""Build the PT Plus live workout for a private preview or a public gateway."""

import argparse
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from mirrorcoach.pi_squat_browser import ASSETS, page

ROOT = Path(__file__).resolve().parents[1]
LIVE = ROOT / "apps" / "pt-plus-live"
PREVIEW = ROOT / "preview" / "pt-plus-live"
PUBLIC_GATEWAY = PREVIEW / "api" / "pt-plus-gateway.mjs"
TAILSCALE_HOST = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.){2,}ts\.net")
GIT_REVISION = re.compile(r"[0-9a-f]{40}")

GATE = """<main id="preview-connect">
  <header><span class="brand">PT PLUS</span></header>
  <h1>Connect to PT Plus</h1>
  <p id="preview-connection" role="status">Checking the private connection to your Pi…</p>
  <button id="preview-retry" type="button" class="primary" hidden>Try again</button>
  <noscript>Turn on JavaScript to connect.</noscript>
</main>"""
CONFIG_SCRIPT = '<script src="/preview-config.js" defer></script>'
WORKOUT_TRANSPORT = '<script src="/preview-transport.js" defer></script>'
PUBLIC_ADAPTER = '<script src="/public-transport.js" defer></script>'
PUBLIC_NOTICE = """<aside id="public-connection-notice" aria-label="Workout service" hidden>
  <p id="public-connection-status" role="status" class="cue"></p>
  <button id="public-session-reload" type="button" class="primary" hidden>Start a new session</button>
</aside>"""
REPLAY_DESCRIPTION = "Run a private test from a video. PT Plus sends resized frames to your Pi and discards them after processing."
PUBLIC_COPY = {
    "camera.js": {
        "The Pi stopped confirming frames.": "PT Plus stopped confirming frames.",
        "Pi receiving camera frames": "PT Plus receiving camera frames",
        "Open the private Live camera link over HTTPS to enable the camera.":
            "Open PT Plus over HTTPS to enable the camera.",
        "Could not connect the camera to PT Plus. Check Tailscale and try again.":
            "Could not connect the camera to PT Plus. Try again when the service is available.",
        "Camera off. Counts stay on the Pi.": "Camera off. Counts stay with this workout.",
        "Pi could not begin a camera capture": "PT Plus could not start the camera",
    },
    "replay.js": {
        "Opening a private test session…": "Opening your replay…",
        "The private replay request was rejected.": "The replay request was rejected.",
        "The Pi stopped confirming frames.": "PT Plus stopped confirming frames.",
    },
    "workout.js": {"The Pi did not confirm that action.": "PT Plus did not confirm that action."},
}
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


def hosted_page(markup, token=None, *, public=False):
    if markup.count("<head>") != 1 or (token is not None and markup.count(token) != 1):
        raise ValueError("The layout or placeholder changed in the source page.")
    scripts = CONFIG_SCRIPT + (PUBLIC_ADAPTER if public else "") + WORKOUT_TRANSPORT
    markup = markup.replace("<head>", "<head>" + scripts)
    if token is not None:
        markup = markup.replace(token, "")
    notice = PUBLIC_NOTICE + "\n" if public else ""
    markup, replaced = re.subn(r"<main(?=\s|>)", notice + "<main data-preview-app hidden", markup, count=1)
    if replaced != 1 or markup.count("</main>") != 1:
        raise ValueError("The workout controls could not be gated.")
    gate = GATE
    if public:
        gate = gate.replace("Checking the private connection to your Pi…", "Connecting to PT Plus…")
    return markup.replace("</main>", "</main>\n" + gate) + "\n"


def routed_javascript(path, *, public=False):
    source = path.read_text(encoding="utf-8").rstrip()
    if public:
        for old, new in PUBLIC_COPY.get(path.name, {}).items():
            source = source.replace(old, new)
    return (
        "window.ptPlusPreview.ready.then(() => {\n"
        "  ((fetch) => {\n"
        f"{source}\n"
        "  })(window.ptPlusPreview.fetch);\n"
        "});\n"
    )


def build(destination, origin, revision, *, public=False):
    if not GIT_REVISION.fullmatch(revision):
        raise ValueError("Use a full lowercase Git commit SHA for the Pi revision.")
    if public:
        if origin is not None:
            raise ValueError("A public build uses only the same-origin PT Plus gateway.")
        gateway_source = PUBLIC_GATEWAY.read_bytes()
    else:
        origin = pi_origin(origin)
    destination.mkdir(parents=True, exist_ok=True)
    if any(destination.iterdir()):
        raise ValueError("Build to an empty directory to keep unrelated files out of the preview.")

    live = page(INITIAL_VIEW, phone_camera=True, video_replay=True, manual_camera=True)
    replay = (LIVE / "replay.html").read_text(encoding="utf-8")
    if public:
        live = live.replace('<button type="button" id="camera-on"',
            '<p class="muted camera-privacy">PT Plus streams camera frames to count reps during your session.</p>\n'
            '<button type="button" id="camera-on"', 1)
        live = live.replace(">Upload video</a>", ">Video replay</a>", 1)
        replay = replay.replace(">Upload video</strong>", ">Video replay</strong>", 1)
        replay = replay.replace(REPLAY_DESCRIPTION, "Replay a workout from a video. PT Plus sends resized frames for squat counting.")
        replay = replay.replace(
            "YouTube links work only for clips in the PT Plus catalogue. For other clips, choose a video file you have permission to use.",
            "Paste a supported link to test a video.",
        )
        replay = replay.replace("You can replay the approved Marine and Get Strong with Emily videos by link. For other videos you have permission to use, choose a file below.",
                                "Use a Wikimedia Commons video file page or a direct DVIDS or Commons video link. YouTube watch links require a clip in the PT Plus catalogue.")
        replay = re.sub(r'  <label for="file">[^\n]*\n  <input id="file"[^\n]*\n  <p id="file-help"[^\n]*\n',
                        "", replay, count=1)
        replay = replay.replace("Choose a video to begin.", "Paste a video link to begin.")
    connect_source = "'self'" if public else origin
    csp = (
        "default-src 'none'; script-src 'self'; style-src 'self'; "
        f"connect-src {connect_source}; media-src 'self' blob:; worker-src 'self' blob:; "
        "base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
    )
    headers = {
        "Cache-Control": "no-store",
        "Content-Security-Policy": csp,
        "Cross-Origin-Resource-Policy": "same-origin",
        "Referrer-Policy": "no-referrer",
        "X-Content-Type-Options": "nosniff",
    }
    replay_headers = [{"key": "Permissions-Policy", "value": "camera=(), microphone=()"}]
    if public:
        # Only replay can look up Commons files or fetch from the approved media hosts.
        del headers["Content-Security-Policy"]
        replay_csp = csp.replace(
            "connect-src 'self';",
            "connect-src 'self' https://d34w7g4gy10iej.cloudfront.net/video/ "
            "https://commons.wikimedia.org/w/api.php "
            "https://upload.wikimedia.org/wikipedia/commons/;",
        )
        replay_headers.append({"key": "Content-Security-Policy", "value": replay_csp})
    vercel = {
        "$schema": "https://openapi.vercel.sh/vercel.json",
        "framework": None,
        "installCommand": "",
        "buildCommand": "",
        "headers": [
            {"source": "/(.*)", "headers": [{"key": key, "value": value} for key, value in headers.items()]},
            *([{"source": "/((?!replay(?:\\.html)?$).*)", "headers": [
                {"key": "Content-Security-Policy", "value": csp},
            ]}] if public else []),
            *({"source": path, "headers": [{"key": "Permissions-Policy", "value": "microphone=()"}]}
              for path in ("/", "/index.html")),
            *(
                {"source": path, "headers": replay_headers}
                for path in ("/replay", "/replay.html")
            ),
        ],
        "rewrites": [{"source": "/replay", "destination": "/replay.html"}],
    }
    config = {"revision": revision}
    if public:
        vercel["regions"] = ["syd1"]
        vercel["rewrites"].append({"source": "/api/pt-plus/:route*",
                                   "destination": "/api/pt-plus-gateway?route=:route*"})
    else:
        config = {"piOrigin": origin, **config}
    files = {
        "index.html": hosted_page(live, public=public),
        "replay.html": hosted_page(replay, "{{REPLAY_KEY}}", public=public),
        "preview-config.js": "window.ptPlusPreviewConfig = Object.freeze(" + json.dumps(
            config
        ) + ");\n",
        "vercel.json": json.dumps(vercel, indent=2) + "\n",
    }
    for source in (ASSETS / "workout.js", *(LIVE / name for name in ("camera.js", "replay.js"))):
        files[source.name] = routed_javascript(source, public=public)
    for source in (
        ASSETS / "workout.css", PREVIEW / "preview-transport.js",
        *(LIVE / name for name in ("captions.js", "replay.css")),
    ):
        files[source.name] = source.read_bytes()
    if public:
        files["public-transport.js"] = (PREVIEW / "public-transport.js").read_bytes()
        files["workout.css"] += b"\n#public-connection-notice { max-width: 620px; margin: 10px auto; padding-inline: 16px; }\n"
        files["api/pt-plus-gateway.mjs"] = gateway_source
        (destination / "api").mkdir()
    for name, value in files.items():
        (destination / name).write_bytes(value.encode() if isinstance(value, str) else value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pi-origin")
    mode.add_argument("--public", action="store_true", help="Use the same-origin anonymous workout gateway")
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        build(args.output, args.pi_origin, args.revision, public=args.public)
    except ValueError as error:
        parser.error(str(error))
    print(f"PT Plus assets written to {args.output}")


if __name__ == "__main__":
    main()
