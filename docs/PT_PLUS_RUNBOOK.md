# PT Plus runbook

## Run the live browser app

Use the private repository's `codex/pt-plus-live` branch for the live app.
The browser sends camera frames to the Pi and accepts setup replies through
short microphone windows. The Pi owns the workout state, and the Mac handles
Whisper transcription, MiniCPM intent for open replies, and coach speech.
Camera reconnects preserve completed reps and sets and reacquire a stable
upright pose before reopening the counter. A lens switch discards partial motion
and waits for at least half a second of clear upright frames from the replacement
lens before counting a new descent.

Run the app on the Mac from a clean, committed checkout. Supply your existing
local configuration for the SSH alias, the Pi's pinned MediaPipe runtime and
pose bundle, and the Mac's Whisper tiny.en checkpoint, local llama-server,
and intent GGUF. The Mac requires the Whisper Python environment, FFmpeg,
and the built-in Alex voice. The Pi requires its existing private Tailscale
Serve setup. Set these shell variables locally and leave them out of Git.

```sh
python3 apps/pt-plus-live/launch_joined.py \
  --pi "$PT_PI_ALIAS" --pi-python "$PT_PI_PYTHON" \
  --pose-model "$PT_PI_POSE_MODEL" --port "$PT_HTTPS_PORT" \
  --whisper-model "$PT_MAC_WHISPER" --llama-server "$PT_MAC_LLAMA_SERVER" \
  --intent-model "$PT_MAC_INTENT_MODEL"
```

The launcher prints the Git revision and the private HTTPS URL. It stages that
revision on the Pi, reserves a separate route on the selected unused port,
and uses an ephemeral token over SSH for the Mac voice worker. Keep the
launcher running during the session. `--duration` bounds the session and
defaults to two hours. `--media-dir` can point to locally held hash-pinned
catalogue clips on the Pi. Upload replay in the browser also works with a
local file. Recording data, keys and weights stay outside the archive.

Open the private URL with Tailscale connected. Enable the camera and
microphone, select Squats, and give the plan when **Listening — speak now**
appears. A clear plan starts when framing is ready. **Try voice again**
opens a fresh turn after a miss. **Continue without voice** starts with the
typed plan when framing is ready. **Stop camera** preserves workout progress.

Check source changes from the repository root:

```sh
python3 -B -m unittest discover -s apps/pt-plus-live -p 'test*.py'
PYTHONPATH=. python3 scripts/build_pt_plus_preview.py --check
```

## Protected live preview candidate

The candidate uses a static frontend on an authenticated HTTPS deployment. The
owner's browser sends frames and short microphone replies directly to the Pi
over Tailscale. The Pi accepts one configured browser origin, verifies the
Tailscale Serve owner and expected Host, and retains the live camera, voice,
and replay session checks. The Mac voice worker still uses the existing private
connection to the Pi. The frontend bundle contains the Pi origin and Git revision.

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
cannot open the session. Then use Safari to test the camera, short voice reply,
framing, counts, coach audio and Stop. A browser test across private HTTPS
origins checks CORS and application behavior. The public-to-private request
from the approved Vercel origin still needs its own Safari check. If that
request is blocked, keep using the private workout origin until a protected
same-origin gateway is separately approved and tested.

## Public workout without sign-in

Build the public site and Function together from the release revision:

```sh
PYTHONPATH=. python3 -B scripts/build_pt_plus_live_preview.py \
  --public --revision "$(git rev-parse HEAD)" --output "$PT_PUBLIC_OUT"
```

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
| Pi workout process | Run the independent loopback process below using the same release SHA. Supply `forward_key` and the dedicated Mac voice reverse-forward `port` and `token` via a private JSON input file. |
| Mac voice process | Run `apps/pt-plus-live/mac_worker.py` in the local Whisper runtime. Its private JSON input uses `port`, `token`, `llama`, `checkpoint`, `whisper` and `log`. Forward only its listener port to Pi loopback over SSH. |

```sh
PYTHONPATH=. "$PT_PI_PYTHON" -uB apps/pt-plus-live/public_workout.py \
  --origin "$PT_PUBLIC_ORIGIN" --gateway-host "127.0.0.1:$PT_GATEWAY_PORT" \
  --port "$PT_GATEWAY_PORT" --revision "$(git rev-parse HEAD)" \
  --model "$PT_PI_POSE_MODEL" < "$PT_PI_PRIVATE_CONFIG"
```

Run the Pi process independently of the Mac connection so counting, rest,
and button controls continue when voice is unavailable. Voice readiness
requires an authenticated health response from the configured Mac worker.
Visitors enable camera and microphone from the workout page. In a degraded
voice session they can continue with buttons and re-enable voice when the
worker returns.

Sessions use a short-lived, in-memory workout with a secure, host-only cookie.
The tab also keeps a session proof so it can reconnect to the same workout
after moving between Wi-Fi and cellular. A successful reconnect preserves
the plan and counts, and does not renew the workout's maximum lifetime.
The Pi limits admission and active pose and voice workloads. The app accepts
live video frames, short replies, and linked-video replay. The public build
ships without the private video catalogue assets. Do not turn on body or
transcript collection in infrastructure logging.

In public replay, paste a Wikimedia Commons video file page or a supported
direct DVIDS or Commons video link. The browser reads the file from its
source and sends resized frames through the same-origin relay. YouTube watch
links require an approved catalogue entry.

Standard replay samples ten frames per second in small, ordered batches. For
clips up to eight seconds, it checks all samples before starting uninterrupted
1× playback. Longer clips start after preparing a short buffer and pause to
refill it when processing falls behind. Counts appear below the video at their
confirmed video timestamps. Spoken counts use the same timing and prepare the
next numbers ahead of time. A clear side view can establish a squat from one
visible hip, knee, and ankle. A short tracking gap can hold an already measured
squat until a fresh, upright measurement confirms the return on the same leg.
When the view ends above the ankle, a side-view replay can count from a clearly
tracked torso, hip and knee after a stable standing setup. It measures lowering,
bend and return from the visible landmarks. If a single thigh estimate jumps
after a measured squat bottom, the counter can wait up to 250 ms for reliable
measurements on the same side. A camera cut or a missing tracked knee clears
the partial movement.
Interactive workout rehearsal processes each sample in turn to keep manual
controls aligned.

For release, verify the exact signed-out HTTPS origin and matching Pi
revision. Check anonymous access from two clean browser profiles, camera and
mic permissions, counts and speech with captions, button-only operation
when the Mac worker disconnects, and rejection of untrusted gateway requests.
Exercise this on iPhone Safari before replacing the current public demo.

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
