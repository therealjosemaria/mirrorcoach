"""Concise English teaching for a user-selected squat.

The caller supplies observed evidence; no pose or foot-direction detection occurs here.
"""

from mirrorcoach.coaching_dictionary import CUES, choose

INTRO = "Today we're going to learn how to do a squat."
SETUP = "Place your feet about shoulder-width apart, with your toes slightly out."
LOWER = "As you lower, move your hips back and keep your chest up."
DEPTH = "Go as low as is comfortable, then come back up."


def introduction():
    return (INTRO, SETUP, LOWER, DEPTH)


def feedback(*, stance=None, hips=None, torso=None, variant=0):
    """Return at most one brief cue, based only on an established observation."""
    observations = [('stance', stance), ('hips', hips), ('torso', torso)]
    for component, value in observations:
        if value is not None and (not isinstance(value, str) or (component, value) not in CUES):
            raise ValueError('Unsupported observation')
    # A supported adjustment takes priority over praising another component.
    for outcome in ('adjustment', 'affirmation'):
        for component, value in observations:
            if value is not None and CUES[component, value].outcome == outcome:
                return choose(component, value, variant=variant)
    return None
