# PT Plus runbook

## Run the live browser app

Develop on the private repository's `main` branch, on the Pi. `main` contains
the live line plus any changes not yet released; the public
`/preview-config.js` and the Pi service unit name the revision that is live.
Tap **Begin squat workout** to grant camera access. Stand upright in view
until the app shows **Ready to squat**.
PT Plus plays confirmed rep counts through the device speaker. The running
total stays in place while you pause. Tap **Finish workout** to end the workout and **New workout**
to start again at zero. The live page requests camera permission only.

The Pi can count from one clearly tracked shoulder, hip and knee when the
head or ankles are cropped. It measures a lowering and a return toward the
starting position. A new lens or an interruption resets partial movement and
preserves completed reps. **Finish workout** immediately turns off the
camera. The final count stays visible after the Pi confirms the workout ended.

During an active workout on a phone, the first screen shows the camera
preview, a scrollable **Coach activity** log, reps and elapsed time. Camera
selection, Finish and camera checks follow below. The log lists each
supported coaching detection once per completed-rep interval, with the
completed-rep total as a time reference, and marks whether its cue was
spoken. Framing and landmark changes appear once they persist for two
seconds. If coach audio cannot play, the correction appears as a caption in
the log area for five seconds.

To start a private route, use a clean committed checkout and supply the SSH
alias, pinned Pi runtime, pose bundle and an unused private Tailscale port.
Set these values locally and keep them out of Git.

```sh
python3 apps/pt-plus-live/launch_joined.py \
  --pi "$PT_PI_ALIAS" --pi-python "$PT_PI_PYTHON" \
  --pose-model "$PT_PI_POSE_MODEL" --port "$PT_HTTPS_PORT"
```

The launcher prints the revision and private HTTPS URL. Keep it running for
the session. `--duration` defaults to two hours. `--media-dir` points to local,
hash-pinned replay videos. To enable optional speech for replay, add
`--whisper-model`, `--llama-server` and `--intent-model` with local paths for
the Mac worker. Live counting runs on the Pi with or without that worker.

Check source changes from the repository root:

```sh
python3 -B -m unittest discover -s apps/pt-plus-live -p 'test*.py'
PYTHONPATH=. python3 scripts/build_pt_plus_preview.py --check
```

## Protected live preview candidate

The candidate uses a static frontend on an authenticated HTTPS deployment. The
owner's browser sends camera frames to the Pi over Tailscale. The Pi accepts
one configured browser origin, verifies the Tailscale Serve owner and expected
Host, and retains live camera and replay session checks. The frontend bundle
contains the Pi origin and Git revision.

Use an isolated port and the same full Git revision for the bundle and Pi:

```sh
PYTHONPATH=. python3 -B scripts/build_pt_plus_live_preview.py \
  --pi-origin "$PT_PI_ORIGIN" --revision "$(git rev-parse HEAD)" \
  --output "$PT_PREVIEW_OUT"
```

The output directory must be empty. In the live launcher command, add
`--browser-preview-origin "$PT_PREVIEW_ORIGIN"` for the exact, separately
authorized HTTPS deployment. The deployment needs Vercel Authentication or
equivalent preview protection administered at the project level. A static
bundle cannot enforce that protection. Leave the public demo on its existing
deployment.

Before enabling media on the real iPhone, verify that the exact hosted URL
denies a signed-out visit and, with Tailscale connected, that it reaches the Pi
with the matching revision. Verify that other origins and tailnet identities
cannot open the session. Then use Safari to test Begin squat workout,
counts with usable framing, and camera shutdown on Finish workout. A browser test across private HTTPS
origins checks CORS and application behavior. The public-to-private request
from the approved Vercel origin still needs its own Safari check. If that
request is blocked, keep using the private workout origin until a protected
same-origin gateway is separately approved and tested.

## Public workout without sign-in

Vercel's `pt-plus` project builds GitHub pushes to `main` and stages them
without assigning the public domain. The browser bundle identifies its
GitHub commit in `/preview-config.js`. Confirm the staged deployment's
source SHA matches the Pi release SHA before promoting it. Schedule the
Pi service switch and Vercel promotion together when no workout is active.

For a manual release, build the public site and Function together from the
release revision:

```sh
PYTHONPATH=. python3 -B scripts/build_pt_plus_live_preview.py \
  --public --revision "$(git rev-parse HEAD)" --output "$PT_PUBLIC_OUT"
```

### Release notes and Web Analytics

- Write a Git commit body explaining the change, why it was made, and what
  was verified. After pushing, read the remote branch back and add a GitHub
  commit comment with the branch, verified SHA, and the check results.
