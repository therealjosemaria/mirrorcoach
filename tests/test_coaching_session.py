import copy
import pytest

from mirrorcoach.coaching_session import CoachingSession


def review(t, code='lower_slower', kind='reference_pace_adjustment', ready=True):
    return {'source_video_sha256': 'a', 'last_input_seconds': t,
            'evidence_plan': {'numeric_emitted_at_seconds': t},
            'knee_range': {'measurement_status': 'ready' if ready else 'unmeasured'},
            'action_candidates': [{'action_id': code, 'kind': kind, 'priority': 80, 'text': 'Lower a little slower.'}]}


def test_confirmation_cooldown_and_measured_count():
    s = CoachingSession()
    assert not s.update(review(2))['pt_cues']
    assert s.update(review(4))['narration'] == 'Lower a little slower.'
    assert not s.update(review(6))['pt_cues']
    assert s.update(review(12))['measured_complete_cycles'] == 4


def test_reversal_and_missing_evidence_break_confirmation():
    s = CoachingSession()
    s.update(review(2))
    assert not s.update(review(4, 'lower_quicker'))['pt_cues']
    assert not s.update(review(6, ready=False))['pt_cues']
    assert not s.update(review(8, 'lower_quicker'))['pt_cues']
    assert s.update(review(10, 'lower_quicker'))['pt_cues']


def test_general_instruction_never_becomes_correction():
    s = CoachingSession()
    for t in (2, 4, 6):
        assert not s.update(review(t, 'hips_back_knees_bend', 'reference_instruction'))['pt_cues']


def test_distinct_corrections_cannot_talk_over_each_other():
    s = CoachingSession(confirmations=1)
    r = review(2, 'heels_down'); r['action_candidates'][0]['text'] = 'Keep your heels on the floor as you lower.'
    first = s.update(r)
    assert first['pt_cues'] and first['estimated_speech_busy_until_seconds'] > 5
    assert not s.update(review(3, 'increase_knee_bend'))['pt_cues']
    assert s.update(review(7, 'increase_knee_bend'))['pt_cues']


def test_duplicate_rep_does_not_confirm_or_increment():
    s = CoachingSession(); s.update(review(2))
    r = review(3); r['evidence_plan']['numeric_emitted_at_seconds'] = 2
    assert s.update(r)['measured_complete_cycles'] == 1
    assert s.update(review(4))['pt_cues']


def test_source_clock_future_and_prefix_contracts():
    inputs = [review(t) for t in (2, 4, 6, 12)]
    full = CoachingSession(); outputs = [full.update(copy.deepcopy(r)) for r in inputs]
    for n in (1, 2, 3):
        prefix = CoachingSession()
        assert [prefix.update(copy.deepcopy(r)) for r in inputs[:n]] == outputs[:n]
    with pytest.raises(ValueError): full.update(review(12))
    other = review(14); other['source_video_sha256'] = 'b'
    with pytest.raises(ValueError): full.update(other)
    future = review(20); future['evidence_plan']['numeric_emitted_at_seconds'] = 21
    with pytest.raises(ValueError): CoachingSession().update(future)


def test_rejected_input_does_not_consume_the_event_clock():
    s = CoachingSession(); s.update(review(2))
    future = review(4); future['evidence_plan']['numeric_emitted_at_seconds'] = 5
    with pytest.raises(ValueError): s.update(future)
    assert s.update(review(4))['pt_cues']


def test_nonsquat_clears_streak_and_says_nothing():
    s = CoachingSession(); s.update(review(2))
    r = review(4); r['status'] = 'no_squat_coaching'
    assert not s.update(r)['pt_cues']
    assert not s.update(review(6))['pt_cues']
