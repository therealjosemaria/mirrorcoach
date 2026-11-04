# Stance-width milestone complete: preserve and review before training

Current user objective:one squat-posture component at a time,with exactly two
coaching outcomes:specific affirmation or an evidence-backed adjustment. Stance
width was explicitly chosen to finish and learn from the existing working component.
Tempo,glasses,count and exercise recognition are outside this task.

[Stance-affirmation-v1 results](../benchmarks/training-runs/2026-11-04/stance-affirmation-v1/RESULTS.md):
**baseline2/4 to4/4 UCLA windows;2/2 Royal Navy cases.** Exact messages:

- "Move your feet a little farther apart."
- "Good. Keep your feet at that width."

Selected same-person-reference stance SETUP coaching only. One new pose detection,
27cached pose records reused,unchanged model/rules,no training/generative calls/
new videos.475tests+4subtests pass,two optional skips,existing warning. Review
artifacts are in ignored benchmarks/private/stance-affirmation-v1/. Both sources
are exposed;these six cases are not six independent people or fresh validation.

**Keep:** existing grounded measurement/target comparison,now connected to both
specific coaching outcomes. **Learn:** missing affirmation was a response-policy
gap;training the visual model was unnecessary for this useful increment.

No automatic next experiment or training. Before training,identify one measured
remaining capability gap,keep the completed stance behavior protected,and show
settings. Use source/family-separated data and grounded pose+reference+action
supervision rather than asking a free-form VLM to invent geometry. This exposed
regression panel must not be repurposed as fresh validation. Old12/36-update and
joint hip/knee proposals remain on hold. Choose the next bounded step with Jose.
