"""Fixed existing-development replay of opt-in personal projected return target."""
import argparse,hashlib,json,time,collections
from pathlib import Path
import numpy as np
from mirrorcoach.standing_return import make_baseline,StandingReturnSession,MARGIN
from mirrorcoach.bodyweight_mode import OBSERVED_CONTEXT
from scripts.directional_coordination_audit import SOURCES
from scripts.articulated_pose_feasibility import validate_output_location

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+"\n")

def replay(baseline,frames):
 s=StandingReturnSession(baseline)
 return [s.update(f,context=OBSERVED_CONTEXT,declared_fixed_view=True,source=baseline["source"]) for f in frames]

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,required=True);p.add_argument("--output-dir",type=Path,required=True)
 a=p.parse_args();validate_output_location(a.root,a.output_dir)
 if a.output_dir.exists():raise FileExistsError("Preserve previous run")
 a.output_dir.mkdir(parents=True);start=time.perf_counter()
 root=a.root;private=root/"benchmarks/private/offline"
 events=json.loads((root/"runs/DC-040/bodyweight-pilot/development-events.json").read_text())["events"]
 audit=json.loads((root/"runs/DC-041/phase-audit/summary.json").read_text());byid={v["source_id"]:v for v in audit["sources"]}
 sources=[];allrows=[];prefix=0
 for sid,folder,_ in SOURCES:
  cache=private/folder/"world-cache.npz";meta=json.loads(cache.with_name("world-cache-metadata.json").read_text())
  if sha(cache)!=meta["cache_sha256"] or meta["contract"]["video_sha256"]!=byid[sid]["video_sha256"]:raise ValueError("Source cache identity mismatch")
  with np.load(cache,allow_pickle=False) as d:w=d["world"];im=d["image"];ts=d["seconds"]
  first=sorted([e for e in events if e["source_id"]==sid and e["input_role"]=="reference_development"],key=lambda e:e["last_input_seconds"])
  record={"source":sid,"video_sha256":meta["contract"]["video_sha256"],"cache_sha256":sha(cache),
   "frames":len(ts),"source_role":"positive_reference_development" if first else "framing_control_not_positive_reference",
   "view_evidence":"Explicit fixed source-camera development assumption from existing recording/review context; not a learned camera-stability classifier",
   "gate_status":"no_previous_positive_standing_endpoint","eligible_frames":0,"events":[],"cues":[]}
  if not first:sources.append(record);continue
  end=first[0]["query"]["anchor_times_seconds"][-1]
  inds=np.flatnonzero((ts>=end-.125-1e-8)&(ts<=end+1e-8))
  fs=[{"seconds":float(ts[i]),"world":w[i],"image":im[i]} for i in inds]
  width,height=byid[sid]["source_dimensions"]
  try:
   b=make_baseline(fs,source=record["video_sha256"],width=width,height=height,
    standing_evidence="Existing positive cycle endpoint "+first[0]["cycle_id"]+"; generated phase proposal, not new expert timestamp or anatomical target")
  except ValueError as e:
   record["gate_status"]="baseline_rejected:"+str(e);sources.append(record);continue
  remaining=np.flatnonzero(ts>b["available_at"])
  fs=[{"seconds":float(ts[i]),"world":w[i],"image":im[i]} for i in remaining]
  result=replay(b,fs)
  for count in sorted({1,len(fs)//2,len(fs)}):
   if count and replay(b,fs[:count])!=result[:count]:raise ValueError("Future prefix leakage")
   prefix+=1
  restored=replay(json.loads(json.dumps(b)),fs)
  if restored!=result:raise ValueError("Saved baseline replay mismatch")
  record.update(gate_status="provisional_baseline_established",baseline=b,
   eligible_frames=sum(r["eligible"] for r in result),
   rejection_counts=dict(collections.Counter(r["reason"] for r in result if not r["eligible"])),
   observed_states=dict(collections.Counter(r.get("state",r["reason"]) for r in result)),
   events=[r for r in result if r["event"]],cues=[r for r in result if r["cue"]])
  sources.append(record)
  allrows.append({"source_id":sid,"rows":result})
 report={"role":"development_personal_projected_completion_not_validated_anatomical_coach",
  "sources":sources,"cached_frames":sum(r["frames"] for r in sources),
  "eligible_frames":sum(r["eligible_frames"] for r in sources),
  "turnaround_events":sum(len(r["events"]) for r in sources),
  "unreturned_target_candidates":sum(bool(v["event"]["candidate"]) for r in sources for v in r["events"]),
  "cue_events":sum(len(r["cues"]) for r in sources),"prefix_checks":prefix,
  "new_inference_or_fit":False,"w12_used":False,
  "parameters_frozen_before_replay":{"coordinate_margin_leg_units":MARGIN,"fixed_baseline_pixel_scale":True,"projected_length_is_stability_gate":False,"turn_confirmation_frames":3,"smoothing_frames":3,"separate_event_confirmations":2,"cooldown_seconds":8},
  "limitations":"Assisted positive endpoint and fixed-view context; image-space target is not anatomical lockout, depth prescription or injury risk. Thresholds provisional engineering assumptions, not validated technique tolerances.",
  "code_sha256":{p:sha(root/p) for p in ["mirrorcoach/standing_return.py","scripts/standing_return_replay.py","tests/test_standing_return.py"]}}
 write(a.output_dir/"summary.json",report);write(a.output_dir/"frame-results.json",allrows)
 print(json.dumps({k:v for k,v in report.items() if k not in ("sources","code_sha256")},indent=2))
 for r in sources:print(r["source"],r["gate_status"],"eligible",r["eligible_frames"],"events",len(r["events"]),"cues",len(r["cues"]),r.get("rejection_counts"),r.get("observed_states"))
 print("elapsed_seconds",time.perf_counter()-start)

if __name__=="__main__":main()
