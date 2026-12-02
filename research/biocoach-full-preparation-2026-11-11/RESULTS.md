# Full BioCoach Mac preparation — 11 November 2026

**Status: engineering prerequisites improved; full real-video BioCoach coaching
has not run.** Reference/input access remains unresolved. No cloud compute,
training, incumbent pose calls or changes to working Mirror PT.

## Resolved and actually executed

- **Released fusion works in INT4 on the Mac GPU.** The prior error was caused by
  the probe's `torch.inference_mode` context. The same official source and weights
  with `torch.no_grad` pass: four quantized linear layers, finite correctly shaped
  output, 7,329,368-byte serialized state versus 55,074,185 bytes FP32. Relative
  synthetic end-output L2 difference is 0.3124%, cosine0.9999941. One timed warm
  forward was9.76ms. This is smaller but slower than the earlier FP16 sample;
  it is not an end-to-end latency or coaching-quality result. Residual paths can
  dilute projection errors. Four component forwards; old failed results preserved.
- **Custom decoder can execute with active visual cross-attention after INT4
  conversion.** Two forwards through a tiny random-weight two-layer structural
  instance, hidden64, visual1280, custom attention64. All20linear layers quantized;
  hooks confirm cross-attention ran in both passes. Finite logits `[1,3,128]`;
  relative difference9.11%. This establishes API/kernel execution only, not
  trained7B quality, its memory fit, generation correctness or full-model coverage.
  The Transformers GenerationMixin warning was retained; the official streaming
  wrapper uses direct language forwards, so this warning alone is not a blocker.
- **Real squat video features prepared with the actual trained encoder.**
  “Healthfx ORIGINAL — squat lowering,” source64.25–67.25s:48frames at16Hz,
  12output feature maps `[12,1280,7,5]` at4Hz. All184inference tensors strictly
  loaded using our existing audited prefix mapping;20unused detector tensors
  explicitly excluded. Official pre-ReLU feature hook and preprocessing used.
  Mac MPS FP32 completed15encoder steps, including temporal warmup, in3.47s.
  Timing excludes model loading and frame preparation. Arrays are finite,
  nonconstant and save/reload identically. This is visual encoding, not an
  exercise/form-recognition or coaching pass.
- **Small SHAPY files retrieved privately.**149training and74benchmark subject
  records, with the expected five measurement fields. These are published subject
  measurements; they must not be assigned to the unrelated Healthfx demonstrator.
- **Body archive confirmed accessible and inspected efficiently.** Its total
  size is398,777,587bytes. A64KiB suffix contains the directory of240entries,
  allowing later retrieval of a matched sample without downloading the whole ZIP.
  No body array was substituted for the selected video.
- **Stream-VLM checkpoint inspected without full download or unpickling.** An
  8MiB HTTP206prefix contains the complete metadata pickle of the first tar member,
  a14,353,067,160-byte state file. `pickletools` finds backbone embedding, LoRA
  and custom-attention names. These are names, not verified complete tensors.
  The archive may avoid downloading a duplicate base tensor set; full integrity,
  tokenizer/config availability and compatible loading remain unverified.

## Remaining blockers and exact next action

