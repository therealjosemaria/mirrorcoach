# Independent session-policy QA

Reviewed `mirrorcoach/technique_session.py` and its tests against the frozen
`docs/TECHNIQUE_RESPONSE_CYCLE.md`. This audit owns no implementation changes.
All inputs are controlled component assessments, not real human behaviour labels.

## Initial audit result

Command: `.venv/bin/python -m pytest -q tests/test_technique_session_audit.py tests/test_technique_session.py`

Initial result: **5 failed, 18 passed**, with the existing pytest configuration
warning. Expectations were written before execution and remain unchanged.

### A. Cancelled offers can be resurrected

The session reports `invalidate_all` or `invalidate_components`, but its
`offered` registry retains the cancelled event. `acknowledge` checks only current
activity/relation/reference and consequently can later accept a previously
invalidated instruction when conditions return to the same relation.

Four reproducible failures:

1. Narrow-stance offer at 0.2 s; paused at 1 s; active again at 2 s. Old offer
   is accepted at 2 s despite cancellation.
2. Same sequence with supplied missing activity instead of pause.
3. Narrow-stance offer; unavailable stance assessment at 1 s; reacquire at 2 s.
   Old offer is accepted after the missing component invalidated it.
4. Narrow-stance offer; inside confirmation; narrow confirmation again. The
   original pre-change instruction is accepted instead of remaining revoked.

These are not claims that the queue itself necessarily plays the stale event:
its explicit invalidation route works in existing tests. The bug is that the
session can falsely acknowledge a cancelled event, corrupting delivered-advice
history. An integration must not rely on a second subsystem never making that
call. Revoke session offers on invalidation/supersession and keep the tests.

### B. Older playback can overwrite newer delivered history

With one-sample confirmation, offer an instruction at 0 s and a retry at 5 s.
Acknowledge the retry with playback start 5 s, then acknowledge the older offer
with playback start 1 s. Both return true; the second call moves delivered
history backwards to 1 s. This can release a reminder/progress window before the
actual latest instruction has had time to take effect. Reject obsolete offers
and require nondecreasing actual playback acknowledgement chronology.

## Positive checks

- A cue offered at 0 s but actually played at 3 s does not license progress
  commentary at 5 s; it does at 8 s under the configured response interval.
- Established inside stance survives an unavailable sample without fresh praise.
  Reacquiring the same accepted stance does not repeat the affirmation.
- Existing tests cover both supported adjustment directions, undercorrection,
  overshoot, recurrence, bounded reminders after playback/new attempt, correction
  priority, queue age, person/context resets, duplicate evidence and no overlap.

## Boundary

Activity/person/view/placement admission remains caller-supplied. These tests
validate session mechanics, not automatic walking/floor detection or real
corrective accuracy. Five initial failures must be repaired before claiming the
new session policy passes the frozen stale-context contract. Root owns repair
and consolidation. No pose calls, fitting, training or videos were performed.

## First repair verification and moving-reference follow-up

Root added explicit offer revocation on activity/component/relation invalidation
and supersession, plus nondecreasing acknowledged playback start times. Independent
rerun of the original unchanged audit and root tests: **24 passed**. All five
original failures are repaired; retained-match and delayed-playback controls pass.

Inspection then identified one remaining causal-state issue in the new
moving-reference guard. With the default two-sample confirmation, a changed band
clears delivered history only on its first sample. At the second confirming sample
the temporary `changed_basis` flag is false again, while the old confirmed relation
remains. A constant measured value can therefore be labelled `overcorrected` or
`corrected` solely because its acceptance region moved. Two targeted frozen tests
reproduce this: **2 failed, 24 passed**. Spoken text remains generic because delivered
history was cleared; this follow-up concerns false causal response-state attribution.
Root notified to carry reference-update cause through confirmation without
repeating an already established inside affirmation.

## Final independent verification

The second repair retains `basis_changed_pending` until confirmed assessment and
clears it after that confirmation. This prevents reference movement from being
described as trainee correction or overshoot across a multi-sample confirmation.
Old offers remain revoked, and acknowledged playback chronology remains guarded.

Final independent rerun of the unchanged original and follow-up expectations:
**26 passed**, existing pytest configuration warning only. All seven initially
failing test instances are now resolved. The earlier failures and intermediate
scores above are retained as the audit trail. No further scope or implementation
changes were introduced by this audit. This is a session-policy pass; real-world
activity detection and human coaching correctness retain their stated boundaries.

## Independent language-integration review

Reviewed the adopted `technique_language.py` paraphrases against existing
component/relation conditions. Stance-below phrases widen; stance-above phrases
bring feet closer; hips-below phrases move hips back; torso-above phrases lift
the chest. Overshoot preserves its supplied concrete opposite-direction action.
Unsupported reverse component directions retain the supplied supported base
rather than inventing a new correction.

The recurrence wording requests another concrete action without saying that the
body drifted, the person forgot or the person ignored prior advice. “Again” means
repeat the adjustment, not a newly inferred explanation for the mismatch. Existing
session evidence/context gates remain responsible for admitting recurrence;
wording alone does not establish it. Progress “Better” still depends on supported
measured improvement and the session's actual-playback response window.

Four additional audit cases explicitly verify recurrence direction and absence
of an unseen-drift claim. Combined language/session/audit run: **35 passed**,
existing pytest configuration warning only. No thresholds, reference intervals,
pose measurements, model weights or shared implementation were changed by this
independent review.
