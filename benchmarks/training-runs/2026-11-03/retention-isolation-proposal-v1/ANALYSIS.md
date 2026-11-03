# Retention diagnosis and proposed task isolation

Status: analysis/proposal only. No new model, processor, teacher or optimizer call.
The rejected branch 199 remains rejected. Historical data, criteria and scores are
unchanged. User requested settings before further training.

## What failed, and how precisely we can explain it

The failed `zawXRtyOTuA-2-6` activity decision was correct at updates 0, 12 and 24,
then changed from squat to insufficient_view at 47. Its hip-lowering cue became
null. Five other preserved activity cases and both standing silences remained
correct. The first observed regression lies between checks 24 and 47. No saved
intermediate model or per-case logit margin identifies the exact offending update.
There may have been unobserved intermediate flips; do not reconstruct them as facts.

Both activity and posture objectives changed the same 16 q/v LoRA tensors in the
last four language layers. Freezing the base did not freeze the activity function:
new hidden representations still feed its output. The optimizer minimized the
mixed training objective; it did not impose an exact preservation constraint on
all old outputs. Replay from other training windows is approximate coverage, not
an immutable activity path. This is the supported interference mechanism. Which
example, gradient direction, prompt feature or optimizer moment caused the observed
case to cross its decision boundary is not established by this trace.

Evidence limits matter:

| Observed evidence | Conclusion and limit |
| --- | --- |
| All input/grid/pixel/time/mask checks passed; parent/base unchanged; 16 adapter tensors changed | No observed missing/reordered-input failure; neither broken encoder nor detailed visual competence established |
| 25 positive cue targets, 22 null targets | Null targets were not a numerical majority; no supported simple null-majority explanation |
| Largest gradient L2 33.253 on replay; new-row maximum 15.606 | Large updates were not exclusive to new cues; aggregate norm does not prove gradient conflict or causality |
| Old and new requests used different activity vocabularies (`hold` versus `low_position`) and contexts | Possible task interference; prefixes distinguished them, so actual contradictory-label causality is unproven |
| `unknown` and syntax had zero direct loss, but evaluation scored the whole answer | A real supervision/evaluation mismatch risk; not proof of the activity regression cause |
| Posture check was scheduled after the failed retention check at 47 | Endpoint posture gain is unmeasured; cannot conclude either successful posture learning or no learning |

The previous maximum was 94 updates, but all 47 rows were seen exactly once before
the stop: 9 new/context and 38 replay. Comparing failure at 47 with the earlier
six-row run's failure at 12 does not isolate a benefit from data, replay or timing.
`diagnosis.json` records the exact counts, source hashes and observed trace values.

## Recommended mechanism: freeze activity, isolate posture learning

Use one frozen quantized base with two explicitly named adapter states:

| Path | Owner and allowed updates | Output responsibility |
| --- | --- | --- |
| Activity | Original exact step-152 adapter, zero updates | Original activity request and recognition result |
| Posture | Independent copy of step-152 weights, separate fresh optimizer | New request's observed state, specific cue, correction and limitation, all scored raw |

Only posture tensors enter the optimizer. Keep activity adapter files and an
independent state fingerprint immutable. Sequential switching should avoid a
second resident base copy; do not merge/unmerge adapters into quantized base weights.
Discard language KV caches between identities. Actual switching correctness,
peak memory and overhead require an implementation/preflight, not an assumption.
The existing saved adapter is approximately 0.92 MB; file size is not total runtime
memory. No S-LoRA installation, CUDA service or new dependency is proposed.

