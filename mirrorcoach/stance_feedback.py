"""Two-outcome coaching for an explicitly selected same-person stance target."""
import math

MESSAGES = {
    'narrower': 'Move your feet a little farther apart.',
    'matches': 'Good. Keep your feet at that width.',
}


def feedback_for(relationship):
    """Choose wording only after the existing comparison supplies evidence."""
    if relationship not in MESSAGES:
        raise ValueError('Only the two admitted stance relationships are supported')
    return dict(outcome='affirmation' if relationship == 'matches' else 'adjustment',
                message=MESSAGES[relationship])


class StanceFeedbackGate:
    """Reuse three-observation stability; one event per outcome per session."""
    def __init__(self):
        self.previous = None
        self.relationship = None
        self.run = 0
        self.emitted = set()

    def update(self, timestamp, relationship):
        feedback = feedback_for(relationship)
        if not math.isfinite(timestamp) or (self.previous is not None and timestamp <= self.previous):
            raise ValueError('Finite strictly increasing timestamps required')
        gap = self.previous is not None and timestamp-self.previous > .15
        self.run = self.run+1 if relationship == self.relationship and not gap else 1
        self.previous = timestamp
        self.relationship = relationship
        if self.run >= 3 and relationship not in self.emitted:
            self.emitted.add(relationship)
            return feedback
        return None
