# Four-recording training readiness: baseline measured, settings proposed

**No training ran.** Task/data are frozen and an existing-weight baseline has been
measured. The proposed small pilot awaits settings review and conditional semantic,
input/loss and isolation preflight. Training is not yet proven necessary.

## Frozen question and data

Compare visible hip position relative to the feet together with knee bending in
two images. Four endpoint observations: hips farther back/knees more bent; hips
farther forward/knees straighter; similar pose; or comparison unsupported by view.
These are observations, not good/bad squat labels, clinical targets, movement
phase or a claim that a correction is needed. Cue delivery/timing is not evaluated.

Reviewed exactly four existing recordings:

| Recording | Reviewed evidence | Proposed role |
| --- | --- | --- |
| Healthfx — Body Squat, a physiotherapy perspective | Side-view 64.600/65.667s, identical-image and existing clipped-view controls | Exposed pilot development; excluded from optimizer |
| Washington Park Chiropractic — How to Perform a Squat / Part 3: The Air Squat | Side-view 37.245/39.665s and comparison controls | Candidate fit, pending settings review |
| Mathew Hawkes — existing knees/back demonstration | Similar low side-view poses at 58.080/59.160s; front-to-side view-change control | Candidate fit, pending settings review |
| Form First — existing squat demonstration | Frontal 30.709/32.000s; outside the narrow longitudinal hip comparison view | Candidate fit, pending settings review |

Eleven exact checked source frames, ten comparisons and two option mappings per
comparison. Reverse/identical pairs are controlled image comparisons, not newly
filmed repetitions or reverse-time exercise. Similar means no clear change within
visible precision. A frontal/view-change/clipped example is uncertainty under this
declared scope, not faulty exercise or universal impossibility of 3D inference.

All official source roles remain training_pool. Proposed optimizer data would be
six comparisons/twelve prompt rows across three publisher families. Development
would be four comparisons/eight conditions from the exposed Healthfx family.
Washington has historical fit and recent diagnostic exposure; it is not a fresh
holdout. Form First/Hawkes exposure metadata is retained. No official validation
or sealed-final source was inspected. Publisher grouping is not population or
person-independence proof. No actual source-role reassignment or training occurred.

## Actual unchanged-step-152 baseline

The previous knee-pair generation echoed its answer choices. This distinct frozen
probe scores the next-token A/B/C/D logits directly, with two semantic-to-letter
mappings to expose label-position effects. It generates no free-form answer.
Conditional probabilities are restricted to four labels, not calibrated confidence.

| Case | Expected | Mapping 1 | Mapping 2 | Both correct? |
| --- | --- | --- | --- | --- |
| H+ | back/bend | back/bend | similar | No |
| H− | forward/straighten | back/bend | similar | No |
| H= | similar | similar | similar | Yes |
| H? clipped | unclear | back/bend | similar | No |
| W+ | back/bend | back/bend | similar | No |
| W− | forward/straighten | similar | similar | No |
| W= | similar | similar | similar | Yes |
| M= held | similar | similar | similar | Yes |
| M? view change | unclear | similar | similar | No |
| F? frontal | unclear | back/bend | similar | No |

**3/10 robust comparisons; 8/20 individual conditions.** Exposed development is
1/4 robust; candidate-fit is 2/6. The three robust passes are all similar controls,
the same robust total an always-similar strategy would obtain. Mapping 2 selected
similar on every case. All twenty unconstrained top next tokens were “The,” not
letters. Five cases change predicted semantics with the option mapping.

This establishes an unreliable constrained comparison interface, not a general
visual-perception failure, free-form coaching accuracy or a guarantee that training
will help. Do not interpret a letter logit as a generated descriptive response.
The next two plain-English controls are proposed only and have not run. If native
English comparisons already work, skip training this label interface.

## Input, integrity and compute verification

Exact 4-bit Qwen3-VL 2B base and step-152 adapter/optimizer file hashes verified
before/after; in-memory parameters also unchanged. Model frozen/eval with zero
trainable tensors; no optimizer instantiated, backward pass, checkpoint copy or
weight update. Exactly twenty forward calls, zero generated tokens/teacher calls.

Full frames letterboxed to 384×192 without cropping; each pair had two grids
[1,12,24], totaling 144 merged visual tokens. Source and input-pixel hashes,
prompt/input-ID hashes, raw four-label logits and unconstrained top token are
recorded. Representative actual canvases were visually reviewed. A processor-only
check inverted H+/H− patch tensors and verified source order and normalized pixels
exactly; prompt/ID hashes match the recorded baseline. It made no model calls.
Initial direct AutoProcessor loading required absent PyTorch; the same installed
MLX NumPy processor patch used by the successful baseline resolved that auxiliary
check. No dependency/model/processor package was changed.

Model run 22.97s; peak MLX allocation 2,509,910,460 bytes (about 2.51GB, not RSS).
Whole-cycle preparation/review is additional effort. No paid compute, new sources,
ASR, voice generation, production default or access/security change. Private
images/input canvases stay ignored. No weights, optimizer tensors or media in Git.
Four new mechanism tests pass; full suite **462 tests plus four subtests passed**,
two optional skips and the existing pytest configuration warning. These do not
establish visual/coaching accuracy. Existing posture/stance/context results stay
preserved, including the failed Washington task and rejected training branches.

## Proposed decision and methodology review

Read PROPOSED_SETTINGS.md/JSON, PROPOSED_TRAIN_ORDER.json and
PROPOSED_SEMANTIC_PREFLIGHT.json. Proposed ceiling: twelve isolated posture-adapter
updates, one pass, checks at 4/8/12; original activity stays on immutable152. Two
plain-English controls precede any optimizer work and may make training unnecessary.
Input/loss/route preflight must pass after review. No runner for weight updates was
implemented or executed in this cycle; the old 36-update proposal is not revived.

The pilot targets one endpoint-observation classifier, not English corrections,
tempo/counts or a gym-personal-trainer release. Fresh corrected Adam, half prior
learning rate and clipping are declared heuristics, not optimized settings. Protect
H=, W=, M= individually and the original activity/standing cases. Both Healthfx
directional comparisons must improve for a positive learning signal; full terminal
fit/development pass is required for experimental promotion. Tiny exposed-source
results cannot rule out memorization or establish mirror/general performance.

Keep source-first admission, image-order/option-order controls, input integrity and
the finite forward budget. The important methodological limit is that forced-label
ranking still contains answer-interface priors; do not train blindly on that
failure. This cycle produces task/data/baseline evidence and reviewable settings,
not improved posture-model capability. No extra model calls, training, acquisition
or scope expansion automatically follows. Await the user's settings review.
