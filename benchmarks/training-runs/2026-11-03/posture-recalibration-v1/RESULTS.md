# Posture applicability resolved; base diagnostic stopped; project recalibrated

## Result

The user authorized resolving applicability or selecting a better-supported decision,
followed by thorough introspection and recalibration. No training was authorized.

**Keep the original corrective panel frozen and not admitted.** Reinspection of the
existing ten-case contact sheet, four temporal source audit sheets and the BOST
sequence did not establish any of the six required knee-direction corrections.
P01–P04 support positive teaching; P05/P06 have an edit/visibility problem and are
not independent recordings. They remain unresolved, not relabelled negatives.
Four controls remain supported. No model was tested against that failed panel.

**Alternative considered:** positive-reference maintenance rather than diagnosis of
wrong movement. The existing repaired-posture-v1 contract already supports this;
creating a renamed ten-case panel would duplicate earlier work. Reuse that contract.

**One new matched diagnostic generation:** unchanged pretrained Qwen3-VL 2B 4-bit,
without adapters, on the existing Washington knee example. A standing control was
frozen second but not executed because the first output was invalid. No retries,
optimizer, tensor updates, downloads, new ASR, paid compute or live-device work.
The two-case pass criterion was not met. No useful coaching gain demonstrated.

## Frozen comparison and actual output

CARD.json was saved before runner implementation/inference. RUNNER_LOCK.json pins
card/code/tests; historical task, rubric, cached step152 response and input-builder
identities are locked. Input frames, pixels, temporal centres, prompt and grid
match the historical processor receipts exactly. Four source instants become two
visual groups, grid [2,12,24], 144 merged tokens, matching the original run.
Installed versions also match the saved run: MLX0.32.4, mlx-vlm0.7.11,
numpy2.5.4, transformers5.22.1. Cached-adapter versus current-base is descriptive,
not a contemporaneous randomized isolation of every runtime factor.

| Case | Cached step152 | Unchanged base, this run |
| --- | --- | --- |
| Washington — grey top/red trousers, FRONT squat | activity=standing; cue=null; “Necessary correction is not visible.” | Markdown-fenced JSON; activity=squat; multiple off-focus instructions; asserted correction |
| Emily — green top, standing outro | activity=standing; cue=null | Not run: first-case stop |

The base's raw instruction was:
`stand with feet shoulder width apart, knees slightly bent, lower body in a stable position`

Its correction field was:
`maintain a neutral spine, engage core, keep knees tracking the center of the body`

Full raw response is preserved in responses.json. Besides violating strict JSON,
this output adds stance, spine and bracing instructions, not the single frozen
source-supported knee-direction reminder. Removing Markdown fences would not
make it pass. Do not normalize away these content failures. The base wrote the
word squat; that is not demonstrated posture understanding. One invalid answer
neither proves general visual inability nor identifies the exact reason for failure.

Measured generation1.541s; entire runner9.370s. One of two maximum calls used.
Frozen-model parameter fingerprint and base-file hash unchanged after inference.
Standing behavior, two-case pass and generalization remain unmeasured/failed as
specified in summary.json. Parent152 and rejected candidate199 remain untouched.

## Thorough introspection: objective versus evidence

| Product requirement | Demonstrated evidence | Remaining gap |
| --- | --- | --- |
| Glasses video plus speech | User previously confirmed simultaneous operation | Reliable integrated movement coach not demonstrated; no retest needed now |
| Specific useful posture feedback | Source-supported targets and inspected positive demonstrations | No accepted neural coaching improvement; current base probe also fails |
| Appropriate tempo guidance | Existing clock/contract tests and local Athletic band timing | Cross-view Marine projected-angle reference rejected; real timing/advice accuracy unproved |
| Rep/set tracking | Prior prototypes and sample tests | Reliable mirrored integrated counts/sets not established |
| Efficient iteration | Early stop used one call, reused all inputs | Many previous supporting cycles did not close a user-visible coaching milestone |

We are not close to a validated general personal trainer. We have reusable
infrastructure and evidence, but insufficient measured coaching capability. Test
counts, corpus size and later checkpoint numbers cannot substitute for that.

## What went wrong, and what is only a hypothesis

1. **Task drift, observed.** Positive-reference learning became a six-needed-fault
   benchmark. The available references do not answer that question. Six arbitrary
   opportunity slots created work before feasibility was established. Keep the
   failed benchmark historical; explicitly choose a supported next task instead.
