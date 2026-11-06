"""One-time, source-grounded introduction for a selected bodyweight squat.

Standing is supplied by the caller: this module does not perform pose detection.
It teaches toe placement without claiming to measure foot direction.
"""

INTRO = "Today we're going to learn how to do a squat."
STAND = "Let's stand up to get ready."
STEPS = (
    'Place your feet about shoulder-width apart, with your toes turned slightly out.',
    'Bend your hips and knees, and move your hips back. Keep your chest lifted.',
    'Lower as far as is comfortable, then stand back up.',
)


class SquatTeachingSession:
    """Generate the introduction once; the caller supplies reliable context."""

    def __init__(self, exercise):
        if exercise != 'bodyweight_squat':
            raise ValueError('A selected bodyweight squat is required')
        self._started = False

    def begin(self, *, standing=None):
        if standing is not None and type(standing) is not bool:
            raise ValueError('Standing must be true, false, or unknown')
        if self._started:
            return []
        self._started = True
        return [INTRO] + ([STAND] if standing is False else []) + list(STEPS)
