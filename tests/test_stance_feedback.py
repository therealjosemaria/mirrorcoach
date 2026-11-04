import pytest

from mirrorcoach.stance_feedback import MESSAGES, StanceFeedbackGate, feedback_for


@pytest.mark.parametrize('relationship,outcome', [('narrower','adjustment'), ('matches','affirmation')])
def test_two_specific_messages(relationship, outcome):
    result = feedback_for(relationship)
    assert result == dict(outcome=outcome, message=MESSAGES[relationship])
    assert 'feet' in result['message']


def test_correct_then_affirm_once_each_without_repeat():
    gate = StanceFeedbackGate()
    relations = ['narrower']*6+['matches']*6+['narrower']*6
    events = [(i, r) for i, rel in enumerate(relations) if (r := gate.update(i*.1, rel))]
    assert [i for i, _ in events] == [2, 8]
    assert [r['outcome'] for _, r in events] == ['adjustment', 'affirmation']


def test_gap_and_changed_relation_restart_stability():
    gate = StanceFeedbackGate()
    for t, rel in [(0,'matches'),(.1,'matches'),(.4,'matches'),(.5,'narrower'),(.6,'matches'),(.7,'matches')]:
        assert gate.update(t, rel) is None
    assert gate.update(.8, 'matches')['outcome'] == 'affirmation'


def test_invalid_evidence_is_not_converted_to_affirmation():
    gate = StanceFeedbackGate()
    with pytest.raises(ValueError):
        gate.update(0, 'unobservable')
    assert gate.previous is None and not gate.emitted


@pytest.mark.parametrize('bad', [0, -1, float('inf'), float('nan')])
def test_invalid_time_rejected(bad):
    gate = StanceFeedbackGate(); gate.update(0, 'matches')
    with pytest.raises(ValueError):
        gate.update(bad, 'matches')


def test_new_explicit_session_can_affirm_again():
    for _ in range(2):
        gate = StanceFeedbackGate()
        outputs = [gate.update(i*.1, 'matches') for i in range(5)]
        assert sum(x is not None for x in outputs) == 1
