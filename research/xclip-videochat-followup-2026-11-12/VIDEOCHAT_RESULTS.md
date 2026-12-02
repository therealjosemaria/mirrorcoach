# VideoChat3-4B — actual Mac results and focused retests

**Full VideoChat3-4B runs locally on the Mac. Neutral activity-choice prompting
matches all three tested windows; free descriptions remain fragile.** The first
prompt repair did not fix the pause error, and that failure is retained below.
These are activity-recognition tests, not validated posture advice, continuous
streaming, or a reproduction of the native proactive speech gate.

## Release, hardware and execution

- Official model: **MCG-NJU/VideoChat3-4B**, pinned revision
  `9f6107bdfee9686dfe493444022f5cf79a1a6acf`.
- All original safetensors shards downloaded and verified against publisher LFS
  SHA256. Weight files total **8,944,849,752 bytes**. All metadata/source hashes
  are in VIDEOCHAT_DOWNLOAD.json; original source notices remain intact.
- **4,472,378,352 parameters**, all loaded onto Apple M1 Pro MPS, 16 GiB unified
  system memory. No missing, unexpected or mismatched weight keys.
- **Unquantized FP16 execution of the original BF16 checkpoint**. No adapters,
  training or cloud inference. Greedy generation, 96-token ceiling, fresh context
  for each clip. Every completed answer ended before the token ceiling.
- Existing PyTorch 2.11.0 / Transformers 4.57.1 runtime reused without upgrading
  packages. Accelerate 1.11.0 added only in the ignored test dependency folder.
  Low-CPU-memory loading avoids making a second complete RAM copy of the weights.
- Author SDPA vision attention and standard SDPA text attention. A bounded
  nonpersistent position-cache capacity and tested rotary-operation shim support
  Metal; these are execution changes, not learned-parameter changes.
- Model/processor loading is local-only and Python socket connections are blocked
  during preparation and inference. No phone, glasses, Pi, cloud inference,
  new pose calls, voice synthesis, video rendering or app integration.

