# Independent played-history audit

## Scope and initial result

Read-only audit of the current `technique_session.py` repair, its three frozen
history cases and the original session/audit/language checks. No shared code,
earlier cycle outputs, reference bank, pose model or thresholds changed.

The existing **38 checks passed**. The repair now stores actual delivered value,
accepted basis, direction and playback time rather than replacing speech history
when neighbour regions change. For progress across changed regions, both old and
current observations are measured on the current basis, and the current value
must also improve relative to the played basis. This correctly blocks improvement
attributed solely to an expanding band while preserving actual improvement.

## Independent targeted cases

Four additional controls in `tests/test_technique_history_audit.py`:

| Case | Actual |
| --- | --- |
| Constant value, changed disjoint regions | No “Better”; delivered time retained |
| Actual improvement with changed disjoint regions | Supported “Better” |
| Value in the gap, equally distant opposing regions | Not accepted; no invented direction |
| Constant value, reference flips above/below/above after two heard reminders | **Fails: reminder count resets to zero** |

Combined result after correcting the new controls' accidental equidistant starting
fixture: **1 failed, 41 passed**, existing pytest configuration warning only.
The first control draft used a tie for an intended uniquely supported initial
instruction; those two fixture errors were corrected, not counted as model bugs.
The separate genuine tie control remains unchanged and passes.

## Material remaining defect

Reproduction keeps the torso measurement at 50 degrees throughout:

1. Selected region 20–30 at 0 s: initial adjustment actually played.
2. Same region at 13 and 26 s: two reminders actually played, exhausting cap two.
3. At 39 s, selected region changes to 55–60: unsupported below-band direction,
   no speech, reminder count still two.
4. At 40 s, region returns to 20–30: relation changes back to above. The
   `old is None or changed` branch resets reminder count to zero and proposes a
   fresh `needs_adjustment` instruction, despite no physical change and the
   already exhausted reminder budget.

The changing-basis guard prevents false “overcorrected” wording but does not yet
preserve the reminder cap through reference-only relation changes. Root notified
with the frozen reproducible test. The intended repair must preserve actual
delivery/budget and avoid treating a reference-only reclassification as a new
unheard instruction opportunity. This is synthetic policy evidence, not a
claim about observed gym behaviour.

## Verification command

`.venv/bin/python -m pytest -q tests/test_technique_history_audit.py tests/test_technique_history.py tests/test_technique_session.py tests/test_technique_session_audit.py tests/test_technique_language.py`

No new model calls, fitting, training, media generation or source acquisition.

## Final independent repair verification

Root repaired reference-only relation changes using the pending basis-change
cause and the current versus last confirmed measurement, within each component's
existing change floor. Reference-only reclassification no longer enters a new
initial-instruction branch or resets the consumed reminder budget. A reference-
only inside classification also preserves that budget, including when its
affirmation is actually acknowledged before a later reference-only departure.
The delivered record remains intact across boundary updates; current/played
basis comparison still gates meaningful-progress wording.

Independent read-only inspection and rerun, including the unchanged four audit
controls and root's additional acknowledgement regression: **43 passed**, existing
pytest configuration warning only. The initially failing reminder-cap case now
passes without changing its expectation. Initial findings above remain historical;
this final result supersedes their unresolved status. No additional scope,
shared-module edits or earlier-cycle changes were introduced by this audit.
