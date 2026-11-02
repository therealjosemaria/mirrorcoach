# Methodology review at the DC-003 checkpoint

31 October 2026. Requested by Jose. DC-003 has closed; this review includes
DC-004 evidence and Jose's subsequent accepted-reference learning direction.
This is a process review, not a new development cycle or model acceptance.

## Outcome against the actual target

The target is gym coaching through glasses: posture and execution tempo are the
core capabilities; rep/set counts support tracking. Genuine camera/speech transport
works. Two recordings now have expert whole-clip acceptance. Frozen pose features
are cached. No integrated posture/tempo guidance model is validated. Diagnostic
totals match the two clip reviews, but event timing is premature and phase
estimates lag. These are component observations, not product acceptance.

The closed-cycle count overstated how far along the work could feel: answering
several small research questions does not mean several working coaching features.
Lead future status updates with product evidence and the current bottleneck;
retain DC identifiers for traceability, not as a proxy for percentage complete.

## Evidence, diagnosis and action

| Area | Evidence from the work | Methodology change | How to check the change |
| --- | --- | --- | --- |
| Objective selection | DC-003/004 concentrated on count/phase diagnostics while posture guidance remained unvalidated. | Make posture-reference assessment and tempo the primary next experiment targets. Counts remain supporting outputs. | Next card names a posture/tempo question and its metric; count-only success cannot pass its coaching gate. |
| Learning strategy | Heel-lift approval became a proposed prerequisite; Jose explicitly chose accepted-pattern learning instead. | Remove the fault-catalogue gate. Use reviewed acceptable execution for reference fitting; preserve a separate independent challenge evaluation. | No collection/training dependency demands heel-lift approval. Out-of-reference scores are not labelled anatomical faults automatically. |
| Representation | CDC left/right projected angles differ greatly despite high visibility; Marine features also differ by leg. | Audit camera/body-proportion sensitivity before pooling references. Visibility confidence is not anatomical accuracy. | Compare equivalent reviewed phases within a supported variation/view. Record view/identity limitations; withhold cross-view claims without appropriate evidence. |
| Tempo measurement | EMA-based phases lag apparent movement; reviewed clips have qualitative speed approval, not exact phase timestamps. | Preserve source time and uncertainty; review event/phase definitions before scoring precise timing. Alignment for posture must not erase speed differences. | Report phase-duration error only against reviewed boundaries. Keep backdated estimates separate from actual detection times and censored endpoints. |
| Model training | The earlier small still-image head matched 35/36 sampled image labels but failed to establish useful independent video feedback. | Match the objective and unit of supervision to temporal gym coaching. A high correlated-frame/image score cannot justify deployment. | Use recording/person groups, separate reference fitting from evaluation, and report guidance/tempo performance on independent footage. |
| Data acquisition | DC-003 fetched 60.4 MB; 52.0 MB was rejected BOST instruction/weighted footage. | Inspect timelines and a short useful segment before larger acquisition. Seek continuous relevant motion rather than tutorial length. | Record fetched bytes versus retained useful seconds; do not repeat discarded source exploration without a changed hypothesis. |
| Preprocessing and reuse | CDC extraction took 4.703 s; compatible cache loads were about 0.01 s. DC-004 reused CDC results. | Keep hash/config-checked caches and preprocess once. Crop only when needed, retaining feet and torso support context. | New runs record cache reuse/miss reasons; unchanged media/backbones must not trigger repeated extraction as a ritual. |
| Reviewer workflow | Jose supplied useful qualitative review; a link inside a question was difficult to copy. | Put playable links in ordinary messages. Ask one consequential question at a time; distinguish qualitative acceptance from numerical annotation. | Each batch has a direct link, exact media hash, one clear decision and saved corrections; do not repeatedly request already-given approval. |
| Deployment effort | Video/speech already worked; Pi review serving helped remote review without a device session. | Preserve that milestone. Avoid transport rebuilds, routine hardware requests and premature server/model infrastructure. | Request devices only when a defined integrated candidate or documented mirror-specific blocker needs them. |
| Reporting overhead | Multiple small cycles and repeated definitions confused cycle closure with product completion. | Keep one concise cycle card/result; use this broader review at major checkpoints or strategy shifts. Reuse manifests rather than duplicate narrative. | Next update states current capability, failed/unknown capability and the next evidence-producing action before mentioning cycle numbers. |

## Keep, change, stop

Keep: expert review, source permissions/provenance, exact media/cache hashes,
bounded compute, causal replay requirements, uncertainty and person/source split
discipline. Preserve the camera/speech milestone. These controls prevented several
unsupported claims and unnecessary repeated work.

Change: learn acceptable posture trajectories and tempo profiles, conditioned on
variation and supported view. Start with an interpretable frozen-feature reference
baseline before a larger trained model. Training objectives, calibration and
evaluation must reflect that change; renaming an all-correct classifier is not enough.
Use only observable evidence for an actionable cue. A novelty score alone is not
a correction, safety judgement or training-effectiveness prediction.

Stop: treating a specific fault catalogue as mandatory; optimizing final count
totals as the main product milestone; downloading long tutorials before inspecting
content; presenting phase proposals as reviewed labels; promoting tiny image scores
or test-suite counts into gym accuracy; treating cycle closure as product completion.

## Next experiment gate

Before execution, the next card must specify one posture/tempo bottleneck, a frozen
baseline, the permitted/reference/evaluation material, grouping by person/source,
one primary metric, resource bounds and stop criteria. The existing two reviewed
clips are starting evidence with different contexts, not enough to set a universal
correctness threshold or estimate generalization. State missing coverage explicitly.

The next smallest representation question is whether accepted posture can be
compared at equivalent phases without view/proportion effects dominating the
comparison. If the available footage cannot answer that question, prepare the
smallest suitable review/data batch rather than run unjustified training. Exact
tempo evaluation additionally needs reviewed timing boundaries. No routine device
session is required for that preparation.

Evaluate learned reference acceptance on new acceptable examples and keep a small
independently reviewed challenge set for misleading reassurance, unnecessary cues
and abstention. Negative examples are not required to define the reference-training
objective; independent checks still need to reveal whether the guidance is useful.
Choose actionable guidance accuracy over an unexplained aggregate similarity score.

## Capability status to use in future updates

| Capability | Evidence status |
| --- | --- |
| Glasses video plus simultaneous app speech | User-confirmed hardware milestone; preserve it. |
| Reviewed acceptable posture/tempo examples | Two recordings; numerical phase labels/coverage limited. |
| Posture-reference coaching | Not implemented/validated as a useful integrated capability. |
| Tempo feedback | Qualitative references available; timing estimator unaccepted. |
| Rep events and set tracking | Diagnostic totals only; reliable live events/sets unvalidated. |
| Offline integrated candidate ready for gym trial | Not ready. |

Follow-up rule: at the next cycle closure, check which actions above were actually
applied and whether they reduced work or improved evidence. Record an unsuccessful
process change honestly; do not claim greater efficiency merely because it was
written into the plan. Source evidence: `DC-003.md`, `DC-004.md`,
`REFERENCE_LEARNING.md`, `SQUAT_TRAINING.md` and the linked benchmark manifests.
