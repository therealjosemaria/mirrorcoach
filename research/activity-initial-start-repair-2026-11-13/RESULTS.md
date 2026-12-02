# Cached initial-start repair — 13 November 2026

**Initial-start repair passes:** Tabata now confirms its first exercise bout at63seconds instead of78seconds. Full-video gate checks improve198/214to213/214. FITTR retains44/44original checkpoints,65/65full-video checks and every previous replay row. Woman tracking, tight-person focus and the169second restart remain unchanged.

## One change

The cached VideoChat3-4B observer alternates B/lowered and A/upright during real repetitions. The prior initial-start rule required a continuous second lowered, so upright repetition tops repeatedly cancelled the evidence.

`InitialStartActivity` now allows initial confirmation from two lowered observations at least1second and no more than3seconds apart, permitting an intervening upright top. A single lowered observation does not confirm a start from an established inactive state. Expired evidence and unknown/other observations clear the pending initial evidence. The existing first-observation admission behavior is preserved.

After activity is first established, the class delegates to the unchanged RestartActivity: the2second upright pause and immediate observed-lowered restart after a confirmed bout remain exactly as before. No second filter or source-specific timing rule was added. The1–3second window is a heuristic history bound for this exposed development task, not a learned exercise-tempo standard.

## Actual decisions

| Source/time | Cached posture | Previous state | Repaired state |
|---|---|---|---|
| Tabata61s |lowered|inactive|inactive|
| Tabata62s |upright|inactive|inactive|
| Tabata63s |lowered|inactive|active|
| Tabata64s |upright|inactive|active|
| Tabata65s |lowered|inactive|active|
| Tabata86s |upright|inactive|inactive|
| FITTR28s |lowered|inactive|inactive|
| FITTR29s |lowered|active|active|
| Tabata169s |lowered|active|active|
| Tabata170s |upright|active|active|

| Recording/check | Before | After |
|---|---:|---:|
| Tabata first-bout confirmation |78s|63s|
| Tabata complete-video gate checks |198/214|213/214|
| Tabata original checkpoints |43/44|43/44|
| FITTR original checkpoints |44/44|44/44|
| FITTR complete-video gate checks |65/65|65/65|

Only15activity decisions change: Tabata63through77seconds, all inactive→active and all supported by the frozen full-video expectations. No previously passing checkpoint or full-video check becomes a miss. The first lower observation at61seconds alone does not open the gate; the second at63seconds confirms it causally. Removing the61second lowered observation in a controlled cached-answer substitution delays confirmation until65seconds, demonstrating dependence on actual past evidence.

## Preservation and verification

- All279cached raw VideoChat3-4B observations are unchanged. No new model calls, training, pose calls, person detections, cloud calls, downloads, audio or video.
- Every FITTR replay row is exactly retained. Every Tabata replay row from78seconds onward is exactly retained, including pauses and restarts. Native source times and cached processing/availability times are unchanged.
- Person-selection code, target selections, tight focus, restart code, prompt/model data and original scoring criteria retain their frozen hashes. The old baseline replay reproduces exactly before comparison.
-17unit tests passed, covering upright tops, single/expired/unknown evidence, elapsed-time bounds, repeated sampling, original admission, unchanged pause/restart behavior, clock translation, timestamp order, immutability, retained timing and future independence. An initial discovery-name collision with historical test_replay.py was repaired with a unique filename and explicit file import; policy and replay code hashes did not change.
-All279temporal prefixes reproduce their corresponding complete-run results.2,698protected pre-existing files and Git index are unchanged. Contract, policy, inputs and final test-code hashes verify.

## Limits and cycle review

One original Tabata miss remains at168.75seconds, where the cached posture observer still reports upright. No criterion was relaxed to remove that miss. This repair does not change the model's perception, identity selection, inference speed or queue scheduler. Full-video labels are assistant-reviewed gate expectations on two exposed recordings; the213/214score is not population accuracy, independent PT validation or measured live performance. Two repeated erroneous lowered observations could still incorrectly start activity; the controlled no-start tests do not establish recognition of arbitrary non-squat movements.

This increment addressed the exact cause with cached evidence: repeated lowered observations should not require the trainee to remain at the bottom. One rule changed, retention stayed fixed, and no additional inference or data acquisition was necessary. The working coaching route and all previous artifacts remain intact; the new candidate is isolated in this directory. The residual168.75second perception/context disagreement is separate from this completed initial-start task.

SCORE.json contains the actual criteria and outcomes; REPLAY.json and DECISIONS.md contain all279before/after decisions; AUDIT.json records preservation and causality. CONTRACT.json froze the task and pass criteria before execution.
