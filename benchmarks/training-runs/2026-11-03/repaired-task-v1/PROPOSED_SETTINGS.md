# Proposed training settings — presented before any model run

Read `PROPOSED_SETTINGS.json` for exact hashes, row IDs, order and safeguards.
This report is a proposal. No model/processor call, update or new teacher request
ran while preparing it. After user review, implement/test the new packet runner,
then perform a single processor/mask preflight. Stop if it disagrees with the freeze;
do not silently modify the frame budget, targets or criteria.

| Setting group | Previous field-balanced pilot | Proposed repaired-task fit test | Reason/status |
| --- | --- | --- | --- |
| 1. Parent/model | Qwen3-VL2BInstruct4bit, step152 adapters and Adam | Same exact base revision and152hashes; resume weights and moments | Existing narrow incumbent; no rejected branch or new model |
| 2. Data | 6fit sections,4families; no replay optimization | 9new/context rows (7positive,2null)+38English coach replay=47rows;15recordings/families;8old protected+8exposed coaching diagnostics excluded | Repair explicit teaching and retain prior capabilities; no claim replay alone fixes forgetting;0tempo neural rows |
| 3. Batch | Microbatch1,accumulation1 | Same:1/1,effective batch1 | No extra memory pressure or batch confound |
| 4. Exposure | Ceiling48updates/8passes; stopped at12,two exposures/row | Ceiling94updates/2passes; each of47rows exactly twice; seeds42,43 | Same two new-row exposures as stopped pilot; bounded fit test, not an optimum epoch claim |
| 5. Optimizer | Adam2e-5,betas0.9/0.999,epsilon1e-8,bias correction false | Identical numerical settings,0weight decay,0warmup,no schedule | No automatic LR sweep; verify restored effective config |
| 6. Clipping/resources | No clipping;6GiBMLX limit,256MiBcache,20%free guard | Same; log gradient norms/swap; stop on non-finite/zero gradients, pressure or stalls | MLX allocation limit is not hard process-RSS protection |
| 7. LoRA | Rank8,alpha16(actual scale2),dropout0;q/v,layers24–27 | Same16adapter tensors; base and vision frozen;4bitbase | Test corrected task before changing model capacity |
| 8. Objective/input | 0.5mean activity-value CE+0.5mean cue-value CE;4instants duplicated,288visual tokens | Same loss,0prompt/other-token weight; one sequence of4/6/8distinct posture instants at384x192; predicted144/216/288tokens | Explicit single-component request; low_position replaces physical hold inference in new task. Original replay input budget remains separately preserved; actual grids/masks not yet measured |
| 9. Evaluation | Fit/retention at0/6/12/24/48; six old correct cases | Fit0/47/94; retention0/12/24/47/94;7/7positive,2/2null,same6/6old plus2old standing silences; afterward>=5/6positive+2/2null,8/8activity on exposed coaching diagnostics | Raw source/semantic audit required; no generic cue, hidden claim or swapped regression accepted. Generation temperature0,max110tokens,max75posture generations |
| 10. Stop/acceptance/cost | Rejected at12after6/6→3/6retention | Terminal candidate only; immediate fixed-check regression stop; no extension;0paid compute,0teacher/download/upload requests | A pass is fit/retention progress only. No live release or general coaching/tempo validation; step152 stays retained |

Tempo separately: approved Marine first rep1.1sdown/1.1sup; proposed20%reference-
matching deadband, not universal correct speed. Freeze10phase/action/uncertainty
contract cases. Before any broader tempo milestone require all4reference events,
max boundary error0.30s,mean0.20s,causal emission and censored endpoints. No new
human timestamps or fabricated slow/fast video labels. No tempo inference ran here.

Changing data semantics and input representation together makes this a repaired
package feasibility test, not a single-factor causal comparison. More complete
replay experiments failed earlier; the hypothesis is explicit, supported and
preserved behavior under the repaired contract, not guaranteed success from scale.
