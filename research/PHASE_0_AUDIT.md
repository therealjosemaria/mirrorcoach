# Phase 0 technical audit

Audit date: **29 October 2026, Australia/Sydney**. Repositories were inspected
through the GitHub connector at the commits below, not assumed to match the
handoff. Local host: Linux aarch64 / Python 3.13.5; no Swift, Xcode, iPhone or
glasses available to these tests. This document records source findings and
prototype decisions; Phase 0 real-footage benchmarking remains pending.

## Findings and reuse decisions

| Repository | Audited commit | Decision |
| --- | --- | --- |
| [Meta DAT iOS](https://github.com/meta/meta-wearables-dat-ios/tree/bbae597cd1c748cd29b9375a1624a8d75b1c9e14) | `bbae597cd1c748cd29b9375a1624a8d75b1c9e14` | Use official CameraAccess app as the device integration baseline; keep SDK lifecycle there |
| [AI Gym Coach](https://github.com/Feki-Tech/ai-gym-coach/tree/6400cb23b1cf68be3d83f2eeadeab05984d6cfbe) | `6400cb23b1cf68be3d83f2eeadeab05984d6cfbe` | Useful reference and runnable Python tests; no source incorporated because a reuse licence was not found |
| [Exercise Form Correction](https://github.com/shahmir2004/exercise-form-correction/tree/b1e56f009f4db193514216914ddb4b69c49c684a) | `b1e56f009f4db193514216914ddb4b69c49c684a` | Reuse the small standalone MIT counter; defer its full classifier/server stack |

### Meta DAT: functional source and platform constraints

The [CameraAccess sample README](https://github.com/meta/meta-wearables-dat-ios/blob/bbae597cd1c748cd29b9375a1624a8d75b1c9e14/samples/CameraAccess/README.md)
specifies iOS 17.2+, Xcode 26.4+, Swift 6.3+. Its source creates a DeviceSession,
adds a Camera and subscribes to its stream. The audited sample selects compressed
HEVC (`hvc1`) at low resolution and 24 fps; a VideoToolbox decoder produces
preview images. Backgrounding stops the active sample session. These are source
observations, not proof that this exact SDK/firmware combination runs on Gen 1.

The [SDK LICENSE](https://github.com/meta/meta-wearables-dat-ios/blob/bbae597cd1c748cd29b9375a1624a8d75b1c9e14/LICENSE)
references Meta's developer terms and acceptable-use policy; it is not a
permissive open-source grant. The [terms endpoint](https://wearables.developer.meta.com/terms)
required login and the policy endpoint could not be retrieved. No conclusion about
commercial rights is made. Use the sample under the applicable signed-in terms.

The repository README distinguishes experimental camera-stream PCM audio from
ordinary Bluetooth capture, and the sample's AudioCaptureHandler captures glasses
microphone audio through HFP. Do not assume all motion/speech APIs listed in the
SDK are supported on Gen 1 or publishable. Account availability, firmware support,
regional eligibility and target-device audio performance remain hardware checks.

### AI Gym Coach: external streams and reflected landmarks

The native iOS [CameraService](https://github.com/Feki-Tech/ai-gym-coach/blob/6400cb23b1cf68be3d83f2eeadeab05984d6cfbe/ios/GymCoach/Sources/CameraService.swift)
is wired to `AVCaptureSession`, obtains a pixel buffer and runs Apple Vision.
It does not expose an external Meta-stream ingestion method in the inspected
service. The [SessionEngine](https://github.com/Feki-Tech/ai-gym-coach/blob/6400cb23b1cf68be3d83f2eeadeab05984d6cfbe/ios/CoachCore/Sources/CoachCore/SessionEngine.swift)
accepts `process(_ raw: Skeleton, t: Double)`, so its movement layer is independent
of the physical camera. Technically an adapter can replace capture and feed
landmarks; source reuse still requires permission.

Its landmark layer uses a 15-joint Vision subset, converts y to a top-left origin,
selects a side by confidence, smooths joints and calculates angles. The service
uses the first detected person. No reflected-wearer identity or mirror-specific
evaluation was found in those inspected files. Horizontal reflection preserves
angles mathematically; it does not establish reliable model labels, subject
selection or useful form feedback in mirror footage. Therefore the answer is
**landmark-compatible in principle, mirror support unproven**.

The full recursive tree at the audited commit contains no licence file. Its
Python runtime declares MediaPipe, OpenCV, NumPy and pyttsx3; optional voice input
adds sounddevice and faster-whisper. The Swift core is a separate package. We
inspected and ran Python code in a temporary directory for evaluation; none is
vendored in MirrorCoach. Public visibility is not treated as permission to copy.

### Exercise Form Correction: reusable components

The [MIT licence](https://github.com/shahmir2004/exercise-form-correction/blob/b1e56f009f4db193514216914ddb4b69c49c684a/LICENSE)
grants reuse subject to its notice requirements. The retained copyright holder is
Muhammad Shahmir Ahmed. The backend accepts MediaPipe-style landmarks, extracts
features, classifies with an HMM, runs exercise modules and exposes WebSocket
endpoints. Its dependencies include FastAPI, NumPy, SciPy, Pydantic and optional
Supabase. This is a Python backend, not a ready-made on-device iOS engine.

The [rep counter](https://github.com/shahmir2004/exercise-form-correction/blob/b1e56f009f4db193514216914ddb4b69c49c684a/backend/pipeline/rep_counter.py)
uses only the Python standard library. It supplies hysteresis, smoothing, phase
signals and completed-rep records; that is enough to reuse in the first slice.
We retained the module and licence, added explicit capture/replay timestamps,
and placed pose validation, tracking-loss reset, curl phase wording and coaching
outside it. Upstream's mechanical phase names invert the conventional lifting/
lowering interpretation for curls; our adapter maps these explicitly.

The full upstream classifier and form-rule system may be reusable later, but
would add multiple dependencies and require reflected-video validation and an iOS
port. They are **not integrated or benchmarked by our synthetic counter test**.

## Test evidence

| Check | Actual result | Scope |
| --- | --- | --- |
| Exercise Form Correction `python -m pytest tests -q` | **102 passed**, one deprecation warning | Upstream backend tests, including HTTP/WebSocket; no real-video evaluation |
| AI Gym Coach `python prop_tests.py` | **12 properties × 300 cases passed** | Generated Python invariants, not pose inference accuracy |
| AI Gym Coach `python pose_coach.py --selftest` | Checks 1–24 reached; voice and MediaPipe checks skipped; **failed at check 25** | OpenCV absent: fallback sets `cv2=None`, then E2E path accesses `cv2.CAP_PROP_FPS`; later checks not run |
| Meta CameraAccess / AI Gym Coach Swift tests | **Not run** | No Swift/Xcode toolchain or Apple device on host |
| MirrorCoach `python -m pytest -q` | **18 passed** | Synthetic geometry/counter and real loopback HTTP integration |
| MirrorCoach synthetic benchmark | **10/10 counts in all three generated cases** | Direct, reflected, reflected with injected upper-arm displacement; 780 frames each |

Upstream Python sources were fetched at their pinned commits into
`/tmp/mirrorcoach-upstream/backend` and `/tmp/mirrorcoach-feki-audit`; test logs and
versions are recorded in `research/VALIDATION.md`. The first backend run skipped
six cases because httpx was missing. Installing it and running with socket access
allowed all 102 cases to pass. This audit did not fix upstream failures or claim
that every repository's complete test matrix passed.

## Pose model benchmark review: no production selection

The [MediaPipe published comparison](https://github.com/google-ai-edge/mediapipe/blob/master/docs/solutions/pose.md)
reports GHUM Lite/Full/Heavy latency of 20/25/53 ms on Pixel 3 GPU and 25/27/38 ms
on a 2017 MacBook Pro. Its evaluation uses single people at 2–4 m in Yoga, Dance
and HIIT datasets and a 17-keypoint subset; it is historical vendor evidence,
not a mirror-glasses benchmark or a current iPhone comparison. The same page's
older Apple Vision comparison cannot establish current Vision performance.

The [TensorFlow MoveNet benchmark](https://github.com/tensorflow/tensorflow/blob/master/tensorflow/lite/g3doc/examples/pose_estimation/overview.md)
reports Lightning FP16 at 25 ms and Thunder FP16 at 45 ms on Pixel 5 GPU, with
mAP 63.0 and 72.0 respectively. Those COCO single-person measurements use different
hardware/data from MediaPipe's table; they are not a cross-table ranking for this
product. [Apple's Vision documentation](https://developer.apple.com/documentation/vision/detecting-human-body-poses-in-images)
provides a native image-request interface but no equivalent target-device mirror
benchmark was obtained in this audit.

**Decision:** keep a model-neutral landmark interface. The original iOS bridge
uses Vision only as an experimental benchmark adapter without downloading model
weights. Production model choice remains open until the protocol in
`benchmarks/README.md` is run on actual reflected gym footage. OpenCV is useful
for offline decoding/replay; Core ML is an iOS deployment mechanism, not itself
an exercise-recognition model. Dataset licences and participant consent need to
be recorded before adding benchmark clips or training assets.

## Smallest implemented slice and unresolved milestone

Implemented: pose parsing → arm geometry → reused curl counter → structured
observation → rate-limited cue → optional local summary. A temporary local
landmark service and an original Swift Vision/TTS bridge connect the intended
frame and audio boundaries; no upstream Meta or Feki source is copied into it.

New implementation still required: production reflected-wearer tracking;
classifier integration; validated form rules; skeletal debug overlay; on-phone
counter/storage; voice commands; weight capture; actual rest timing; conversational
memory; interruption recovery validation; and additional exercises.

The first live glasses milestone is **not achieved**. The next concrete step is
building the pinned official sample and our bridge on a Mac, then running the
controlled single-person ten-curl demonstration using `docs/IOS_INTEGRATION.md`.
Live >=95% count accuracy and <1 s median audible feedback latency remain targets.
Competitor beta requests and commercial-product testing were not performed;
this assignment's immediate work focused on the three priority repositories.