Primary release and inference source:
[VideoChat3-4B](https://huggingface.co/MCG-NJU/VideoChat3-4B/tree/9f6107bdfee9686dfe493444022f5cf79a1a6acf).
Reported performance below is from this Mac, not the paper's hardware/results.

## Exact inputs and preflight

Same raw **Healthfx ORIGINAL** used for the preceding squat/stop/restart trial.
Three representative windows, **not a full continuous replay**:

| Clip name | Source interval | Visible evidence used for evaluation |
| --- | --- | --- |
| Healthfx ORIGINAL — side squat | **38–42 s** | Squat lowering and rising |
| Healthfx ORIGINAL — standing/setup | **47–51 s** | Standing; hands move behind head; no squat repetition |
| Healthfx ORIGINAL — front squat after restart | **55–59 s** | Squat lowering and rising |

Every window uses the same **eight chronological frames, 2 fps**, with actual
source frame indices and timestamps. Source: 30 fps, 640×360, 3,287 video frames;
no audio enters the model. Author video processing resizes to 168×280, creates
grid `[8,12,20]` and the expected 120 video placeholder tokens. No cropping.

The original 192 source frames used by X-CLIP redecoded pixel-identically.
VideoChat3's actual packed/normalized video tensors were independently inverted
and compared with the source resize for **all 24 frames**: maximum absolute
error **0.0000076294 on the 0–255 pixel scale**. The full person, chronological
motion and colors were visually checked in source-versus-model-pixel sheets.
VIDEOCHAT_INPUTS.json and VIDEOCHAT_PIXEL_CHECK.json retain exact details.

### Runtime failure and repair, before usable answers

The first full load succeeded in **25.723 s**. Its first generation failed in
`Rope2DPosEmb.get_freqs_cis`: `repeat(): Not supported for complex yet!`
on MPS. It produced **zero answers**. The log and attempt ledger are preserved;
this is not scored as a wrong activity prediction.

The compatibility shim keeps the original CPU frequency calculation/repeat,
transfers its small real view to MPS, and applies algebraically equivalent
real-valued rotary multiplication on Metal. CPU complex-versus-real and FP16
Metal-versus-CPU checks pass; frequency transfer is exact. No downloaded source
or weights were edited. See mps_rope.py and test_mps_rope.py.

A separate preflight found an upstream eager-fallback mask discrepancy: eager
adds a Boolean +1 bias where SDPA excludes other packed clips. The runner uses
SDPA, which passes independent explicit per-clip attention math. Eager was never
used for a checkpoint prediction. Full details are in VIDEOCHAT_SETUP_NOTES.md.

## 1. Baseline: ordinary video description

Frozen prompt:

> Describe the person's activity across this short video. Be specific about visible movement. One short sentence in English.

Actual answers, verbatim (generation / total processing times):

1. **Side squat, 38–42 s — activity supported** (8.163 / **8.263 s**):
   “A woman performs a squat exercise in a gym, lowering her body and then standing back up.”
2. **Standing/setup, 47–51 s — description unsupported** (4.694 / **4.736 s**):
   “A woman performs a series of upper body stretches, raising her arms overhead and then bringing them down to her sides.”
   The frames show hands moving behind the head and remaining there. They do not
   show a repeated stretch series or the described return to the sides.
3. **Front squat after restart, 55–59 s — squat activity supported**
   (5.803 / **5.851 s**):
   “A woman performs a squat exercise in a gym, lowering her hips while keeping her back straight and hands clasped behind her head.”
   “Keeping her back straight” is an unsolicited form claim, not a technique
   measurement established by this experiment.

**Activity-level result: 2/3 grounded descriptions.** This does not count the
unverified back-quality phrase as validated coaching. Repaired full-model load:
**21.896 s**, recorded separately from generation.

## 2. First prompt-only retest: squat-session context

VIDEOCHAT_RETEST_CONTRACT.json froze this before generation. Frames, processor,
FP16 weights, attention/shim, token limit and greedy settings stayed identical.

> You are observing a trainee during a squat session. Describe what the person is actually doing across this sequence, not what they might do next. Focus on leg motion: lowering and rising versus standing or setting up. Arm gestures alone do not establish another exercise. Do not invent repeated movements or judge posture quality. One short sentence in English.

Actual answers:

| Input | Verbatim answer | Total processing |
| --- | --- | ---: |
| Side squat | The person is performing a squat, lowering their hips back and down while keeping their feet planted, then rising back up to a standing position. | 7.010 s |
| Standing/setup | The person is performing a squat, lowering their hips back and down while keeping their feet planted and rising back up to a standing position. | 4.972 s |
| Front squat after restart | The person is performing a squat, lowering their hips back and down while keeping their feet planted, then rising back up to a standing position. | 5.647 s |

**No improvement: still 2/3 activity matches, now with a false squat claim during
the pause.** Nearly identical descriptions across different motion provide
evidence of prompt sensitivity. Supplying “a squat session” appears to bias
generation toward the selected exercise; this is not evidence of reliable
current-activity observation. The exact internal cause is not fully isolated.
Load: **20.592 s**. All failed descriptions remain unchanged in the raw artifacts.

## 3. Final neutral activity-choice control

After checking the actual processed pixels, a final **three-generation** control
was frozen, retaining identical frames/model/settings. Only the prompt changed:

> Which description matches the person's visible lower-body activity in this video? A: Standing or adjusting their setup, without a squat lowering-and-rising movement. B: Performing a squat, with visible lowering followed by rising. C: Another activity, or not enough visible evidence to distinguish A and B. Do not infer repetitions from the room or the person's hand position. Choose A, B, or C, then give one brief visible reason. English only.

| Input | Actual final answer | Generation | Total processing |
| --- | --- | ---: | ---: |
| Side squat, 38–42 s | **B. Performing a squat, with visible lowering followed by rising.** | 4.396 s | **4.457 s** |
| Standing/setup, 47–51 s | **A. Standing or adjusting their setup, without a squat lowering-and-rising movement.** | 3.815 s | **3.832 s** |
| Front squat after restart, 55–59 s | **B. Performing a squat, with visible lowering followed by rising.** | 3.442 s | **3.459 s** |

**3/3 choices match visible activity on these development clips.** The model
largely repeats the selected option rather than supplying a distinct explanation.
This is a successful constrained recognition check, not evidence of richer
reasoning or improvement in unrestricted coaching language. Load: **21.248 s**.
Shorter answers also reduce decoding time; the model itself was not optimized.

## Assessment, limits and next decision

The input check passes, the full checkpoint loads, and the unquantized port
produces complete English responses. The observed failures are not established
as missing pose landmarks, bad video feeds, quantization damage or deficient
training. No MediaPipe call occurred. The controlled prompt changes show that
**task framing materially affects the same model's activity decisions** here.

The broad caption prompt overinterpreted gestures. Adding selected-exercise
context did not fix it. Neutral contrasting descriptions improved this narrow
decision. Keep perception questions neutral: knowing the selected exercise does
not establish that repetitions are currently occurring.

Speed is substantially more practical than the prior Stream-VLM core trial,
but **3.46–4.46 s per short neutral response does not meet a 1 Hz decision rate**
in this configuration. Do not interpret per-clip processing as live audio latency.
Post-generation samples show about 8.95 GB active MPS allocation and 10.84–10.89 GB
driver allocation in the neutral run; these are not peak total system-RAM figures.

All cases are from one previously exposed person/recording. No water-break,
walking-away, new person/view, active-versus-rest generalization, or continuous
state/history behavior was established. The native proactive `</Silence>`,
`</Standby>`, `</Response>` protocol was **not** evaluated by these description/
choice prompts. No new posture assessment or speech gate is promoted.

**Decision:** keep VideoChat3 as a locally executable experimental candidate;
retain the neutral-choice setting as a development result. Preserve the existing
MediaPipe Pose Full geometry, Reference Posture Model, coaching policies/queue
and Kokoro-82M Michael pipeline. Next transfer evaluation should use another
existing recording with settings frozen, not further tuning against this clip.

## Verification and call accounting

- **10 full-model generation attempts:** one runtime failure before an answer,
  three repaired baseline answers, three first-retest answers and three neutral
  answers. All completed outputs are retained verbatim with tokens/times.
- **Eight focused tests pass**, including causal windows, stable ranking,
  independent SDPA math, cache invariance and CPU/MPS rotary equivalence.
- Final artifact audit verifies every downloaded source/weight hash, frozen
  settings, cached input hash, exact attempt counts, complete outputs and
  **2,197 protected files unchanged**, including the Git index and working code.
- No training, cloud inference, pose calls, new audio/video, staging, commits
  or pushes. Raw frames and model assets remain Git-ignored/private.

See VERIFICATION.json and the per-stage `VIDEOCHAT_*_RESPONSES.jsonl` /
`VIDEOCHAT_*_RUN.log` files. This comparison is now complete; no further inference
follows automatically.
