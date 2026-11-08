# Goal alignment review — 9 November 2026

## Goal and verdict

The immediate product is an English-speaking squat personal trainer: teach a
user-selected squat, observe the trainee, affirm a familiar accepted component
pattern or give a clear sourced adjustment, then respond naturally to what the
trainee actually does. Current components are stance width, hip-back initiation
and torso inclination. Foot direction, spinal rounding, tempo, counts, other
exercises and glasses integration remain deferred for this task.

We made real implementation progress, but most new response trajectories remain
controlled tests. A larger dictionary and hundreds of unit tests do not establish
continuous real-video coaching accuracy. Do not mark the new layer live-ready.

## What we have, and where the boundary is

| Layer | Verified current evidence | Not yet established |
| --- | --- | --- |
|Body measurements|Pretrained MediaPipe Pose Full landmarks; own geometry; cached-source preservation|Accuracy across arbitrary gym/mirror views|
|Stance|Selected compatible target with preserved±10% comparator; narrow setup correction and later affirmation|Population bell curve or real overwide-response accuracy|
|Hips|Backward projected movement while knees bend in admitted lowering windows; locked-leg positives|Learned excessive-back threshold or reverse correction|
|Torso|Reference Posture Model, nearest neighbours from3families, existing bank6950ba79;21 retained positives preserved|General corrective accuracy or universal inclination target|
|Language|Original18 plus16 additional unique phrases; source-practice paraphrases, Gemini3.8FlashHigh critique|34 independent faults, direct trainer quotations, or clinical outcome validation|
|Response history|Simulated improvement/recurrence/overshoot/reminders, now independently audited|Observed closed-loop trainee response across these states|
|Speech|Kokoro-82M Michael, eight privately synthesized phrases; Groq Whisper47/47 words; measured durations|Concurrent pose+speech performance on target device or human approval of every variant|
|Consolidation|One chronological Healthfx session/queue; all3components; old four cues preserved|All-frame evaluation, complete lesson+new history layer in one normal entry point, live product integration|
|Context/outliers|Explicit pause/missing/off-task/context-event handling|Automatic walking/floor/exit recognition|

Only the torso Reference Posture Model is fitted from reference feature examples.
Stance is a selected-target comparator; hips use a directional measurement rule.
The source material does not form one validated Gaussian distribution. Source
speech grounds coaching practices; Gemini reviews language/evidence, not truth.

## Review findings and concrete repair

1. `TechniqueSession` is connected in benchmark replays/tests, not the normal
   server/iOS path. Existing teaching functions still use the original dictionary.
   Availability of a component must not be described as product-wide activation.
2. The delivered replay uses selected admitted observations and supplied context.
   It is causal in those inputs, but not evidence that it independently selects
   every useful observation from a whole video.
3. A real review defect was found: changing a reference region erased acknowledged
   delivery history. Controlled physical improvement then remained `unchanged`,
   and an instruction already played was later called `unheard_adjustment_retry`.
4. The bounded repair preserves the fact/time/value/reference of played advice.
   Progress requires improvement when both measurements use the same current basis
   AND toward the played target. Reference-only changes cannot claim improvement,
   reset reminder budgets or restart initial instructions. Pending stale text still
   cancels, and unsupported reverse directions remain unsupported.
5. Independent audit found an additional budget-reset route through reference-only
   relation changes; repaired with the original frozen expectations retained.
   See `reviews/2026-11-09-goal-alignment/` for before-diagnosis, audit and tests.
6. The existing same-recording Healthfx result reproduces exactly after repair:
   source50.0/54.2/65.0/67.6s, same four messages. Historical output was not rewritten.
7. `NEXT_INCREMENT.md` accumulated historical latest/proposed entries. A current
   review pointer now precedes them so an old experiment is not resumed by mistake.

Final validation:724tests plus24subtests pass, two existing skips and the existing
pytest configuration warning. Independent history audit:43focused checks pass.

No new pose calls, model fitting, speech generation, downloads or training were
needed for this review/repair. No wording changed, so another Gemini language
call or another video would not validate this state-history fix.

## Revised next priority: one continuous offline slice

The previous suggestion, an isolated real overwide example, remains a useful
coverage gap. It is not the most direct next product milestone. Prioritize one
complete cached-input slice through the connected coach before collecting more
phrases, training, automatic activity recognition or another exercise.

The existing Healthfx cache contains116 observations:112dense samples plus4anchors,
source49.0–72.0s,73front and43side. Raw cached pose evidence also exists. This avoids
new acquisition/inference merely to test integration.

Proposed bounded task:

- One known squat demonstrator/source, existing view transitions explicit. Process
  every cached observation in source order, including missing/out-of-profile data.
  Keep user-selected exercise and supplied person/view context; do not pretend to
  solve arbitrary walking/floor recognition before a controlled demonstration.
- Recompute component inputs from cached landmarks/features. Do not feed old
  `match`, `outcome`, `message` fields, desired cue times or previous coaching outputs
  into the new decisions. Inventory any manual admission/context fields explicitly.
- Keep the current reference bank, accepted source guidance and measurement rules.
  Freeze evaluation opportunities and preservation checks before scoring outputs.
  Log why each component does or does not produce feedback; do not silently remove
  hard frames, change references or treat missing evidence as good posture.
- Integrate the already accepted concise teaching opening once, the component
  assessments, response history, queue and measured/cached Michael audio.
  One documented driver should own this vertical slice; avoid another parallel
  collection of unconnected prototypes.
- Success: all116records accounted for; known supported stance adjustment/match
  and hip/torso positives retained; no new unsupported cue, reference-only praise
  for trainee compliance, stale feedback, overlapping speech or per-frame chatter.
  Any new real miscue is isolated by measurement/reference/history/delivery cause.
- Deliver one exercise-trimmed MP4 with embedded Michael audio and measurements
  only when the complete-input run passes and adds evidence beyond the old sparse
  replay. Then request Gemini frame+actual-transcript review, assess its findings
  against evidence and preserve the first result. No separate audio upload.

This is a prospective next task, not a claim that the full-input run is executed.
It needs no neural training by default. A landmark failure, source-view mismatch,
missing target bound or integration omission is not itself a training justification.

## Methodology changes to keep

Start with the desired end-to-end output and input inventory, then assign workers.
Separate real observations, controlled trajectory tests, model critique and product
activation. Keep actual playback history distinct from changing measurement targets.
Use focused adversarial tests to expose failure mechanisms, then preserve real
results. A reviewed, useful incremental gain beats a larger unverified claim.
