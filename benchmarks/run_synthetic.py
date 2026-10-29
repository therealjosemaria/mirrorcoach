"""Counter smoke benchmark. Does not benchmark video, pose models or audio."""
import json
from pathlib import Path
import statistics
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mirrorcoach.engine import CurlSession
from mirrorcoach.fixtures import curls
from mirrorcoach.pose import Pose


def main():
    rows = []
    for name, frames, expected in [
        ("synthetic_curls", list(curls()), 10),
        ("synthetic_reflected_curls", list(curls(mirrored=True)), 10),
        ("synthetic_reflected_upper_arm_displacement", list(curls(mirrored=True, swing=True)), 10),
    ]:
        session = CurlSession()
        latencies = []
        cues = 0
        for frame in frames:
            start = time.perf_counter_ns()
            result = session.process(Pose.parse(frame))
            latencies.append((time.perf_counter_ns()-start)/1e6)
            cues += bool(result["cue"])
        rows.append({"case": name, "expected": expected, "actual": session.reps,
                     "exact_count_match": session.reps == expected, "frames": len(frames),
                     "cues": cues, "engine_median_ms": statistics.median(latencies),
                     "engine_p95_ms": sorted(latencies)[int((len(latencies)-1)*0.95)]})
    report = {"scope": "synthetic landmark counter smoke test only", "cases": rows,
              "real_mirror_accuracy": None, "capture_to_audible_latency_ms": None}
    print(json.dumps(report, indent=2))
    return int(any(not row["exact_count_match"] for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
