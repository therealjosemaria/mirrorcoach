"""Concise English teaching for a user-selected squat.

The caller supplies observed evidence; no pose or foot-direction detection occurs here.
"""

INTRO = "Today we're going to learn how to do a squat."
SETUP = "Place your feet about shoulder-width apart, with your toes slightly out."
LOWER = "And as you lower, bend your knees, move your hips back, and keep your chest lifted."
DEPTH = "Go as low as is comfortable, then come back up."


def introduction():
    return (INTRO, SETUP, LOWER, DEPTH)


def feedback(*, stance=None, hips=None):
    """Return at most one brief cue, based only on an established observation."""
    if stance not in (None, 'matches', 'narrower') or hips not in (None, 'matches'):
        raise ValueError('Unsupported observation')
    if stance == 'narrower':
        return 'Move your feet a little farther apart.'
    if stance == 'matches':
        return 'Good stance.'
    if hips == 'matches':
        return 'Good, your hips are moving back.'
    return None
