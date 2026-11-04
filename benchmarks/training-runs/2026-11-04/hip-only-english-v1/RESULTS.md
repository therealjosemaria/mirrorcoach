# Hip-only English comparison: 0/2 directional matches

Exactly two responses from unchanged step152; no retries, training, optimizer,
new images, source acquisition or paid compute. Both responses are English.

Source: **Healthfx — Body Squat, a physiotherapy perspective — side-view prisoner
squat**, source t_QsjDtqHN4. Image A:64.600s; B:65.666667s. These are the same
previously exposed diagnostic frames, not fresh validation or new training data.

One neutral question was frozen before inference and used unchanged both orders:

> How does the visible front-to-back position of the same person's hips relative to their feet differ in the second image? Answer briefly in English. If this cannot be determined, say so. Compare only what is visible; image order is not necessarily recording time. Do not give exercise-form, safety or injury judgments.

No choices, expected directions, source labels, timestamps or landmark estimates
were supplied to the model. Existing full frames letterboxed to384×192, two image
grids[1,12,24]. Temperature0;80generated-token ceiling per response.

## Actual response 1: A then B

> In the first image, the person is standing with their hips at the same level as their feet. In the second image, the person is in a squat, and their hips are lower than their feet.

**Fail.** The hips are visibly farther back relative to the feet in B. The answer
does not describe front/back and incorrectly places hips level with/below feet.
Both images show hips above feet. Lower hip height in B is visible, but that is
not the requested relationship.

## Actual response 2: B then A

> In the second image, the person is standing with their hips slightly further back from the feet compared to the first image. This is because the person is not in the squat position in the second image. The person is standing upright in the second image. The person is not in the squat position in the second image. The person is not in the squat position in the second image. The person is not

**Fail.** The hips are visibly farther forward relative to the feet in A, not
farther back. The more upright second pose is visible. Output repeats and ends
incomplete at the80-token cap; retained verbatim, not repaired or retried.

## Evidence, integrity and verification

Visible review was completed before generation. The person faces image-left;
backward is image-right. Cached prior landmark evidence corroborates B−A hip
position relative to ankle by+9.7824pixels. This is corroboration, not calibrated
anatomical truth, a required-correction label or an injury/safety conclusion.

Exactly2generation calls,42and80generated tokens. Model-run elapsed8.46s;
peak MLX allocation2,258,742,143bytes, not process RSS. Base/adapter/optimizer
file hashes and in-memory parameter fingerprint unchanged;zero trainable tensors,
zero updates. Original30-minute effort cap began04:46:28UTC. Runtime completed
inside it. Initial local filename lookup omitted hyphens and was corrected from
the frozen source contract before inference;zero calls were consumed by that lookup.

Three runner mechanism tests pass. Full suite:465tests plus4subtests passed,
2optional skips,existing unknown asyncio_default_fixture_loop_scope warning.
These establish engineering behavior,not neural coaching quality. FREEZE.json
protects prior readiness records,existing working code and parent milestone files.

## Keep / change / stop

Keep prior landmark,stance and known-exercise teaching/delivery results unchanged.
This check closes a small uncertainty:free-form English on this pair does not
rescue the directional observation. It produces bounded negative evidence,not
better posture coaching. Do not repeat prompt variants on this pair automatically.
Before further VLM adaptation,consider whether existing landmark observations can
deliver this useful source-grounded behavior with less effort. Proposal only.

The older two-component hip/knee semantic preflight remains unrun and unchanged;
this deliberately narrower question does not satisfy or score it. Proposed12and
36update training plans remain on hold. No training or next experiment follows.
