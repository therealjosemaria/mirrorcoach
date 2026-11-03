"""Transcript-grounded positive descent profiles and opt-in target selection.

No universal depth, anatomical knee-direction or foot-pressure verdict.
"""
import copy
import math
import numpy as np
from .component_reference import ComponentReferenceMemory,_component
from .positive_reference import _validate_sample
from .bodyweight_mode import OBSERVED_CONTEXT
from .coaching_session import CoachingSession

KIND="teaching_conditioned_descent_reference_v1"
EVIDENCE={"audit":"DC-043","videos":7,"instructor_source_groups":3,
 "bodyweight_descent":["B02:864563:212.96-229.8","B05:864563:259.22-265.14"],
 "context_only":["N15:DaqSbicsxFn:4.04-16.5","G03:737860:36.08-39.48","G05:737860:42.74-51.88"],
 "raw_ASR_audio_verified":False,"frequency_is_not_safety":True}

def finite(x):
 return isinstance(x,(float,int)) and not isinstance(x,bool) and math.isfinite(x)

def profile(s):
 _validate_sample(s)
 if not s.get("recording_group"):raise ValueError("Explicit recording group required")
 a=np.asarray(s["poses"],float)
 t=np.asarray(s.get("anchor_times_seconds"),float)
 if t.shape!=(11,) or not np.isfinite(t).all() or np.any(np.diff(t)<0) or t[0]>=t[4] or t[4]>t[5] or t[5]>t[-1]:
  raise ValueError("Ordered compatible descent/bottom anchors required")
 expected={"descent":t[4]-t[0],"bottom_hold":t[6]-t[4],"ascent":t[10]-t[6],"total":t[10]-t[0]}
 if abs(t[5]-(t[4]+t[6])/2)>1e-8 or any(not finite(s.get("durations_seconds",{}).get(k)) or abs(s["durations_seconds"][k]-v)>1e-6 for k,v in expected.items()):
  raise ValueError("Actual phase durations and anchors disagree")
 flex=a[0]-a[:6]
 bottom=np.mean(flex[4:6],axis=0)
 parts={"knee_descent_degrees":flex[:5,:2].tolist(),
  "hip_descent_degrees":flex[:5,2:].tolist(),
  "bottom_flexion_degrees":bottom.tolist()}
 ranges=np.array([bottom[:2].mean(),bottom[2:].mean()])
 if (ranges>1e-8).all():
  progress=np.stack([flex[:5,:2].mean(axis=1),flex[:5,2:].mean(axis=1)],axis=1)/ranges
  parts["hip_knee_progress_unitless"]=progress.tolist()
 torso=_component(s.get("components",{}).get("torso_thigh_coordination"),"torso_thigh_coordination")
 if torso is not None:parts["torso_thigh_descent_degrees"]=torso[:6].tolist()
 span=_component(s.get("components",{}).get("stance_and_knee_spans"),"stance_and_knee_spans")
 foot=_component(s.get("components",{}).get("shank_foot_direction_angles"),"shank_foot_direction_angles")
 stance={"ankle_span_leg_units":float(span[0,0]),"interfoot_axis_degrees":float(foot[0,2])} if span is not None and foot is not None else None
 return {"parts":parts,"stance_signature":stance,
  "descent_anchor_times_seconds":t[:5].tolist(),"bottom_anchor_seconds":float(t[5]),
  "real_durations_seconds":copy.deepcopy(s["durations_seconds"]),
  "minimum_estimated_visibility":min(s["anchor_visibility"][:6]),
  "view_group":s.get("view_group"),"body_proportion_status":s.get("body_proportion_status","unknown"),
  "normalization_limits":"Standing-angle offset removed;amplitude retained. Angles do not normalize camera or body proportions. Dimensionless progress does not define ideal timing."}

def pareto_stance(rows):
 if not rows:return []
 return [r for r in rows if not any(
  all(other["stance_distance"][k]<=r["stance_distance"][k] for k in r["stance_distance"])
  and any(other["stance_distance"][k]<r["stance_distance"][k] for k in r["stance_distance"])
  for other in rows)]

