# DC-032 — working positive-exemplar memory and measured limits

## Outcome

A working offline reference comparator now retains multiple accepted positive
phase-aligned motion examples without fitting one bell curve or requiring bad-form
training examples. It was built from14generated complete cycles in2accepted
recordings and compared with10accepted cycles in a third known recording. The
mechanics and guards work; cross-recording similarity is not yet reliable enough
to identify correctness or drive spoken corrections. No production default changed.

## Implementation and reproducible run

- `mirrorcoach/positive_reference.py`: standard-library-only phase sampling,
  context/visibility/provenance admission and multi-exemplar per-source similarity.
- `scripts/positive_reference_pilot.py`: exact source/review/feature/phase-model
  contract checks, one fixed pilot, leave-one-cycle-out development diagnostics,
  separate real-second tempo descriptions and export/reload parity.
- `tests/test_positive_reference.py`:10meaningful checks covering offset versus
  excursion preservation, separate positive modes, evaluation/rights admission,
  variation/loading/range/view support, low visibility, missing/stale/gapped
  phases, mirrored coordinates, repeatability and separate timing.

Run from the repository:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/positive_reference_pilot.py --root /Users/josemosciaro/meta_pt --output-dir <new-output-directory>
```

Outputs are under `benchmarks/offline-results/DC-032/pilot/`. Preserve previous
runs: the runner refuses to overwrite its named outputs. The memory stores all
positive exemplars, not an average pose. Nearest-example distances are reported
separately for each source; empirical descriptive ranks give each recording equal
mass. These are not Gaussian probabilities, prevalence estimates, safety scores or
corrective instructions. The comparison does not erase amplitude differences.

## Actual data and quality

Marine14s:4generated fully bounded development cycles from Jose's accepted source;
the accepted fifth clip-level repetition has a censored final endpoint and is
excluded from this complete-cycle memory. Workout16black T-shirt24s:10accepted
development cycles. Workout20white T-shirt28s:10known-positive validation cycles,
not fitted into memory or development-distance ranks. Its whole-clip acceptance
previously informed policy, so it is not an untouched final test.

All3source/review/replay identities, feature hashes, common cached
MediaPipe0.10.21Full extractor settings/assets and frozen phase-model hashes
match. All24complete cycles pass the existing generated-evidence freshness rule
and feature visibility/gap checks. Source grouping and rights are retained:
Marine public-domain provenance; MM-Fit RGB CC BY4.0 with attribution and crop
mapping. No raw video copied, new pose extracted, dependency installed or model
weights downloaded. The pilot uses generated phase boundaries, not new independent
expert phase labels. MediaPipe estimated world angles are not motion-capture truth.

Eleven anchors per cycle align5descent positions,1bottom sample and5ascent
positions. Actual descent/hold/ascent/total seconds are retained separately. This
is completed-cycle offline alignment, which can use the completed motion; it is
not a live causal phase detector. Four estimated knee/hip angles represent a
limited lower-body component, not feet/contact, spine or whole-body technique.
Workout16's known clipped-foot evidence remains a limitation even when pose
visibility scores are high. No demographic or body-proportion labels were inferred.

## Measured results

| Estimated-feature RMS distance | Positive development median, source-balanced | Known accepted Workout20 median |
| --- | ---: | ---: |
| Raw four angles |5.26degrees|9.98degrees|
| Standing-start-relative four angles |4.95degrees|9.98degrees|

Standing-relative normalization barely changed the known-positive query distance.
All10Workout20cycles selected Workout16as their nearest source. Their relative
distances range9.08–10.79estimated-feature degrees and exceed every development
leave-one-cycle-out distance; their descriptive empirical rank is1.0. These known
accepted movements must NOT be called faulty merely because the tiny reference
bank does not cover them closely. Camera/projection/body proportions, estimated
pose quality and limited positive coverage remain plausible confounds; this
experiment does not distinguish their causes.

Median per-phase distances for the nearest source: descent11.28, bottom11.83,
ascent8.55estimated-feature degrees. These identify where representation comparison
differs, not what body part should be corrected. The absolute units/aggregation
differ from historical Gaussian scores, so no head-to-head accuracy superiority
is claimed. A lower within-source distance is not a validated quality metric.

Pilot processing took0.060seconds excluding prior feature extraction;20raw/relative
export/reload comparison checks reproduce exactly. The full repository suite passes
206tests in3.37s, including loopback integration; the existing unknown pytest option
warning persists. Focused new/reference tests passed27/27 before the pilot. Tests
establish implementation behavior, not gym-coaching accuracy.

## Positive corpus schema and governing guidance

`benchmarks/offline-results/DC-032/positive-reference-schema.json` specifies
positive exemplar identity/grouping, exercise variation/loading/range, view/cuts,
reference-quality provenance, phase confidence and source-use eligibility. The
five Nunzi records now carry these positive-reference fields while preserving
their raw transcripts and observations. They cover bodyweight teaching/challenges,
intentional dumbbell pulses/holds and unknown-bar-load stances; they are not pooled
as one uniform bodyweight movement. All five are one instructor/style group.

Nunzi motion-memory admission remains withheld because source training-use rights
and positive motion-reference quality/context are unresolved, NOT because bad-form
examples are missing. Their positive instructional/style analysis is preserved.

The authoritative guidance is updated in `AGENTS.md`,
`research/REFERENCE_LEARNING.md` and `docs/TRAINING_PROTOCOL.md`. Older DC031
corrective-label-centric next-step notes/spec are marked superseded as learning
prerequisites without deleting history. Positive learning can continue without an
error catalogue or more manual timing work from Jose. Empirical commonness is
descriptive and context-dependent; multiple modes and out-of-coverage uncertainty
are explicit rather than one universal bell curve.

## Keep/change/stop and next useful work

Keep the working multimodal exemplar memory, source-separated reports, context
guards, exact cached features and distinct real-second tempo. Tests confirm that
offset normalization does not hide range differences and shape alignment does not
erase a doubled playback-duration control. Numeric fixtures are mechanics tests,
not bad-form data requirements.

Change the next measurement: inspect positive cross-source phase feature quality
and supported view coverage before scaling this four-angle memory. Add varied,
permitted accepted references and assess how much they improve acceptance/coverage
of other accepted recordings with source grouping fixed in advance. Do not tune
the bank/threshold on Workout20and claim new independent validation. No bad-form
collection is required to perform that positive-reference experiment.

Stop equating a positive-distribution tail, source frequency, high pose visibility
or a tiny same-source distance with wrong/safe/correct movement. More epochs or
another spoken template would not fix the observed positive transfer gap.

No paid/cloud execution, third-party media upload, optimizer training, phone/glasses
trial, remote-access change, code push or production integration occurred. Existing
dirty work and older model artifacts were retained. The next material constraint
is positive-reference coverage/representation and the permitted-use/quality of
additional examples; absence of mistake labels is not a blocker.
