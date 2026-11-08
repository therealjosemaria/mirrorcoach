# Review screenshot sampling: 1, 2 and 4 fps

Compared one exposed **PureGym — How to bodyweight squat** interval,
source **3.6–6.8 seconds**, against the unchanged cached 0.2-second knee-angle
trace in `visible-leg-lock-v1/REPLAY.json`. No new pose inference, training,
downloads or reviewer calls. This measures a sampling tradeoff, not new motion
recognition or human-labelled accuracy.

## Frozen method

`FREEZE.json` precedes cadence scoring. A descriptive backward knee-angle
velocity below -10 degrees/s marks lowering, above +10 rising, otherwise hold.
The 10-degree/s boundary is an explicit analysis convention, not a trained phase
classifier or normative tempo. The first cached observation is setup. Resulting
cached episodes are:

- Setup: 3.6–3.8 s.
- Lowering: 3.8–4.8 s.
- Near-bottom hold: 4.8–5.2 s.
- Rising: 5.2–6.6 s.
- Returned hold: 6.6–6.8 s.

Uniform requested screenshot grids start at 3.6 s; the last grid point is 6.6 s
at all three rates. No bonus endpoint is added. Source pixels are 25 fps; requested
times map to the nearest actual source frame, with both times saved. Exposure
uses the latest cached state at or before the actual screenshot time, never a
future cached label. The cached observation clock itself has 0.2-second sampling
and landmark uncertainty; its boundaries are not human ground truth.

## Actual results

| Review density | Screenshots | Descent first-exposure delay | Near-bottom hold delay | Rise delay | Returned hold delay | Missed cached episodes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 fps | 4 | 0.80 s | missed | 0.40 s | 0.00 s | 1 |
| 2 fps | 7 | 0.28 s | 0.28 s | 0.40 s | 0.00 s | 0 |
| 4 fps | 13 | 0.04 s | 0.04 s | 0.16 s | 0.00 s | 0 |

Setup is present at all cadences. The zero returned-hold delay happens because
this grid lands on its cached transition at 6.6 s; it is not a general latency
guarantee. Changing the grid origin or a person's movement would change delays.

Separately, applying the same slope threshold to the sparsely sampled angle
intervals misses the returned-hold transition at both 1 and 2 fps: their long
last intervals still average positive motion. At 4 fps this proxy recovers all
five cached states, with zero state disagreements at its screenshot times.
Angle values at noncached screenshot times are **linearly interpolated cached
measurements**, not newly measured poses. A screenshot exposing a labelled
position and a sparse interval estimating motion are distinct tasks.

## Practical recommendation for this review pipeline

Use 2 fps for an active-exercise overview, 1 fps or sparse anchors for unchanged
setup/context, and temporarily inspect 4 fps around a disputed transition or
correction-response window. For **this 3.2-second fast-change segment**, submit
the 13-frame 4 fps row when the reviewer needs the full lowering/hold/rise context.
It removes the missed pause at a cost of 13 rather than 4 screenshots. Do not
sample whole long demonstrations densely by default or interpret extra similar
frames as independent correctness evidence.

Use existing cached measurements to identify where refinement is useful. If no
motion trace exists, begin with a coarse review and refine an ambiguous interval;
that is review acquisition, not an automatic unvalidated visual activity detector.
No live phase trigger or inference rate changes follow from this study.

## Reproduction and visual check

Run `python3 benchmarks/training-runs/2026-11-09/technique-response-v1/sampling/compare.py`.
It computes metrics twice and independently extracts the same source frames and
renders the sheet twice. Metrics, source/cache SHA256 and decoded RGB sheet hash
matched exactly. Run the helper tests with
`python3 -m unittest discover -s benchmarks/training-runs/2026-11-09/technique-response-v1/sampling -p test_compare.py`.
All five helper tests passed. A separate `ffprobe` per-frame timestamp check
verified all 24 grid entries against decoded source presentation times, with
zero discrepancy; see `SOURCE_CLOCK_CHECK.json`.

`RESULTS.json` retains exact sample clocks, episode delays, sparse-slope outputs,
hashes and reproduction status. A private timestamped combined sheet is saved at
`/private/tmp/mirrorpt-technique-response-sampling/puregym-review-1-2-4fps.png`.
It was visually inspected: the same demonstrator lowers, pauses near bottom and
returns, consistent with the existing contact sheet. Its labels clearly identify
the cached proxy rather than presenting them as independent truth. Raw/private
images and source video were not added to Git.

The default project `.venv` lacked Pillow and stopped before scoring. The existing
system `python3` already has Pillow 12.0.0 and completed the unchanged study;
no package install or environment mutation was needed.