class DescentReferenceMemory:
 def __init__(self,component_model):
  self.base=ComponentReferenceMemory.load(component_model)
  self.profiles={s["id"]:profile(s) for s in self.base.samples}

 def export(self):
  return {"model_kind":KIND,"teaching_evidence":copy.deepcopy(EVIDENCE),
   "component_model":self.base.export(),"profiles":copy.deepcopy(self.profiles),
   "purpose":"Positive development descent/bottom reference,not validated corrective coach"}

 @classmethod
 def load(cls,m):
  if m.get("model_kind")!=KIND or m.get("teaching_evidence")!=EVIDENCE:raise ValueError("Unknown model/evidence contract")
  x=cls(m["component_model"])
  if x.profiles!=m.get("profiles"):raise ValueError("Derived profile identity mismatch")
  return x

 def describe(self,q,context):
  if context!=OBSERVED_CONTEXT:
   return {"status":"wrong_or_unknown_selected_task","comparisons":[],"action_candidates":[]}
  try:p=profile(q)
  except (ValueError,TypeError,KeyError) as e:
   return {"status":"unsupported_query","reason":str(e),"comparisons":[],"action_candidates":[]}
  blocked={q.get("recording_group")}
  blocked.update(s["recording_group"] for s in self.base.samples if
   s["video_sha256"]==q["video_sha256"] or s["source_id"]==q["source_id"] or s["id"]==q["id"])
  refs=[s for s in self.base.samples if s["recording_group"] not in blocked and s["context"]==q["context"]]
  rows=[]
  for r in refs:
   b=self.profiles[r["id"]];parts={}
   for name,values in p["parts"].items():
    if name not in b["parts"]:continue
    diff=np.asarray(values)-np.asarray(b["parts"][name])
    parts[name]={"signed_residual":diff.tolist(),"rms_native_units":float(np.sqrt(np.mean(diff*diff)))}
   stance=None
   if p["stance_signature"] is not None and b["stance_signature"] is not None:
    stance={k:abs(p["stance_signature"][k]-b["stance_signature"][k]) for k in p["stance_signature"]}
   rows.append({"reference_id":r["id"],"reference_group":r["recording_group"],
    "quality_role":r["role"],"stance_distance":stance,"parts":parts,
    "view_match_supported":bool(p["view_group"] and p["view_group"]==b["view_group"]),
    "body_proportion_match_supported":False})
  conditioned=pareto_stance([r for r in rows if r["stance_distance"] is not None])
  chosen=conditioned if conditioned else rows
  groups=sorted({r["reference_group"] for r in chosen})
  # Keep native-unit minima per source/group. Never add lengths and degrees.
  minima={}
  for name in p["parts"]:
   minima[name]=[min([r for r in chosen if r["reference_group"]==g and name in r["parts"]],
    key=lambda r:r["parts"][name]["rms_native_units"]) for g in groups
    if any(r["reference_group"]==g and name in r["parts"] for r in chosen)]
   minima[name]=[{"reference_id":r["reference_id"],"reference_group":r["reference_group"],**r["parts"][name]} for r in minima[name]]
  return {"status":"descent_bottom_reference_description" if rows else "no_disjoint_compatible_reference",
   "query_profile":p,"comparisons":chosen,"source_balanced_component_minima":minima,
   "stance_conditioning":"observed_signature_pareto_front" if conditioned else "unsupported_stance_unconditioned_description_only",
   "available_reference_groups":groups,"view_and_body_uncertainty":True,
   "anatomical_knee_direction_supported":False,"foot_pressure_supported":False,
   "global_quality_or_injury_score":None,"action_candidates":[]}

 def range_candidate(self,q,description,goal,clock):
  if not isinstance(goal,dict) or goal.get("selected_context")!=OBSERVED_CONTEXT or goal.get("confirmed_task_goal") is not True:
   return None,"no_confirmed_selected_range_goal"
  if description.get("stance_conditioning")!="observed_signature_pareto_front":
   return None,"unsupported_stance_context"
  if goal.get("reference_id"):
   targets=[s for s in self.base.samples if s["id"]==goal["reference_id"]]
  else:
   targets=[s for s in self.base.samples if s["recording_group"]==goal.get("reference_recording_group")
    and s["video_sha256"]==goal.get("reference_video_sha256")]
  targets=[s for s in targets if s["role"]=="accepted_reference_development" and s["context"]==q["context"]]
  if not targets:return None,"reference_not_accepted_selected_target"
  available={r["reference_id"] for r in description["comparisons"]}
  if not any(s["id"] in available for s in targets):
   return None,"selected_target_source_excluded_or_outside_supported_stance_front"
  if any(goal.get("compatibility",{}).get(k) is not True for k in ["stance","view","body_proportions"]):
   return None,"unconfirmed_stance_view_or_body_compatibility"
  v=goal.get("observation_validation",{})
  if v.get("source_video_sha256")!=q["video_sha256"] or v.get("cycle_id")!=q["id"] or not v.get("basis"):
   return None,"missing_source_bound_observation_validation"
  bounds=[v.get("query_error_upper_degrees"),v.get("reference_error_upper_degrees")]
  end=q["anchor_times_seconds"][-1];validated=v.get("validated_at_seconds")
  if any(not finite(x) or x<0 for x in bounds) or not finite(validated) or not end<=validated<=clock:
   return None,"unknown_or_noncausal_error_budget"
  criterion=goal.get("source_criterion",{})
  if criterion.get("selected_context")!=OBSERVED_CONTEXT or not criterion.get("instruction_ids") or not set(criterion["instruction_ids"]).issubset({"B02","B05"}):
   return None,"unsupported_or_inapplicable_source_instruction_criterion"
  actual=np.asarray(description["query_profile"]["parts"]["bottom_flexion_degrees"])
  # Whole selected positive record may contain several accepted patterns.
  # Do not tighten the goal to whichever individual repetition would force a cue.
  examples=np.array([self.profiles[s["id"]]["parts"]["bottom_flexion_degrees"] for s in targets])
  lower,upper=examples.min(axis=0),examples.max(axis=0)
  error=2*sum(bounds) # each relative flexion uses two measured angles
  if np.all(actual < lower-error):direction="increase";residual=actual-lower
  elif np.all(actual > upper+error):direction="reduce";residual=actual-upper
  else:return None,"within_positive_envelope_or_uncertainty_or_conflicting_joint_direction"
  text=("Lower a little farther toward your selected reference." if direction=="increase"
        else "Use a little less lowering range to match your selected reference.")
  return {"component":"descent_bottom_range","theme":"hip_knee_descent_and_selected_range",
   "teaching_evidence":["B02","B05","G05_context_only"],"action_id":"selected_range:"+direction,
   "kind":"reference_adjustment","priority":20,"text":text,
   "support_grade":"explicit_goal_and_source_bound_conditional_measurement",
   "signed_outside_selected_envelope_degrees":residual.tolist(),"residual_error_bound_degrees":error,
   "reference_ids":[s["id"] for s in targets],"anatomical_correctness_claim":False,"injury_claim":False},None

