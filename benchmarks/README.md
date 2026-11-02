# Evaluation plan and current limits

## Offline frozen-checkpoint research

The 30 October batch needs no phone, glasses or Pi. Results and curated creator
attribution are in `offline-results/2026-10-30/`; raw media, model binaries and
upstream checkouts remain in gitignored `private/offline/`. The environment is
isolated from the standard-library prototype. Read the matching section in
`research/VALIDATION.md` before interpreting the results.

Create a disposable Mac research environment and install the recorded direct
dependencies (these are not Raspberry Pi deployment requirements):

```bash
python3 -m venv /tmp/mirrorpt-research-venv
/tmp/mirrorpt-research-venv/bin/python -m pip install -r research/offline-requirements.txt
```

Replay the original PoseRAC checkpoint with the exercise chosen before inference;
the runner never reads a ground-truth repetition count. The macOS MediaPipe graph
needs a usable graphics context even for its CPU pose graph:

```bash
XDG_CACHE_HOME=/tmp/mirrorpt-cache MPLCONFIGDIR=/tmp/mirrorpt-mpl /tmp/mirrorpt-research-venv/bin/python scripts/offline_poserac.py --source benchmarks/private/offline/upstream/PoseRAC --video benchmarks/private/offline/videos/12minuteathlete-air-squat.mp4 --exercise squat --output benchmarks/private/offline/results/poserac-squat.json
```

Prepare small clips with an offline whole-clip full-body ROI, padding and
aspect-preserving letterboxing. This generates both H.264 MP4 and VP9 WebM at
256×384, 16 fps and benchmarks decoding locally. A live ROI needs a causal
tracking/calibration replacement; it cannot use future frames:

```bash
XDG_CACHE_HOME=/tmp/mirrorpt-cache MPLCONFIGDIR=/tmp/mirrorpt-mpl /tmp/mirrorpt-research-venv/bin/python scripts/prepare_offline_video.py --video benchmarks/private/offline/videos/12minuteathlete-air-squat.mp4 --output-dir benchmarks/private/offline/prepared
```

Audit and replay the frozen FitCoach encoder/classifier without loading its LLM.
This checks every inference tensor and exports a classifier-only checkpoint;
the export removes an unused detector and does not quantize or train anything:

```bash
/tmp/mirrorpt-research-venv/bin/python scripts/offline_fitcoach.py --source benchmarks/private/offline/upstream/FitCoach --model-dir benchmarks/private/offline/models/fitness_ally_hypermodel --video benchmarks/private/offline/prepared/12minuteathlete-air-squat-body-256x384.mp4 --start-seconds 24 --max-seconds 6 --output benchmarks/private/offline/results/fitcoach-body-motion.json
```

Do not equate a horizontal flip with an actual moving-mirror recording, a small
file with inexpensive decoding, or a recogniser/counting model with a validated
form assessor. Keep the whole body and context in the default crop. Body-part
crops should only be added for models designed to consume them.

`python3 benchmarks/run_synthetic.py` checks direct/reflected kinematics and the
coaching path. Generated skeletons are not gym footage. The saved report labels
real-mirror accuracy and capture-to-audible latency as unmeasured.

## Benchmark before selecting a pose model

Use consented recordings from the actual glasses/iPhone, with a trained reviewer
labelling completed curl cycles and agreed visible deviations. Keep recordings
in `benchmarks/private/` (gitignored) and do not collect bystanders without consent.
No gym footage was supplied in this handoff; the real-video benchmark is pending.

Record each clip's content hash, consent reference, split, phone/iOS version,
glasses/firmware, resolution/FPS, model revision, inference delegate and thermal
state. Annotate rep event times, selected anatomical side, occlusions, mirror
orientation, confidence failures and reviewer-labelled deviation intervals.

Compare Apple Vision, MediaPipe Lite/Full and MoveNet Lightning/Thunder on the
**same frames**. Include full/partial body framing; 1–4 m mirror distance; gym
lighting; head movement; both anatomical sides; weights occluding wrists; partial
reps; loss/reacquisition; direct versus reflected views; people entering/exiting;
and two mirrors. Split by participant, not adjacent frames. Use at least 20 sets
across multiple participants before interpreting the first 95% target.

