"""Synthetic mechanics,not human coaching accuracy or technique labels."""
import copy
import numpy as np
import pytest
from test_component_reference import sample
from mirrorcoach.component_reference import ComponentReferenceMemory
from mirrorcoach.bodyweight_mode import OBSERVED_CONTEXT
from mirrorcoach.teaching_descent import DescentReferenceMemory,TeachingDescentSession,profile

def fixture(name="ref",source="reference",amplitude=1.,stance=(.5,20)):
 s=sample(name,source)
 f=np.array([0,.25,.5,.75,1,1,1,.75,.5,.25,0])[:,None]*np.array([80,80,50,50])*amplitude
 s["poses"]=(170-f).tolist()
 s["components"]["stance_and_knee_spans"]["values"][0][0]=stance[0]
 s["components"]["shank_foot_direction_angles"]["values"][0][2]=stance[1]
 return s

def model(refs=None):return DescentReferenceMemory(ComponentReferenceMemory(refs or [fixture()]).export())

def event(t,amplitude=.6):
 q=fixture("q"+str(t),"query",amplitude)
 q["anchor_times_seconds"]=[v+t-1 for v in q["anchor_times_seconds"]]
 return {"query":q,"cycle_id":q["id"],"source_video_sha256":q["video_sha256"],
  "last_input_seconds":t,"observed_context":dict(OBSERVED_CONTEXT)}

def goal(e):
 return {"selected_context":dict(OBSERVED_CONTEXT),"confirmed_task_goal":True,
  "reference_id":"ref","source_criterion":{"selected_context":dict(OBSERVED_CONTEXT),"instruction_ids":["B02","B05"]},"compatibility":{"stance":True,"view":True,"body_proportions":True},
  "observation_validation":{"source_video_sha256":e["source_video_sha256"],"cycle_id":e["cycle_id"],
  "query_error_upper_degrees":1.,"reference_error_upper_degrees":1.,
  "validated_at_seconds":e["last_input_seconds"],"basis":"synthetic assumed certificate,not a real measurement"}}

def test_saved_profiles_and_evidence_contract_are_checked():
 m=model();saved=m.export()
 assert DescentReferenceMemory.load(saved).export()==saved
 saved["profiles"]["ref"]["parts"]["bottom_flexion_degrees"][0]+=1
 with pytest.raises(ValueError):DescentReferenceMemory.load(saved)

def test_amplitude_is_retained_while_progress_is_separate():
 a=profile(fixture());b=profile(fixture(amplitude=.5))
 np.testing.assert_allclose(b["parts"]["bottom_flexion_degrees"],np.array(a["parts"]["bottom_flexion_degrees"])*.5)
 np.testing.assert_allclose(a["parts"]["hip_knee_progress_unitless"],b["parts"]["hip_knee_progress_unitless"])

def test_standing_offset_removed_but_ascent_shape_not_used():
 a=fixture();b=copy.deepcopy(a)
 b["poses"]=(np.array(b["poses"])+5).tolist()
 assert profile(a)["parts"]==profile(b)["parts"]
 b=copy.deepcopy(a);b["poses"][6:]=[[110]*4]*5
 assert profile(a)["parts"]==profile(b)["parts"]
 assert profile(a)["real_durations_seconds"]==a["durations_seconds"]

def test_descent_bottom_and_torso_keep_separate_units():
 d=model().describe(fixture("q","query",.7),OBSERVED_CONTEXT)
 assert d["status"]=="descent_bottom_reference_description"
 parts=d["comparisons"][0]["parts"]
 assert parts["knee_descent_degrees"]["rms_native_units"]>0
 assert parts["bottom_flexion_degrees"]["signed_residual"][0]<0
 assert d["global_quality_or_injury_score"] is None

