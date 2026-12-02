# Mixed-precision Stream-VLM checkpoint test

11 November 2026. **Keeping visual attention and the output head in FP16 was
not sufficient to recover the original FP16 start-feedback decision.** The
variant still predicts the internal observe action. No spoken words were
generated. No cloud, training or working-pipeline change.

## Frozen variant and input

- Same Healthfx ORIGINAL source checkpoint at 40.2 seconds, with causal context
  beginning at 35 seconds. Identical 64-token prefix and 21 cached visual maps.
- Replaced all 45 visual-attention projection linears and the output head with
  original FP16 weights. Existing LoRA merges remain unchanged.
- Kept all 224 text-backbone linears in INT4, with module identities verified
  unchanged. No trainable parameters or new fitted thresholds.
- Exactly two core forwards: a matched two-item real/zero-feature batch, then
  one warm single-item real-input forward. Zero input is a modality ablation,
  not actual rest footage. No encoder or pose inference, full replay or speech.

## Actual native decisions

| Configuration | Real-input next action | Answer-minus-observe logit margin |
| --- | --- | ---: |
| Earlier full INT4 baseline | `<vision>`: continue observing | -3.234375 |
| New FP16 visual attention/head + INT4 text | `<vision>`: continue observing | -2.6171875 |
| New variant, warm single-item check | `<vision>`: continue observing | -2.6328125 |
| Earlier original FP16 control | `<answer>`: start feedback | +0.484375 |

New zero-visual-input condition also chooses observe, margin -1.859375.
Logit margins are model scores, not probabilities or a technique-quality grade.
The shift toward start-feedback is not a functional pass: the native action
remains observe. These are internal action tokens, not spoken phrases.

## Actual timing and memory

| Stage | Wall time |
| --- | ---: |
| Restore existing INT4 core | 9.84s |
| Replace selected layers with FP16 originals | 2.27s |
| Two-item real/zero full-prefix batch | 3.98s |
| Warm real-input single full-prefix decision | 3.71s |

Forward timings synchronize Metal before and after inference. They exclude
loading, conversion and feature preparation. The warm measurement repeats the
same checkpoint without cached token history; it is not continuous-video or
end-to-end speech latency. Two calls are not a sustained performance benchmark.

Recorded active Metal allocations: 4,879,212,032 bytes after batch and
4,870,298,624 bytes after warm single. Driver allocations: 5,717,590,016 and
5,717,639,168 bytes. These are separate GPU counters, not total process memory.
Both forwards complete below the frozen 8 GiB driver limit after cache release.

## Verification and interpretation

Three helper tests pass for selection boundaries, faithful floating replacement,
source-weight preservation and rejection of unsupported replacements. Runtime
checks verify all 46 selected floating layers, 224 untouched INT4 text layers,
frozen inputs, finite outputs and no trainable parameters. The saved-output
audit checks native decisions against private logit arrays and preserves every
protected artifact, including previous experiments and the Git index.

This rules out the hypothesis that this visual-attention/head precision change
alone repairs the action at the chosen checkpoint. Remaining differences from
the earlier FP16 control lie in the quantized text backbone. That does not yet
identify a particular text layer or establish that a given higher-bit variant
will succeed. The earlier original FP16 start-feedback result remains positive
diagnostic evidence; neither result validates a coaching sentence or break
recognition. No automatic further variant, prompt change, replay or promotion.

Artifacts: `CONTRACT.json`, `RESULT.json`, `VERIFICATION.json` and preservation
snapshots. New logit arrays are Git-ignored; original weights are unchanged.
