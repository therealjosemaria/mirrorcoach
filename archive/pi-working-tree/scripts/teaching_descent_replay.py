"""Fixed DC044 offline replay;no new footage,inference or live changes."""
import argparse,collections,copy,hashlib,json,statistics,time
from pathlib import Path
from mirrorcoach.teaching_descent import DescentReferenceMemory,TeachingDescentSession
from mirrorcoach.bodyweight_mode import OBSERVED_CONTEXT
from scripts.articulated_pose_feasibility import validate_output_location

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,separators=(",",":"),allow_nan=False)+"\n")

def replay(model,events):
 sessions={};rows=[]
 for e in sorted(events,key=lambda e:(e["source_video_sha256"],e["last_input_seconds"])):
  s=sessions.setdefault(e["source_video_sha256"],TeachingDescentSession(model))
  rows.append({"source_id":e["source_id"],"input_role":e["input_role"],**s.update(e)})
 return rows

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,required=True);p.add_argument("--output-dir",type=Path,required=True)
 p.add_argument("--model",type=Path);p.add_argument("--verify-results",type=Path)
 a=p.parse_args();validate_output_location(a.root,a.output_dir)
 if a.output_dir.exists():raise FileExistsError("Preserve earlier run")
 a.output_dir.mkdir(parents=True);root=a.root;start=time.perf_counter()
 source=root/"runs/DC-039/component-pilot/component-reference-model.json"
 if sha(source)!="e25baf4738706d14cd04d7cafdb709284cb2e25ffc111bcb0a1f029e004d1897":raise ValueError("Frozen bank changed")
 audit=root/"runs/DC-043/teaching-evidence.json"
 if json.loads(audit.read_text())["raw_segment_count"]!=171:raise ValueError("Teaching audit identity scope")
 ep=root/"runs/DC-040/bodyweight-pilot/development-events.json"
 events=json.loads(ep.read_text())["events"]
 # Do not fabricate personal numeric range or stance/view validation from whole-clip acceptance.
 if any(e.get("selected_range_goal") for e in events):raise ValueError("Unexpected new goal evidence in frozen input")
 selection_path=root/"benchmarks/reviews/primary-squat-reference.json"
 selection=json.loads(selection_path.read_text())["primary_reference"]
 goal={"selected_context":dict(OBSERVED_CONTEXT),"confirmed_task_goal":True,
  "reference_recording_group":selection["clip_id"],"reference_video_sha256":selection["sha256"],
  "goal_provenance":str(selection_path),"source_criterion":{"selected_context":dict(OBSERVED_CONTEXT),"instruction_ids":["B02","B05"]},"compatibility":{"stance":None,"view":None,"body_proportions":None},
  "observation_validation":{},"limits":"Whole-reference selection is known;numeric tolerances and cross-person action validation are not approved"}
 for e in events:e["selected_range_goal"]=copy.deepcopy(goal)
 model=DescentReferenceMemory.load(json.loads(a.model.read_text())) if a.model else DescentReferenceMemory(json.loads(source.read_text()))
 rows=replay(model,events)
 if len(rows)!=32:raise ValueError("Fixed development scope")
 if a.verify_results:
  expected=json.loads(a.verify_results.read_text())["rows"]
  if rows!=expected:raise ValueError("Saved artifact replay differs")
  write(a.output_dir/"verification.json",{"exact_rows":len(rows),"model_sha256":sha(a.model),"original_results_sha256":sha(a.verify_results)})
  print(json.dumps({"verified_exact_rows":len(rows)}));return
 write(a.output_dir/"descent-reference-model.json",model.export())
 restored=DescentReferenceMemory.load(json.loads((a.output_dir/"descent-reference-model.json").read_text()))
 if replay(restored,events)!=rows:raise ValueError("Model save/load mismatch")
 checks=0
 for source_id in sorted({e["source_video_sha256"] for e in events}):
  group=sorted([e for e in events if e["source_video_sha256"]==source_id],key=lambda e:e["last_input_seconds"])
  for n in sorted({1,len(group)//2,len(group)}):
   prefix=replay(model,group[:n]);ids={e["cycle_id"] for e in group[:n]}
   if prefix!=[r for r in rows if r["cycle_id"] in ids]:raise ValueError("Prefix mismatch")
   checks+=1
 for r in rows:
  group=r["source_id"]
  if any(c["reference_group"]==group for c in r["description"]["comparisons"]):raise ValueError("Source leakage")
 write(a.output_dir/"development-results.json",{"rows":rows,"role":"development_only_conditional_reference_not_correctness"})
 metrics={}
 for name in ["knee_descent_degrees","hip_descent_degrees","bottom_flexion_degrees","hip_knee_progress_unitless","torso_thigh_descent_degrees"]:
  v=[min(x["rms_native_units"] for x in r["description"]["source_balanced_component_minima"].get(name,[])) for r in rows if r["description"]["source_balanced_component_minima"].get(name)]
  metrics[name]={"query_coverage":len(v),"median_nearest_native_units":statistics.median(v) if v else None}
 old=json.loads((root/"runs/DC-040/bodyweight-pilot/summary.json").read_text())
 report={"role":"teaching_led_positive_descent_feasibility_not_validated_coach",
  "reference_cycles":len(model.base.samples),"reference_recordings":len({s["recording_group"] for s in model.base.samples}),
  "accepted_reference_cycles":sum(s["role"]=="accepted_reference_development" for s in model.base.samples),
  "provisional_reference_cycles":sum(s["role"]!="accepted_reference_development" for s in model.base.samples),
  "development_query_cycles":len(rows),"development_recordings":5,
  "stance_conditioned_queries":sum(r["description"]["stance_conditioning"]=="observed_signature_pareto_front" for r in rows),
  "unconditioned_queries_due_to_foot_support":sum(r["description"]["stance_conditioning"]!="observed_signature_pareto_front" for r in rows),
  "conditional_range_candidates":sum(bool(r["eligible_candidates"]) for r in rows),
  "movement_cues":sum(bool(r["session"]["pt_cues"]) for r in rows),
  "eligibility_reasons":dict(collections.Counter(r["candidate_eligibility_reason"] for r in rows)),
  "phase_profile_metrics":metrics,"prefix_checks":checks,"save_load_exact_rows":len(rows),
  "before":{"phase_RMS_already_available":True,"joint_excursions_already_available":True,
   "stance_conditioned_reference_selection":False,"separate_descent_amplitude_and_own_range_progress":False,
   "movement_cues":old["anatomical_or_movement_correction_events"],"framing_cues":old["framing_setup_cue_events"]},
  "after":{"stance_context_conditioning":"native_unit_Pareto_front_when_supported",
   "descent_bottom_joint_residuals":"separate_bilateral_amplitude_progress_and_torso_context",
   "primary_teaching_evidence":"DC0437videos3groups;B02,B05withcontextualN15,G03,G05",
   "movement_cues":0,"framing_policy":"DC040unchanged,separate_opt_in_component"},
  "cross_metric_RMS_is_not_accuracy_gain":True,"w12_used":False,"optimizer_runs":0,"new_pose_inference":0,
  "teaching_evidence_sha256":sha(audit),"existing_primary_reference_selection_sha256":sha(selection_path),"input_events_sha256":sha(ep),"source_bank_sha256":sha(source),
  "new_model_sha256":sha(a.output_dir/"descent-reference-model.json"),
  "code_sha256":{x:sha(root/x) for x in ["mirrorcoach/teaching_descent.py","scripts/teaching_descent_replay.py","tests/test_teaching_descent.py"]},
  "limits":"Stance signatures and angular features are estimates,not calibrated biomechanics. Existing sample stance class,view/body matching and numerical range-action validation remain incomplete. Descriptions are not faults;no lower-always-better or injury score."}
 write(a.output_dir/"summary.json",report)
 print(json.dumps({k:v for k,v in report.items() if k not in ["code_sha256","limits","before","after"]},indent=2))
 print("elapsed_seconds",time.perf_counter()-start)

if __name__=="__main__":main()
