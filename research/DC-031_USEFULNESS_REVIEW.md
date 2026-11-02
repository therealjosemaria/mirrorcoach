# Three coaching-usefulness examples — high-level review only

Direction update: the later explicit positive-reference reaffirmation in AGENTS.md and REFERENCE_LEARNING.md supersedes this document's corrective-label-centric next-step gate as a learning prerequisite. Existing artifacts remain historical; positive-reference feasibility proceeds in DC032 without bad-form examples.

These are instruction paraphrases, not verified audio quotations, new biomechanical truth or already-implemented model improvements. Timing is the downloaded playback clock. The purpose is to review style/specificity without asking Jose to annotate timestamps.

## 1. Ordinary squat teaching: lower, then pause

Source: [Let me teach you how to squat —47.21s, trainer in red shorts alongside trainee in pink](https://www.instagram.com/iamnunzi/reel/DbbqBZzyE84/), instruction18.32–24.70s.

Paraphrase: **Lower slowly for this drill, then pause low.**

Visible evidence: both are partly lowered at17.32s, lower at21.51s and still low at25.20s. This supports an instructional lowering/pause demonstration, not measured descent/hold duration or a diagnosed fault. Appropriate app behavior: offer a short action when this drill is selected or a reviewed target supports it; otherwise remain quiet. Do not tell an already acceptable squat to slow down merely because a trainer narrated slowly.

Uncertainty: sparse frames do not establish continuous pause, knee-valgus fault, exact timing or causal correction. Raw transcript and speaker assignment are not human-audio-verified.

## 2. Intentional dumbbell pulses: partial movement is the goal

Source: [Dumbbell low-loaded squat lesson —34.63s, white-tank/red-cap coach beside trainee in blue](https://www.instagram.com/iamnunzi/reel/DYsLoK2sfNe/), instruction12.80–18.42s.

Paraphrase: **Keep these squat pulses low; rise partway and lower again.**

Visible evidence: trainee is low with dumbbell at11.80s, rises partway at15.61s and remains bent at18.92s while coach guides her. This is variation-specific teaching, not an incomplete-repetition fault. Appropriate app behavior: recognize the selected weighted-pulse drill and avoid demanding full standing on every pulse. If variation or visibility is unknown, abstain from that correction.

Uncertainty: camera moves and upper-body context is partly out of frame. Heel pressure, activation, suitable load and safe rep prescription cannot be inferred from these frames. Hands-on/staged demonstration is not proof of effective autonomous feedback.

## 3. Challenge hold: a requested target is not a measured result

Source: [Partner squat challenge —37.27s, black-shirt trainer and partner in pink](https://www.instagram.com/iamnunzi/reel/DfAkTgjPGXK/), instruction28.60–32.30s.

Paraphrase: **Hold this squat position for the requested drill.**

Visible evidence: both are low at30.45s and32.80s. This is a hold instruction, not proof of a30-second hold or50completed repetitions. Appropriate app behavior: if the user requests a timed hold, start a separate timer from the actual event and track completion with adequate ongoing evidence. Do not infer workout completion from narration.

Uncertainty: the edited clip is too short after the instruction to establish the narrated30-second hold. Sparse samples do not prove continuous contact or a full hold. Without live evidence, report unmeasured rather than completed.

Suggested single review question: **Are these short, context-specific actions the kind of useful coaching you want, or what should change in their tone/specificity?** No manual timestamp task is needed.

## Fixed challenge and useful work before review

`benchmarks/offline-results/DC-031/challenge-spec.json` freezes a three-case known-source diagnostic panel: accepted Workout20, non-squat Workout05 floor footage, and the known clipped-feet Workout16 reference. Exact files/hashes, retained CC BY4.0 attribution, prior-use roles and unknown person grouping are explicit. The third case is a training/reference visibility regression, never independent testing. Workout20 has already informed policy validation, so the panel cannot support fresh corrective accuracy.

The independent challenge is blocked by an uninspected rights-cleared recording reserved before outcomes, independently reviewed necessary/unnecessary-action labels, supported context/speed evidence, and a compatible permitted candidate. We have no positive necessary-correction ground truth in this panel. No dataset or split was invented.

A useful local next implementation is a small input/expected-behavior validation layer around the existing verified-evidence compiler/session runner: enforce exact source hashes, source roles, non-squat gating, unsupported-contact abstention and unknown-label denominators before comparing candidates. Existing `scripts/evaluate_coaching_batch.py` already checks source/trace/frame identity and reports corrective accuracy as unknown without labels. Extend/reuse those mechanics only under a bounded next cycle; tests establish delivery/contract reliability, not better perception or usefulness. No new architecture, model run or training was started here.
