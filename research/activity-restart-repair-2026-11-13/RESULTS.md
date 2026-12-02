# Cached restart repair — 13 November 2026

**The bounded repair passes.** Tabata resumes at169seconds and retains exercise through its upright repetition top at170seconds. FITTR retains44/44 original checkpoints and65/65 complete-video gate checks. All original event windows, labels and prior results are preserved.

## One change

`RestartActivity` extends the existing single activity history. After that history observes an active bout and confirms a pause, the next observed lowered posture resumes activity immediately. Established activity then uses the existing brief-upright continuity. First starts still require the original1second confirmation; pauses still require2seconds upright. Unknown/other outputs remain visible and disarm restart eligibility. No second history layer, crop change, model prompt change, inference or training was used.

The policy consumes only the cached VideoChat3-4B posture answer and its native image timestamp. It has no source ID, expected answer, hand-coded event time or future frame. The isolated class is exercised by the new replay runner; the working posture-coaching route was not changed.

## Actual results

| Recording | Original checkpoints before → after | Full-video gate checks before → after |
|---|---:|---:|
| In Motion: Tabata Air Squat — ORIGINAL |39/44 →43/44|171/214 →176/214|
| FITTR — Bodyweight Squats, Proper Form & Technique — ORIGINAL |44/44 →44/44|65/65 →65/65|

| Moment | Cached posture | Old activity | Repaired activity |
|---|---|---|---|
| Tabata161s |upright|inactive|inactive|
| Tabata168.75s |upright|inactive|inactive|
| Tabata169s |lowered|inactive|active|
| Tabata170s |upright|inactive|active|
| Tabata171s |lowered|inactive|active|
| FITTR42s |upright|inactive|inactive|
| FITTR44s |lowered|inactive|active|

Tabata's original restart window168.5–170seconds now passes. Its remaining original checkpoint miss is168.75seconds, where the cached observer still says upright. FITTR restarts at44seconds instead of45seconds, within its unchanged44–46second window; its pause remains42seconds. No previously passing original checkpoint or full-video gate check became a miss.

All279cached observations from both full recordings were replayed. Every changed decision is retained in DECISIONS.md and REPLAY.json. Additional changes are Tabata129,130,131 and139seconds: earlier resumption plus the unchanged2second pause grace period. Those changes remain within the frozen full-video tolerances; they are not independent proof of correct person tracking. The improvement at139seconds carries prior-bout history from earlier footage. The targeted169/170/171second restart was also verified with a fresh history beginning131seconds, excluding the earlier two-person footage.

## Verification

-14unit tests passed: initial starts, pauses, repeated bouts, idle periods, unknowns, clock translation, strict timestamp ordering, future independence, immutable inputs and retained processing costs.
-The old history replay exactly reproduced the previous279decisions before comparison. Raw model answers, source times, input costs, expected labels and scorers are unchanged.
-All279temporal prefixes reproduced their corresponding complete-run outputs. Removing the lowered observation at169seconds prevented early activity at169/170seconds in a controlled diagnostic; no new model inference occurred.
-All2,635protected pre-existing files and Git index match their recorded hashes. Frozen contract, data and implementation hashes verify.
-Zero new model calls, pose calls, training, cloud requests, downloads, audio or video renders.

## Limits and methodology

This repairs the observed source-time restart failure. It does not make the complete Tabata recording pass: wrong-person crops remain in its earlier two-person sections. Setup versus break cannot be inferred from upright posture alone. These are exposed recordings, and complete-video gate annotations are assistant visual labels, not independent PT validation. FITTR includes an instructional pause rather than a natural gym water break.

The deliberate tradeoff is quicker re-entry after established exercise, so one erroneous lowered prediction after a pause can now open the gate. Neither observed recording gains a newly scored false opening, but this does not validate arbitrary movement or stale person identity.

The measured processing costs from the earlier run are unchanged. A replay of their queued arrivals scores28/44 on Tabata and43/44 on FITTR; no live-speed improvement is claimed. The restart repair does not remove the earlier processing stalls or queue backlog.

The efficient step was to isolate the history failure and repair it using existing evidence, preserving the FITTR control instead of repeating inference or changing the model prompt. Keep the candidate isolated until the remaining input-selection and scheduling gaps are evaluated independently. No additional experiment follows from this result.
