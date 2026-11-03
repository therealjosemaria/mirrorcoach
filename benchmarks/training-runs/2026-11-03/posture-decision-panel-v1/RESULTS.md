# Ten-case knee-direction panel prepared; corrective admission fails

User requested one useful posture decision, ten existing-footage cases, criteria
frozen before testing, no training, and a protocol update to prevent drift.

**Prepared:** ten real review excerpts across nine recordings, 52.07 seconds of
source ranges, 768,262 bytes of derived video. Named local and self-contained HTML
review pages include all ten clips, original source ranges, target person and
explicit label status. No new footage acquisition, ASR, pose extraction, teacher/
student/model calls, optimization, paid compute or production-default changes.

**Not achieved:** a balanced, supported corrective-posture benchmark. All six
proposed correction-opportunity slots remain unresolved. None is counted as a
needed correction, negative label, correct abstention or a model score. The gate
requires six supported opportunities, so model testing is blocked. This is an
evidence-admission result, not improved coaching or 10/10 successful predictions.

## One decision and frozen criteria

Decision: does the visible execution justify a knee-direction correction for
the intended person? The single action is “Keep your knees pointing in the same
direction as your feet.” No clinical valgus, injury, pain, pressure, universal
stance/depth, count or tempo claim. Front/oblique knee-and-foot visibility is
needed; mirror/head-camera performance remains untested.

`criteria.json`, `PROMPT.txt`, case identities/ranges and evidence labels are
hash-bound by FREEZE.json. Scoring separates visual grounding, applicability,
specificity and usefulness. The eventual feasibility gate is six supported
opportunities receiving the right specific instruction and four controls receiving
appropriate non-correction/uncertainty, with zero unsupported additions. This is
not a population accuracy standard. Constant advice and constant silence cannot
pass. Unknown labels cannot be manufactured to reach the required denominator.

| Case | Clearly named existing footage | Role | Current evidence |
| --- | --- | --- | --- |
| P01 | WeLift — yellow shirt, knee teaching | Candidate | Positive teaching, no needed correction established |
| P02 | Canberra — teal top, central FRONT view | Candidate | Positive teaching; raw source has three simultaneous views |
| P03 | Washington — grey top/red trousers, FRONT squat | Candidate | Positive teaching; earlier narration is retained at its real time |
| P04 | Hawkes — black clothing, FRONT knee teaching | Candidate | Positive reference/maintenance, not established inward drift |
| P05 | BOST — black-shirt trainee and kneeling coach, lesson A | Candidate | Narration mentions inward knees; close view clips feet |
| P06 | BOST — same trainee/coach, lesson B | Candidate | Same recording/context; no second independent correction label |
| P07 | CDC — FREE half-squat, purple top | Accepted variation | Jose previously accepted form; do not impose a correction/depth target |
| P08 | Marine — ORIGINAL squat, green shirt | Accepted reference | Jose previously accepted form; do not fabricate a knee issue |
| P09 | Emily — green top, standing outro | Standing control | No squat correction |
| P10 | Scott — shirtless outro, knees/feet clipped | View control | Insufficient evidence for knee-direction advice |

Existing audit sheets and four hash-verified v2 ASR files were inspected for
P01–P04. Native transcript text supports teaching intention, not observed defect.
An existing BOST trainer–trainee segment was sampled for review: an edit changes
the wide shot to a close view that omits feet. The transcript statement does not
by itself establish the visible knee-to-foot correction event. P05/P06 are adjacent
windows from one recording, not two people or independent examples. Nine recordings
are not nine independently verified participants. All sources are eligible existing
training-pool material or explicitly exposed historical references; no validation
or sealed final source is admitted or relabelled.

## Freeze, media preparation and checks

The first panel/criteria freeze preceded all candidate testing; no candidate was
tested. Direct media review then clarified P02's central-view actor description
and corrected P07's top colour from blue to purple. Version 1.1 records this
metadata-only revision in REVISION.json. Initial panel/freeze are retained;
source ranges, roles, evidence labels and criteria are unchanged. Current frozen
hashes reverified. These corrections do not rescue a model result.

Pi preparation checks every source hash and range before creating derivatives.
Three obsolete filenames were resolved to exact existing hash matches; original
source-plan.json remains frozen, recovery receipt and resolved plan are retained.
No replacement source was acquired. Failed initial preflight wrote no clips.
Ten whole-frame excerpts were then fit within 640 pixels without upscaling/cropping,
encoded H264 CRF28 at 10fps, audio removed. Derivatives are for review, not precise
phase-clock ground truth. FFprobe checked frame rate/duration; all ten transferred
hashes and ranges were checked against the plan. Raw source media stays on Pi.

The review page has ten valid named video targets. Portable HTML embeds the ten
small clips/posters and makes no external media requests. Both pages and media
remain in ignored storage; only hashes/paths/compact records are published. No
web server, service, tunnel, credential or access policy was created. Pi folder:
`runs/pi-preprocessing-b-2026-11-02/posture-panel-v1/media` under the recorded
Pi workspace root. Mac pages are under `benchmarks/private/posture-panel-v1/`.

410 engineering tests plus four subtests passed, two optional Pillow tests skipped,
one existing configuration warning. Four new tests verify that ten cases do not
imply six opportunities, narration-only positives are rejected, and sealed,
duplicate or over-budget inputs fail. Unresolved controls also prevent admission. Actual Pi encode/probe and Mac ten-link/hash
checks verify the review workflow. These tests are not coaching accuracy. An
initial metadata-generation syntax error was corrected before any freeze or model
test; no dataset or model result was lost or reinterpreted.

## Protocol change and next decision

TRAINING_PROTOCOL now requires a real coaching milestone above diagnostics, reuse
of existing components/results, separate admission versus scoring, and at most
one bounded diagnostic follow-up before reassessment. It explicitly rejects
rolling prerequisite chains and counting guards, transcripts, clocks, test totals
or silence as a coaching gain. NEXT_INCREMENT and AGENTS point here; the prior
pelvis-height/tempo proposals remain historical and unexecuted.

Positive-reference learning remains allowed without a bad-form catalogue or an
external judge. A claim to select needed corrections still requires supported
applicability evidence. The present selected material does not establish the
six-case correction coverage; do not silently rename teaching as correction to
pass. No model comparison or training is justified by this panel's current state.

Next useful decision: resolve applicability for this one action through high-level
review of the named candidates, or explicitly select a different coaching decision
with supported existing examples. Do not automatically collect more footage,
train, run another pose diagnostic or ask for manual event timestamps. Any later
supported panel revision must be versioned and frozen before candidate testing.
