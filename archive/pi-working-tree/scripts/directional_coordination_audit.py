"""Fixed DC041 development measurement audit; no fit, inference or cue changes."""
import argparse, hashlib, json, subprocess, time
from pathlib import Path
import numpy as np
from mirrorcoach.directional_coordination import (
    bend_plane_proxy, frame_support, projected_axis_length,
    orientation_error_bound, rigid_segment_error_lower_bound)
from scripts.articulated_pose_feasibility import validate_output_location

SOURCES = [
 ("marine-bodyweight","dc006/marine-bodyweight","dc006/review/marine-bodyweight.mp4"),
 ("mmfit-w16","dc010/mmfit-w16-world","dc010/mmfit-w16-squats-crop.mp4"),
 ("mmfit-w02","dc030/w02-world","dc030/w02.mp4"),
 ("mmfit-w19","dc030/w19-world","dc030/w19.mp4"),
 ("mmfit-w01","dc030/w01-world","dc030/w01.mp4")]
LEGS={"left":[23,25,27,29,31],"right":[24,26,28,30,32]}

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v): p.write_text(json.dumps(v,indent=2,allow_nan=False)+"\n")
def stats(v):
 v=np.asarray(v,dtype=float);v=v[np.isfinite(v)]
 return {"n":len(v),"min":float(v.min()) if len(v) else None,
         "median":float(np.median(v)) if len(v) else None,
         "max":float(v.max()) if len(v) else None}

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--root",type=Path,required=True);p.add_argument("--output-dir",type=Path,required=True)
 a=p.parse_args();validate_output_location(a.root,a.output_dir)
 if a.output_dir.exists(): raise FileExistsError("Preserve previous audit")
 a.output_dir.mkdir(parents=True);started=time.perf_counter()
 root=a.root;private=root/"benchmarks/private/offline"
 eventpath=root/"runs/DC-040/bodyweight-pilot/development-events.json"
 events=json.loads(eventpath.read_text())["events"]
 bundle=root/"runs/DC-040/bodyweight-pilot/standard-bodyweight-bundle.json"
 if sha(bundle)!="bd7882fafc7b0ca6669d13fe0a08d4cea61bdc6626c3dabe3595c9d27fba2458":
  raise ValueError("DC040 bundle changed")
 frozen=list((root/"benchmarks/offline-results/DC-036").rglob("*.json"))
 before={str(x.relative_to(root)):sha(x) for x in frozen}
 rows=[];cycles=[];total=0
 for sid,folder,video in SOURCES:
  cache=private/folder/"world-cache.npz";meta=cache.with_name("world-cache-metadata.json")
  m=json.loads(meta.read_text());vid=private/video
  if sha(cache)!=m["cache_sha256"] or sha(vid)!=m["contract"]["video_sha256"]:
   raise ValueError("Cache/video source identity mismatch")
  probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
   "-show_entries","stream=width,height","-of","json",str(vid)],text=True))["streams"][0]
  width,height=int(probe["width"]),int(probe["height"])
  with np.load(cache,allow_pickle=False) as d: w=d["world"];im=d["image"];ts=d["seconds"]
  total+=len(ts);legdata={};summary={}
  for leg,ids in LEGS.items():
   supported=np.array([frame_support(x,y,ids) for x,y in zip(w,im)])
   angle=np.full(len(ts),np.nan);pixels=np.full(len(ts),np.nan)
   bounds={str(e):np.full(len(ts),np.nan) for e in (.001,.005,.01)}
   for j in np.flatnonzero(supported):
    pts=w[j,ids,:3];r=bend_plane_proxy(*pts)
    if r["angle_degrees"] is not None: angle[j]=r["angle_degrees"]
    pixels[j]=projected_axis_length(im[j],ids[-2],ids[-1],width=width,height=height)
    for e in (.001,.005,.01):
     b=bend_plane_proxy(*pts,positional_error_upper=e)["error_bound_degrees"]
     if b is not None: bounds[str(e)][j]=b
   legdata[leg]={"support":supported,"angle":angle,"pixels":pixels}
   summary[leg]={"supported_frames":int(supported.sum()),"proxy_degrees":stats(angle),
    "projected_foot_pixels":stats(pixels),
    "hypothetical_world_coordinate_upper_bound_diagnostics":{
     e:stats(v) for e,v in bounds.items()},
    "hypothetical_pixel_endpoint_error_diagnostics":{
     str(e):stats([np.nan if (v:=orientation_error_bound(x,2*e)) is None else v
                   for x in pixels[np.isfinite(pixels)]]) for e in (1,2,4)}}
  source_events=[e for e in events if e["source_id"]==sid]
  complete=0
  for e in source_events:
   q=e["query"];anchors=q["anchor_times_seconds"];start,end=anchors[0],anchors[-1]
   if end>e["last_input_seconds"]+1e-8: raise ValueError("Future evidence")
   indices=np.flatnonzero((ts>=start-1e-8)&(ts<=end+1e-8))
   if len(indices)<2: raise ValueError("Empty past cycle")
   cr={"cycle_id":e["cycle_id"],"source_id":sid,"start":start,"end":end,
       "available_at":e["last_input_seconds"],"all_frames_past_event":True,"legs":{},
       "target_coordination_status":"abstain_missing_independent_support_plane_frame_and_error_upper_bound",
       "proposed_movement_action":None}
   both=True
   for leg,ids in LEGS.items():
    supported=legdata[leg]["support"][indices]
    both &= bool(supported.all())
    lengths=[]
    for x,y in [(ids[0],ids[1]),(ids[1],ids[2])]:
     visible=[j for j in indices if frame_support(w[j],im[j],[x,y])]
     ls=np.linalg.norm(w[visible,x,:3]-w[visible,y,:3],axis=1)
     lengths.append(rigid_segment_error_lower_bound(ls) if len(ls)>=2 else None)
    cr["legs"][leg]={"all_cycle_frames_visible_in_frame":bool(supported.all()),
     "supported_frames":int(supported.sum()),"total_cycle_frames":len(indices),
     "proxy_degrees":stats(legdata[leg]["angle"][indices]),
     "necessary_positional_error_lower_bounds_estimated_units":lengths,
     "lower_bound_is_not_accuracy_certificate":True}
   phase_rows=[]
   for anchor,phase in zip(anchors,q["phase_names"]):
    # Closest real cached frame, never future to the event clock; no fabricated pose.
    j=min(indices,key=lambda j:abs(float(ts[j])-anchor))
    phase_rows.append({"phase":phase,"requested_anchor_seconds":anchor,
     "cached_frame_index":int(j),"cached_seconds":float(ts[j]),
     "anchor_offset_seconds":float(ts[j]-anchor),
     "legs":{leg:{"supported":bool(v["support"][j]),
       "proxy_degrees":float(v["angle"][j]) if np.isfinite(v["angle"][j]) else None,
       "projected_foot_pixels":float(v["pixels"][j]) if np.isfinite(v["pixels"][j]) else None}
       for leg,v in legdata.items()},
     "calibrated_directional_action":None})
   cr["phase_evidence"]=phase_rows
   complete+=int(both);cycles.append(cr)
  rows.append({"source_id":sid,"source_dimensions":[width,height],"video_sha256":sha(vid),
   "cache_sha256":sha(cache),"metadata_sha256":sha(meta),"frames":len(ts),
   "cycles":len(source_events),"both_legs_all_cycle_frames_supported":complete,"legs":summary,
   "independent_support_plane_present":False,"justified_coordinate_error_upper_bound_present":False,
   "calibration_audit_scope":"Cached contracts contain video/extractor/model metadata, no independently calibrated support plane or validated coordinate upper error budget"})
 if total!=1184 or len(cycles)!=32: raise ValueError("Preregistered scope changed")
 after={str(x.relative_to(root)):sha(x) for x in frozen}
 if before!=after: raise ValueError("Frozen evaluation changed")
 # Deterministic summary excludes elapsed time; repeat run must match.
 report={"role":"development_observability_audit_not_accuracy_or_training",
  "sources":rows,"frames":total,"cycles":len(cycles),
  "fully_visible_bilateral_cycles":sum(x["both_legs_all_cycle_frames_supported"] for x in rows),
  "new_movement_actions":0,"coordination_action_supported":False,
  "missing_gate":"Independent support-plane/registered temporal frame and validated coordinate-error upper bound; then check positive instruction/action mapping and stable-foot assumptions",
  "hypothetical_budgets_are_not_calibrated":True,"bone_length_lower_bound_not_upper":True,
  "no_w12_outcomes_loaded":True,"frozen_w12_files_sha256":before,
  "dc040_bundle_sha256":sha(bundle),"events_sha256":sha(eventpath),
  "source_code_sha256":{s:sha(root/s) for s in [
   "mirrorcoach/directional_coordination.py","scripts/directional_coordination_audit.py",
   "tests/test_directional_coordination.py"]}}
 write(a.output_dir/"summary.json",report);write(a.output_dir/"cycle-evidence.json",{"cycles":cycles})
 print(json.dumps({"frames":total,"cycles":len(cycles),
  "fully_visible_bilateral_cycles":report["fully_visible_bilateral_cycles"],
  "new_movement_actions":0,"seconds":time.perf_counter()-started,
  "per_source":[{"source":r["source_id"],"dimensions":r["source_dimensions"],
   "both_legs_complete_cycles":r["both_legs_all_cycle_frames_supported"],
   "supported_leg_frames":{k:v["supported_frames"] for k,v in r["legs"].items()}} for r in rows]},indent=2))

if __name__=="__main__": main()
