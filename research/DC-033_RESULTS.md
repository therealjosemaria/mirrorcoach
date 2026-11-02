# DC-033 — transfer calibration corrected; optional common-motion descriptor

The main DC032 failure was an invalid comparison of within-recording repetition
variation with cross-recording transfer distance. The accepted w20 movements are
closer to the reference bank than the two accepted reference recordings are to
each other. This does not make them correct by a new threshold: no threshold was
selected. It removes the reason to describe them as anomalous from the old rank.

## Fixed diagnostic results

Same sources and hashes as DC032: Marine4 and MM-Fit w16 ten fully bounded cycles
in the positive bank; w20 ten accepted cycles queried, never fitted into the bank.
All three are now explicitly inspected representation-development data. w16/w20
are author-supported different subject groups; Marine identity versus MM-Fit is
not established. No person-independent or fresh-held-out performance claim.

Median nearest-example RMS estimated-angle distance (degrees):

| Fixed metric | Marine vs w16 only | w16 vs Marine only | w20 vs bank | Same-recording Marine / w16 |
| --- | ---: | ---: | ---: | ---: |
| Standing-relative four angles | 16.41 | 15.28 | 9.98 | 5.50 / 4.95 |
| Bilateral mean knee/hip | 15.81 | 14.77 | 8.26 | 5.04 / 4.33 |
| Four angles, constrained phase warp | 13.54 | 14.55 | 9.98 | 5.50 / 4.95 |
| Bilateral mean, constrained phase warp | 13.08 | 14.10 | 8.26 | 5.04 / 4.33 |

All ten original w20 distances (9.08–10.79) are BELOW every original
recording-disjoint development distance (minimum13.25), despite exceeding every
original within-recording distance (maximum7.13). The earlier descriptive rank
was not a calibrated cross-person novelty estimate. We do not replace it with a
larger cutoff or claim ten newly correct classifications.

Bilateral averaging reduces the query median17.26%, but deliberately removes side
identity from that one shape descriptor. Original signed knee/hip side differences,
four joint excursions and actual phase durations remain in each comparison.
Averaging cannot validate symmetry or whole-body technique. Warp helps the
Marine/MM-Fit comparison but adds ZERO w20 improvement; it is not adopted as a
universally better representation. Four prespecified ablations, no parameter sweep.

## What the audit establishes and leaves uncertain

All required cached landmarks in these complete cycles have visibility>=0.943,
with zero below0.6. This does not prove correct pose or complete shoes/floor.
Median absolute left/right knee differences are2.80,4.53,10.96 estimated degrees
for Marine,w16,w20 respectively; hip differences3.08,3.52,5.71. Projection,
monocular depth estimation, anatomy or actual motion can contribute; this audit
cannot identify a physical cause or a fault from those differences.

Estimated thigh/shin segment lengths fluctuate within recordings: per-segment
CV ranges2.19–12.12%. A real limb is not changing length that much; estimated pose
noise/projection is a material confound. Estimated segment ratios are NOT measured
body proportions, so fitting a person-specific correction from these three clips
would be unjustified. Rigid rotation, uniform size and translation already leave
joint angles invariant (tested). Another uniform scale normalizer cannot solve
these angle residuals. Arbitrary per-joint/range rescaling could hide meaningful
excursion; it was not applied.

Median cycle duration remains2.47s Marine,1.84s w16,2.16s w20. The optional warp
is confined to each completed descent/ascent, endpoints locked, max one-anchor
index displacement, no cross-phase matching. It leaves all original clocks,
excursions and side evidence intact. Generated phase proposals and smoothed pose
remain uncertain; no new expert timing truth or tracking-identity truth was added.

## Implemented and verified

- `mirrorcoach/positive_transfer.py`: optional source-disjoint retrieval excludes
  query source IDs AND identical video hashes (derivative alias protection), with
  preserved positive-quality/rights/context/visibility admission. It reports
  `uncalibrated_positive_similarity`, insufficient independent-person calibration
  and no corrective action. No Gaussian distribution or good/bad verdict.
- `scripts/positive_transfer_diagnosis.py`: exact baseline/source/feature/review/
  phase/landmark-cache/extractor hash checks, fixed ablations, cached landmark audit,
  source-separated results and saved-output reload checks.
- `tests/test_positive_transfer.py`:10checks including scale invariance, leakage,
  derivative aliases, bounded alignment, range/timing preservation, side evidence,
  unsupported context/visibility, admission and repeatability.

Full suite:216passed in3.29s, existing unknown pytest option warning unchanged.
Each diagnostic run passed152 serialized/reloaded comparisons. The final verified
run took0.915s, including existing NumPy import and cached geometry analysis but
excluding historical feature extraction. First diagnostic and final provenance-QA
run produce the same three artifact hashes. Zero new extraction, optimizer fits,
weights, dependencies, remote uploads, paid compute, device work or runtime changes.
Existing dirty files and DC032 baseline artifacts were preserved.

Reproduce with the already installed research environment:

```sh
PYTHONDONTWRITEBYTECODE=1 /tmp/mirrorpt-research-venv/bin/python scripts/positive_transfer_diagnosis.py --root /Users/josemosciaro/meta_pt --output-dir <new-output-directory>
```

Final evidence: `benchmarks/offline-results/DC-033/verified/summary.json`,
`ablation-results.json`, `landmark-audit.json`, `input-manifest.json`.
The runner refuses an existing output directory. `benchmarks/reviews/evaluation-ledger.json`
now explicitly records diagnostic-development use; w20 bank fitting remains false.

## Keep/change/stop and smallest next evidence

Keep multimodal positive exemplars, source-disjoint diagnostics and the optional
bilateral common-motion descriptor with all side/clock evidence. No model default
or deployed bank changed. Change the calibration unit from correlated repetitions
to genuinely separate recordings/people; two reference recordings cannot establish
a calibrated population tail. Stop treating the old rank1.0 as evidence that an
accepted movement is undesirable. Do not erase asymmetry to claim better coaching.

The smallest useful next transfer experiment needs TWO additional accepted,
matched-context recordings (roughly3–5 complete cycles each): one to expand the
positive bank and one prospectively reserved from a verified different person for
unchanged evaluation. This is a feasibility increment, not enough for population
coverage or a statistical safety threshold. Verify source/person grouping first;
acceptance can be whole-clip, no new manual timestamps or mistake labels required.

Already local licensed candidates: MM-Fit w05 six squat seconds (dc020), w13 six
seconds (dc026), and w01/w02/w17/w19 twelve seconds each (dc030), all RGB CC BY4.0
with retained source/crop attribution and cached landmarks. They are inspected
development candidates, NOT fresh tests or automatically positive references.
Technique acceptance and matched view/full-body support are not established;
w01 has known clipped-foot limitations, and source numbers alone do not establish
different people. No new download is necessary to prepare their acceptance review.
CDC accepted half-squats remain a separate variation. Nunzi remains one instructor
with mixed loading/range modes and unresolved training-use rights, not a silent
substitute for independent accepted continuous bodyweight motion.

Current capability is reproducible positive-reference resemblance with stronger
leakage/uncertainty controls. Correct anatomical adjustments, whole-body quality,
independent-person calibration and integrated form/tempo/count coaching are still
unvalidated. This fixed cycle is closed; another threshold sweep on these same
clips would add optimism, not evidence.
