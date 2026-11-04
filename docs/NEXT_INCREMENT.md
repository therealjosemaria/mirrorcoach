# Review the proposed hip-pattern pilot before any training

The [readiness cycle](../benchmarks/training-runs/2026-11-04/hip-pattern-readiness-v1/RESULTS.md)
is complete. Four existing recordings,ten frozen endpoint comparisons,two answer
mappings:3/10robust passes,8/20individual conditions. No training;20forward scores,
exact152weights unchanged. Only similar controls pass robustly. All unconstrained
top tokens were The,so forced-label failure is not general visual inability.
Input-only H+/H-patch/order verification passed.462tests+4subtests,two skips.

**Current gate:** user review of [proposed settings](../benchmarks/training-runs/2026-11-04/hip-pattern-readiness-v1/PROPOSED_SETTINGS.md)
and [two semantic controls](../benchmarks/training-runs/2026-11-04/hip-pattern-readiness-v1/PROPOSED_SEMANTIC_PREFLIGHT.json).
No new model call,optimizer,training,source acquisition or old proposal restart
is authorized by this document. The user asked to see settings before training.

Proposed future sequence,only if approved:

1. Run the two frozen native-English comparisons from unchanged152. If both
   already describe the relationship correctly,skip training this label interface.
2. Otherwise implement/test the isolated classifier runner and actual input/loss/
   source/isolation preflight. No source/target/mask mismatch or baseline regression.
3. If approved preflight passes,at most12updates/one pass:12fit prompt rows from
   Washington/Hawkes/FormFirst;Healthfx8diagnostic rows excluded. Checks4/8/12;
   preserve H=,W=,M= and original activity/standing identities. Stop on regression,
   nonfinite/resource guard,or0/2fit-direction gains at8;no extension/cherry-pick.

This tests one observation classifier,not English corrections or whole-squat
quality. All sources are already exposed;official roles and historical scores
remain intact. No official validation or sealed-final source is used. Positive
movement/return/similar and view-uncertainty labels are not bad-form labels.
The earlier36-update isolation proposal stays on hold;rejected weights stay rejected.
Context/delivery parent-v2 is complete;wider posture coaching remains open.