Report exact set-count agreement, total absolute count error / labelled reps,
rep-event precision/recall within a declared timing tolerance, joint visibility
and tracking dropout rate, angle error versus reviewed labels, form-cue
precision/recall, dropped frames, inference median/p95 and energy/thermal behaviour.
Use confidence intervals and failure-case clips; don't infer form accuracy from
count accuracy. Reviewer labels and sample size remain required inputs.

Capture-to-audio latency needs separate instrumentation: capture/PTS → decode →
pose → counter event → cue scheduling → speech request → **audible onset** measured
with loopback recording or synchronized external audio. A Python timer, HTTP
round-trip or call to `speak()` cannot establish audible latency below one second.

Hardware milestone acceptance: a controlled mirror scene, ten labelled curls,
correct audible counts, agreed useful technique cue, saved set, and no phone
interaction during the set. Then validate >=95% count accuracy on the declared
test set and median capture-to-audible latency <1 s. Neither target is claimed yet.

## Current squat reference pipeline — 31 October 2026

Use the current development handoff and `research/PROGRESS_2026-10-31.md` before
historical curl milestones above. The active native3D reference pipeline combines
accepted-only posture distances and causal past-only tempo summaries. It does not
yet give validated posture corrections. Core/runtime uses only the standard library;
pose extraction and covariance fitting use isolated research dependencies.

Replay already-cached features without repeating pose inference:

```bash
.venv/bin/python scripts/replay_coaching_components.py --motion-model benchmarks/offline-results/DC-011/motion-reference-model.json --posture-model benchmarks/offline-results/DC-012/posture-reference-model.json --features benchmarks/private/offline/dc015/mmfit-w20-world/world-features.json --world-report benchmarks/private/offline/dc015/mmfit-w20-world/world-report.json --output /tmp/mirrorpt-w20-replay.json --role reserved_recording_probe
```

This validates source/extractor contracts and checks prefix-invariant outputs.
The reserved probe is not technique-labelled and must not be used for tuning while
claimed untouched. Cache/report/model hashes accompany results. Main reviewed
Marine timings are development data, so the fitted0.025s error is not independent
accuracy. Automatic labels remain estimates; final Marine standing is censored.

The private static page at `http://100.64.230.61:8768/progress/` names each original
and shows optional diagnostics separately. It requires no frame annotation or
new accounts. Build it from the already-prepared manifest/media (hashes verified):

```bash
.venv/bin/python scripts/build_progress_review.py --root benchmarks/private/offline/progress
```

`render_component_replay.py` takes `--video`, `--report`, `--output`, `--label` in
the research environment. It checks matching source SHA/clock, shows only summaries
emitted by the displayed time, verifies the full output decode/frame count and
records derivative hashes. Overlays are review artifacts, never model inputs.
Use the accepted Marine anchor without requesting its review again. New MM-Fit
examples need only high-level posture/tempo/visibility decisions; source exercise
labels are not automatic technique approval. No raw/private media belongs in Git.

## Posture guidance research candidate — DC-025

`mirrorcoach/posture_guidance.py` measures standing-relative knee/hip movement
and generates scoped reference suggestions/reinforcement. Fit provenance, frozen
candidates and earlier failed policies are under DC023–025 results. No independent
corrective-feedback accuracy claimed; w20 was used for policy design. The head
reinforces overall knee range, never whole-form correctness.

Use `scripts/replay_posture_guidance.py fit --manifest ... --output ...` for a
review-checked fit, or `replay --model ... --features ... --components ...
--world-report ... --output ...` for a cached replay. Combined component replay
also accepts `--guidance-model benchmarks/offline-results/DC-025/guidance-model.json`
alongside its motion/posture/tempo arguments. No new pose extraction required.

`render_guidance_prototype.py` uses `--video`, `--guidance`, `--output`, `--label`
for an inspectable saved-video prototype. Local speech-file export may need Mac
speech-service access; no live playback is used. Empty audio fails verification.
A labelled frozen final frame may let the cue finish; do not use the extended
artifact for training or as an altered source timeline. Rendering/speech-onset
checks are not capture-to-audible benchmarks. Private demo `/posture-draft/`.
