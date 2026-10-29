# Validation record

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
