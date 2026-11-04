# Proposed12-update hip-pattern pilot — review before training

**No training authorized or executed.** Exact identities/order/settings are in
PROPOSED_SETTINGS.json. This differs from the old36-update isolation proposal;
that proposal remains on hold. Never resume rejected branches by step number.

The frozen task compares visible hip-to-foot position and knee bend in two images.
It does not label bad squats,choose a required correction or train spoken feedback.

## First decision: is training actually necessary?

The fixed-choice baseline is3/10robust comparisons and8/20prompt conditions.
Every unconstrained next token was “The,”not a label. This isolates unreliable
constrained comparison behavior,not a proven visual-encoder failure. After settings
review,first run the two frozen plain-English H+/H- controls in
PROPOSED_SEMANTIC_PREFLIGHT.json. If both describe the correct relationships,
**skip training**:do not optimize merely to teach letters. No extra calls ran now.
Otherwise proceed only if input/loss/data/isolation preflight also passes.

| Group | Previous actual run | Proposed | Reason |
| --- | --- | --- | --- |
|1.Model/ownership|Shared step152adapter changed activity and posture|Same2B4-bit base and exact152initial weights;independent posture candidate;activity updates **0**|Protect the working activity path;not a new shared-adapter retry. |
|2.Data/splits|47optimizer rows,15recordings/families|**12prompt rows =6comparisons across3fit families**;**8diagnostic rows =4comparisons from1exposed Healthfx family**|Small source-separated feasibility set;no validation/final source or new video. |
|3.Batch|Microbatch1,accumulation1|**1/1,effective batch1**|Reuse the small local memory budget. |
|4.Exposure|Ceiling94updates/2passes;actual47|**12updates maximum,1pass**,one exposure per row,seed**42**,fixed order|Bound effort;no extension or extra epochs. |
|5.Optimizer|Adam2e-5,resumed moments,bias correction false|Fresh Adam step**0**,LR**1e-5**,betas**0.9/0.999**,epsilon**1e-8**,bias correction **true**,no decay/warmup/scheduler|Explicit startup for the new objective;LR is a heuristic,not an optimum. |
|6.Clipping/resources|No clipping;6GiB MLX/256MiB cache/20%free guard|Global gradient L2 clip **1.0**;same **6GiB/256MiB/20%** guards;run ceiling **30min**|Conservative bounded pilot;MLX allocation is not total RSS. |
|7.LoRA|Rank8,scale2,dropout0,q/v layers24–27|Same **8modules/16tensors**,rank**8**,scale**2**,dropout**0**;base/vision frozen|Avoid a larger model or new trainable architecture in this pilot. |
|8.Objective/input|Mixed activity/cue-value supervision;4/6/8frames|Conditional **4-way CE** at one prompt position;two **384×192**images,**144visual tokens**,two answer mappings|Match the measured observation decision;no direct loss on prompts/placeholders or generic cue text. |
|9.Checks|Posture0/47/94;retention0/12/24/47/94|Reuse cached0;posture checks at **4/8/12**,20scored forwards each. Original8activity/standing cases at0/terminal through immutable152|Measure posture early and retain exact capabilities. ≤61score/loss forwards and18generation requests including semantic controls. |
|10.Stop/success|Stopped when old activity6/6fell5/6|Stop on regression of **H=,W=,M=**,old activity/standing,state mismatch,nonfinite/resource issue;at8stop if fit direction pairs **0/2**. Positive signal requires both H+/H-;promotion needs **6/6fit +4/4diagnostic**,both mappings|No aggregate swaps,cherry-pick or unmeasured posture gain. Partial learning can be recorded without promotion. |

All previous correct cases remain protected individually. The original activity
route is not replaced by the posture adapter;the latter is a classifier candidate,
not a validated activity or joined coaching model. Routing/isolation must be tested
before optimization and no production default changes follow a pilot pass.

Candidate identity is parent152 plus **branch-local updates0–12**,not a reused
“step164” or other rejected checkpoint. No new tensor/optimizer copy was made in
this readiness cycle. No checkpoint cleanup is authorized;the historical24-directory
inventory and lack of validated coaching rollback remain accurately recorded.

Washington/Mathew Hawkes/Form First are only proposed fit candidates from the
official training pool. Historical fit/diagnostic exposures remain visible;they
are never called fresh holdouts. Healthfx remains exposed local development and
is excluded from the proposed optimizer. This is a small interface-and-observation
learning experiment,not generalization or personal-trainer validation.
