# X-CLIP and VideoChat3 local follow-up — 12 November 2026

**Both local tests produced useful improvement in a bounded activity-recognition
task. The working Mirror PT pipeline is unchanged.** No cloud inference, training,
new pose calls, audio/video production or app integration.

| Model | Prior/baseline result | Best current development result | Processing on Mac M1 Pro |
| --- | --- | --- | --- |
| Microsoft X-CLIP base patch16 zero-shot, original FP32 | 6/13 pure-window matches | **13/13**, short activity names + 32 frames over 2 s | **0.598 s/window median** |
| MCG-NJU VideoChat3-4B, unquantized FP16 | 2/3 grounded activity descriptions; first prompt repair still 2/3 | **3/3 neutral activity choices** | **3.459–4.457 s per 4 s clip** |

The VideoChat3 output format changed from free descriptions to constrained
choices; this does not establish improved unrestricted coaching language.
These are separate tasks/sample sizes from one exposed Healthfx recording.
Do not combine them into a general accuracy estimate.

## What changed and why

- **X-CLIP:** a frozen wording × sampling comparison kept all six activity
  candidates. Short descriptions fixed active-squat recognition. Shortening the
  32-frame trailing history from 4 s to 2 s also removed two pause errors seen
  with short wording alone. Exact original control logits and source pixels
  reproduced; no checkpoint, preprocessing or scoring changes.
- **VideoChat3:** full official weights load on Metal. A tested position-encoding
  compatibility shim fixes one MPS complex-operation failure. Broad descriptions
  hallucinated a stretch sequence during setup. Supplying “squat session” caused
  a false squat description there; that retest failed. A separately frozen
  neutral A/B/C activity-choice prompt then selected **squat / standing-setup /
  squat** correctly, with the same frames and model settings.

Actual final VideoChat3 answers:

| Healthfx ORIGINAL clip | Verbatim answer |
| --- | --- |
| Side squat, 38–42 s | B. Performing a squat, with visible lowering followed by rising. |
| Standing/setup, 47–51 s | A. Standing or adjusting their setup, without a squat lowering-and-rising movement. |
| Front squat after restart, 55–59 s | B. Performing a squat, with visible lowering followed by rising. |

## Deliverables and checks

- [X-CLIP factorial results](XCLIP_RESULTS.md), exact settings/rankings/times in
  XCLIP_CONTRACT.json, XCLIP_PREDICTIONS.jsonl and XCLIP_RESULT.json.
- [VideoChat3 actual answers, runtime repair and all retests](VIDEOCHAT_RESULTS.md).
  Raw responses and failed attempts are preserved; no selective removal.
- [Methodology review](CYCLE_REVIEW.md): neutral perception prompts, complete tiny
  backend preflight, independent references and more efficient persistent testing.
- VERIFICATION.json: **8 focused tests pass; 2,197 protected files unchanged**;
  original model/source/input hashes verified; all limits and outputs checked.
- 64 X-CLIP forwards; 10 VideoChat3 generation attempts with 9 complete answers
  and one runtime failure before an answer. No truncated completed answers.

**Next decision:** retain the promising X-CLIP setting and the neutral VideoChat3
choice task for transfer testing on another existing recording. No model is
promoted into the working pipeline. Continuous streaming speech gating and
professional posture-feedback quality remain separate, untested capabilities
for these new model configurations. All inference for this task has stopped.
