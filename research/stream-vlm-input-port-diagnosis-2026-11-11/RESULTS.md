# Stream-VLM input versus quantized-port diagnosis

11 November 2026. **The quantized port changes the native speak/wait decision
at a controlled real-video checkpoint. We should not give up on Stream-VLM on
the basis of the earlier INT4 replay.** No cloud, training, new pose/encoder
inference, speech synthesis, video rendering or production changes.

## Actual controlled comparison

Same Healthfx ORIGINAL causal source35–40.2s, same64input tokens, same21visual
feature maps, same visual masks and same merged pretrained weights. The point
was selected prospectively for this diagnostic as the smallest observe-versus-
answer margin in the earlier active pre-stop trace. This is exposed diagnostic
data, not held-out coaching validation. No desired action was forced.

Each precision receives a two-item batch: real features and a zero-feature
ablation. There are exactly two complete model forwards, plus one separate
output-head projection. FP16 is loaded layer by layer from the existing mmap
checkpoint; the full unquantized model is never resident on the GPU. Every
loaded FP16 module is checked for floating parameters and no QLinear modules.

| Configuration | Visual input | Native next action | Answer logit minus observe logit |
| --- | --- | --- | ---: |
| Existing INT4 port | Real | `<vision>`: observe | -3.234375 |
| Existing INT4 port | Zeroed | `<vision>`: observe | -2.171875 |
| INT4 hidden states, original FP16 output head | Real | `<vision>`: observe | -2.968750 |
| INT4 hidden states, original FP16 output head | Zeroed | `<vision>`: observe | -1.859375 |
| Original FP16 network | Real | `<answer>`: start feedback | +0.484375 |
| Original FP16 network | Zeroed | `<answer>`: start feedback | +0.046875 |

**These are internal decisions, not spoken words. No coaching sentence or audio
was generated.** Logit margins are model scores, not calibrated probabilities.

The real-input action changes when quantization is removed, with a3.71875shift
in answer-minus-observe margin. Restoring just the output head is insufficient.
The existing quantized body also contributes; which particular layers are
responsible remains unisolated. This is evidence about the port, not a complete
attribution for every earlier silent timestep.

Zeroing the visual input changes full logits in both versions (RMS1.34744INT4,
1.21237FP16). The video is reaching and influencing both networks. Both FP16
conditions still select start-feedback, so this does not demonstrate that FP16
can distinguish activity from rest. Zero features are an artificial modality
ablation, not real rest footage.

## Checks on feeding and compatibility

- The official video encoder, feature processor and BGR/RGB/crop/resize utilities
  match our local source byte-for-byte. Feature tap is the original pre-ReLU
  convolution, with16Hz source input and4Hz feature output.
- The feature ordering matches the official processor. Only21causal maps are
  supplied; later footage and evaluation labels are excluded.
- The original prompt, special-token IDs, LoRA r32/alpha16, nine insertion
  layers and one-head visual attention agree with the release.
- Original cached INT4 action and new full-prefix INT4 action agree. Their
  answer logits differ by only0.0078125at this point, making cache drift an
  unsupported explanation for this specific action difference.
- The local decoder has one mask-lookup difference from Qualcomm's source,
  but actual visual layers receive the same mask in this test. BioCoach helper
  differences are not used. See `SOURCE_AUDIT.json`.
- This does not rule out camera/view/domain differences in wider use.

Primary code: [configuration](https://github.com/Qualcomm-AI-research/FitCoach/blob/main/configs/base.yaml),
[feature extraction](https://github.com/Qualcomm-AI-research/FitCoach/blob/main/scripts/extract_efficientnet_features.py),
[feature processor](https://github.com/Qualcomm-AI-research/FitCoach/blob/main/src/vision_modules/vision_model.py).

## Local runtime and preservation

- INT4 restore10.22s; one two-item INT4 forward5.68s.
- One two-item layer-streamed FP16 forward21.80s, including repeated layer loads.
  These are checkpoint diagnostics, not a continuous replay speed comparison.
- All32FP16decoder layers plus embedding, final norm and output head ran.
  All549source tensors are accounted for, with no missing or unexpected keys.
- Peak recorded streamed FP16 active Metal allocation507,036,928bytes; driver
  allocation1,145,798,656bytes. These are GPU counters, not total process/system
  memory. File-backed CPU mmap and OS memory were not benchmarked.
- Both diagnostic forwards completed with the same8GiBdriver limit. Releasing
  layers and allocator cache avoids loading an entire FP16 model; this does not
  establish the cause of the earlier long-replay allocation growth.
- Three helper tests pass; an actual-output audit verifies saved logits,
  precision-dependent decisions, all35module visits and artifact preservation.
- All1,882protected files, including the previous failed experiment and Git
  index, are unchanged. New logit arrays are in Git-ignored private storage.
- Python sockets blocked, local-only tokenizer and offline Hugging Face flags.
  The frozen diagnostic completed in41.4s, within its45minute wall cap.

## Next focused repair

Keep Stream-VLM as a candidate. First test a precision-preserving port variant
on this exact checkpoint before another full replay: retain higher precision in
the added visual-attention blocks and output head, then assess whether the
remaining text backbone can stay compressed. That repair is a hypothesis, not
yet implemented or guaranteed. If insufficient, a higher-precision backbone
comparison can follow as a separately bounded task. No prompt bias toward speech,
forced answer token, new data collection or neural training is justified by this
diagnostic. Existing posture/reference/Michael pipeline remains unchanged.