class TeachingDescentSession:
 def __init__(self,model):
  self.model=model;self.arbiter=CoachingSession();self.seen=set()

 def update(self,event):
  q=event["query"];source=event["source_video_sha256"];clock=event["last_input_seconds"]
  if q["video_sha256"]!=source or q["id"]!=event["cycle_id"]:raise ValueError("Source/cycle identity mismatch")
  if not finite(clock) or clock<0:raise ValueError("Finite current clock required")
  end=q["anchor_times_seconds"][-1]
  fresh=finite(end) and end<=clock and clock-end<=.75
  context=event.get("observed_context");candidates=[]
  d=self.model.describe(q,context);reason="unsupported_context_or_observation"
  ready=fresh and d["status"]=="descent_bottom_reference_description" and q["id"] not in self.seen
  if ready:
   candidate,reason=self.model.range_candidate(q,d,event.get("selected_range_goal"),clock)
   if candidate:candidates=[candidate];reason="conditional_reference_range_candidate"
   self.seen.add(q["id"])
  elif not fresh:reason="stale_or_future_cycle"
  elif q["id"] in self.seen:reason="duplicate_cycle"
  selected=self.arbiter.update({"source_video_sha256":source,"last_input_seconds":clock,
   "status":"descent_reference" if ready else "no_squat_coaching",
   "knee_range":{"measurement_status":"ready" if ready else "unmeasured"},
   "evidence_plan":{"numeric_emitted_at_seconds":end} if ready else {},
   "action_candidates":candidates})
  return {"cycle_id":q["id"],"source":source,"seconds":clock,"description":d,
   "candidate_eligibility_reason":reason,"eligible_candidates":candidates,"session":selected,
   "rank_policy":"Primary transcript themes;only evidence-supported actionable candidate enters arbitration. Frequency alone never overrides eligibility.",
   "unsupported_primary_themes":{"knee_3D_direction":"uncertified","foot_pressure":"unmeasured","spine_or_core_force":"unmeasured"},
   "readiness":"Offline reference comparison and conditional selection;not validated human corrective accuracy"}