2. **Duplicate discovery, observed.** Affirmative maintenance is already in the
   repaired contract; clocks/action contracts also exist. A new name or file is
   not a new capability. Inspect existing results before implementing.
3. **Coupled objectives, observed interference but not a complete causal account.**
   Shared adapter updates preceded activity regressions. Saved traces do not
   identify the offending gradient/example. The isolation proposal may protect a
   separate activity route, but has never established useful posture learning.
4. **Late benefit measurement, observed.** Repaired run stopped at47 before its
   terminal posture check. Post-update posture gain is unknown, not zero and not
   positive. Measure the new behavior early, before retention-only spending.
5. **Request/answer mismatch, observed.** Step152 gives generic abstentions under
   the teaching request; base gives off-focus instructions and invalid structure.
   This is not fixed merely by adding transcripts, stripping fences or training
   more epochs. Do not infer whether vision, prompting, representation or training
   history is the sole cause from these results.
6. **Evidence granularity, observed limitation.** Sparse, resized frames support
   coarse state/teaching tasks; they are not continuous tempo or calibrated joint
   truth. Frame delivery checks prove delivery, not adequate detailed perception.
7. **Success accounting, observed process problem.** Small cheap diagnostics
   accumulated without a complete coaching event. Bounded negative evidence can
   prevent waste, but repeated failures are not positive increments. Review total
   effort per product outcome, not only the cost of each small test.

## Recalibration: keep, change, stop

**Keep:** squat-only scope; posture and tempo as the product priorities; approved
Marine/reference diversity; source/family roles and sealed final data; source-grounded
English cues; existing Pi preparation/Mac experiment ownership; exact raw answers;
no mandatory bad-form catalogue or separate judge. Counts remain a useful aid.

**Change:** next proposed product slice is ONE complete offline positive-reference
coaching event, not generalized fault diagnosis. Name the person, phase, visible
movement evidence and one specific action. Separate the measured movement state
from the approved sentence. A controlled sentence library is a proposed delivery
mechanism, not evidence that the state detector or advice is correct. Test the
state-to-action event and ordinary-standing counterexample together. Do not pass
by parroting a caption, target label or cue embedded in the model input.

An example of the intended spoken specificity is “As you lower, keep your knees
pointing in the same direction as your feet.” This is affirmative teaching, not
an assertion that the shown knees are faulty. Its phase timing, applicability and
perceptual grounding must be measured before claiming a working coaching event.
No new cue script or such event was executed in this review.

Before another experiment, choose one evidence-backed mechanism change for that
slice, using the existing repaired packet and observed failures. Do not combine
new model, optimizer, data, schema and routing changes. Start from one eligible
reference and one contrast, then a different eligible recording only after a
useful first result. Reuse the previous isolation analysis if parameter ownership
is chosen; do not repeat its9-row/36-update proposal without narrowing/justifying
it. No training settings or run are approved by this report.

**Stop:** current free-form base comparison, failed corrective panel admission,
rejected training branches, new data acquisition, generic advice rewrites and
rolling pose/calibration detours. Do not restart them on the strength of this
review. No hypothesis has earned another training run yet.

## Acceptance and efficiency for the next proposed slice

Freeze the event and evidence before code: visible state/phase, intended actor,
source-supported action, correct timing, no unsupported additions and a standing
contrast. Judge the raw perception output and final cue separately. If state is
wrong, a polished sentence does not pass; if state is right but cue is vague,
perception alone does not pass. Sparse sources must not acquire timing labels.

A first two-case result is feasibility only. Expansion to a different recording
is the next gate, not a population-accuracy claim. Current matched probe has used
one bounded diagnostic on the reused maintenance question and failed; it does not
reset the protocol's follow-up allowance or authorize another call automatically.
Next execution must state its distinct hypothesis, limits and criteria first.

Review each cycle with four numbers/statuses: new supported coaching events,
protected-capability regressions, total effort/model calls, and what evidence
changed the next decision. Research only a named unresolved mechanism; do not
launch another model catalogue or transcript acquisition campaign. Expected gain
must be a better complete coaching event, not another reporting artefact.

## Verification

412 engineering tests plus four subtests pass, two optional skips and the existing
pytest configuration warning. Two added tests verify role/case limits and pinned
builder extraction without executing training/top-level side effects. Actual
processed-input equality and post-inference fingerprint checks passed. No
engineering test is counted as neural coaching quality. Media and weights stay
outside Git; all original freezes and historical scores remain unchanged.
