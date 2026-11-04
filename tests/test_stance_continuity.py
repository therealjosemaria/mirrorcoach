import pytest

from mirrorcoach.stance_continuity import StanceContinuity


def confirm(state, t, relationship):
    return state.update(t, event="confirm", relationship=relationship,
                        clear_evidence=True, evidence_id="visible-foot-placement")


def test_unknown_does_not_become_correct_during_missing_observations():
    state = StanceContinuity()
    result = state.update(0)
    assert result["last_confirmed_relationship"] is None
    assert not result["assessment_current"] and result["feedback"] is None


def test_ordinary_observations_retain_confirmed_state_without_fresh_praise():
    state = StanceContinuity()
    assert confirm(state, 0, "matches")["feedback"]["outcome"] == "affirmation"
    for t in range(1, 10):
        result = state.update(t)
        assert result["last_confirmed_relationship"] == "matches"
        assert result["assessment_current"] and result["feedback"] is None
        assert result["last_confirmation_time"] == 0


def test_real_reposition_invalidates_then_can_correct_again():
    state = StanceContinuity()
    confirm(state, 0, "matches")
    moved = state.update(1, event="reposition", clear_evidence=True, evidence_id="visible-step")
    assert not moved["assessment_current"] and moved["feedback"] is None
    assert not state.update(2)["assessment_current"]
    result = confirm(state, 3, "narrower")
    assert result["feedback"]["message"] == "Move your feet a little farther apart."
    assert confirm(state, 4, "matches")["feedback"]["outcome"] == "affirmation"


def test_same_confirmed_state_does_not_repeat_but_new_setup_can_affirm():
    state = StanceContinuity()
    confirm(state, 0, "matches")
    assert confirm(state, 1, "matches")["feedback"] is None
    state.update(2, event="context_reset", clear_evidence=True, evidence_id="new-person-or-view")
    assert state.relationship is None
    assert confirm(state, 3, "matches")["feedback"] is not None


@pytest.mark.parametrize("kwargs", [
    dict(event="confirm", relationship="matches"),
    dict(event="confirm", relationship="unobservable", clear_evidence=True, evidence_id="x"),
    dict(event="confirm", relationship="matches", clear_evidence=True, evidence_id=" "),
    dict(event="observe", relationship="narrower"),
    dict(event="reposition"), dict(event="context_reset"), dict(event="hip-position"),
])
def test_unverified_changes_rejected_without_mutation(kwargs):
    state = StanceContinuity()
    confirm(state, 0, "matches")
    old = vars(state).copy()
    with pytest.raises(ValueError):
        state.update(1, **kwargs)
    assert vars(state) == old


@pytest.mark.parametrize("time", [0, -1, float("nan"), float("inf")])
def test_bad_clock_cannot_change_state(time):
    state = StanceContinuity()
    confirm(state, 0, "matches")
    old = vars(state).copy()
    with pytest.raises(ValueError):
        state.update(time)
    assert vars(state) == old
