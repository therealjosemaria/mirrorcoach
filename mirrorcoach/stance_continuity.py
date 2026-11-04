"""Retain confirmed squat foot placement; change evidence is supplied, not inferred."""
import math

from mirrorcoach.stance_feedback import feedback_for


class StanceContinuity:
    """Keep raw measurements separate from reviewed/verified assessment events.

    This class does not detect feet, visibility, repositioning or exercise context.
    A caller must establish those facts before submitting a clear-evidence event.
    Ordinary observations, including changed raw ratios, cannot change the state.
    """

    def __init__(self):
        self.previous_time = None
        self.relationship = None
        self.evidence_time = None
        self.current = False
        self.revision = 0

    def update(self, timestamp, *, event="observe", relationship=None,
               clear_evidence=False, evidence_id=None):
        if not math.isfinite(timestamp) or (self.previous_time is not None
                                          and timestamp <= self.previous_time):
            raise ValueError("Finite strictly increasing timestamps required")
        if event not in ("observe", "confirm", "reposition", "context_reset"):
            raise ValueError("Unknown stance evidence event")
        if event == "confirm":
            feedback = feedback_for(relationship)
        elif relationship is not None:
            raise ValueError("Only confirmed evidence may supply a relationship")
        if event != "observe" and (clear_evidence is not True
                                   or not isinstance(evidence_id, str)
                                   or not evidence_id.strip()):
            raise ValueError("A clear-evidence event needs a nonempty evidence identifier")
        changed = event == "confirm" and (not self.current
                                         or relationship != self.relationship)
        self.previous_time = timestamp
        output = None
        if event == "confirm":
            self.relationship = relationship
            self.evidence_time = timestamp
            self.current = True
            if changed:
                self.revision += 1
                output = dict(feedback, evidence_id=evidence_id, revision=self.revision)
        elif event in ("reposition", "context_reset"):
            self.current = False
            if event == "context_reset":
                self.relationship = None
                self.evidence_time = None
        return dict(last_confirmed_relationship=self.relationship,
                    last_confirmation_time=self.evidence_time,
                    assessment_current=self.current,
                    state_origin="confirmed_now" if event == "confirm" else "retained",
                    event=event, feedback=output)