This applies the parameter-isolation principle illustrated by [Progressive Neural
Networks](https://arxiv.org/abs/1606.04671), without adding full progressive columns.
[Learning without Forgetting](https://arxiv.org/abs/1606.09282) supplies an alternative
shared-model distillation constraint, but empirical retention is not our exact
per-case guarantee and would add another objective to tune. [S-LoRA](https://arxiv.org/abs/2311.03285)
supports the shared-base/multiple-adapter serving concept; its CUDA benchmarks do
not prove our MLX switching or Pi performance. Exa screened 15 search results across
three targeted lookups; three primary studies were selected, not 15 unique papers.

Protection is conditional on preserving the whole old path: weights, input frames,
prompt, preprocessing and execution. The activity router must depend on the actual
application request, not source identity, true phase, known answer or an evaluation
case ID. Preflight must demonstrate unchanged old responses after a round trip;
each learning check must verify the restored state and exact old compatibility
panel. Any mismatch stops before another update. Preserving fixed outputs is not
new activity accuracy or learned resistance to forgetting in the posture adapter.

## Prevent a misleading combined result

Keep both raw outputs with their adapter identity. Do not copy the frozen activity
label into an incorrect posture response to make its rubric pass. The posture
branch must predict its own context/state correctly on the nine fit cases and the
exposed diagnostic cases. The original legacy panel still uses the original
activity prompt, vocabulary and scoring, including its two known failures.

Frozen activity recognition has not been proven accurate on new repaired views.
Log disagreements between the frozen coarse result and the posture branch's raw
observation on applicable moving/standing cases. `low_position` is not automatically
mapped to a physical isometric hold. Do not call not-comparable states agreement.
A joined coach needs its own agreement/applicability, latency and wearer/mirror
tests later. Passing this isolated offline learning experiment is not that release.
No production composition or routing is implemented by this proposal.

## Make useful posture measurable early

Keep the existing nine repaired/context targets, prompts, selected frames and
strict source-grounded rubric: seven specific positive instructions and two null
contexts across five source recordings/families. No new videos or fault catalogue.
Remove the 38 old activity-replay rows from the posture optimizer because the old
activity function is now frozen; those rows retain their historical training role
and assets. They do not become fresh validation or get deleted.

Supervise all assistant completion tokens, including `unknown` and schema, with
prompt/visual-placeholder tokens masked out. This closes the omitted-field mismatch.
It does not claim full-completion loss is novel or sufficient: earlier uniform-loss
attempts also failed. A copied 152 adapter retains learned initialization; a fresh
Adam state makes the new objective explicit instead of inheriting unrelated moments.
Enable bias correction for that fresh state; the old continued optimizer had it
disabled. The saved constant-gradient arithmetic illustrates the startup scaling
difference, not actual neural update magnitudes or the cause of the past failure.

Proposed budget: 9 rows x 4 passes = 36 updates maximum, with no replacement in a
pass. This is a small feasibility heuristic, not an optimal epoch estimate or a
promise that four passes work. Architecture, training mix, optimizer history and
objective change together; this is an integration/feasibility comparison, not a
single-factor causal experiment.

At updates **0, 6, 12, 24 and 36**:

1. Verify immutable fingerprints first. Measure all nine raw posture responses
   under the trainable posture adapter, recording specific-cue coverage, activity,
   unknown/schema and complete-case results separately.
2. Restore the frozen activity adapter and run the original eight-case panel.
   Preserve the exact six correct activity identities and two standing silences;
   compare raw responses to baseline to detect switching/caching errors. Any
   mismatch stops before the next optimizer update. The posture result at that
   check is already available, so a retention stop cannot hide learning again.
3. Restore and verify the posture state before any next update. Its optimizer must
   retain only posture state. No training on the protected monitoring cases.

At update 24, stop if there are still zero complete supported positive posture
responses. Otherwise allow the fixed final 12 updates, never more. This progress
floor is prospective; it does not change a historical run's score or stopping rule.
Only the fixed terminal 36 candidate can qualify, not the best intermediate score.

The terminal gate remains 7/7 complete specific positive cases, 2/2 complete nulls,
unchanged old-path recognition and a raw semantic/source audit. Then evaluate the
same eight exposed coaching diagnostics once: at least 5/6 positive complete,
2/2 null complete, 8/8 activity, no unsupported/unverified additions. These three
families are exposed diagnostics, not fresh validation. Official validation and
final sources remain untouched. Frozen activity retention by itself cannot make
the new experiment pass; useful posture remains an independent required result.

## Current boundary

This is the next proposed experiment, not authorization to train. The existing
runner would need adapter isolation and a full-completion-mask path implemented
and tested after review. No checkpoint was loaded, copied or created here. Tempo
work remains the existing separate measured-reference contract; this proposal adds
zero fabricated timing labels. Do not resume rejected 199, expand its budget,
change prior criteria, install tools or deploy a coach on the basis of this analysis.
