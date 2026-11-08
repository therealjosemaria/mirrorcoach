"""Independent frozen-contract checks; controlled evidence, no pose calls."""

import pytest

from mirrorcoach.stance_response import assess
from mirrorcoach.technique_session import TechniqueSession
from mirrorcoach.technique_language import adjustment


def observation(session, time, value=.6, **kwargs):
    row=assess(value, reference_id="selected-target", evidence_id=f"evidence-{time}",
               placement_confirmed=True)
    return session.observe(time, context_id="same-person-view-exercise", assessments=[row], **kwargs)


def initial_offer(session):
    observation(session,0)
    return observation(session,.2)["events"][0]


@pytest.mark.parametrize("interrupt", ["paused", "missing"])
def test_cancelled_offer_cannot_be_resurrected_after_activity_resumes(interrupt):
    session=TechniqueSession()
    event=initial_offer(session)
    packet=session.observe(1,context_id="same-person-view-exercise",activity=interrupt)
    assert packet["invalidate_all"]
    observation(session,2)
    assert not session.acknowledge(event["id"],started_at=2), "cancelled instruction was resurrected"


def test_offer_invalidated_by_missing_component_stays_revoked_after_reacquisition():
    session=TechniqueSession()
    event=initial_offer(session)
    packet=session.observe(1,context_id="same-person-view-exercise",assessments=[
        {"component":"stance","relation":"unavailable"}])
    assert "stance" in packet["invalidate_components"]
    observation(session,2)
    assert not session.acknowledge(event["id"],started_at=2)


def test_relation_change_invalidates_old_offer_even_if_relation_later_returns():
    session=TechniqueSession()
    event=initial_offer(session)
    observation(session,1,1)
    observation(session,1.2,1)
    observation(session,2,.6)
    observation(session,2.2,.6)
    assert not session.acknowledge(event["id"],started_at=2.2)


def test_an_older_playback_cannot_overwrite_a_newer_acknowledged_delivery():
    session=TechniqueSession(stable_samples=1,reminder_seconds=4,response_seconds=2)
    first=observation(session,0)["events"][0]
    later=observation(session,5)["events"][0]
    assert session.acknowledge(later["id"],started_at=5)
    assert not session.acknowledge(first["id"],started_at=1), "playback history must remain chronological"


def test_actual_delayed_playback_starts_response_window_not_offer_time():
    session=TechniqueSession(stable_samples=1)
    event=observation(session,0)["events"][0]
    assert session.acknowledge(event["id"],started_at=3)
    packet=observation(session,5,.75)
    assert not packet["events"]
    packet=observation(session,8,.75)
    assert packet["events"][0]["message"].startswith("Better.")


def test_unavailable_preserves_established_match_without_new_affirmation():
    session=TechniqueSession(stable_samples=1)
    accepted=observation(session,0,1)["events"][0]
    assert session.acknowledge(accepted["id"],started_at=0)
    packet=session.observe(1,context_id="same-person-view-exercise",assessments=[
        {"component":"stance","relation":"unavailable"}])
    assert packet["states"]["stance"]["retained_relation"] == "inside"
    assert not packet["events"]
    assert not observation(session,2,1)["events"]


@pytest.mark.parametrize("new_relation,distance,new_lower,new_upper", [
    ("above",.1,.3,.5),("inside",0,.5,.7)])
def test_reference_change_cause_survives_two_sample_confirmation(new_relation,distance,new_lower,new_upper):
    session=TechniqueSession()
    original=initial_offer(session)
    assert session.acknowledge(original["id"],started_at=.2)
    for time in (1,1.2):
        row=assess(.6,reference_id="selected-target",evidence_id=f"changed-{time}",
                   placement_confirmed=True)
        row.update(relation=new_relation,distance=distance,lower=new_lower,upper=new_upper,
                   correction="Bring your feet a little closer together." if new_relation=="above" else None,
                   affirmation="Good stance." if new_relation=="inside" else None)
        packet=session.observe(time,context_id="same-person-view-exercise",assessments=[row])
    assert packet["states"]["stance"]["state"] not in ("overcorrected","corrected"), \
        "a changed acceptance band is not evidence the trainee changed stance"


@pytest.mark.parametrize("component,relation,action", [
    ("stance","below","wider"),("stance","above","closer"),
    ("hips","below","hips back"),("torso","above","chest up")])
def test_recurrence_phrasing_keeps_direction_without_unseen_drift_claim(component,relation,action):
    text=adjustment(component,relation,"recurred","Source-supported action")
    assert action in text.lower()
    assert not any(claim in text.lower() for claim in
                   ("drifted","you moved","you forgot","ignored","still haven't"))
