# Stance continuity: bounded supplied-evidence replay PASS

An isolated StanceContinuity state policy implements the Evidence Continuity
Principle for squat foot placement. It consumes separately established assessment,
repositioning and context-reset events; ordinary raw-ratio changes cannot replace
confirmed placement. It does not detect those events automatically.

Independent review of original source pixels preceded candidate-output inspection.
Healthfx initial narrower setup remains supported. Feet visibly widen during
50–52s; the first sampled changed placement is50.2. Three frozen numeric matching
samples54.0/54.2/54.4, together with stable visible shoe placement, retain the
original affirmation at54.4. Actual generated events:

| Source time | Feedback |
| --- | --- |
|49.0s|Move your feet a little farther apart.|
|54.4s|Good. Keep your feet at that width.|

Three disputed raw flags53.4/.6/.8 occur during reacquisition before confirmation;
they do not produce new cues. Four later flags58.4/.6/.8/59.2 retain the confirmed
matching stance without fresh correction. The eighth point62.8 is a real shoe
pivot/turn: the current stance assessment resets, rather than concealing the
change as jitter. No front stance cue follows through the turn.

Fifteen unit controls and two real-source replay tests pass. Controls cover missing
evidence, unchanged state, genuine confirmed narrowing after a match, new context,
duplicate suppression and invalid-input atomicity. Actual new narrowing after
confirmation and real occlusion are not present in this source; those remain
synthetic controls. All545main tests+4subtests pass,two optional skips,one existing
configuration warning. All537protected files and the staging index are unchanged.
Zero new pose calls,training,model changes,new sources or paid compute.

## What improved, what did not

Retained stance state is now explicit and separate from raw geometry and new
speech. Genuine observed repositioning invalidates it. This is a state-policy
gain using supplied evidence, not automatic foot-motion perception or a new
posture-accuracy score. V2's speech queue already avoided the disputed late
widening messages; no reduction in delivered false speech was demonstrated.
The original raw flags and per-frame match rates remain unchanged.

Keep this isolated implementation and the independent evidence. The four-component
general personal-trainer objective remains open. Proceed to the authorized20-source
reference/development cycle only after its criteria are frozen; do not turn a
policy replay pass into an automatic live-coach validation or training approval.