def test_stance_conditioning_retains_pareto_modes_without_mixed_unit_sum():
 refs=[fixture("a","A",stance=(.4,20)),fixture("b","B",stance=(.6,40)),fixture("c","C",stance=(.8,60))]
 d=model(refs).describe(fixture("q","query",stance=(.5,30)),OBSERVED_CONTEXT)
 ids={r["reference_id"] for r in d["comparisons"]}
 assert ids=={"a","b"}
 assert d["stance_conditioning"]=="observed_signature_pareto_front"

def test_missing_feet_preserves_core_description_but_blocks_range_action():
 q=fixture("q","query")
 q["components"]["shank_foot_direction_angles"]["status"]="unsupported"
 m=model();d=m.describe(q,OBSERVED_CONTEXT)
 assert d["comparisons"] and d["stance_conditioning"]=="unsupported_stance_unconditioned_description_only"
 e=event(2);e["query"]=q
 c,r=m.range_candidate(q,d,goal(e),2)
 assert c is None and r=="unsupported_stance_context"

def test_missing_torso_is_component_local():
 q=fixture("q","query");q["components"]["torso_thigh_coordination"]["status"]="unsupported"
 d=model().describe(q,OBSERVED_CONTEXT)
 assert "torso_thigh_descent_degrees" not in d["query_profile"]["parts"]
 assert d["comparisons"][0]["parts"]["bottom_flexion_degrees"]

@pytest.mark.parametrize("field,value",[("loading","weighted"),("range_mode","pulses"),("range_mode","partial"),("intentional_drill","hold"),("exercise","unknown")])
def test_wrong_selected_drill_abstains(field,value):
 e=event(2);e["observed_context"][field]=value;e["selected_range_goal"]=goal(e)
 r=TeachingDescentSession(model()).update(e)
 assert not r["eligible_candidates"] and not r["session"]["pt_cues"]

def test_source_hash_alias_blocks_entire_recording_group():
 a=fixture("a","A");b=fixture("b","A");c=fixture("c","C")
 q=fixture("query","renamed");q["video_sha256"]=a["video_sha256"]
 d=model([a,b,c]).describe(q,OBSERVED_CONTEXT)
 assert {r["reference_group"] for r in d["comparisons"]}=={"C"}

def test_unconfirmed_goal_or_measurement_never_becomes_depth_advice():
 s=TeachingDescentSession(model())
 for t in [2,4,6]:
  r=s.update(event(t))
  assert not r["eligible_candidates"] and not r["session"]["pt_cues"]
  assert r["candidate_eligibility_reason"]=="no_confirmed_selected_range_goal"

@pytest.mark.parametrize("amplitude,word",[(.6,"farther"),(1.2,"less")])
def test_conditional_selected_reference_range_can_cue_both_directions(amplitude,word):
 s=TeachingDescentSession(model());rows=[]
 for t in [2,4,6,12]:
  e=event(t,amplitude);e["selected_range_goal"]=goal(e);rows.append(s.update(e))
 assert [bool(r["session"]["pt_cues"]) for r in rows]==[False,True,False,True]
 assert word in rows[1]["session"]["narration"]
 assert all(len(r["session"]["pt_cues"])<=1 for r in rows)

def test_uncertainty_overlap_and_conflicting_joints_abstain():
 m=model();e=event(2,.98);q=e["query"];d=m.describe(q,OBSERVED_CONTEXT)
 assert m.range_candidate(q,d,goal(e),2)[0] is None
 e=event(2,.6);q=e["query"]
 for i in [4,5]:q["poses"][i][2:]=[100,100] # hip flexion70>target50,opposite knee direction
 assert m.range_candidate(q,m.describe(q,OBSERVED_CONTEXT),goal(e),2)[0] is None

@pytest.mark.parametrize("change",["view","body_proportions","source","future","unknown_error"])
def test_unknown_compatibility_and_error_validation_abstain(change):
 e=event(2);g=goal(e)
 if change in ["view","body_proportions"]:g["compatibility"][change]=False
 if change=="source":g["observation_validation"]["source_video_sha256"]="other"
 if change=="future":g["observation_validation"]["validated_at_seconds"]=3
 if change=="unknown_error":g["observation_validation"]["query_error_upper_degrees"]=None
 e["selected_range_goal"]=g;r=TeachingDescentSession(model()).update(e)
 assert not r["eligible_candidates"]

