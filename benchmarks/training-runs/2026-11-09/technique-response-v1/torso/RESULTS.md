# Torso response adapter

## Current fitted-reference retention

The initial worker replay below only covered the historical narrow single-angle
criterion. That is not the latest accepted torso context. Follow-up integration
now loads the unchanged bank `6950ba79483915c595fdfe214e1b6e1afa794e8774febc16e18f7ccbd4764a74`
and re-executes its comparison on cached features with the Healthfx family
excluded. All **21 retained positive predictions** exactly reproduce the latest
`reference-context-replay-v2` outputs, and `assess_regions` preserves them as
inside accepted compatible regions. Actual delivered-cue evidence at **67.4s and
67.6s** is explicitly recorded in `RETAINED_CONTEXT_REPLAY.json`.

This extension accepts existing bank-selected intervals verbatim, keeps disjoint
regions separate, and avoids an invented direction on a nearest-boundary tie.
It does not impose an exact-position veto on the already admitted known-squat
context. Regions vary with compatible neighbour selection; region movement alone
cannot establish trainee improvement. The old simple-band behavior stays intact.
No new pose calls, refits or training. Ten new component tests and 32 combined
focused tests pass (existing pytest configuration warning).

## Historical single-band diagnostic, preserved

Implemented the frozen shared response format without modifying legacy torso
policy, dictionary, reference bank or measurements. New `assess` reports numeric
relationship, distance, identity/context and sourced speech separately.

**Actual replay:** Healthfx 67.3s recomputed from saved MediaPipe Pose Full
landmarks is 30.04530099149876 degrees, inside the unchanged selected criterion:
`Good, keep your chest up.` Seven previously eligible 5Hz low-squat measurements
retain four matches and three above-band departures. Generated candidate texts
and distances are in `REPLAY.json`; this adapter does not schedule speech.

The three departure suggestions are `Lift your chest a little.` Their direction
is supported as reference-target guidance, but this accepted demonstration does
not independently establish that the person needed correction. Their original
raw nonmatches remain unchanged; real corrective accuracy is **unmeasured**.
No promotion as a verified fault detector is warranted by this replay.

**Synthetic coverage:** above-band chest-lift direction, inclusive boundaries,
below-band departure without invented lean-forward advice, improvement/stagnation/
match/overshoot/recurrence values, missing/invalid measurements, wrong view/position/
exercise, invalid references and reference immutability. Session chronology is
tested centrally by the root worker, not inferred in this stateless component.

The initial eight unit tests and historical cached replay passed; two additional
region tests support the current extension above. Zero new pose calls, neural
training, reference fits, downloads
or external reviews. Input hashes are recorded in `REPLAY.json`.

**Methodology gain:** one explicit interface now distinguishes measurement from
supported spoken action and prevents an unsupported reverse correction. Full
Emily transcript review substantiates the direction while avoiding a universal
upright target. **Remaining gap:** accepted demonstrations and experimental narrow
bands cannot supply independent real adjustment ground truth. Keep raw numeric
departures visible, obtain component-specific evidence before asserting correction
accuracy, and do not spend new inference on unchanged cached arithmetic.
