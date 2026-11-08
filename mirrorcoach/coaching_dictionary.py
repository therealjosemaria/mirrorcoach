"""Source-grounded wording, selected AFTER an admitted posture decision.

These conditions are supplied by the measurement policy, not inferred by this
module. Phrasing diversity does not add measurements or expand accepted ranges.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class CueGroup:
    outcome: str
    condition: str
    sources: tuple
    phrases: tuple


CUES = {
    ('stance', 'matches'): CueGroup('affirmation',
        'Current or retained stance-width match to the selected compatible target.',
        ('9jzO-mRvLok', 'MdUaeVJGyR0', 'AjS8ibRzTiU', 'B1-PSPaVhFs', 'jQr-Zo4m0os', 'oN0mB5oLXHY'),
        ('Good stance.', 'Good, keep your feet there.', 'Good, keep them that far apart.')),
    ('stance', 'narrower'): CueGroup('adjustment',
        'Admitted current stance narrower than selected target; missing landmarks are not evidence.',
        ('9jzO-mRvLok', 'MdUaeVJGyR0', 'AjS8ibRzTiU', 'B1-PSPaVhFs', 'jQr-Zo4m0os', 'oN0mB5oLXHY'),
        ('Move your feet a little farther apart.', 'Step your feet a little wider.', 'Widen your stance a little.')),
    ('hips', 'matches'): CueGroup('affirmation',
        'Admitted lowering observations show supported backward hip movement with knee bending.',
        ('t_QsjDtqHN4', 'MdUaeVJGyR0', 'AjS8ibRzTiU', '3gqTBy0KlxM', 'B1-PSPaVhFs', 'oN0mB5oLXHY'),
        ('Good, hips back.', "That's it, you're moving your hips back.", "Good, you're sitting back.")),
    ('hips', 'needs_back'): CueGroup('adjustment',
        'Admitted lowering evidence supports hip-back guidance; never infer this from a still image, a hold or ascent.',
        ('t_QsjDtqHN4', 'MdUaeVJGyR0', 'AjS8ibRzTiU', '3gqTBy0KlxM', 'B1-PSPaVhFs', 'oN0mB5oLXHY'),
        ('As you lower, move your hips back.', 'Move your hips back as you go down.', 'Sit your hips back a little as you lower.')),
    ('torso', 'matches'): CueGroup('affirmation',
        'Admitted torso inclination matches compatible references at a comparable squat position/view.',
        ('t_QsjDtqHN4', 'MdUaeVJGyR0', 'AjS8ibRzTiU'),
        ('Good, keep your chest up.', "That's it, keep your chest lifted.", 'Good, chest up.')),
    ('torso', 'needs_lift'): CueGroup('adjustment',
        'Supported chest-lift direction toward a compatible reference; not spinal rounding or all out-of-range angles.',
        ('t_QsjDtqHN4', 'MdUaeVJGyR0', 'AjS8ibRzTiU'),
        ('Lift your chest a little.', 'Bring your chest up a little.', 'Raise your chest a little.')),
}


def choose(component, observation, *, variant=0):
    """Return text for one explicit admitted condition; no automatic chatter."""
    if (not isinstance(component, str) or not isinstance(observation, str)
            or (component, observation) not in CUES):
        raise ValueError('Unsupported component or performance condition')
    group = CUES[component, observation]
    if type(variant) is not int or not 0 <= variant < len(group.phrases):
        raise ValueError('Variant must identify an available phrase')
    return group.phrases[variant]
