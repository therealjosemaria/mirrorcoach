"""Condition-specific delivery paraphrases; no new posture thresholds.

Royal Navy/Healthfx/Washington/Emily support the underlying practices. Gemini
reviews wording only. Reminder choice follows actual playback, never frame count.
"""
PRACTICES = {
    ('stance','below'): {
        'progress': 'Better. Move your feet slightly wider.',
        'reminders': ('Step your feet a little wider.', 'Widen your stance a little.'),
        'recurrence': 'Step your feet a little wider again.',
    },
    ('stance','above'): {
        'progress': 'Better. Bring your feet slightly closer.',
        'reminders': ('Step your feet slightly closer together.', 'Narrow your stance a little.'),
        'recurrence': 'Bring your feet slightly closer again.',
    },
    ('hips','below'): {
        'progress': 'Better. Move your hips back a little more.',
        'reminders': ('Sit your hips back as you lower.', 'Hips back as you go down.'),
        'recurrence': 'Move your hips back as you lower.',
    },
    ('torso','above'): {
        'progress': 'Better. Lift your chest slightly more.',
        'reminders': ('Bring your chest up a little.', 'Raise your chest a little.'),
        'recurrence': 'Chest up a little on this one.',
    },
}


def adjustment(component, relation, state, base, *, reminders_delivered=0):
    """Phrase an already supported adjustment, preserving its admitted direction."""
    if not isinstance(base,str) or not base.strip():
        raise ValueError('A supported base adjustment is required')
    if type(reminders_delivered) is not int or reminders_delivered < 0:
        raise ValueError('Nonnegative delivered reminder count required')
    phrases=PRACTICES.get((component,relation))
    if phrases is None:return base
    if state=='improving_still_outside':return phrases['progress']
    if state in ('reminder','moving_away'):
        return phrases['reminders'][min(reminders_delivered,len(phrases['reminders'])-1)]
    if state=='recurred':return phrases['recurrence']
    # Overshoot still needs a concrete opposite action, never bare "less".
    return base
