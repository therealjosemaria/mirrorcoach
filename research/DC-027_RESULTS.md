# DC-027: spoken tempo and activity-conditioned posture feedback

1 November2026. Delivered an offline four-component narrated review: knee range,
torso, feet/apparent support and a measured comparison with the selected Marine
tempo. Known-source challenge results improved activity handling; real corrective
accuracy and continuous/full-form assessment remain unvalidated.

## Baseline failure and single candidate

The unchanged v2 posture query asserted that its input was a squat. On the real
MM-Fit05floor/push-up control it hallucinated a bodyweight squat and compiled three
inappropriate squat cues. Raw output retained under private dc027/baseline-reviews.

One frozen candidate added an activity-first query and neutral posture wording;
`contextual_coach.py` requires source-matched activity evidence before compiling
squat advice. It preserves DC026 torso/knee/feet wording and adds measured tempo
speech against Jose's reviewed first Marine repetition. No new weights, range
thresholds or pose extraction; no fine-tuning on self-generated visual judgments.

| Check | Result | Scope |
| --- | --- | --- |
| Activity on seven sheets from six known recordings | Six squat sheets and one floor sheet matched known activity | One duplicate masked control; not an independent recognition accuracy estimate |
| Floor control squat cues | Baseline3; candidate0 | One real non-squat control, not all gym activities |
| Full-target numeric guidance | Marine,Workout20,Workout13 received knee reinforcement plus tempo | Workout16 withheld numeric range/tempo because emission was one frame later than selected evidence |
| Approved full references | No more-knee-bend or torso-correction drafts on Marine/16/20 | One unnecessary view request on Workout16; not a clean usefulness pass |
| CDC accepted half-squat | Separate context, no Marine-depth shortfall | Supplied reference context, not automatic variation recognition |
| Masked Workout13 feet | All contact/surface fields unknown; knee/tempo retained | Synthetic observability control, not heel-lift sensitivity |
| Marine clocks scaled0.7/1/1.5 | Same four bounded cycles; durations scaled to numerical precision | Cached timestamp transformation, not new real timing ground truth |

Workout13 speech now includes: “That was about0.8seconds down and0.9up. For the
Marine pace, aim for1.1seconds down and1.1up.” Observations are rounded estimates;
the target is selected, not a universal correct pace. The narrated video is
27.9375s,780,553bytes:6s source then four spoken cues over selected evidence.
Full video decode/frame count, nonempty exported speech and layout checked.
The private `/pt-challenge/` page includes the clearly named original Marine14s
reference and floor3s control. All20served files matched SHA256; three videos
passed HTTP206. Server recreated as mirrorpt-review-dc027.service, same tailnet-only
bind/port8768,24h limit. No Pi model deployment or phone/glasses interaction.

## What failed or remains missing

The Workout16 fallback says “Keep the whole squat in view” despite an adequate
reviewed view. The actual cause is that the numeric result is not available at
the sheet's evidence endpoint. Preserve this as an unnecessary cue; do not move
frames after observing the result and call the original candidate a complete pass.
Next assembly must distinguish timing readiness from visibility and select support
frames prospectively from cue emission time while preserving actual motion endpoints.

The original manifest referenced three combined traces rather than standalone
numeric reports. Corrected to existing reports with identical video identities;
original manifest/hash and explicit correction retained in candidate-lock.json.
No inference sheets, prompts, model policy or numerical ranges changed. Next
batch must validate input schemas before any expensive inference. The old transient
review service had expired; recreated rather than debugging passed camera hardware.

Only sparse ordinary squat views, one half-squat, occlusion and one non-squat were
tested. Real heel/support changes, weighted exercises, rest, walking, other body
proportions/views and whole-cycle torso deviations remain unmeasured. No independent
cue-usefulness labels, pressure/physical floor-level truth or spinal assessment.
Raw model prose still sometimes uses demographic words despite instructions;
these remain raw evidence only, not inference features, profile fields or PT speech.
General visual queries took about11.3–11.6s per ordinary sheet excluding extraction;
this is offline post-set analysis, not a live coaching latency result.

## Strict keep/change/stop review

Keep the explicit selected target, fixed source-space crops, numeric source/freshness
checks, old raw failures and the one-candidate limit.156tests passed. Actual cache
re-run hit7/7 without inference; no downloads, installs, cloud spend or pose extraction.
New derivatives about5.4MB; exact final elapsed time/resource totals in validation.json.
Do not claim an improvement over DC026 elapsed time, which was not logged reliably.

Change: validate standalone/combined-report schemas at manifest creation; identify
activity before exercise-specific prose; distinguish missing measurement reasons
before choosing a spoken fallback; cache observation by sheet/prompt/runner/model
identity. Preserve a final set of recordings for later independent evaluation.

Stop feeding the model the desired exercise name as a factual premise. Stop
equating activity matches, unit tests or contact-mask controls with technique
accuracy. Do not train on the observer's own labels and report agreement as progress.

Next bounded task: fix evidence assembly and readiness/visibility wording with
no numerical model changes; require complete knee/torso/feet/tempo coverage on the
three approved full references without the unnecessary view request. Then prepare
a small permitted real technique-divergence batch for high-level review, preserving
generated proposals separately. No more manual timestamp requests. Actual cue
correction performance, counts/sets, target-device conversion and later gym trials
remain product gates, not achievements of this cycle.
