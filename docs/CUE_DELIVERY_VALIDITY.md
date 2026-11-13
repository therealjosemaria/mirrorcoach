# Validity of queued coaching observations

An observation's measurement conditions and its useful speaking window are
different. A supported observation made during lowering can remain useful after
that phase ends, within the same ongoing squat exercise. Ending a phase alone is
not evidence that the observed practice was wrong.

The opt-in repair in `mirrorcoach/recent_coaching_observation.py` applies this to
**already-confirmed pending hip affirmations only**. It can preserve the original
evidence for at most six seconds while a previous cue and quiet gap finish. It
does not create another event or renew the original timestamp. Replayed evidence
keeps its identity and cannot count as another confirming sample.

Delivery still requires fresh observable hip/leg landmarks, the same person,
exercise, view and selected hip reference, and an active activity decision. A
pause, unknown activity, missing/stale current pose, changed context/reference,
contradictory current hip measurement, or expiration cancels pending praise.
Only neutral phase-unavailability may bridge; unexplained missing evidence may
not. Retention never implies that the unmeasured current phase is correct.

The six-second setting allows one brief existing utterance plus the two-second
quiet gap. It is a bounded delivery setting, not an anatomical accuracy claim.
Other components and corrective cues retain their one-second evidence rule in
the Washington integration. There is no automatic extension to all coaching.

The original policy and historical videos remain unchanged. This repair is an
explicit integration option, not a deployed live-camera route. The observed
result and negative controls are recorded in
`research/hip-cue-delivery-repair-2026-11-13/`.
