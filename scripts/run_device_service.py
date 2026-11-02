"""Run the development service; export its process token to a private build resource."""
import argparse
import os
from pathlib import Path
import plistlib
import secrets

from mirrorcoach.server import CoachServer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--db", type=Path, default=Path("workout-data/sessions.sqlite3"))
    args = parser.parse_args()
    token = secrets.token_urlsafe(24)
    server = CoachServer((args.host, args.port), args.db, token)
    args.config.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    # O_EXCL refuses to follow/overwrite an existing file, including symlinks.
    fd = os.open(args.config, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as resource:
        plistlib.dump({"endpoint": args.endpoint, "token": token}, resource)
    print(f"Landmark service ready at {args.endpoint}; private configuration written.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        args.config.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
