# Athletic squat — dense coverage and operational timing pass locally

**Clip: Athletic side-view squat — grey top and maroon trousers**, WTaypN04omQ.
Same exposed training-pool recording and short squat section. No new acquisition,
training, source-role change, independent-person validation or live-device work.

## Outcome

**Pass for the frozen local question:**31/31usable fixed-leg observations,
plausible foreground hip/knee/ankle alignment across the reviewed contact sheet,
one ordered upper-to-lower-to-upper reference-band sequence, each crossing
bracketed by adjacent native samples0.1sapart. Minimum visibility0.9196.
Fixed model-left23/25/27throughout; no side switching, smoothing or retry.
This supports sampled consistency, not identity between every source frame,
independently verified anatomical left or calibrated3Djoint angles.

Frozen crossing intervals, in native source seconds:

| Operational event | Adjacent-sample bracket |
| --- | --- |
| Leave upper reference band while lowering |23.1–23.2s |
| Enter lower reference band |23.8–23.9s |
| Leave lower reference band while rising |24.8–24.9s |
| Return to upper reference band |25.3–25.4s |

| Derived reference-band interval | Duration bounds |
| --- | --- |
| Lowering between bands |0.6–0.8s |
| Within lower reference region |0.9–1.1s |
| Rising between bands |0.4–0.6s |
| Leave-upper to return-upper |2.1–2.3s |

The lower region includes continued movement; it is **not a measured stationary
pause**. These durations do not cover the full anatomical descent/ascent or prove
an exact complete-repetition time.0.1s is the sampling bracket for a computed
crossing, **not independently measured event-timing error**. No acceptable-speed,
fast/slow coaching, form correctness or injury/safety judgement was produced.

## Frozen method and provenance

Prior exposed sparse anchors defined upper angle166.1011degrees and lower
angle72.3116degrees. Progress=(upper-angle)/(upper-lower); boundaries0.1/0.9
were declared before inference. These are heuristic operational reference bands,
not universal angles or percentages of the newly observed full movement range.
Their projected thresholds are about156.7/81.7degrees. The dense trace reaches
about58degrees, illustrating why the old lower anchor must not be called the
true bottom or used to label an observed depth fault. All raw outputs retained.
The four directed crossings had to occur once in order; no post-result threshold
or smoothing adjustment was made. Interval subtraction preserves sample uncertainty.

Pi found the existing registered source after the obsolete unregistered path was
absent. Its SHA256matched the frozen source hash exactly. FFprobe provided native
30fps timestamps; the31nearest distinct decoded frames to22.8–25.8s at0.1ssteps
were selected, with maximum allowed offset0.02s and no reset/interpolated clock.
Pi FFmpeg scaled the entire480x854source to108x192,padded to384x192then applied
the same[136,0,248,192]crop. This retains the full person and matches prior
geometry, but regenerated lossless PNGs are not byte-identical to historical
JPEG samples; scaling/encoding differences remain a measurement sensitivity.
Packet31PNGs,total1,211,684bytes,plus manifest transferred over existing SSH.
The full source stayed on Pi. All31Mac hashes and dimensions verified before
inference; input contact sheet reviewed for whole-person visibility/no view cut.

Same MediaPipe0.10.21Full/detector hashes and configuration: static-image mode,
complexity1,smoothing/segmentation off,detection confidence0.5. Constructor-only
preflight in approved unsandboxed context passed in0.242s with process()blocked
and zero process calls. First image processed/overlaid and reviewed before the
remaining30. The rest used static-image mode, not a newly enabled tracking model.
The NORM_RECT/IMAGE_DIMENSIONS runtime warning remains a precision limitation.
No dependency/model installation, credential/VPN/security change or paid compute.

## Verification and cycle review

Exactly31new detections, no retries or extra frames. Scientific outcome recorded
about313s after card freeze with5minutes reserved for initial preparation, within
30minutes. Scripts cover Pi packet selection and Mac bounded inference/intervals;
hashes and paths in verification/runner-contract/packet-manifest records. Pi packet
remains at the recorded preprocessing path, Mac images/plots in ignored private
storage; this is not a new checkpoint backup or validated coaching rollback.

Four new engineering tests check native timestamp selection, rejected missing/
nonchronological inputs, crossing interval arithmetic and ambiguous/missing/wide
bracket refusal. Main suite398tests plus four subtests pass,two optional Pillow
checks skipped,one existing pytest configuration warning. Tests are not pose or
coaching accuracy. Raw31landmark records, interval outputs and visual review are
text evidence; images,weights and unrelated staged network files are excluded.

Learned: the previous timing blocker was sparse sampling. One small Pi packet
replaced0.667–1.033sgaps with0.1ssamples and produced coherent band crossings,
without training or another source download. First-frame gating caught runtime/
framing issues before the longer batch. It remains cheaper and more informative
to establish perception and timing before fine-tuning advice generation.

Keep the fixed preprocessing,visible leg,native timestamps and uncertainty.
Next proposed step: apply the same declared timing method to an approved reference
and test whether a known tempo change leads to the correct directional assessment
before emitting trainer-style speed advice. Do not call this clip's bands an ideal
tempo, promote checkpoint152as a coach, add posture rules or automatically run
another experiment. Independent timing accuracy and useful coaching remain open.
