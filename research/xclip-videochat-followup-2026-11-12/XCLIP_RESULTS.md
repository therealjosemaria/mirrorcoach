# X-CLIP wording and frame-sampling diagnosis

**Positive result on this exposed recording: short activity names plus a
two-second trailing window match all 13 pure-phase decisions.** The old model,
original scores and production coaching remain unchanged. This is a development
diagnostic, not generalization or learned speech-gate validation.

Same `microsoft/xclip-base-patch16-zero-shot` checkpoint, original FP32 MPS,
same six competing activities, same author processor and same 21 decision times
on **Healthfx ORIGINAL — squat, pause and restart, 35–59 seconds**. The former
13 pure windows and eight unscored transitions are retained for paired analysis,
even where the shorter duration could admit additional pure cases.

| Frozen setting | Active before | Pause/setup | Active after restart | Pure total |
| --- | ---: | ---: | ---: | ---: |
| Original sentences, 4 s (preserved baseline) | 1/6 | 5/5 | 0/2 | 6/13 |
| Short activity names, 4 s | 6/6 | 3/5 | 2/2 | 11/13 |
| Original sentences, 2 s | 1/6 | 5/5 | 0/2 | 6/13 |
| Short activity names, 2 s | **6/6** | **5/5** | **2/2** | **13/13** |

Short descriptions: `squatting`, `standing still`, `preparing to squat`,
`walking`, `drinking water`, `jumping jacks`. The hard preparation class was
**kept**, not deleted. The author inference helper uses class names directly:
[Microsoft generate_text](https://github.com/microsoft/VideoX/blob/master/X-CLIP/utils/tools.py).

## What the controlled comparison supports

- **Wording matters here:** with the same four-second input, short names change
  active matching from 1/8 to 8/8, including both restart decisions. Our original
  longer descriptions were therefore an important contributor to the confusion;
  we cannot conclude that X-CLIP is incapable of recognizing these squats.
- **Sampling alone did not fix the original wording:** its pure-phase counts are
  identical with two seconds. With short names, two seconds remove the erroneous
  active predictions at 49 and 50 s that remained in four-second windows.
- Sampling duration and density covary: the checkpoint always receives 32 frames,
  so the comparison is 8 Hz over four seconds versus 16 Hz over two. This does not
  independently identify a frame-rate or history-length cause.
- At 49–53 s the successful setting says `preparing to squat`, not `squatting`.
  It says `squatting` at 39–44 and 58–59 s. Transitions remain visible in the raw
  output; no exact boundary-detection pass is claimed.

The original end=42 control reproduces all six logits with **maximum absolute
difference 0.0**. All original 192 input frames are redecoded **pixel-identically**.
No resize, crop, normalization, weights or activity labels were changed. The
factorial matrix and criteria were frozen before its 64 neural calls (63 variant
windows plus one control). Model-visible frames are chronological and causal.

Processing stays around **0.60 s/window** on the Mac M1 Pro; exact per-setting
forward/processing medians are in XCLIP_RESULT.json. All rankings, six raw logits,
conditional scores and timings are in XCLIP_PREDICTIONS.jsonl. These softmax scores
are relative to six descriptions, not calibrated correctness probabilities.

Three comparison-helper tests pass. XCLIP_RESULT.json records the preservation
audit. No training, pose calls, cloud inference, new media or app integration.
No prompt was changed after seeing this comparison's outputs.

**Interpretation:** retain this promising setting for further evaluation rather
than discard X-CLIP. Reusing one exposed clip cannot establish reliable handling
of new people, views, water breaks, walking away or arbitrary live input. A
contrastive activity ranking is still not an autonomous personal-trainer policy.
