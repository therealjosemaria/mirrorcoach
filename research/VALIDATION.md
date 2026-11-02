# Validation record

## Offline model and video evaluation — 30 October 2026

Product name: **Mirror PT**. The user is away and authorised downloading public
exercise footage and testing existing pretrained models without the phone,
glasses or Pi. Mac: M1 Pro, 16 GB unified memory. It is a development host, not
the planned always-on server. No training, Pi access or new hardware session
occurred. Existing camera and simultaneous glasses-speech evidence is retained.

### Inputs and reproducibility

- Public creator clip: [12 Minute Athlete — How to Do a Proper Air Squat](https://www.youtube.com/watch?v=R0vJBTrzLac), requested source interval 15–55 s.
- Public creator clip: [ScottHermanFitness — How To: Alternating Dumbbell Curl](https://www.youtube.com/watch?v=sAq_ocpRh_I), requested source interval 20–50 s.
- Only the squat clip was run through the models. The curl asset was fetched and
  visually inspected; both evaluated checkpoints lack curl classes, so no curl
  inference success is claimed.
- Videos, binaries, raw downloader metadata and retained separate checkouts are
  in gitignored `benchmarks/private/offline/`. Media is for local evaluation,
  not redistribution or training. Curated attribution, hashes and output reports
  are under `benchmarks/offline-results/2026-10-30/`.
- Exact direct package versions: `research/offline-requirements.txt`. Environment:
  `/tmp/mirrorpt-research-venv`; this temporary directory may disappear. Research
  dependencies do not change the standard-library runtime dependency list.
- Original replay/preparation runners and commands: `benchmarks/README.md`.

### FitCoach encoder/classifier: actual frozen-weight run

Source: Qualcomm `a573ee0b98938b81c1b3e19f94c5fab5d1856f26`; encoder archive
from release `v1.0`. The archive contains a checkpoint and its own label map.
The global head has **3,031 labels and no curl labels**. It includes fitness
variants and errors, but label availability alone does not prove error accuracy.

The original loader permissively remaps by tensor order. Our original adapter
uses explicit feature/classifier name-prefix mappings, checks every shape, loads
strictly and verifies tensor equality. All **184 inference tensors** loaded.
Twenty named detector/upsampler tensors are excluded. The inference network has
**18,293,087 parameters**. Repacking the unchanged classifier reduces the binary
from **157,515,969 bytes to 73,231,597 bytes**; this is removal of an unused head,
not quantization, pruning of the classifier, or training. Binaries remain private.

The original 40-second squat clip took **191.99 s** to replay at sampled 16 fps
on CPU with four PyTorch threads. This exploratory run overlapped some other
research work, so it is not an isolated hardware benchmark. A six-second motion
excerpt separately took **29.63 s**. Both runs ranked broad `standing` and
visibility labels highest; useful exercise/form recognition was not established.
A six-second body-cropped motion interval took **29.82 s**, still ranking
`standing` highest. Its strongest squat-related mean score was about **0.00045**.
These sigmoid scores are uncalibrated and are not correctness probabilities.
The model is not accepted as a live Pi baseline. Reproduction on an author-supplied
reference video is needed before attributing the failed recognition to the model
rather than remaining integration/input-domain issues.

The requested four-way full sweep was interrupted for efficiency after the first
40-second run. No completed FitCoach curl or flip result is claimed. The median
per-frame call is misleading because three of four calls only buffer frames;
use total elapsed time and prediction-step timing when comparing runtimes.

### PoseRAC: actual learned counter, no ground-truth selection

Source: `469590b611bde3595eaf163b517263da634e2096`. Published checkpoint:
**10,772,679 bytes**, **2,686,682 parameters**, SHA-256
`21afc8334333e5f5751f0e5d765376a778415285c0ac3078d8358ccb83b2b34a`.
The original network is imported and its state loads strictly. Its eight action
channels include squats, push-ups, pull-ups, front raises and bench pressing;
they do not include curls or trained form-error outputs.

The supplied upstream visualisation chooses an action channel by minimising
error against the ground-truth count (`inference_and_visualization.py`, lines
192–270 at the pinned revision). Our runner instead requires `--exercise squat`
before inference and never reads a ground-truth count. Its eight outputs are
pose-saliency channels, not a validated autonomous exercise recogniser.

Pose input uses MediaPipe 0.10.21's pretrained full pose model and the upstream
33-joint/min-max normalization contract, sampled at 16 fps. Missing detections
reset the counter so a cycle cannot span a tracking gap. Two known input cycles
counted twice in a mechanism check; inserting a missing-pose gap prevented a
spanning cycle. No model parameters or published thresholds were tuned.

| Input | Pose frames returned | Whole-clip count | One-frame-at-a-time count |
| --- | --- | --- | --- |
| Original 854×480 clip | 640/640 | 2 | 2 |
| Horizontal flip | 640/640 | 3 | 2 |
| Padded body crop, H.264 MP4 | 640/640 | 3 | 2 |
| Padded body crop, VP9 WebM | 640/640 | 2 | 2 |

Visual frame review shows **one clear slow stand→squat→stand cycle**, including
a long bottom hold and instruction gestures. This is a provisional visual
observation, not trainer-reviewed rep-event or form annotation. The model's two
single-frame counts therefore suggest overcounting; do not present them as a
successful accuracy benchmark. Returning landmarks on every frame does not
establish their joint-position accuracy.

The original clip's pose pass took **12.23 s for 40 s of video**; subsequent
one-frame neural inference took **0.68 s total**. Body-cropped variants took about
11.94–11.95 s for pose extraction. These are exploratory Mac CPU observations,
not Pi or capture-to-audio measurements.

The full-clip transformer is noncausal: appending later frames changed earlier
predictions by up to 0.35 on the original and 0.44 on its flip. One-frame mode
avoids that future access but changes the released evaluation protocol and still
overcounts this clip. Keep it as a small learned baseline for further evaluation,
not a selected live model or a form assessor.

### Efficient video preparation: tested, not assumed

The preparation runner estimates an **offline whole-clip full-body ROI** from
80 pose samples, adds 15% context padding, preserves aspect ratio and letterboxes
to **256×384, 16 fps**, without audio. ROI on this clip: x=282, y=0, w=202, h=480.
Visual inspection confirmed the prepared frame retains head, hands and feet.
This whole-clip union uses future frames; live use needs causal tracking or an
initial calibration box. It is not multi-person identity tracking.

| Input/output | Size | Change from original | Local decode time |
| --- | --- | --- | --- |
| Original 854×480, 29.97 fps | 641,479 B | — | 0.625 s |
| Body crop, MP4/H.264, CRF 28 | 221,968 B | 65.4% smaller | 0.080 s |
| Body crop, WebM/VP9, CRF 36 | 326,853 B | 49.0% smaller | 0.077 s |

The two encoder CRF values do not imply matched perceptual quality. This is a
single local comparison, not a general codec ranking or a Pi benchmark. Both
prepared clips retained 640 pose detections and the same one-frame model count;
whole-clip counts varied, so model-output invariance is not established. Reducing
file size does not remove the CNN's fixed input compute cost. Full-body context
is retained; body-part crops require a model designed for those inputs.

### Checks and remaining work

` .venv/bin/python -m pytest -q ` completed with **30 passed**, plus the existing
unknown `asyncio_default_fixture_loop_scope` option warning. This includes strict
checkpoint mapping/shape coverage and crop geometry/invalid-input tests. Actual
video runs check finite outputs, strict model state, frame dimensions, frame rate
and duration. The downloaded media and model binaries remain excluded from Git.

Next: expand frozen-checkpoint evaluation with clearly labelled normal/held/
partial motion; verify the classifier against an upstream reference clip; seek
released lightweight exercise-quality checkpoints with clear terms and curl
coverage. Do not start training, spend on GPUs or deploy onto the Pi based on
this small exploratory batch.

---

## Original Linux validation record

Run date: 29 October 2026 (Australia/Sydney). Linux aarch64, Python 3.13.5.
Tests used a project virtual environment with system site packages enabled.
Python runtime for MirrorCoach itself has no third-party dependencies.

## MirrorCoach

```text
$ .venv/bin/python -m pytest -q
18 passed in 1.60s
```

HTTP integration tests require loopback socket access. The sandbox initially
denied socket creation; rerunning with socket permission passed both HTTP tests.
The suite verifies the actual HTTP request/response flow through the engine and
SQLite persistence; it does not replace the engine with a mock.

```text
$ python3 -m mirrorcoach.cli demo --mirrored --swing
...
{"timestamp": 38.45, "cue": "10. Set complete. Rest for ninety seconds."}
...
"status": "complete", "reps": 10, "frames": 780
```

`benchmarks/synthetic-results.json` records direct, reflected, and reflected with
injected upper-arm displacement cases. All counted 10 expected reps. The measured
engine-only median was approximately 0.020 ms/frame on this host. This excludes
capture, decoding, pose inference, networking and speech. The JSON intentionally
leaves mirror-video accuracy and capture-to-audible latency null.

Python byte-compilation completed. Swift compilation, native tests and hardware
tests could not run because no Swift/Xcode toolchain or Apple device is available.

`pip wheel --no-deps --no-build-isolation` built the Python wheel successfully;
archive inspection confirmed `mirrorcoach/vendor/LICENSE` is included.

## Exercise Form Correction upstream

Pinned commit: `b1e56f009f4db193514216914ddb4b69c49c684a`.
Only Python backend source/config files were needed for this test run; no video
or model assets were downloaded. Temporary audit directory is outside our repo.

```text
$ cd /tmp/mirrorcoach-upstream/backend
$ /home/jmos0905/meta_pt/.venv/bin/python -m pytest tests -q
102 passed, 1 warning in 0.85s
```

The warning was a Starlette deprecation for its httpx test-client integration.
The first run had 96 passed / 6 skipped because httpx was absent. Installing httpx
and allowing the suite's socket operations resolved those skips. A sandboxed API
run stalled; a bounded rerun outside socket restrictions completed successfully.

Relevant installed versions: numpy 2.2.4, pytest 9.2.0, pytest-asyncio 1.4.1,
fastapi 0.162.0, starlette 1.10.0, pydantic 2.14.1,
pydantic-settings 2.16.2, python-multipart 0.0.32, aiofiles 25.1.0,
httpx 0.28.1 and httpcore 1.0.9. These are audit-environment dependencies, not
MirrorCoach runtime requirements. The upstream environment also contains
python-dotenv 1.2.4. Full production server/dependency compatibility was not tested.

To reproduce independently, check out the pinned upstream commit in a separate
directory and install its backend test requirements plus httpx in an isolated
environment; dependency versions may affect results.

## AI Gym Coach upstream

Pinned commit: `6400cb23b1cf68be3d83f2eeadeab05984d6cfbe`.
Source was inspected and tested temporarily outside our repository, with no
redistribution into MirrorCoach.

```text
$ cd /tmp/mirrorcoach-feki-audit
$ /home/jmos0905/meta_pt/.venv/bin/python prop_tests.py
All 12 properties held over 300 cases each.
```

The properties cover counter bounds, time conservation, parsers, collected-data
partitioning, sensor windows, rest advice, history, finite features and sentence
splitting. These are generated-input invariants, not real exercise accuracy.

```text
$ /home/jmos0905/meta_pt/.venv/bin/python pose_coach.py --selftest
1) joint_angle sanity: OK
...
9) voice engine: SKIPPED (ModuleNotFoundError)
10) MediaPipe landmarker init + blank frame: SKIPPED (mediapipe not installed)
...
24) real eval set: OK (export from reserved slice, dedup, never trains)
25) E2E golden session (full run() via test seams):
AttributeError: 'NoneType' object has no attribute 'CAP_PROP_FPS'
```

The selftest exited 1. OpenCV was unavailable; upstream permits a `cv2=None`
fallback in its test-seam mode but then dereferences that module for FPS. No
upstream code was patched to hide the failure. Subsequent selftest checks did
not execute. Swift package tests and live MediaPipe/TTS were not run.

## Meta upstream

Pinned commit: `bbae597cd1c748cd29b9375a1624a8d75b1c9e14`.
README, licence, CameraViewModel, VideoFrameDecoder and AudioCaptureHandler were
inspected. Sample tests were not run. Registration, firmware support, Gen 1
video streaming, Bluetooth route behaviour and on-device latency remain pending.
