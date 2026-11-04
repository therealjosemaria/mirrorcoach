import pytest

from mirrorcoach.hip_pattern_task import build_prompt, rank_options


def test_permuted_letters_keep_semantic_prediction_and_expose_letter_bias():
    forward = ['back', 'forward', 'same', 'unclear']
    reverse = list(reversed(forward))
    assert rank_options([4, 0, 0, 0], forward)['prediction'] == 'back'
    assert rank_options([0, 0, 0, 4], reverse)['prediction'] == 'back'
    assert rank_options([4, 0, 0, 0], reverse)['prediction'] == 'unclear'


def test_ties_and_nonfinite_scores_cannot_be_silent_correct_answers():
    assert rank_options([1, 1, 1, 1], list('abcd'))['prediction'] == 'tie'
    with pytest.raises(ValueError):
        rank_options([1, 2, 3, float('nan')], list('abcd'))


def test_probabilities_are_explicitly_restricted_and_numerically_stable():
    row = rank_options([10000, 9999, 9998, 9997], list('abcd'))
    assert sum(row['restricted_probabilities'].values()) == pytest.approx(1.)
    assert row['margin'] == 1.


def test_prompt_is_labelled_from_frozen_classes_without_case_target():
    contract = dict(prompt_prefix='Compare images.', classes=dict(a='Back.', b='Forward.', c='Similar.', d='Unclear.'))
    assert build_prompt(contract, list('dcba')).startswith('Compare images.\nA. Unclear.')
    with pytest.raises(ValueError):
        build_prompt(contract, list('aabc'))
