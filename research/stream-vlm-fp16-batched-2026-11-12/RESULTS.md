# Original FP16 Stream-VLM: completed squat / pause / restart test

12 November 2026. **The unquantized local test completed, but this configuration
failed practical suitability: the generated text was generic or unsupported,
and processing was far too slow for live coaching.** No cloud or training.

## Exact generated words

Input: **Healthfx ORIGINAL squat demonstration, source 35–59 seconds**, using
the existing cached EfficientNet3D features. The person squats, stops/turns and
sets up another demonstration, then restarts. This is not a water-break test.

| Source time | Visible context | Actual model-generated text |
| --- | --- | --- |
| 40.20s | Active squat | `Let's go, come on!` |
| 43.43s | Active squat | `5` |
| 45.93s | Standing pause / turn / setup | `I like these.` |
| 48.70s | Standing setup, not jumping | `Don't hold him back, jump back and forth.` |
| 53.5–58.7s | Squatting restarted | No new response |

These are decoded native text tokens, **not synthesized audio**. Internal
`<vision>` markers are observation decisions, never spoken words. No language
model reviewer, script editor, coaching dictionary substitution or TTS was used.

## What the words demonstrate

- Encouragement is natural enough as language, but gives no specific squat
  posture affirmation or correction.
- The count `5` is not established by the supplied clip/context. This test does
  not validate counting; cumulative repetitions before the input were not given.
- `I like these.` could refer to the preceding reps. Speaking during a pause
  is not automatically wrong, and this vague phrase does not prove break awareness.
- The instruction to jump back and forth is unrelated to the selected squat
  and unsupported by the visible setup. It must not enter the accepted cue bank.
- Silence after restart is an observation over the remaining 5.2 seconds, not
  proof that every restart requires immediate speech or that the model detected
  this one. The outputs do not establish reliable stop/restart context awareness.

This is one exposed development recording. It does not establish that every
FP16 implementation or every Stream-VLM input fails. It does establish a concrete
failure for this local configuration, prompt and recording. No useful posture
feedback was demonstrated and no model was promoted into Mirror PT.

## Actual speed

| Measurement | Observed |
| --- | ---: |
| Reuse and verify prepared FP16 assets | 2.76s |
| Original-control and causal-block preflight | 45.59s |
| Complete replay processing | **1,544.88s — 25min 44.88s** |
| Nominal source duration consumed | **23.75s** |
| Processing / real-time ratio | **65.05 times slower** |
| Individual text-token step | About 23s; exact median in `VERIFICATION.json` |
| First generated text token from replay start | 229.35s |

The replay includes 129 native decisions and 66 actual whole-model forwards,
plus two preflight forwards. There are 95 observation decisions, four feedback
starts, four feedback endings and 26 text tokens. No wrapper coercions occurred.

Observation-block batching amortizes weight loading; its very short cached
callback times are **not model inference latency**. Serial text tokens still
require expensive floating-weight transfers. Tokens include punctuation and
subword pieces, so 23s/token is not 23s per complete human word. No audio delivery
or live end-to-end latency was measured.

## Execution repair and remaining bottleneck

All weights remain original FP16, with the original pretrained LoRA merges.
There are zero INT4/INT8 layers and no parameter optimization. The same prompt,
source features and released generation-function body were retained.

The resumed work tested buffer/allocator reuse, profiled complete forwards,
staged exact FP16 values through RAM and fixed the wrapper's explicit empty-cache
key contract. The cache-reuse-only attempt did not speed its preflight; small
kernel probes did not explain the full runtime. Profiles showed weight transfers
dominating the profiled full forwards. None of those failed hypotheses is
presented as a successful standalone fix; earlier traces remain preserved.

Full-prefix decoding avoids KV-cache dependence. Up to 16 observation proposals
are causally verified per forward, with prefix matching and invalidation after
speech. All feedback starts and near-ties are rechecked at their exact prefix;
text is generated serially. Changed future frames produced **0.0 difference** in
past logits, and the known FP16 checkpoint decision was reproduced. Details and
limitations are in `METHOD.md` and the frozen `CONTRACT.json`.

This made the bounded offline replay finish, but **did not solve live latency**.
Repeated transfer of the large unquantized network remains expensive. It is not
a production Mac/Pi serving implementation or full BioCoach reproduction.

## Coverage and preservation

- Active before stop: 38 observations, two feedback starts.
- Pause / turn / setup: 32 observations, two feedback starts.
- Restarted squat: 21 observations, no new feedback start.
- Boundary intervals: four observations, unscored for activity.
- All 95 expected native feature positions were visited. The upstream loop
  omits its final map: 96 were available, 95 consumed, last actual frame 58.7s.
- All 549 original source tensors accounted for; 354 model tensors and 97 LoRA
  pairs, no missing or unexpected parameters. Original merged-value hashes checked.
- Peak active Metal allocation: 970,823,936 bytes. Peak driver allocation:
  2,370,912,256 bytes. These are separate GPU counters, not total system memory.
- Five helper tests and the actual-output audit pass. Raw/applied tokens,
  chronology, causal coverage, precise text decoding and call accounting checked.
- **All 1,955 protected files, including the working coach, earlier experiments
  and Git index, are unchanged.** No original weight writes or public uploads.
- No cloud inference, training, new encoder/pose calls, TTS, video render, live
  device integration or acceptance of generated phrases as professional references.

Actual evidence: `RESULT.json`, `TRACE.jsonl`, `VERIFICATION.json`,
`PRESERVATION_AFTER.json`. Earlier technical failures are summarized in
`PRIOR_ATTEMPTS.json`; the profiler harness import failure remains separately
recorded under the earlier repair folder. Historical failures were not rescored.

## Decision

Retain the working geometry/reference/curated-language/Michael pipeline.
This test demonstrates local FP16 text generation, not a usable personal trainer
or a reliable replacement for the missing trained context gate. Do not train on
these generated instructions or connect its raw advice to live users. Further
candidate work needs a small, explicitly justified evaluation, not another long
replay by default.