def test_frequent_unsupported_pressure_or_knee_claim_does_not_override_eligibility():
 e=event(2);e["external_candidates"]=[{"theme":"knee_direction","frequency":999,"priority":999},{"theme":"foot_pressure","frequency":999}]
 r=TeachingDescentSession(model()).update(e)
 assert not r["session"]["pt_cues"]
 assert r["unsupported_primary_themes"]["knee_3D_direction"]=="uncertified"
 assert r["unsupported_primary_themes"]["foot_pressure"]=="unmeasured"

def test_future_stale_duplicate_and_source_identity():
 s=TeachingDescentSession(model());e=event(2);e["last_input_seconds"]=1.5
 assert s.update(e)["candidate_eligibility_reason"]=="stale_or_future_cycle"
 s=TeachingDescentSession(model());e=event(2);s.update(e)
 duplicate=copy.deepcopy(e);duplicate["last_input_seconds"]=2.1
 assert s.update(duplicate)["candidate_eligibility_reason"]=="duplicate_cycle"
 e=event(4);e["source_video_sha256"]="wrong"
 with pytest.raises(ValueError):s.update(e)

def test_saved_model_prefix_and_source_balanced_outputs_repeat():
 m=model([fixture("a","A"),fixture("b","A"),fixture("c","C")])
 e=event(2);d=m.describe(e["query"],OBSERVED_CONTEXT)
 assert len(d["source_balanced_component_minima"]["bottom_flexion_degrees"])==2
 events=[event(t) for t in [2,4,6]]
 def replay(es):
  s=TeachingDescentSession(DescentReferenceMemory.load(m.export()))
  return [s.update(e) for e in es]
 assert replay(events[:2])==replay(events)[:2]

def test_selected_recording_preserves_positive_range_envelope():
 refs=[fixture("a","A",1),fixture("b","A",1.4)]
 m=model(refs);e=event(2,1.2);g=goal(e);g.pop("reference_id")
 g.update(reference_recording_group="A",reference_video_sha256=refs[0]["video_sha256"])
 assert m.range_candidate(e["query"],m.describe(e["query"],OBSERVED_CONTEXT),g,2)[0] is None
 e=event(2,.6);g["observation_validation"]=goal(e)["observation_validation"]
 c,reason=m.range_candidate(e["query"],m.describe(e["query"],OBSERVED_CONTEXT),g,2)
 assert c and set(c["reference_ids"])=={"a","b"}

def test_already_selected_reference_is_not_a_new_user_choice_gate():
 m=model();e=event(2);g=goal(e)
 g["compatibility"]={"stance":None,"view":None,"body_proportions":None}
 e["selected_range_goal"]=g
 r=TeachingDescentSession(m).update(e)
 assert r["candidate_eligibility_reason"]=="unconfirmed_stance_view_or_body_compatibility"

def test_phase_duration_mismatch_is_rejected():
 q=fixture("q","query");q["durations_seconds"]["descent"]+=1
 with pytest.raises(ValueError):profile(q)

def test_inapplicable_source_criterion_cannot_authorize_a_cue():
 e=event(2);g=goal(e);g["source_criterion"]["instruction_ids"]=["band_walk_only"];e["selected_range_goal"]=g
 r=TeachingDescentSession(model()).update(e)
 assert not r["eligible_candidates"]
 assert r["candidate_eligibility_reason"]=="unsupported_or_inapplicable_source_instruction_criterion"

def test_other_stance_variation_cannot_borrow_standard_context():
 q=fixture("q","query");q["context"]["variation"]="sumo_or_ballarina"
 assert not model().describe(q,OBSERVED_CONTEXT)["comparisons"]
