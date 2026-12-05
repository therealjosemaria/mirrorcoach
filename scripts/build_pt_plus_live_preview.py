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
WEB_ANALYTICS_SCRIPT = '<script src="/_vercel/insights/script.js" defer></script>'
PUBLIC_NOTICE = """<aside id="public-connection-notice" aria-label="Workout service" hidden>
  <p id="public-connection-status" role="status" class="cue"></p>
</aside>"""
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
    if public:
        scripts += WEB_ANALYTICS_SCRIPT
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


def build(destination, origin, revision, *, public=False, static_only=False):
    if not GIT_REVISION.fullmatch(revision):
        raise ValueError("Use a full lowercase Git commit SHA for the Pi revision.")
    if static_only and not public:
        raise ValueError("Only the public build supports static-only output.")
    if public:
        if origin is not None:
            raise ValueError("A public build uses only the same-origin PT Plus gateway.")
    else:
        origin = pi_origin(origin)
    destination.mkdir(parents=True, exist_ok=True)
    if any(destination.iterdir()):
        raise ValueError("Build to an empty directory to keep unrelated files out of the preview.")

    live = page(INITIAL_VIEW, phone_camera=True, video_replay=not public,
                manual_camera=True, live_layout=public)
    if public:
        live = live.replace('<button type="button" id="camera-on"',
            '<p class="muted camera-privacy">PT Plus streams camera frames to count reps. '
            'Pose measurements and lighting diagnostics are recorded on the workout server. '
            'Squat coaching suggestions are experimental.</p>\n'
            '<button type="button" id="camera-on"', 1)
    connect_source = "'self'" if public else f"'self' {origin}"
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
    vercel = {
        "$schema": "https://openapi.vercel.sh/vercel.json",
        "framework": None,
        "installCommand": "",
        "buildCommand": "",
        "headers": [
            {"source": "/(.*)", "headers": [{"key": key, "value": value} for key, value in headers.items()]},
            *({"source": path, "headers": [{"key": "Permissions-Policy", "value": "microphone=()"}]}
              for path in ("/", "/index.html")),
        ],
    }
    config = {"revision": revision}
    if public:
        if not static_only:
            # Standalone CLI releases use the same routes and headers as Git builds.
            vercel = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
            vercel.pop("git", None)
            vercel.pop("outputDirectory", None)
            vercel["buildCommand"] = ""
    else:
        config = {"piOrigin": origin, **config}
        replay_headers = [{"key": "Permissions-Policy", "value": "camera=(), microphone=()"}]
        vercel["headers"].extend({"source": path, "headers": replay_headers}
                                 for path in ("/replay", "/replay.html"))
        vercel["rewrites"] = [{"source": "/replay", "destination": "/replay.html"}]
    files = {
        "index.html": hosted_page(live, public=public),
        "preview-config.js": "window.ptPlusPreviewConfig = Object.freeze(" + json.dumps(
            config
        ) + ");\n",
    }
    if not static_only:
        files["vercel.json"] = json.dumps(vercel, indent=2) + "\n"
    for source in (ASSETS / "workout.js", LIVE / "camera.js"):
        files[source.name] = routed_javascript(source, public=public)
    for source in (
        ASSETS / "workout.css", PREVIEW / "preview-transport.js",
        LIVE / "live-count.js", LIVE / "squat-counts.mp3",
        LIVE / "coach-transition-also.mp3",
        *(LIVE / f"coach-correction-{component}.mp3" for component in ("stance", "hip", "torso")),
    ):
        files[source.name] = source.read_bytes()
    if public:
        files["coaching-log.js"] = (LIVE / "coaching-log.js").read_bytes()
        files["public-transport.js"] = (PREVIEW / "public-transport.js").read_bytes()
        files["workout.css"] += b"\n#public-connection-notice { max-width: 620px; margin: 10px auto; padding-inline: 16px; }\n"
        if not static_only:
            files["api/pt-plus-gateway.mjs"] = PUBLIC_GATEWAY.read_bytes()
            (destination / "api").mkdir()
    else:
        replay = (LIVE / "replay.html").read_text(encoding="utf-8")
        files["replay.html"] = hosted_page(replay, "{{REPLAY_KEY}}")
        files["replay.js"] = routed_javascript(LIVE / "replay.js")
        for name in ("captions.js", "replay.css"):
            files[name] = (LIVE / name).read_bytes()
    for name, value in files.items():
        (destination / name).write_bytes(value.encode() if isinstance(value, str) else value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pi-origin")
    mode.add_argument("--public", action="store_true", help="Use the same-origin anonymous workout gateway")
    parser.add_argument("--static-only", action="store_true", help="Write only public browser assets for Vercel's output directory")
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        build(args.output, args.pi_origin, args.revision, public=args.public, static_only=args.static_only)
    except ValueError as error:
        parser.error(str(error))
    print(f"PT Plus assets written to {args.output}")


if __name__ == "__main__":
    main()