- Stage the Vercel release with `--meta "releaseSha=$PT_REVISION"` and
  `--meta "releaseNote=$PT_RELEASE_NOTE"`. Set the note to a brief summary of
  the change and checks. Verify both metadata fields on the exact deployment.
  After checking the public URL, link the deployment and record the production
  result in the GitHub commit comment.
- [PT Plus Analytics](https://vercel.com/josemosciaros-projects/pt-plus/analytics)
  is for public page views and visitors. The public HTML loads Vercel's
  same-origin tracking script. After changing the integration, open the
  deployed page without starting a workout and verify a successful page-view
  request and a recorded view. Keep camera frames, audio, transcripts,
  landmarks, and workout results out of Analytics.

### Workout gateway

The browser uses the Vercel origin for all requests. Its gateway sends only
workout routes to a single Cloudflare Worker. The Worker binds one Cloudflare
Workers VPC Service on the existing Pi tunnel. The VPC Service targets only
the dedicated workout process at `127.0.0.1` and its configured HTTP port. Neither
the Pi workout listener nor the Mac worker has a public listener. Keep
the existing owner-only service on its separate route.

Configure these values on the services, with a new random URL-safe forward
key shared by the three server processes. Keep the key out of the frontend,
Git, command-line arguments and logs.

| Service | Configuration |
| --- | --- |
| Vercel Production Function | Exact public HTTPS origin in `PT_PLUS_PUBLIC_ORIGIN`, exact HTTPS Worker origin in `PT_PLUS_GATEWAY_ORIGIN`, secret in `PT_PLUS_FORWARD_KEY`. |
| Cloudflare Worker | Deploy `preview/pt-plus-live/worker/relay.mjs`. Bind the dedicated VPC Service as `PT_PLUS_SERVICE`, set its canonical `http://127.0.0.1:<port>` in `PT_PLUS_INTERNAL_ORIGIN` and set the same `PT_PLUS_FORWARD_KEY` as a secret. |
| Pi workout process | Run the independent loopback process below using the same release SHA. Supply `forward_key` via a private JSON input file. The optional reverse-forward `port` and `token` enable replay speech. |
| Optional Mac replay voice process | Run `apps/pt-plus-live/mac_worker.py` in the local Whisper runtime. Its private JSON input uses `port`, `token`, `llama`, `checkpoint`, `whisper` and `log`. Forward only its listener port to Pi loopback over SSH. |

```sh
PYTHONPATH=. "$PT_PI_PYTHON" -uB apps/pt-plus-live/public_workout.py \
  --origin "$PT_PUBLIC_ORIGIN" --gateway-host "127.0.0.1:$PT_GATEWAY_PORT" \
  --port "$PT_GATEWAY_PORT" --revision "$(git rev-parse HEAD)" \
  --model "$PT_PI_POSE_MODEL" < "$PT_PI_PRIVATE_CONFIG"
```

Run the Pi process independently. **Begin squat workout** turns on the camera
and starts live counting. The Pi keeps one running rep total until
**Finish workout**, which releases the camera. The browser plays live counts
from a bundled Kokoro-82M Michael audio file, with local device speech as a
fallback. The [Kokoro-82M v1.0](https://huggingface.co/hexgrad/Kokoro-82M)
Michael clips cover counts 1 to 100 in fixed 1.25-second slots. Replay speech
is available when the optional worker responds.

After an upright full-body setup, the public live counter can keep using
the same visible shoulder, hip, and knee when other landmarks disappear.
It needs a measured lowering and return. Losing that usable track or
changing the lens invalidates unfinished motion and keeps completed reps.
When the shoulder-hip-knee profile is already counting, as after a cropped
setup, it keeps measuring against its own standing reference, including
after a turn to the side mid-set. The full-body reference then covers only
frames in which that profile has no measurement. Its return check also
compares the thigh's on-screen direction, which a turn changes.
A turn also moves a standing person's tracked landmarks against a reference
set in the other view. In recorded turns replayed on the Pi, side-view
standing placed the shoulder up to 0.17 and the hip up to 0.14 of the
shoulder-to-knee height above a front-view reference, so the first side-view
squat after a turn could go uncounted. Each shoulder-hip-knee reference
records whether the person faced the camera (projected shoulder width at
least 0.25 of that height) or stood side-on (at most 0.18). After a turn
between those views, a reference that is counting and has measured standing
accepts a hip or shoulder up to 0.25 of that height above it as standing, and
the full-body reference no longer compares the thigh's direction. A lowered
hip or shoulder, the same view, or a reference that is only being prepared
during setup keeps the original limits.
Facing the camera, each heel is hidden behind its own shoe, so the framing
check and the counter need an in-frame heel position, not a heel visibility
score; ankles and toes still need both. After a measured bottom on that
shoulder, hip and knee, the return to standing also counts by body shape: the
thigh back under the hip near its standing length and the torso at 0.75 or
more of its standing length. That holds when a tilted phone or a step
closer moves every landmark on screen. Before a measured bottom only the
standing reference positions count as standing.
The camera border turns green only when the counter is armed by a measured
standing position and frames are fresh; a usable view that never measures
standing stays amber ("Stand upright to start counting."). Until a partial-view
reference has measured standing once, a steady standing posture elsewhere in
the image (the person stepped back, or the phone shifted, after its first
frames) replaces it when the thigh-to-torso length ratio stays within 10% and
both segment tilts within 8 degrees for three frames. A held half squat or a
measured bottom never becomes the reference, and a reference that has
measured standing does not move.
A live setup with a clipped or border-margin toe, or one missing foot, starts
the shoulder-hip-knee profile when the head and one shoulder-hip-knee chain
are clearly in view. If both legs still give reliable ankle and world-landmark
evidence, the calibrated full view keeps priority first: a toe crop lasting
2.5 seconds, or 8 seconds without calibration, starts the partial profile.
A crop that clears sooner keeps the full view. Without that evidence the
partial profile starts at once. After the partial profile has measured
standing, a frame without a detected pose within the 0.9-second live gap keeps
that choice for the same camera view (the frame still resets unfinished
motion); a longer loss, a scene cut or a new camera repeats the setup.
A rep with poor form still counts when the measured lowering and return
happen. Leaning the torso toward the camera makes it look shorter; the
shoulder-hip segment may shrink to 0.30 of its standing length. After a
measured bottom, a knee hidden behind the torso, a blurred frame or a frame
without a detected pose keeps the rep open for up to 1.75 seconds while the
camera border stays on counting. The rep then still needs an observed return
to the standing position.
Live stance-width, torso-inclination, and hip-back checks use their own view
and landmark evidence. Torso uses the fitted private reference bank at
`reference-posture.json` next to the Pi pose model. Verify its SHA-256
`6950ba79483915c595fdfe214e1b6e1afa794e8774febc16e18f7ccbd4764a74`.
That side-view comparison is the supported torso check; trainers assess
excessive forward lean from the side. Facing the camera, an experimental
check compares the torso's on-screen height at squat depth with the same
person's standing height. It gives the chest-lift cue only when that height
stays below 0.45 of standing for two frames while the shoulders still face the
camera; see `docs/COACHING_LANGUAGE.md`.
Corrections use the phone's available English system voice and give counting
priority. Stance uses one selected demonstration reference and hip corrective
precision is unverified on real trainees. The torso check has a real
reference-match demonstration and synthetic correction checks; directional
live correction transfer remains unverified.

The public live service records sampled MediaPipe landmark coordinates and
visibility, approximate head and torso brightness, tracking state and rep
count in the Pi service journal. Samples are taken approximately every
300 milliseconds while camera frames arrive, including before a workout
starts. Each sample also lists the capture and arrival gaps before that frame,
plus the counter's state changes and resets since the previous sample, each
reset with its reason (for example `frame_gap`, `not_framed` or
`view_changed`). The sample's `view` field records the counting view
(`mode`), whether the partial-view profile is active and whether the
shoulder-hip-knee fallback has a standing reference or an open rep. When the
frontal world landmarks are reliable it adds their mean knee angle, hip turn
and left-right agreement; a calibrated frontal view also gives its standing
knee angle (`anchor`) and the hip-to-ankle height as a fraction of standing
(`span_ratio`). They contain no images,
audio, names, or session credentials. Each
workout has a randomly generated diagnostic ID. Head and torso brightness
are estimates around detected landmarks, including nearby background. An
unobserved region has no brightness estimate. Journal retention follows the
Pi's system configuration and may end on reboot or rotation. As audited on
5 December 2026, journald on this Pi uses volatile storage under
`/run/log/journal` (cleared at reboot, about 59 MB in use), readable by root
and the `adm` and `systemd-journal` groups. journald's syslog forwarding is
enabled but no syslog daemon is installed, so no `/var/log` copy is written.

Sessions use a short-lived, in-memory workout with a secure, host-only cookie.
The tab also keeps a session proof so it can reconnect to the same workout
after moving between Wi-Fi and cellular. A successful reconnect preserves
the workout and its count, and does not renew the workout's maximum lifetime.
The Pi admits up to six browser sessions per network address and 16 in total.
Idle browser sessions expire after two minutes. On expiry, Live Camera stops
any capture and returns to **Begin squat workout**. Live Camera and Replay share
one pose-processing slot. The app accepts
live camera frames and linked-video replay. The public build
ships without the private video catalogue assets. The sampled pose diagnostics
described above stay in the Pi journal. Do not log camera frames or transcripts.

In public replay, paste a Wikimedia Commons video file page or a supported
direct DVIDS or Commons video link. The browser reads the file from its
source and sends resized frames through the same-origin relay. YouTube watch
links require an approved catalogue entry.

Standard replay samples ten frames per second in small, ordered batches. It
checks the whole recording before playback and shows preparation progress.
After those checks it releases the Pi and plays at 1×, with counts shown at
their confirmed video timestamps. Optional spoken counts are prepared before
playback. The video and on-screen counts can finish even if the network
disconnects after playback starts.

Replay and Live Camera use the same counting profiles. A stable side view can
use one visible hip, knee and ankle. Cropped or inconsistent foot coverage can
use one visible shoulder, hip and knee and a measured standing reference.
Each count requires an observed lowering and a return toward standing. A camera
cut or lost tracking clears the partial movement. Replay uses timestamps from
the recording. Live Camera samples up to 12 fresh frames per second while
the Pi answers, sends up to three per request, and drops stale queued frames.
The Pi checks the original capture timestamps and frame arrival freshness.
Because frames arrive once per network round trip, Live Camera keeps an
unfinished movement across a capture or arrival gap of up to 0.9 seconds.
A longer gap discards it and keeps completed reps. Recorded replay keeps its
0.45-second limit on recording time.

For release, verify the exact signed-out HTTPS origin and matching Pi
revision. Check anonymous access from two clean browser profiles, camera
permission, one-tap setup, clear cropped-view counts, lens switching,
replay speech when enabled, and rejection of untrusted gateway requests.
Exercise this on iPhone Safari before replacing the current public demo.

### Pi replay checks

Two development checks run on the Pi with a local recorded squat video,
the pinned pose bundle and simulated network delay. Neither is an iPhone,
Safari, speaker or real-network test. Keep videos, screenshots and traces
out of Git; the browser check writes them to a private temporary directory.

`scripts/replay_pt_plus_live.py` sends 12 fps frames through the live Pi
session in `camera.js` batches and reports counts, offered corrections,
delivery gaps and every discarded movement with its reason:

```sh
"$PT_PI_PYTHON" -B scripts/replay_pt_plus_live.py --video "$PT_VIDEO" \
  --start 140 --duration 60 --rtt-ms 290 --jitter-ms 60
```

`scripts/replay_pt_plus_browser.py` builds the public bundle, starts the Pi
workout process on loopback, serves the bundle through the real gateway
Function and Worker relay in `scripts/pt_plus_local_site.mjs`, and drives a
390×844 Chromium page with the video as its camera. It reports the visible
count, captions and activity log, then checks that **Finish workout** turns
the camera off. It needs Playwright for Python with Chromium, node, ffmpeg
and openssl:

```sh
~/playwright-agent/venv/bin/python scripts/replay_pt_plus_browser.py \
  --video "$PT_VIDEO" --start 140 --seconds 60 --one-way-ms 145 --jitter-ms 60
```

## Open the preview

Deploy only `preview/pt-plus/` as a static site with the existing project’s
preview protection. Git pushes to the preview branch do not trigger deployment.
The directory is prebuilt and needs no install command,
build command, environment variables, or backend. From the repository root,
serve that same directory locally with:

```sh
python3 -m http.server 8080 --bind 127.0.0.1 --directory preview/pt-plus
```

Open [the local preview](http://127.0.0.1:8080/) and choose **Select Squats**.
Save the default 4×6 plan or enter another plan. Tap **Begin workout** and
watch the timer and simulated counts. **Start next set** resumes from rest,
**Finish workout** ends early, and **New workout** resets to the defaults.
The timer includes rest. Reloading the page starts a new demo. The preview
has no camera, microphone, account, model, or Pi dependency.

If you edit the shared workout page or stylesheet, generate the static assets
from the repository root with `PYTHONPATH=. python3 scripts/build_pt_plus_preview.py`.
Append `--check` to verify the checked-in assets.

## Component diagram

```mermaid
flowchart LR
    Preview["Static preview in browser"] --> Demo["In-memory simulated session"]
    Demo --> Preview
    Glasses["Ray-Ban Meta glasses"] --> Bridge["Native iPhone relay"]
    Browser["Private workout browser"] --> Pi["Pi workout service"]
    Bridge -->|"Fresh JPEGs"| Pi
    Bridge -.->|"Scoped audio"| Mac["Optional Mac ASR, intent and speech"]
    Mac -.->|"Typed proposal"| Pi
    Pi -->|"Status, timing and cues"| Browser
    Pi -.->|"Authorized replies and cues"| Mac
    Mac -.->|"Playback audio"| Bridge
```

The split development service keeps authoritative plan revisions, readiness,
rep counts, set transitions and timing on the Pi. Synthetic controls and the
Pi browser page share markup, styling and rendering. The static run uses a
fixed timer for counts. The development relay provides a candidate private
HTTPS client; wiring it into the signed bridge and published workout page is
a separate device integration step.

## Session sequence

```mermaid
sequenceDiagram
    actor T as Trainee
    participant W as Workout browser
    participant B as Native iPhone relay
    participant P as Pi workout service
    participant M as Optional Mac voice
    T->>W: Select Squats and review suggested plan
    B->>P: Register the camera generation and send fresh frames
    alt Manual workout controls
        T->>W: Save sets and reps
        W->>P: Save exact plan revision
        T->>W: Begin workout
        W->>P: Confirm saved plan
    else Voice available
        M->>P: Propose plan from trainee reply
        P-->>M: Read back saved values and ask if ready
        B-->>P: Acknowledge completed playback
        M->>P: Propose explicit readiness from fresh reply
    end
    P->>P: Validate explicit start and fresh framing
    loop Workout and rest
        B->>P: Send timestamped frames
        P-->>W: Update timer, counts, readiness and cues
        opt Speech available
            P-->>M: Send authorized cue
            M-->>B: Render and relay audio
        end
    end
    T->>W: Finish or start a new workout
```

## Local development

The two Python entry points bind to loopback. In separate terminals, run
`python3 -m mirrorcoach.pi_squat_service --split-voice` and
`python3 -m mirrorcoach.pi_squat_browser`. Set distinct temporary control,
relay and voice credentials when the service prompts. Use the same control
credential at the browser server prompt. Visit
[the local control page](http://127.0.0.1:8780/). The service without a model
accepts synthetic observations for development. A separately provisioned
MediaPipe Pose Landmarker Full artifact with `--pose-model` enables JPEG
analysis. This path requires the corresponding MediaPipe Tasks, Pillow and
NumPy runtime. The artifact and credentials stay outside Git.

| Interruption | Recovery |
| --- | --- |
| Missing or unclear voice | Use the sets and reps fields, **Save plan**, then **Begin workout**. |
| Missing audio playback | Follow on-screen cues and use the manual controls. |
| Frame loss or poor framing | Reframe or reconnect. The service preserves completed counts and waits for fresh evidence. |
| Missed rest prompt | Use **Start next set** when framing is ready. |
| Pi or browser connection lost | The page displays the last confirmed status. Reconnect to restore controls. Restarting the development service clears the in-memory session. |
| iPhone backgrounded | Reopen the bridge and reconnect the glasses. The staged CameraAccess preview stops when backgrounded. |

Run the checks from the repository root:

```sh
python3 -m pytest tests/test_pi_squat_development.py tests/test_pi_squat_guided.py
PYTHONPATH=. python3 ios/DevelopmentTests/run_workout_browser_smoke.py
PYTHONPATH=. python3 ios/DevelopmentTests/run_split_workout_smoke.py
PYTHONPATH=. python3 scripts/build_pt_plus_preview.py --check
```

The Swift package adds a `PiSquatBridge` library. The focused wire smoke
compiles `ios/Sources/PiSquatBridge/PiSquatBridge.swift` together with
`ios/DevelopmentTests/SplitSquatRelaySmoke.swift`. Pass the compiled executable
as `--wire` to `ios/DevelopmentTests/run_split_squat_relay_smoke.py`. It
generates a JPEG and checks frame relay and exact playback acknowledgement.

## Physical acceptance remaining

Use a signed bridge, the intended authenticated workout origin, a private
route to the Pi, and the paired glasses. With the phone unlocked, verify the
Safari tap, bridge foreground, capture start, first fresh decode, and first
and subsequent Pi frame sequences under one run ID. Keep the first Bluetooth
Classic run short and retain only timing and status. If Safari handoff fails,
start the bridge natively to isolate capture and relay. Record first-frame
delay with clock uncertainty. Physical capture, full-body framing in a real
mirror, and wearer audibility require their own tests.
