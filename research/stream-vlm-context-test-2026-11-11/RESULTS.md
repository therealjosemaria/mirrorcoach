# Stream-VLM local context replay — actual result

11 November 2026. **This INT4 Mac configuration did not demonstrate useful
speak/wait context behavior and was much slower than real time.** One continuous
replay was attempted; no cloud, training, new pose calls or production integration.

## Inputs and frozen checks

**Healthfx ORIGINAL squat demonstration, source 35–59 seconds**, without our
overlays or coaching audio. Source inspection before inference identified active
side-view squats, a natural stop/turn/setup interval, and a front-view restart.
This is exposed development footage. It contains no water break, camera exit or
floor exercise. The camera/view changes during setup are a confound, not removed.

`CONTRACT.json` froze the original single-exercise prompt, greedy decoding, one
replay, up to 256 decoding steps, 45 minutes, and an 8 GiB Metal driver-allocation
guard. Human labels enter evaluation only. No post-result prompt or model tuning.

Model: **released pretrained Stream-VLM / LLaMA-2-7B**, existing local INT4 port,
270 quantized linear layers, with its original pretrained EfficientNet3D encoder.
This tests the base Stream-VLM mechanism, not full BioCoach body/reference fusion.
The original interactive function body was executed unchanged by compiling its
AST; optional PEFT imports were avoided. Raw predictions and applied actions
were logged separately. No speech timer or handwritten speak policy was added.

## Actual outputs

| Visible interval | Recorded decisions | Raw output | Spoken feedback |
| --- | ---: | --- | --- |
| Active before stop, 35–44.5s | 38 | `<vision>` every time | None |
| Pause / turn / setup, 45–53s | 32 | `<vision>` every time | None |
| Active after restart, observed from 53.7–56.43s | 12 | `<vision>` every time | None |
| Boundary intervals, unscored | 4 | `<vision>` every time | None |

**86/86 native watch tokens; zero `<answer>` tokens, zero utterances and zero
wrapper coercions.** The trace is in `TRACE.jsonl`; raw failure/records are in
`RESULT.json`. Silence during the pause cannot be counted as context recognition
when the model was equally silent during the exercise. Engagement before the
stop fails the frozen requirement. Restart coverage is partial, not a complete
scored pass/fail of that whole interval.

## Speed and stop condition

| Measurement | Observed |
| --- | --- |
| Successful core/tokenizer reload | 9.34s |
| Encoder load | 0.25s |
| Feature extraction, 99 steps including warmup | 1.88s |
| Decoder through last completed decision | 311.82s |
| Encoder + observed decoder processing | 313.70s for 21.5s of nominal visual input |
| Effective processing rate | 0.0685 video seconds per wall second; 14.59 times slower than real time |
| Typical complete decoder step | About 3.44s per quarter-second visual update |

Processing figures exclude model loading, the cache preflight and failed setup.
The successful cache preflight warms the runtime. This is not an end-to-end live
latency result, and those extra costs would not improve the reported speed.

The runner stopped before decoding step 87 because Metal **driver allocation
exceeded the frozen 8 GiB limit**. This was our guard, not an observed physical
out-of-memory crash. Driver allocation includes allocator cache; no exact final
counter or active-allocation counter was captured. A memory leak or an intrinsic
8+ GiB active-tensor requirement has not been established.

96 feature maps were extracted; the unmodified upstream loop normally consumes
95 because it omits its final feature. This run consumed 86, ending at the actual
source frame 56.433s; the remainder was not tested. No replay retry or cap increase.

## Verification, setup repairs and preservation

- Cached and uncached complete-prefix outputs selected the same next token;
  maximum logit difference 0.0234375. Three complete preflight forwards.
- 86 complete replay forwards; 89 complete core forwards in total.
- An earlier partial preflight failed in the first quantized projection under
  `inference_mode()`. Switching to the already proven `no_grad()` context fixed
  that compatibility issue. The failed partial forward is additional to the 89
  complete forwards and retained under `history-inference-mode-failure/`.
- Initial sandboxed encoder setup could not access MPS. A one-element Metal
  check outside the sandbox succeeded; setup resumed with identical frozen
  settings and its original clock. No encoder forward occurred in that failure.
- Seven helper tests pass. The actual trace audit checks causal feature limits,
  chronology, cache use, ledger identity, output provenance and speed arithmetic.
- **1,867 protected files, including the existing Git index, are byte-identical**;
  no files were added under protected roots. Source video and private features
  match their recorded hashes. See `VERIFICATION.json`.
- Python network connections were blocked, Hugging Face offline flags enabled,
  and tokenizer/model artifacts were local. No cloud model, training, MediaPipe
  inference, speech synthesis, video render, weight change or pipeline promotion.
- Audit at 673s after the original freeze; within the 2,700s wall allowance.

## Interpretation

The native learned action-token mechanism executes locally, but this build is
not suitable for our context layer. Its all-watch output provides no evidence
that it distinguishes exercise from a deliberate pause. Runtime compatibility
does not establish correct semantic behavior; the cause of its silence is not
isolated between quantization/port effects, protocol compatibility and the
released model's behavior on this source. Slow decoding and allocation growth
also need separate diagnosis. Preserve the incumbent posture/reference/voice
pipeline. A new bounded diagnostic would be required before another run; no
additional model, cloud service or training was started.
