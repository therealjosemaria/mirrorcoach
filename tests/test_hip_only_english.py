import json
import pytest

from scripts.training.run_hip_only_english import QUESTION, claim_attempt, ordered_pairs


def test_exact_reverse_orders():
    first, second = ordered_pairs()
    assert first == ('healthfx0', 'healthfx1')
    assert second == tuple(reversed(first))


def test_attempt_cap_and_no_retry(tmp_path):
    for number, order in enumerate(ordered_pairs()):
        claim_attempt(tmp_path, number, order)
    assert len(list(tmp_path.glob('attempt-*.json'))) == 2
    assert json.loads((tmp_path/'attempt-0.json').read_text())['order'] == list(ordered_pairs()[0])
    with pytest.raises(FileExistsError):
        claim_attempt(tmp_path, 0, ordered_pairs()[0])
    with pytest.raises(ValueError):
        claim_attempt(tmp_path, 2, ordered_pairs()[0])


def test_question_does_not_leak_answer_or_other_joint():
    assert 'English' in QUESTION and 'hips' in QUESTION and 'feet' in QUESTION
    for word in ('knee', 'farther back', 'farther forward', '64.6', 'Healthfx'):
        assert word not in QUESTION
