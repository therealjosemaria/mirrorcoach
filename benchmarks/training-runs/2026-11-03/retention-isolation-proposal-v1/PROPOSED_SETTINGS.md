# Proposed isolated-posture experiment — review before any new run

Exact values, identities, order and limits are in PROPOSED_SETTINGS.json.
Nothing in this proposal has been trained or model-preflighted.

| Setting group | Previous shared-adapter run | Proposed | Why |
| --- | --- | --- | --- |
| 1. Model/parent | One step-152 adapter and resumed Adam changed for both tasks | Same exact Qwen3-VL 2B Instruct 4-bit base; immutable activity-152 state; independent posture copy initialized to 152 weights; fresh posture Adam step 0 | Protect activity function instead of relying on replay; do not resume rejected 199 |
| 2. Data/splits | 47 optimizer rows: 9 new/context + 38 replay, 15 families | 9 posture rows: 7 positive + 2 null, 5 recordings/families; 0 activity updates/replay optimizer rows | Focus learning on useful posture; old 38 remain historical training data; protected 8 and exposed 8 never trained |
| 3. Batch | Microbatch 1, accumulation 1 | Same 1/1, effective batch 1 | Reuse measured memory budget |
| 4. Exposure | Ceiling 94/2 passes; actual 47/1 pass | Ceiling **36 updates/4 passes**, exactly four exposures per row; seeds 42–45, no replacement per pass | More direct posture exposures with fewer total updates; heuristic feasibility budget |
| 5. Optimizer | Adam 2e-5, betas 0.9/0.999, epsilon 1e-8, bias correction false; moments at 152 | Same LR/betas/epsilon, **bias correction true**, 0 weight decay/warmup, no scheduler; **fresh moments/step 0** for posture only | Keep learned weights; fresh moments plus bias correction make startup explicit for the new objective |
| 6. Clipping/resources | No clipping; 6 GiB MLX, 256 MiB cache, 20% free guard | Same; sequential adapter execution, one base-copy target; measure swap/time and stop on pressure/stall | No second full model or new compute service; switching correctness and actual memory still need proof |
| 7. LoRA | Rank 8, alpha 16, actual scale 2, dropout 0; q/v layers 24–27 | Same 16 trainable posture tensors; separate 16 frozen activity tensors; base/vision frozen | Isolate state ownership without increasing rank/layers |
| 8. Objective/input | Equal mean activity/cue value CE; unknown/syntax weight 0 | **Mean full assistant-completion CE**, prompt/placeholders 0; unchanged four-field targets/prompts; same 4/6/8 distinct frames at 384x192, 144/216/288 visual tokens | Train the entire scored response; keep specific-source rubric unchanged; full loss alone is not a proven cure |
| 9. Checks | Posture 0/47/94; retention 0/12/24/47/94 | **Both at 0/6/12/24/36**; posture measured first, frozen-activity check second; temperature 0, max 110 tokens, max 93 generations | Obtain an early posture result before a possible stop; no oracle labels/routing or scoring substitutions |
| 10. Stop/pass/cost | Stopped at 47 when preservation 6/6→5/6 | Any frozen-path/state mismatch stops; **stop at 24 if 0/7 complete positive cues**; terminal 36 requires 7/7 positives + 2/2 nulls and preserved activity, then exposed gate ≥5/6 positives, 2/2 nulls, 8/8 activity and zero unsupported additions | Both useful posture and preserved function required; no checkpoint cherry-pick/extension; 0 paid compute, new sources, teacher/ASR/dependency requests |

Activity preservation belongs to the immutable activity route. The posture adapter's
raw activity/state errors still fail its own rubric and are not overwritten. New-view
recognition, branch disagreements, adapter-switch latency and integrated coaching
are separate measurements; frozen routing does not establish them automatically.

Historical step-199 scores and prior frozen criteria remain unchanged. Candidate
selection is terminal-only, and step 152 remains retained. No pipeline deployment,
new model inference, tensor copying or training is part of this proposal cycle.
