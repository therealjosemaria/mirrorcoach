# Local adopt/adapt/retain assessment —10November2026

**Decision: retain the working measurement/reference/audio pipeline; adapt the
research architecture; do not promote a new coaching model from this assessment.**
No cloud compute or neural training. The two specialized systems were audited,
not reproduced end-to-end. Six clearly separate generic local VLM calls establish
hardware/output evidence, not a BioCoach/FitCoachPipe comparison score.

## 1. Released-artifact verification

### BioCoach — partly available, substantial integration required

Pinned source: `VILab-Drexel/Biocoach` commit
`5ff175d9eb615637450867c849dfc101fd41ecba`.

- Original-QEVD fusion archive actually downloaded from its official README link:
  **55,074,676bytes**, SHA256
  `33180d25fe4ee21d44981445270768f5f488f6c0eadf699bc24e207f52581efa`.
- Container inspected, then loaded with PyTorch `weights_only=True`, on CPU.
  All9tensors finite. This verifies a readable tensor archive, not training quality
  or end-to-end compatibility; the publisher provides no independent checksum.
- `k_proj`/`v_proj` have shape1280×4096. Our existing Qwen text states are2048wide.
  These weights cannot be directly substituted into that smaller model. Matching
  dimensions alone would not establish compatible representations either.
- The bio-augmented fusion weights still have a coming-soon placeholder.
- README says `golden_standards/` is shipped, but that directory is absent from
  the pinned recursive source tree. An external reference link is advertised;
  those external assets were not verified/ingested here.
- Source metadata has no declared repository licence, and no licence file was
  found in the pinned tree. No BioCoach source is vendored into Mirror PT.
  Source/checkpoint/body-asset/data permissions remain distinct unresolved items
  for product incorporation; public retrieval is not a commercial-use conclusion.
- The original stack needs LLaMA-2-7B, Stream-VLM, EfficientNet video features,
  SHAPY subject geometry and HSMR/SKEL body inputs. MediaPipe landmarks are not
  the same interface as those learned feature/body representations.

The upstream FitCoach release inventory contains **11,162,650,806bytes** of
compressed Stream-VLM weights, plus157,849,600bytes for its video encoder.
Its README recommends48GB GPU VRAM and32GB system RAM. Our Mac has16GiB unified
RAM; Pi has nominal8GB RAM. A CPU loading path exists in BioCoach source, so this
is not a claim that all CPU/quantized ports are impossible. The stock configuration
fails our local resource/input preflight. Quantization and custom fusion support
would require a deliberate port, not merely loading a generic quantized LLaMA.
Those large checkpoints, base-model terms and QEVD datasets were not acquired.

### FitCoachPipe — relevant method, reproducible trained release unverified

The official paper and challenge organizer confirm supervised Qwen3.5 models for
speak/silence selection and feedback, plus SAM3DBody observations, utterance
history and causal past frames. That is task-specific coaching work.

Targeted searches and official pages did not establish an accessible author
code/checkpoint package for the trained gate/content models. This is a limited
release-discovery result, not proof no private/unindexed release exists.
The organizer's `varworkshop/ai_coach_fitness_2026` repository is a **generic
Qwen3-VL baseline**, not the trained FitCoachPipe system. We do not substitute one
for the other or claim its published competition scores as our reproduced results.

## 2. Actual local baseline comparison

We additionally tested local generic VLM feasibility, explicitly labelled apart
from the specialized release audit. Two previously exposed Healthfx sequences
were manually inspected before expectations/prompt freeze:

- **Healthfx ORIGINAL introduction0–3s:** woman standing, no visible squat.
  Personal posture-fault advice is not warranted from those frames.
- **Healthfx ORIGINAL squat lowering64.2–67.4s:** same woman lowers into a squat;
  previous hip-back/compatible torso evidence exists. No new fault was introduced.

Each sequence used3chronological320px-wide full-scene frames. No audio or new pose
inference. This is sampled-video input, not direct continuous-video evaluation.
There is no drinking/water-break example in these two sequences.

| Runtime | Calls | Measured result | Decision |
| --- | ---: | --- | --- |
|Pi5CPU, SmolVLM2-500M-Video-Instruct Q8|4:raw+numeric hybrid for each sequence|36.66–39.23s per fresh-process request;~1GiB processVmHWM;0/4valid structured answers|Do not promote this configuration|
|Mac, existing Qwen3-VL-2B-Instruct MLX4bit base|2:identical raw prompts/frames|1.88/1.66s generation calls after1.12s load;peakMLX allocation2.47GB, not totalRSS;0/2complete structured answers|Latency encouraging; output/grounding criteria not passed|

