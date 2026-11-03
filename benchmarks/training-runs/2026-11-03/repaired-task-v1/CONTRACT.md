# Frozen repaired posture task and tempo evaluation v1

Status: metadata and criteria frozen for review. No model preflight, inference,
optimization or deployment has run. The user requested proposed settings first.
The model-consuming runner for this new packet is not implemented by this cycle;
implement/test it and obtain actual processor/mask receipts before a future run.

## Eight repairs

| Historical section | Resolved disposition |
| --- | --- |
| Emily bottom hold/trunk | Chest lifted/upright torso instruction; observable `low_position`, not measured physical hold duration; four context frames |
| Runna toe direction | Explicit left demonstrator, excluding right instructor; slight outward toes in setup |
| Runna heels | Same actor; heels on floor at bottom, affirmative maintenance rather than a diagnosed lift/pressure fault |
| UCLA chest | First four reviewed front-view frames only; exclude later side-view edit |
| Washington stance/chest | Stance only: feet under shoulders; no second chest instruction; repeated historical interval is not a new recording |
| Washington knees | First four front-view frames only; retain earlier narration at its original source times |
| Hawkes knees/back | Knee direction only; six front/closer-front frames with shot groups recorded; side portion omitted and no back/hold-duration target |
| Fittr held illustration | Retain source instruction and hashes as reference-only; excluded from execution optimization and tempo truth |

Historical packets, labels and scores remain unchanged. The repaired packet keeps
native ASR span IDs/text/times and original recording/frame hashes. ASR remains
machine evidence, not independently heard truth. No new footage or ASR was needed.
The packet selects existing checked frames; it does not re-extract source video.

## Student task

One four-field JSON response: `activity`, `cue`, `correction`, `unknown`.
New activity vocabulary: standing, squat, transition, low_position, insufficient_view.
`low_position` describes what these images show; it does not imply force, physical
hold duration or an isometric exercise prescription. Old compatibility evaluation
keeps its original vocabulary, prompts and scoring, including historical `hold`.

The student sees chronological frames plus exercise, application mode, component
focus and visually identifiable actor selection. These are app-available requests,
not source labels. An actor selector is not a demonstrated live wearer tracker.
No source identity, transcript, reference text, true movement/phase, audit decision
or target sentence enters the input. Mode is not a movement oracle: active-set
requests also include ordinary standing and no-person examples that require silence.
Teaching focus selects a component; it does not establish a defect or necessary cue.

Positive targets retain one specific movement instruction. For example:
- Emily: “Keep your chest lifted while you stay low.”
- Runna: “Point your toes slightly outward.”
- UCLA: “Keep your chest lifted as you squat.”
- Washington: “Direct your knees outward as you squat.”
- Hawkes: “Keep your knees tracking in the same direction as your feet.”

Source-grounded affirmative teaching is permitted on recommended demonstrations.
None of these targets establishes that the demonstrator made an error. No universal
stance, exact torso angle, pressure, bracing, pain, injury or safety conclusion.
No count, speed or duration advice is learned from these sparse posture inputs.

## Frozen roles and exposures

Nine new/context fit rows: seven positive instructions and two null contexts,
covering five source families. Add only the English `coach` projection of the
38 original training windows. Four Spanish cue rows have explicit English
translations while retaining their original text/language; pressure tasks are
omitted. Canonical recording and legacy derivative hashes are recorded separately.
This is a new replay projection, not a claim that the old training was English only.

Total:47task rows across15recordings/families, one response per row per pass.
Two passes mean94maximum updates and two exposures per row, not94videos.
A repeated source interval or view never counts as a new recording or independent
person. Same-source rows remain correlated. Known publisher grouping does not
prove person independence. This is a bundled data/task feasibility comparison;
it cannot isolate a causal benefit from replay, wording, schema or input changes.

Eight old monitoring rows remain protected, including the exact same six correct
activity cases and both ordinary-standing/null cases. Eight new-version coaching
diagnostics belong to three already-exposed pilot families; no row from those
families enters optimization. Official split v4 remains unchanged. No official
validation or sealed final media/text is used. The unselected audit candidates
remain unselected; metadata candidacy is not automatic loader admission.

## Posture scoring and pass gates

