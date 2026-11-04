"""Offer a source-grounded lesson in known exercise context, without form claims."""
from copy import deepcopy

from .hip_back_guidance import CUE

SOURCE_IDS = ('t_QsjDtqHN4', 'MdUaeVJGyR0')


def offer_instruction(context, visual_observation):
    """Context is supplied by the caller, not inferred from pose or a still image.

    This returns an eligible teaching candidate, not a speech event on every frame.
    The observation retains its original phase/visibility uncertainty.
    """
    if context is None:
        context = {}
    if not isinstance(context, dict) or not isinstance(visual_observation, dict):
        raise ValueError('Context and visual observation must be records')
    result = dict(eligible=False, cue=None, instruction_purpose=None,
                  observed_correction=None, source_ids=[],
                  visual_observation=deepcopy(visual_observation))
    if context.get('known') is not True:
        result['reason'] = 'exercise_context_unknown'
    elif context.get('exercise') != 'bodyweight_squat':
        result['reason'] = 'outside_selected_exercise'
    elif context.get('window') not in ('preparing', 'in_set', 'between_sets'):
        result['reason'] = 'no_known_ongoing_exercise_window'
    else:
        result.update(eligible=True, cue=CUE,
                      instruction_purpose='source_grounded_affirmative_teaching',
                      source_ids=list(SOURCE_IDS), reason='known_ongoing_squat_exercise')
    return result
