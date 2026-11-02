# DC-035 — working provisional typical-motion expansion

The final bounded offline feasibility experiment is complete. A separate opt-in
bank now retains25phase-aligned cycles across4recordings:14previously accepted
cycles plus11provisional exercise demonstrations (w02five,w19six). No expert
acceptance was invented, and the original accepted bank/defaults are unchanged.
This learns coverage of observed squat-like motion, not validated best practice.

## Frozen comparison and measured change

One fixed DC033 representation: standing-relative bilateral mean knee/hip angles,
no warp and no amplitude normalization. Side-specific estimated differences,
four-joint excursions and real phase clocks remain separately available. Sources
share observed continuous unloaded lowering/rising; intended target depth is NOT
silently approved. Frontal/oblique view metadata is retained, with cross-view
pose uncertainty. The common context is explicitly exploratory; original accepted
context labels remain in each baseline record's provenance.

Every query excludes its entire recording by source ID AND video hash, including
all added examples from that recording. All five recordings are inspected
DEVELOPMENT data. Unknown MM-Fit participant relations are conservatively one
unresolved-overlap group for this experiment, not person-independent train/test.
w20's10cycles remain outside both banks. No threshold was fitted or widened.

Median nearest-example distance in estimated-feature degrees:

| Query recording | Cycles | Before14-example bank | After25-example bank | Reduced cycles |
| --- | ---: | ---: | ---: | ---: |
| Marine | 4 | 15.81 | 15.81 | 0/4 |
| w16 | 10 | 14.77 | 11.95 | 7/10 |
| w02 provisional | 5 | 16.09 | 9.72 | 5/5 |
| w19 provisional | 6 | 11.39 | 8.86 | 5/6 |
| w20 known accepted development query, never fit | 10 | 8.26 | 8.26 | 0/10 |

17/35cycles have lower distance. Median reductions are19.1%w16,39.6%w02 and22.2%w19.
w02 improves by retrieving w19; most w19cycles retrieve w02. These two recordings
might share participant factors; that is NOT proven independent transfer. Marine
and w20 do not improve, so adding these examples does not solve the original
accepted-query coverage/representation limitation. More exemplars mechanically
cannot increase nearest-neighbor distance; lower distances alone establish neither
accuracy nor biomechanical quality. No correctness/corrective-action metric exists.

## Implementation, guards and reproducibility

`ExploratoryTransferMemory` in `mirrorcoach/positive_transfer.py` is explicitly
opt-in. Provisional admission requires permitted local-use rights, exercise-label
provenance, assistant visual-suitability evidence, development-only scope and an
explicit NOT-expert-validated quality status. It preserves that role in retrieval
output and never promotes it to accepted. The strict `TransferReferenceMemory`
and original `PositiveReferenceMemory` still reject provisional examples.

`scripts/expand_typical_motion.py` verifies original bank hashes, common extractor
and frozen phase model, source/video/cache/feature/replay/evidence identities,
cycle freshness and serialization parity. It refuses an existing output directory.
The separate artifacts are versioned DC035-v0 exploratory context and DC035-v1
provisional expansion; historical DC032/033 banks and results are not overwritten.

Full suite224passed in3.24s; the pre-existing pytest unknown-option warning persists.
New checks cover opt-in/strict rejection, unresolved rights, missing evidence,
invalid scope/evaluation role, quality immutability, serialization, duplicate
source exclusion, context mismatch and visibility abstention. Actual experiment
controls abstain for dumbbell loading, pulses and low visibility, and exclude a
renamed same-video derivative.35serialized comparison checks pass per run. Four
saved artifact hashes match exactly between the initial run and finalized
phase-contract-guard reproduction. Processing0.213s in the finalized run excludes
historical pose extraction. This is offline completed-cycle analysis, not causal
live coaching latency.

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/expand_typical_motion.py --root /Users/josemosciaro/meta_pt --output-dir <new-output-directory>
```

Final artifacts: `benchmarks/offline-results/DC-035/reproduced/summary.json`,
`expanded-provisional-memory.json`, `baseline-exploratory-context.json`,
`input-manifest.json`, `paired-comparisons.json`. No raw-video copy, optimizer
training, pose extraction, new dependency, model/media download, third-party
upload, paid compute, production default or live pipeline change occurred.

## Official metadata inspection and next independent step

Read-only inspection of the [authors' project page](https://mmfit.github.io/) and
[official starter code](https://github.com/KDMStromback/mm-fit/blob/master/train_multimodal_ar.py)
confirms dataset exercise scope and author workout split configuration. The code
lists w02/w16 in training, w19 in validation and w00/w05/w12/w13/w20 in the optional
unseen test list. These lists are not individual participant IDs or proof that
w19 is distinct from another chosen recording. The inspected README/project/code
and retained Zenodo metadata do not resolve all candidate participant mappings.
No repository code was executed or installed.

Retained original RGB archive metadata specifies CC BY4.0. Do not substitute the
starter-code MIT license for dataset terms. Its file inventory includes w12 RGB,
which is not among the locally inspected candidate movement clips and is in the
authors' optional unseen list. That is a concrete prospective source candidate,
NOT a downloaded or verified independent evaluation. No acquisition was attempted.

Smallest next independent-data step: verify authoritative participant/source
separation for a prospective matched squat recording (w12 is the identified archive
candidate), freeze its intended view/context and evaluation protocol, then acquire
only3–5complete cycles under separately authorized bounded acquisition. Do not
inspect its movement outcomes before the split is locked. Exercise-labelled
provisional evaluation can measure typical-motion coverage without new expert
approval; it must not be called best-practice or correctness accuracy. Existing
unresolved participant metadata and lack of fresh local footage limit independent
claims, not continued positive-only exploration. No mistake catalogue or user
manual timestamps are required.

## Keep/change/stop

Keep the runnable provisional bank and explicit quality tiers: common-motion
exploration can progress without waiting for a qualified best-practice verdict.
Canonical AGENTS/REFERENCE_LEARNING/TRAINING_PROTOCOL now state that distinction;
DC034's overly strict exploratory admission gate is superseded for this purpose.
Change future measurement to a prospectively reserved, group-verified recording
before more same-data expansion. Stop this fixed experiment here: measured local
coverage improved for some sources, but w20/Marine did not, and no independent
anatomical coaching result has been established. The current capability is
reproducible, provenance-bearing typical-motion retrieval with uncertainty and
context abstention, not a complete trained gym coach.