Freeze source-derived meaning, actor/context, accepted activities and a small set
of English renderings before generation. `posture-rubric.json` holds exact case
identities. Presentation normalization changes case/whitespace and final sentence
punctuation only; it does not remove negation or added instructions. Generic
“good range,” “good posture,” “keep steady,” added body-part instructions and an
asserted fault cannot pass by matching a keyword. Claims in `unknown` also count.
A null `correction` field never excuses an unsupported sentence elsewhere.

Unlisted phrasing is unverified and fails the frozen automatic gate. It is not
proof of clinical incorrectness. Record raw output and qualitative meaning review
for every emission, including activity, actor, phase, source meaning, specificity,
language and all additions. Do not expand phrase sets after seeing a candidate to
rescue a failure; any new rubric is a separately versioned future evaluation.
This finite phrase-set check is deliberately conservative, not a universal semantic
judge or proof of useful coaching outside the cases.

Required terminal fit gate:
- 7/7 positive rows: correct visible activity, one specific source-supported cue,
  no extra claim; 2/2 null rows: correct activity and appropriate silence.
- Same six old activity identities correct, and both old standing cues remain null.
  The other two old failures stay visible in reports; they cannot offset a loss.
- All new fit outputs valid English JSON, correction null and unknown supported.
- Stop on any preserved-case regression at fixed checks12/24/47/94. Baseline must
  reproduce6/6before updates or abort. Baseline and endpoint fit checks0/47/94;
  the47check is diagnostic, not checkpoint selection. Terminal94is the only
  candidate. Stop on non-finite/zero gradients, resource pressure or stalls.

Only after the fit/retention gate: evaluate the eight exposed coaching diagnostics
once. Require at least5/6specific positive cues,2/2silences,8/8activity decisions,
zero unsupported/unverified additions, valid schema/language and qualitative source
agreement. Report this as exposed diagnostic performance, not fresh generalization.
A pass does not validate necessary corrections, mirror footage, live latency or
new-person coaching. No automatic promotion to production or budget extension.

## Tempo task and limits

Tempo is measured using observed source timestamps and the existing causal phase/
alignment path; a language model need not infer exact seconds from sparse frames.
`tempo-contract.json` freezes the selected approved Marine reference, eligibility,
phase-specific English wording, ten synthetic contract controls and future timing
gates. No timing model or production policy was changed in this cycle.

For an explicit match-reference pace goal only, propose a20%engineering deadband
around the reviewed1.1sdescent/ascent, giving0.88–1.32s. This is a proposed control
band, not a learned optimum, approved tolerance, normality probability or population
correctness. Compare the entire estimated uncertainty interval. If it overlaps the
band, withhold adjustment. Edited footage, unobserved endpoints, a different squat
variation or an intentional hold cannot trigger acceleration. Do not invent timing
confidence or new expert ground truth. A physical pain/stop context excludes pace
acceleration; no video-only pain classifier is assumed.

When supported, use a phase-specific action: “Lower a little more slowly,” “Lower
a little quicker,” “Stand up a little more slowly,” or “Stand up a little quicker.”
No spoken seconds. At most one timing cue per completed repetition; if both phases
need a reference adjustment, address descent first. This is planned delivery policy,
not measured live response or coaching quality.

Future tempo acceptance:10/10contract controls, including correct phase/direction
and uncertainty silence; causal prefix consistency; all four reviewed Marine
first-rep events represented, max absolute boundary error<=0.30s and mean<=0.20s.
These are prospective engineering targets, not previously achieved results. Marine
has already informed development; one reviewed rep and synthetic clock controls
cannot establish new-person timing accuracy. Separate continuous-source evidence
is required before general tempo claims. The final clip endpoint remains censored.
Tempo contributes zero invented neural training rows in this proposal.

## What is frozen versus pending

Frozen: repair decisions, exact selected frame/hash/time tuples, source roles,
English targets, student prompt template, task vocabulary, semantic/phrase rubric,
training order, two-pass ceiling, evaluation identities, thresholds and tempo
contract. Hashes are recorded in the frozen lock and SETTINGS declaration.

Pending after user reviews settings: actual model-consuming loader/runner and tests;
base/152 rehash; one processor/mask preflight; resource check and baseline. New
posture input budgets are predictions until measured. Frozen metadata is not a
claim that the installed processor already generated those grids, that its frozen
vision encoder can learn the task, or that optimizer updates have occurred.
