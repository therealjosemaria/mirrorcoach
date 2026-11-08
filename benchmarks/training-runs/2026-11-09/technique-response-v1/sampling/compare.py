"""Deterministic screenshot-cadence study against a cached descriptive trace."""

import hashlib
import json
import math
import subprocess
from bisect import bisect_right
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parent
PRIVATE = Path("/private/tmp/mirrorpt-technique-response-sampling")
VIDEO = Path("/private/tmp/mirrorpt-puregym-review.mp4")
TRACE = ROOT / "benchmarks/training-runs/2026-11-05/visible-leg-lock-v1/REPLAY.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def state(speed):
    return "lowering" if speed < -10 else "rising" if speed > 10 else "hold"


def analyse():
    sequence = json.loads(TRACE.read_text())["sequence"]
    rows = [r for r in sequence if 3.6 <= r["source_seconds"] <= 6.8]
    times = [r["source_seconds"] for r in rows]
    angles = [r["measurement"]["knee_internal_degrees"] for r in rows]
    phases = ["setup"] + [state((angles[i] - angles[i-1]) / (times[i] - times[i-1]))
                            for i in range(1, len(rows))]
    starts = [i for i in range(len(rows)) if i == 0 or phases[i] != phases[i-1]]
    episodes = []
    for number, i in enumerate(starts):
        end = times[starts[number+1]] if number+1 < len(starts) else times[-1] + 1e-9
        episodes.append(dict(id=f"episode-{number}", phase=phases[i],
                             start=times[i], end=end))

    def interpolated(t):
        left = max(0, min(len(times)-2, bisect_right(times, t+1e-9)-1))
        ratio = (t-times[left]) / (times[left+1]-times[left])
        return angles[left] + ratio * (angles[left+1]-angles[left])

    comparisons = []
    for fps in (1, 2, 4):
        samples = []
        for n in range(math.floor((6.8-3.6)*fps + 1e-9)+1):
            requested = 3.6 + n/fps
            frame = round(requested*25)
            actual = frame/25
            index = max(0, bisect_right(times, actual+1e-9)-1)
            angle = interpolated(actual)
            speed = None if not samples else (angle-samples[-1]["interpolated_knee_angle"]) / (actual-samples[-1]["actual_seconds"])
            samples.append(dict(requested_seconds=round(requested, 6), frame_index=frame,
                                actual_seconds=actual, cached_state=phases[index],
                                cached_state_time=times[index], interpolated_knee_angle=angle,
                                sparse_interval_speed=speed,
                                sparse_interval_state="setup" if speed is None else state(speed)))
        exposures = []
        for episode in episodes:
            exposed = [s for s in samples if s["actual_seconds"]+1e-9 >= episode["start"]
                       and s["actual_seconds"] < episode["end"]-1e-10]
            # The last interval includes the last cached observation exactly.
            if episode is episodes[-1]:
                exposed = [s for s in samples if s["actual_seconds"]+1e-9 >= episode["start"]]
            exposures.append(dict(episode=episode["id"], phase=episode["phase"],
                                  reference_start=episode["start"],
                                  first_exposure=None if not exposed else exposed[0]["actual_seconds"],
                                  delay_seconds=None if not exposed else round(exposed[0]["actual_seconds"]-episode["start"], 6),
                                  missed=not exposed))
        transitions = [dict(time=s["actual_seconds"], phase=s["sparse_interval_state"])
                       for i, s in enumerate(samples)
                       if i == 0 or s["sparse_interval_state"] != samples[i-1]["sparse_interval_state"]]
        comparisons.append(dict(fps=fps, frames=len(samples), samples=samples,
                                cached_episode_exposure=exposures,
                                missed_episodes=sum(e["missed"] for e in exposures),
                                sparse_interval_transitions=transitions,
                                sparse_vs_cached_state_disagreements=sum(s["sparse_interval_state"] != s["cached_state"] for s in samples)))
    return dict(source_sha256=sha(VIDEO), cached_trace_sha256=sha(TRACE),
                cached_episodes=episodes, comparisons=comparisons,
                new_pose_calls=0, training=0, downloads=0,
                caveat="Cached slope labels are a descriptive proxy, not human phase truth. A screenshot label exposure is not a motion inference.")


def sheets(report):
    PRIVATE.mkdir(exist_ok=True)
    frames = sorted({s["frame_index"] for c in report["comparisons"] for s in c["samples"]})
    for frame in frames:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(VIDEO),
                        "-vf", f"select=eq(n\\,{frame})", "-frames:v", "1",
                        str(PRIVATE / f"frame-{frame:03}.png")], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    font = ImageFont.load_default()
    height = 60 + sum(35 + math.ceil(c["frames"]/4)*210 for c in report["comparisons"])
    canvas = Image.new("RGB", (1280, height), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((10, 8), "PureGym squat: REVIEW sampling only; source 3.6-6.8 s; no pose calls", fill="black", font=font)
    draw.text((10, 26), "Labels below come from cached knee-slope proxy, NOT human ground truth or single-image recognition.", fill="black", font=font)
    y = 60
    for comparison in report["comparisons"]:
        draw.text((10, y), f'{comparison["fps"]} fps | {comparison["frames"]} screenshots | missed cached episodes: {comparison["missed_episodes"]}', fill="black", font=font)
        y += 35
        for i, sample in enumerate(comparison["samples"]):
            x = i%4*320
            sy = y+i//4*210
            with Image.open(PRIVATE / f'frame-{sample["frame_index"]:03}.png') as im:
                canvas.paste(im.convert("RGB").resize((320, 180)), (x, sy))
            draw.text((x+5, sy+183), f'{sample["actual_seconds"]:.2f}s | cached: {sample["cached_state"]}', fill="black", font=font)
        y += math.ceil(comparison["frames"]/4)*210
    path = PRIVATE / "puregym-review-1-2-4fps.png"
    canvas.save(path)
    return dict(path=str(path), decoded_pixels_sha256=hashlib.sha256(canvas.tobytes()).hexdigest(),
                width=canvas.width, height=canvas.height)


def main():
    first = analyse()
    sheet_first = sheets(first)
    second = analyse()
    sheet_second = sheets(second)
    reproducible = first == second and sheet_first == sheet_second
    first.update(contact_sheet=sheet_first, reproducible=reproducible,
                 reproducibility_method="Two independent metric computations and frame extractions, identical metrics/source/cache hashes and sheet decoded RGB SHA256.")
    (OUT / "RESULTS.json").write_text(json.dumps(first, indent=2)+"\n")
    print(json.dumps(dict(reproducible=reproducible,
                          comparisons=[dict(fps=c["fps"], frames=c["frames"], missed=c["missed_episodes"],
                                            delay=[e["delay_seconds"] for e in c["cached_episode_exposure"]])
                                       for c in first["comparisons"]], sheet=sheet_first)))
    if not reproducible:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
