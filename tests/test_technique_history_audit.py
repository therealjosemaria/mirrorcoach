"""Independent controls for played-history preservation; no new pose evidence."""
from mirrorcoach.technique_session import TechniqueSession
from mirrorcoach.torso_response import assess_regions


def step(session,time,value,regions,attempt="1"):
    reference=dict(id="same-bank",exercise="bodyweight_squat",view_context="near-side",
                   position_context="compatible",accepted_intervals=regions)
    row=assess_regions(value,reference,evidence_id=f"sample-{time}",
                       view_context="near-side",position_context="compatible")
    return session.observe(time,context_id="same-person-view",attempt_id=attempt,assessments=[row])


def hear(session,packet):
    event=packet["events"][0]
    assert session.acknowledge(event["id"],started_at=event["evidence_time"])


def test_disjoint_reference_shift_alone_never_generates_better():
    session=TechniqueSession(stable_samples=1)
    hear(session,step(session,0,50,[[20,30],[75,85]]))
    packet=step(session,5,50,[[20,40],[75,85]])
    assert packet["states"]["torso"]["state"] == "unchanged"
    assert not packet["events"]
    assert session.history["torso"]["delivered"]["time"] == 0


def test_real_improvement_respects_disjoint_regions_and_both_bases():
    session=TechniqueSession(stable_samples=1)
    hear(session,step(session,0,50,[[20,30],[75,85]]))
    packet=step(session,5,45,[[20,31],[75,85]])
    assert packet["events"][0]["message"] == "Better. Lift your chest slightly more."


def test_departure_does_not_fill_gap_between_disjoint_regions():
    session=TechniqueSession(stable_samples=1)
    packet=step(session,0,45,[[20,30],[60,70]])
    assert packet["states"]["torso"]["relation"] != "inside"
    assert not packet["events"]  # Equidistant opposing targets supply no direction.


def test_reference_only_relation_flip_cannot_reset_consumed_reminder_budget():
    session=TechniqueSession(stable_samples=1,max_reminders=2)
    hear(session,step(session,0,50,[[20,30]]))
    hear(session,step(session,13,50,[[20,30]],attempt="2"))
    hear(session,step(session,26,50,[[20,30]],attempt="3"))
    assert session.history["torso"]["reminders"] == 2
    assert not step(session,39,50,[[55,60]],attempt="4")["events"]
    packet=step(session,40,50,[[20,30]],attempt="5")
    assert session.history["torso"]["reminders"] == 2
    assert not packet["events"], "reference-only shifts must not bypass the played-reminder cap"
