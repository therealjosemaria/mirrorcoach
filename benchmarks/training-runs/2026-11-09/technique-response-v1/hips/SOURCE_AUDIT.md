# Hip-back source and evidence audit

## Primary demonstration: Healthfx — Body Squat, a physiotherapy perspective

Source ID `t_QsjDtqHN4`; original source:
https://www.youtube.com/watch?v=t_QsjDtqHN4

Reviewed the complete existing raw ASR narrative and two available cached
side-view overlays. This is a review of previously cached ASR and images, not a
new transcription or a claim to have re-listened to the original audio. Source
identity/credentials are inherited from the existing project attribution, not
independently certified here. ASR contains obvious wording errors, so use semantic
agreement with the demonstrated action rather than treating every token as a
trainer-authored sentence.

Existing ASR path on Pi:
`/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt/runs/pi-preprocessing-b-2026-11-02/training-transcripts-v2/t_QsjDtqHN4/raw-asr.json`

Recorded ASR SHA256:
`b548579fe0c6a01b5a67942f8c74dc0daed7831209b4487e1a9d5ece54865fc7`.
Existing source ledger: `coaching-dictionary-v1/SOURCES.json` in the same date.

### Narrative in context

| Source interval | What is taught | Implication for this task |
| --- | --- | --- |
| 0–12.30 s | Introduces two-legged body squats and their functional use. | Selected exercise context; not automatic activity recognition. |
| 12.30–24.60 s | Hands-on-hips introduction, initiating by sending the bum backward as if sitting into a chair. | Supports a short backward-hip instruction at initiation. The narration's knee wording is not adopted as a universal knee-travel restriction. |
| 24.60–39.26 s | Continues sitting/reaching back, discusses lowering and then shows the side view. | Supports the demonstrated direction, not a universal displacement magnitude, distance band or fixed setup anchor at every depth. |
| 39.26–47.00 s | Adds knee alignment and describes a deeper position. | Context only; this adapter does not introduce new knee or depth grading. |
| 47.00–66.06 s | Progresses to hands behind the neck; repeats backward hip movement while descending and chest-up instruction, then shows the side. | Corresponds to the cached 64.6→65.666667 s hip window. Chest wording is corroboration, not an additional hip measurement. |
| 66.06–69.08 s | No ASR segment in the existing record. | No invented speech or timing label. |
| 69.08–98.52 s | Introduces weight held in front as a counterbalance and demonstrates again. | A changed load/variation; not silently pooled with unloaded hip windows. |

### Available imagery inspected

`benchmarks/private/hip-back-guidance-v1/full0-overlay.png` and
`full1-overlay.png` show the same woman in an approximately side view, facing
image-left. The first observation is higher and already slightly bent, the second
lower with more knee bending and the hip farther behind the ankle in the projected
view. They support backward movement over this window; they do not establish a
maximum backward displacement, a round/straight-spine judgement, an independent
pose-error bound, or a whole-repetition quality label. The upstream points are
cached **MediaPipe Pose Full** estimates; the Python displacement and knee-angle
arithmetic is our existing project code.

Also inspected the existing PureGym cached leg-identity contact sheet:
`benchmarks/private/visible-leg-lock-v1/evaluation/PUREGYM-cached-leg-identity.png`.
The visible model-right leg is selected once at 3.6 s and maintained as the woman
lowers through 4.0–4.6 s, holds and returns. This supports the preserved lock and
the four earlier admitted lowering checks. The later hold/ascent images are not
new lowering opportunities simply because the knees remain bent.

## Two corroborating cached sources

1. **Washington Park Chiropractic — Air Squat**, source `MdUaeVJGyR0`,
   https://www.youtube.com/watch?v=MdUaeVJGyR0 . The cached 18.20–24.56 s
   instruction describes chest-up setup followed by pushing hips down and back.
   This corroborates the direction, not a quantitative upper bound.
   Existing ASR SHA256:
   `6e2a6805f1f76ed09134f4d39b4fa7bf13576b765d30f4adbe51c22bd90ef920`.
2. **Emily — Bodyweight squat**, source `AjS8ibRzTiU`,
   https://www.youtube.com/watch?v=AjS8ibRzTiU . Cached 14.44–19.26 s and
   61.70–66.30 s passages emphasize hips backward first, with knee bending following.
   This supports initiation/lowering language. It does not authorize claiming a
   trainee overdid hip-back movement from an arbitrary setup-relative pixel value.
   Existing ASR SHA256:
   `fb71f1771a6a64f39af9fa76737272ebb393e06c7ea0a428bed9035bd5fde79d`.

The corroboration uses the already extracted relevant ASR passages in the existing
source ledger. No new audio transcription, source acquisition or trainer-label
fabrication occurred.

## Admitted wording and deliberate gaps

- Affirmation: **Good, hips back.** Supported positive projected backward motion
  with knee bending over an admitted window; not whole-form praise.
- Directional suggestion: **As you lower, move your hips back.** Supported by
  all three narrated practices. Its branch is inherited from the existing sign
  criterion and only synthetic zero/forward controls exercise it in this run.
- An absent/forward trend can numerically approach zero and then become positive;
  the session may report that progress if context/reference are stable. This is
  not evidence that a real trainee followed a spoken correction.
- **No sourced opposite-direction branch is established.** The review yields no
  upper hip-back cutoff and no basis for automatically saying move your hips
  forward. Optional caller-selected finite upper bounds are labelled reference
  departures only, with no correction or affirmation. They require an explicitly
  compatible selected window and matching supplied phase.
- No universally safe distance, mandatory hip path at every squat depth, or
  Gaussian population range is claimed. The existing zero sign boundary is not
  calibrated pose uncertainty; tiny changes may be detector noise. Do not treat
  this adapter as a new calibrated measurement model.