1. **LLaMA access.** Local Hugging Face authentication remains absent. The prior
   required-base request returned401GatedRepo. Open
   [LLaMA-2-7b-hf](https://huggingface.co/meta-llama/Llama-2-7b-hf), request access
   after reviewing the terms, then use a read token from
   [token settings](https://huggingface.co/settings/tokens) in this hidden prompt:

   ```sh
   /private/tmp/mirrorpt-biocoach-mac-20261111/bin/hf auth login
   ```

   This authenticates the local runtime. Decline adding the token to Git
   credentials; never send it in chat. The installedCLI0.35.1prompt was verified.
   Newer online CLI documentation describes additional browser-login features
   that are not present in this pinned CLI. Account approval may take time.
2. **Author's golden-reference folder.** The exact README link
   [golden references](https://drive.google.com/drive/folders/1ZmnD611vdbhqiK6Z0v64uLuYMPGRE3NH)
   redirected to Google sign-in; no files were retrieved. Connected Drive
   metadata/fetch tools returned an unknown-tool backend error, so authenticated
   retrieval was unavailable here. User clarification about access is pending.
   If the owner has not shared it, access/republication is needed from the owner.
   Do not fabricate a reference or silently continue without this modality.
3. **A matched video/body bundle.** Published SHAPY/HSMR outputs are for QEVD
   subjects, not Healthfx. A valid route is either one authorized published
   squat video with matching body outputs/subject measurements, or HSMR/SKEL
   processing of this same Healthfx excerpt. The official HSMR setup requires
   separately accessed SKELv1.1.1body assets; these are not available locally.
   Matching source identities/timestamps must be verified. MediaPipe or a random
   published subject is not a replacement. No raw QEVD media acquired and no
   dataset account terms accepted in this task.
4. **Full trained-state Mac loader remains to be assembled and tested.** INT4
   fusion and a small active custom decoder now execute, but that does not verify
   every real7Bweight, adapter, cache or generation path. The published loader's
   CPU/device-selection and post-load quantization issues require an isolated
   streamed/memory-mapped loading route. The complete11.16GBStream-VLM download
   is held while reference/matched-input access is unresolved, to avoid a large
   download with no admissible end-to-end input. Never treat silent fusion
   fallback as a successful BioCoach run.

No full model is promoted. The real encoder array, body measurements, source clone,
downloaded weights and temporary runtime stay outside Git. A new video would not
resolve these access/input gaps; none rendered.

## FitCoachPipe on the Mac

The [author paper](https://varworkshop.github.io/assets/pdf/14.pdf) and
[official challenge page](https://varworkshop.github.io/challenges/) identify
supervised Qwen3.5 timing/content models and SAM3DBody-derived observations.
Neither provides a verified trained release. Targeted GitHub repository searches
for `FitCoachPipe` and `ISCT_FitCoach` returned no repositories; direct Hugging
Face registry searches for both names returned empty lists. Author-name web
searches found the paper/workshop, not a release. This is a bounded discovery
result, not proof no private or differently named release exists.

The paper does not specify the Qwen3.5parameter count, so its Mac memory fit cannot
be established. SAM3DBodyhas its own gated checkpoints and dependencies, as shown
in its [official installation guide](https://github.com/facebookresearch/sam-3d-body/blob/main/INSTALL.md).
We cannot currently run or claim reproduced FitCoachPipe on the Mac. A generic
Qwen model or Qualcomm's different FitCoach release is not its trained system.
No alternative generic VLM calls, training or cloud inference performed.

## Verification and methodology

All176protected files, previous experiments and original Git index unchanged.
Three bounded-archive helper tests pass, including GNU large-file headers and
truncation handling. The original helper test used a PAX-extended header while
expecting a direct GNU header; corrected the fixture and reran before interpreting
the final archive result. No criteria changed after a neural result.

Actual probe assertions covered source/weight fingerprints, strict loading,
quantized layer counts, numeric output, real feature dimensions and array roundtrip.
No changes to the incumbent justify rerunning its entire suite. No optimizer,
cloud service, new speech or published media. Do not equate these component
successes with a complete personal trainer or a full BioCoach reproduction.

Method improvement: enumerate matched input assets and external access gates
before downloading/converting a large language checkpoint. Check runtime context
and tiny active custom layers before treating a quantizer exception as a model
incompatibility. Preserve the first failed result and label synthetic versus real
video evidence explicitly.

Primary source pin: BioCoach`5ff175d9eb615637450867c849dfc101fd41ecba`.
[HSMR asset setup](https://github.com/IsshikiHugh/HSMR/blob/main/docs/SETUP.md),
[upstream weights](https://github.com/Qualcomm-AI-research/FitCoach/releases/tag/v1.0),
[gated-model access](https://huggingface.co/docs/hub/models-gated).
Public encoder archive SHA256:
`31d0720b42324edfca6529e4245bc0df22bec87069bb2f6604c077111cf93bc7`.
Publisher supplied no independent checksum. See individualJSONreports for raw
measurements and artifact metadata.