Pi model/projector files were built/run through pinned MIT `llama.cpp` commit
`d5bbcd1f31dba754f716a26c3a4784502a6b9ede`. Both Q8 files match the publisher's
HuggingFace LFS SHA256 values; total545,593,888bytes. Two CPU threads, no server,
no daemon or existing service change. The experimental CLI produced repeated
prompt fragments; root cause is not fully isolated. No claim that all SmolVLM
models or other runtime versions fail. Logs show substantial repeated image
encoding cost, so a persistent service alone cannot be assumed to remove the gap.

Actual Pi outputs include:

> standing, squatting, talking alone, standing, squatting, talking alone...

> standing

The latter was the squat-hybrid response. Numeric evidence did not make these
outputs usable in the frozen test.

Mac reused the existing1.66GiB4bit base weights, without any earlier experimental
adapter. Isolated runtime:MLX0.32.4,MLX-VLM0.7.12,Transformers5.22.2. Both responses
hit the96token cap and left JSON incomplete. Truncation is a bounded-interface
failure, not proof every underlying judgement is wrong. Nevertheless, visible
errors occur before cutoff: intro activity says squatting; squat text describes
arms at sides although the hands are behind the head. It also makes unsupported
spinal descriptions. No valid professional coaching result is claimed.

The exact MLX-patched processor's six reconstructed pixel inputs match resized
source pixels with **MAE0**. This checks identity/patch order; it does not prove
all model-internal reasoning/attention is correct. No extra model forward or
generation was used for that diagnostic. Parameters remain byte-identical.

Full responses/timings are in `pi-results/`, `mac-results/` and `LOCAL_SCORE.json`.
Raw sources, PNGs and downloaded weights remain private/out of Git.

## 3. Adopt/adapt/retain decision

- **Adopt as a design direction:** separate context-sensitive speak/wait decisions
  from evidence-grounded content, conditioned on recent video and actual utterance
  history. This direction is supported by the research; it is not a trained gate
  newly added to our app.
- **Adapt only after a declared next feasibility task:** BioCoach's explicit
  perception/evidence/language interface. Its fusion checkpoint is real and can be
  inspected, but trained representations and prerequisites are not drop-in MediaPipe
  or Qwen3-VL replacements. A port must preserve those learned interfaces or train
  an explicitly evaluated replacement. No such training was run.
- **Retain now:** MediaPipe Pose Full geometry, accepted Reference Posture Model,
  stance/hip policies, evidence continuity, response-history repairs and Michael
  delivery. They provide an auditable baseline for any replacement.
- **Do not adopt from this run:** either untested specialized full stack, the tested
  Pi generic VLM configuration, or the unadapted Mac base model as autonomous PT.

The next reuse decision needs either a usable specialized release or a scoped
local port. It should not automatically become another dictionary expansion,
100video download, cloud rental or fine-tuning run. We have not proved the stock
research systems inferior or superior to Mirror PT on matched videos.

## 4. Verification, mistakes and methodology

- Six helper unit tests and a Mac message-assembly mechanism pass. Actual six-image
  numeric preprocessor check passes. Six model calls total, no hidden prompt retries.
- Full existing suite:724tests+24subtests pass;2existing skips/config warning.
- Protected geometry/model/session/teaching code and original Git index unchanged.
- First Pi launch stopped before model load because `/usr/bin/time` was absent.
  Runner changed to stdlib timing/process-group cancellation plus sampled Linux
  VmHWM; failed launch record retained remotely. Frozen frames/prompts unchanged.
- Standalone generic AutoProcessor audit initially required Torchvision. We used
  the exact MLX-patched processor class installed by the runtime; no generation
  was repeated to obtain the successful numerical check.
- No coaching video rendered: the new outputs failed admission and another
  positive incumbent replay would conceal rather than resolve that finding.

**Method improvement:** verify exact trained artifacts and input representation
before planning adoption; distinguish paper results from downloadable components;
measure local inference without equating quantized fit with useful coaching. Keep
failure diagnosis bounded. Hardware progress is positive; coaching-quality gain
from these new generic models is **not demonstrated**.
