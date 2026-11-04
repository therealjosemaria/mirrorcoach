# Parent v2 result: bounded offline teaching milestone passed

Status: **PASS — controlled, selected-exercise offline mode**.

The [acceptance contract](POSTURE_MILESTONE_V2.md) remains unchanged,including its
original OPEN header. This completion receipt records the later outcome rather
than editing the frozen contract or rescoring historical experiments.

Evidence: [context-coaching-replay-v1](../benchmarks/training-runs/2026-11-04/context-coaching-replay-v1/RESULTS.md).
One12-second Healthfx cached-frame replay carries explicit exercise selection
through preparation,execution,standing between sets,and exercise end/change.
The existing instruction “As you lower, move your hips back” is spoken once.

| Parent criterion | Evidence |
| --- | --- |
| Separate observation from eligibility | Raw cached observations preserved;6historical pose predictions exact. |
| Permit teaching within known squat exercise | Explicit selection establishes context;one delivery during preparation,without a phase gate. |
| Block unknown/other/ended contexts | Raw candidate eligibility false before selection and after end/change;repeat suppression cannot hide this. |
| Complete offline coaching event |18causal events,one delivery,one local speech render,muxed once into a reviewed video. |
| Protect prior behavior and report limits |9policy cases preserved;stance/pose/source/results hashes unchanged. Old Washington failure/unrun case preserved. |

The replay uses four existing source images held between timestamps and scripted
selection/set events. It is not continuous source video,automatic activity/set
recognition,real advice-induced improvement or live latency validation. One local
macOS speech-output operation was used;no pose/student/teacher model inference,
training,new acquisition or paid compute occurred.

The wider gym-personal-trainer objective remains open. This completion establishes
the controlled reference-teaching path,not general posture accuracy or adaptive
selection of corrections. The next substantive work should address posture
evidence and useful reference-relative guidance,without extending the timing/
delivery machinery by default. No next experiment is authorized by this receipt.
