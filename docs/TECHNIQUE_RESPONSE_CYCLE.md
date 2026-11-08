# Technique response cycle: execution contract

User authorizes parallel execution for stance, hips and torso, consolidation,
testing and Gemini critique. Objective: performance-conditioned coaching across
initial mismatch, improvement, undercorrection, accepted match, recurrence,
stagnation and overcorrection, with off-task/context interruption handling.

## Shared worker contract (frozen before implementation)

Each component worker owns one new `mirrorcoach/<component>_response.py`, its
matching test file, and its own directory under
`benchmarks/training-runs/2026-11-09/technique-response-v1/`. Preserve all older
measurement policies, results, reference bank, video assets and staging index.
Root owns shared session/queue integration, review sampling and final audit.

Component adapters return a plain dictionary:
`component` (stance/hips/torso), `relation` (below/inside/above/unavailable),
`value`, `lower`, `upper`, `distance` (nonnegative distance outside the accepted
band; zero inside), `reference_id`, `evidence_id`, `correction` (specific string
or None), `affirmation` (specific string or None), `reason`, `source_ids`.
Distance and reference must remain comparable within a tracked component/context.
Invalid/unobservable inputs cannot become matches. A numeric departure does not
authorize a directional cue without a compatible selected reference and source
support. Explicitly record unsupported reverse-direction cases, not invented
measurements or universal posture rules. Optional additional evidence is allowed.

Current frozen acceptance questions:

1. Every supported component direction selects the right sourced action; stance
   includes both narrower and wider than a selected target. Accepted reference
   variation remains separate from an out-of-target observation.
2. Chronological history distinguishes moving toward the band, still outside,
   confirmed match, overshoot, unchanged/repeated evidence and later recurrence.
3. Do not repeat an instruction on every frame/rep; allow an actionable response
   interval, acknowledge supported progress, prefer corrections over other praise.
4. Cancel pending old-context advice on exit, person/view change, exercise stop or
   explicit off-task activity. Missing evidence is not a posture fault. Retained
   planted stance survives transient landmark loss but does not generate fresh
   praise. Reset before coaching a new person/session. No floor/walking claims
   from absence alone; label supplied activity context versus visual detection.
5. Preserve existing regressions and raw results. Require a real cached-measurement
   integration replay; synthetic response/edge-case controls are reported separately.
6. Gemini 3.8 Flash High reviews the consolidated behaviours and wording, and
   sampled visual evidence where useful. Reviewer suggestions are evidence-checked,
   not automatically admitted as new accepted posture measurements.
7. Compare 1/2/4 fps on a short existing fast-change segment. Use higher density
   near relevant changes when it resolves ambiguity; do not equate more samples
   with independent accuracy. Review sampling is not pose-inference sampling.

## Work bounds and stops

Use existing sources/cached landmarks first. Each worker thoroughly reviews one
existing relevant demonstration's transcript and available cached imagery, with
at most three corroborating source transcripts if needed. No new source downloads,
neural training or reference refit by default. Up to six consolidated Gemini calls
(text/visual combined) and at most two critique/revision rounds; preserve initial
and revised findings. New pose inference, if genuinely needed, must be separately
recorded and capped before its first call; not a hidden fallback.

Freeze substantive test labels before scoring; bugs may be fixed with the original
expectations retained. Stop promotion on a real unsupported cue or preservation
regression, isolate the cause and retain the result. Do not use a failed component
to conceal progress in the others. Do not extend into feet direction, tempo,
rep counting, spinal rounding or live hardware. This prepares a bounded live demo;
it cannot establish coverage of every arbitrary activity or camera view.

## Deliverable and review

Deliver implemented component adapters and session policy, source/case coverage
matrix (real vs synthetic vs unsupported), actual generated cue timelines,
regression results and the Gemini critique with acceptance/rejection rationale.
Render one compact embedded-audio demonstration only if it adds evidence beyond
the timeline/visual review; no video merely to mark completion. Finish with a
methodology reassessment: useful gain, remaining gap, wasted effort and what to
keep/change next. Commit only scoped artifacts via the existing clean publishing
checkout; leave the user's unrelated working tree/index intact.
