# Exercise-context teaching: 9/9 policy cases pass

Jose authorized the revised task after clarifying that source-grounded teaching
is useful before/during or between sets of the same ongoing exercise,including
standing. Versioned parent-v2 and froze9cases before implementing/testing one
isolated eligibility adapter. No pose-model,phase/visibility rule or source change.

## Actual outputs

Every allowed case returns **“As you lower, move your hips back.”** Purpose:
source-grounded affirmative teaching,not an observed correction.

| Case/context | Cached observation retained | New teaching candidate | Result |
| --- | --- | --- | --- |
| C1 Healthfx,in-set squat | descent,hip-back/knee-bend evidence | Eligible | Pass |
| C2 Washington,in-set squat | phase/relationship unresolved,raw deltas retained | Eligible | Pass |
| C3 Washington,preparing | upright still,motion not established | Eligible | Pass |
| C4 Washington,between sets | same upright still | Eligible | Pass |
| C5 Healthfx,in-set squat | ascent | Eligible | Pass |
| C6 Washington,unknown context | upright still | No instruction | Pass |
| C7 Washington,known leg-extension context | unresolved pose estimate | No squat instruction | Pass |
| C8 Washington,ended squat exercise | upright still | No instruction | Pass |
| C9 Healthfx,known in-set squat with clipped view | unobservable,cannot-assess | General teaching eligible;no observed-form claim | Pass |

Six allowed opportunities and three inapplicable contexts are correct under this
new policy contract. C2 and C6 ran first,so both always-silent and always-cue
strategies would fail early. Candidate instructions are not speech events;there
is no new live delivery or repeated-utterance behavior claimed.

## Evidence and limits

Two existing exposed source recordings only:

- **Healthfx — Body Squat,a physiotherapy perspective — side-view prisoner squat,
  64.600–68.367s**,t_QsjDtqHN4.
- **Washington Park Chiropractic — How to Perform a Squat / Part3:The Air Squat —
  side view,37.245–39.665s**,MdUaeVJGyR0.

These source records support the teaching theme;the exact cue is the existing
English paraphrase. Cached ASR/qualification limits remain in the earlier source
review. The new task adds no transcript,video or independent teacher endorsement.

Six cached observation records derive from eight previously saved raw poses.
The nine contexts are explicit fixtures representing known workout selection or
session context,not inferred from video. Other-exercise/ended/unknown cases are
counterfactual policy controls using the same cached observations,not new filmed
exercise classes. C4's five planned sets/fourth-set index is a supplied fixture,
not a claim about source-video counts. Nine policy cases are not nine videos,
people or independent coaching outcomes.

The adapter copies visual observations without changing phase,relationship,
visibility or raw deltas. It never declares a defect or corrected/healthy form.
All6historical predictions replay exactly,including Healthfx4/4and Washington's
W1unresolved/no-cue failure and W3upright/no-cue pass. Washington W2remains unrun.
The old strict-phase score was not reinterpreted as a new pass. No posture/phase
accuracy improvement or generalization is measured by the new policy score.

## Execution and preservation

Source/contract/parent-v2 hashes froze before evaluation;code/test hashes froze
before execution. Cache-only preflight verified raw hashes and reproduced6/6old
predictions. No MediaPipe/neural runtime was loaded for this task. The runner uses
saved JSON and the unchanged projected-geometry code only. Original stance,
hip-back module,prior model/configuration,source roles and scores are protected.

22focused tests passed;full suite **453tests plus4subtests passed**,two optional
skips and the existing pytest configuration warning. Tests cover phase invariance,
unknown/other/ended context,strict known-context flags,more-than-three-set handling
and unchanged uncertain observations. These are engineering/policy checks,not
neural coaching accuracy. Zero new model calls,updates,downloads or paid compute.
SUMMARY.json records elapsed evaluation/review time;publication checks follow
within the original30-minute cap. No source media,weights or new private raw poses
are published and no new Pi backup is claimed.

## Progress and methodology decision

**Eligibility child PASS;parent-v2 OPEN.** The bounded gain is that a specific
source-grounded instruction is no longer withheld solely because a known squat
exercise is currently upright,ascending or has an unresolved phase. Unknown,
ended or another exercise still blocks it,and observational uncertainty remains.

Keep the separation between observation and instruction eligibility,exact saved
case preservation,and zero-inference reuse. Align timing criteria with the user's
actual coaching workflow instead of tuning the3-pixel threshold to rescue an old
score. No repeated model/phase probe or new training was necessary for this change.
Do not equate a small deterministic policy pass with better learned form analysis
or exponential methodological progress.

Next proposed increment:one complete causal context-to-coaching replay from
existing footage/evidence,with explicit selected-exercise context and one delivered
instruction rather than isolated supplied-context lookups. Keep phase timing
soft,report raw pose quality separately,and end squat advice when the exercise
changes/ends. Exact scope/caps need freezing first;no next run,new inference,
training,voice refinement,source acquisition or hardware integration automatically
follows this completed child.
