import pytest

from mirrorcoach.natural_squat_teaching import LOWER, feedback, introduction


def test_teaching_is_clear_and_does_not_use_old_awkward_instruction():
    text = ' '.join(introduction())
    assert LOWER == 'As you lower, move your hips back and keep your chest up.'
    assert 'move your hips back' in text
    assert 'bend your hips' not in text
    assert 'comfortable' in text


def test_feedback_needs_observed_evidence_and_prioritizes_adjustment():
    assert feedback() is None
    assert feedback(stance='matches') == 'Good stance.'
    assert feedback(hips='matches') == 'Good, hips back.'
    assert feedback(stance='narrower', hips='matches') == 'Move your feet a little farther apart.'
    with pytest.raises(ValueError):
        feedback(hips='unknown')
