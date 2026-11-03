import json
import pytest
from mirrorcoach.field_objective import decision_masks, decision_spans, balanced_mean


def target(cue=None):
    return json.dumps(dict(activity='standing', cue=cue, correction=None, unknown='Not established.'), separators=(',', ':'))


def prefixes(text):
    return [text[:i] for i in range(len(text) + 1)]


def test_exact_null_content_and_shifted_prompt_alignment():
    text = target(); masks = decision_masks(text, prefixes(text + '<|im_end|>'), 3)
    assert sum(masks['activity']) == len('standing')
    assert sum(masks['cue']) == len('null')
    assert all(mask[:3] == [0, 0, 0] for mask in masks.values())
    assert all(len(mask) == 3 + len(text + '<|im_end|>') for mask in masks.values())
    assert not any(a and b for a, b in zip(*masks.values()))
    assert all(not any(mask[-10:]) for mask in masks.values())


def test_escaped_string_and_keylike_phrase_are_not_new_fields():
    text = target('Keep your chest up; say "cue": clearly.')
    masks = decision_masks(text, prefixes(text))
    start, end = decision_spans(text)['cue']
    assert sum(masks['cue']) == end - start


def test_each_field_has_half_weight_independent_of_phrase_length():
    assert balanced_mean([2., 8.], {'activity': [1, 0], 'cue': [0, 1]}) == 5.
    assert balanced_mean([2., 8., 8., 8.], {'activity': [1, 0, 0, 0], 'cue': [0, 1, 1, 1]}) == 5.


def test_ambiguous_token_and_nonmonotonic_decode_fail_closed():
    text = target()
    with pytest.raises(ValueError): decision_masks(text, ['', text])
    with pytest.raises(ValueError): decision_masks(text, ['', '{x', text])
    with pytest.raises(ValueError): decision_masks(text, ['', 'not the target'])


def test_duplicate_or_missing_decisions_are_rejected():
    with pytest.raises(ValueError): decision_spans('{"activity":"squat","cue":null,"cue":null,"unknown":null}')
    with pytest.raises(ValueError): decision_spans('{}')
    with pytest.raises(ValueError): decision_spans(target(''))
