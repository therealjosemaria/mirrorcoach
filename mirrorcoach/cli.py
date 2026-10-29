import argparse
import json
import statistics
import time
from uuid import uuid4
from .engine import CurlSession
from .fixtures import curls
from .pose import Pose
from .storage import save_summary


def replay(frames, target=10):
    session = CurlSession(target)
    timings = []
    for frame in frames:
        start = time.perf_counter()
        result = session.process(Pose.parse(frame))
        timings.append((time.perf_counter()-start)*1000)
        if result["cue"]:
            print(json.dumps({"timestamp": frame["timestamp"], "cue": result["cue"]}))
    if not timings:
        raise ValueError("replay contains no frames")
    return {**result, "frames": len(timings), "engine_median_ms": statistics.median(timings),
            "engine_p95_ms": sorted(timings)[int(0.95*(len(timings)-1))],
            "latency_scope": "pose parsing and engine only; excludes capture, pose inference, network and audio"}


def main():
    parser = argparse.ArgumentParser(description="MirrorCoach Phase 0 prototype")
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo")
    demo.add_argument("--mirrored", action="store_true")
    demo.add_argument("--swing", action="store_true")
    demo.add_argument("--save", help="optional SQLite summary destination")
    rp = sub.add_parser("replay")
    rp.add_argument("path", help="JSONL pose frames")
    rp.add_argument("--target", type=int, default=10)
    serve = sub.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--db", default="workout-data/sessions.sqlite3")
    args = parser.parse_args()
    if args.command == "serve":
        from .server import serve as run_server
        run_server(args.host, args.port, args.db)
        return
    if args.command == "demo":
        result = replay(curls(mirrored=args.mirrored, swing=args.swing))
        if args.save:
            save_summary(args.save, str(uuid4()), result)
    else:
        with open(args.path) as f:
            result = replay((json.loads(line) for line in f if line.strip()), args.target)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
