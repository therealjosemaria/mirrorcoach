# DC-026 result: concrete knee, torso and feet coaching

The deliverable is two narrated offline squat reviews with body/foot evidence,
numeric knee excursion and phase durations. This replaces the previous knee-only
prototype with actual multi-component PT-style wording. It does not establish
corrective usefulness, full-form accuracy, exercise recognition or live readiness.

## Baseline, change and observed result

Baseline: DC025 knee-reference drafts, no feet/contact observer. Add a pinned
Qwen3-VL-2B four-bit visual observer beside the existing numeric engine, without
changing its models or extraction/scoring code. All ten evaluation-lock hashes
remain unchanged. New observation/compiler code is a separate experimental layer.

| Recording | Selected knee excursion | Estimated descent / ascent | Visual proposals |
| --- | --- | --- | --- |
| Workout05, black T-shirt/grey shorts,6s | 89.48deg | 0.6875 / 0.8125s | Coordinated torso, stable stance, slight toe-out, apparent planted contact/shared flat-looking surface |
| Workout13, black logo shirt/black trousers,6s | 95.64deg | 0.8125 / 0.9375s | Same scoped component proposals |

Angles are estimated standing-relative excursions, not calibrated anatomy. Phase
times are inferred. Foot judgments use three selected frames, not proof of contact
throughout the set. Workout13 yielded two numeric range reinforcements; the visual
review covers the first bounded cycle only. No full-excerpt count label invented.
Workout05 was development; Workout13 was reserved before extraction/inference and
processed with unchanged numeric models and the frozen revised visual prompt.
Neither has independent expert truth for these specific new cues. Therefore no
form precision, generalization score or corrective efficacy is reported.

Delivered speech: “Good range. Keep that knee bend controlled on your next squat.”
“Keep your chest steady and let your hips and knees move together.” “Both feet
look planted on the same flat surface. Keep that base steady.” Spoken after the
six-second clip while selected body/foot frames are displayed. Both videos are
19.1875s;690,649/657,520bytes, with exported speech and full decode checks.
No live playback/device operation, capture-to-audible result or Pi inference.
All nine published review files match SHA256; both narrated videos return HTTP206.
See `benchmarks/offline-results/DC-026/{combined-results,published-review}.json`.

## Failure evidence and limits

The initial large structured prompt failed schema coverage and asserted planted
feet in the masked-foot control. Rejected, raw output retained. A simple visibility
diagnostic could distinguish visible from hidden shoes. Revised protocol separates
visibility, posture and foot queries; contact inference is skipped for hidden shoes.
Use a fixed source-space union crop across frames to avoid scale-change artifacts.
The masked control then withheld all foot-contact claims. An additional compiler
test makes hidden-floor contact/surface unknown even if model output contradicts it.
These controls test evidence handling, not true heel-lift/uneven-surface sensitivity.
No post-Workout13 prompt/model tuning. Generic templates are experimental coaching
language, not independently approved prescriptions. Raw model demographic words
are retained only as raw evidence and are not used as features or spoken cues.

Actual visible contact and floor continuity are camera appearance estimates. RGB
does not establish force distribution, hidden heel contact or surveyed floor level.
Sparse pose points cannot establish spinal shape. An unusual stance is not a fault.
The observed roughly9.2s visual inference excludes pose extraction/rendering and
does not support a live-latency claim; this Mac is development infrastructure only.

## Research decisions

[Lorenzetti et al.2018](https://pubmed.ncbi.nlm.nih.gov/30026952/) investigated stance
width/foot angle effects on squat kinematics and loading; it does not supply one
universal toes-forward target. [Glave et al.2012](https://pubmed.ncbi.nlm.nih.gov/22158095/)
found arm-position differences in bodyweight squat kinematics; forward arms remain
valid balance context, not a mandatory correction. Neither establishes our output
accuracy or guarantees exercise outcomes.
[Fitness-AQA](https://github.com/ParitoshParmar/Fitness-AQA) offers expert-annotated
weighted-exercise quality data, but request/noncommercial conditions and exercise
mismatch prevent treating it as a drop-in commercial bodyweight training corpus.
No Fitness-AQA assets or competitor code acquired.

## Strict cross-cycle retrospective

Keep: compatible pose caches, exact source identity, fresh endpoint checks, private
licensed sources, frozen new-recording probe, natural spoken cues linked to frames.
This cycle added a usable observable component rather than another novelty score.
150 tests passed, including combined cue/source/freshness/visibility and narration
schedule checks; existing unrelated pytest configuration warning remains.

Change: test simple grounding/visibility first, then each component, before requesting
a large structured answer. Cache one visual observation per unchanged frame/prompt
hash. Fixed source-space crops are now required for temporal comparisons. Separate
software/control checks from independently reviewed cue accuracy in every result.
Do not call a new recording an independent technique test when its cue truth is absent.

Stop: bulk acquisition by quota, additional model-size sweeps and fine-tuning against
the observer's own unsupported judgments. Only one new six-second source segment
was fetched,8,156,533upstream payload bytes rather than its2.46GB recording. Model
and runtime occupy roughly2.7GiB together, exceeding the planned2.5GB asset bound;
media/derivatives are about7.1MiB. No cloud spend. Active-time total was not reliably
logged, so no claim that the two-hour bound was met. Next install must preflight
dependency footprint as well as weight size and record elapsed experiment time.

Next bounded question: can this observer distinguish useful technique reinforcement
from misleading reassurance on real, separately reviewed body/foot examples? Start
with <=6licensed short clips spanning supported ordinary stance, occlusion and
visible support changes; <=50MB new media, one frozen candidate, no parameter sweep.
Count complete/partial separately; retain tempo estimates and uncertainty. Prepare
generated high-level review proposals, never ask Jose for timestamps. Stop acquisition
once those cases are covered; no100video training run without suitable labels.
Only then choose targeted fine-tuning/distillation if errors justify it. Promotion
requires cue-level correctness/usefulness evidence and later target-device latency;
neither more narration nor a closed cycle substitutes for those checks.
