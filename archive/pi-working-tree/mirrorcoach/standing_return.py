"""Opt-in projected personal target completion; not anatomical form validation."""
import math
import numpy as np
from .bodyweight_mode import OBSERVED_CONTEXT
from .directional_coordination import frame_support
from .coaching_session import CoachingSession

IDS=[23,24,25,26,27,28,29,30,31,32]
MARGIN=.05
CUE="Return to your starting standing position before the next squat."


def descriptor(image,width,height):
    a=np.asarray(image,dtype=float)
    if a.shape!=(33,4) or not np.isfinite(a[IDS]).all():
        raise ValueError("Finite image lower-body points required")
    xy=a[:,:2]*[width,height]
    scale=sum(float(np.linalg.norm(xy[x]-xy[y])) for x,y in
              [(23,25),(25,27),(24,26),(26,28)])/2
    if scale<=1e-9:raise ValueError("Nondegenerate projected legs required")
    ankles=xy[[27,28]].mean(axis=0)
    return (xy[[23,24,25,26,27,28]]-ankles)/scale,scale,xy[[27,28]],xy


def make_baseline(frames, *, source,width,height,standing_evidence):
    """Explicit prior standing-end evidence, not automatic neutral-pose discovery."""
    if not source or not standing_evidence or len(frames)<3:
        raise ValueError("Three source-bound standing frames and provenance required")
    times=[f["seconds"] for f in frames]
    if any(not math.isfinite(t) or t<0 for t in times) or any(b<=a for a,b in zip(times,times[1:])) or times[-1]-times[0]>.25:
        raise ValueError("Short increasing standing window required")
    values=[]
    for f in frames:
        if not frame_support(f["world"],f["image"],IDS):
            raise ValueError("Baseline relevant lower-body points must be visible")
        values.append(descriptor(f["image"],width,height))
    coords=np.array([v[0] for v in values]);scale=float(np.median([v[1] for v in values]))
    coords=np.array([v[0]*v[1]/scale for v in values])
    target=np.median(coords,axis=0);spread=np.max(np.abs(coords-target),axis=0)
    if np.max(spread)>MARGIN or np.ptp([v[1] for v in values])>.1*scale:
        raise ValueError("Unstable standing baseline")
    return {"source":source,"width":width,"height":height,
            "available_at":times[-1],"target":target.tolist(),
            "band":(spread+MARGIN).tolist(),"scale":scale,
            "feet":np.median([v[3][[29,30,31,32]] for v in values],axis=0).tolist(),
            "standing_evidence":standing_evidence,"role":"provisional_personal_projected_target_not_safe_form"}


class StandingReturnSession:
    def __init__(self,baseline):
        self.b=baseline;self.clock=baseline["available_at"];self.queue=[]
        self.state="waiting";self.bottom=0.;self.top=0.;self.returned=False;self.turn=0
        self.arbiter=CoachingSession(confirmations=2,reminder_seconds=8.)
        self.events=0

    def _reset_motion(self):
        self.queue=[];self.state="waiting";self.bottom=0.;self.top=0.;self.returned=False;self.turn=0
        self.arbiter.streaks={}

    def update(self,frame, *, context,declared_fixed_view,source):
        t=frame["seconds"]
        if source!=self.b["source"]:raise ValueError("Separate source session required")
        if not isinstance(t,(int,float)) or isinstance(t,bool) or not math.isfinite(t) or t<=self.clock:
            raise ValueError("Strictly increasing finite current clock required")
        gap=t-self.clock;self.clock=t
        reason=None
        if context!=OBSERVED_CONTEXT:reason="wrong_or_unknown_selected_task"
        elif declared_fixed_view is not True:reason="unconfirmed_fixed_view"
        elif gap>.25:reason="observation_gap"
        elif not frame_support(frame["world"],frame["image"],IDS):reason="missing_visible_lower_body"
        if reason:
            self._reset_motion()
            return {"seconds":t,"eligible":False,"reason":reason,"event":None,"cue":None}
        coords,scale,ankles,xy=descriptor(frame["image"],self.b["width"],self.b["height"])
        # Fixed personal pixel scale: current projected bone length varies with flexion.
        coords=coords*scale/self.b["scale"]
        if np.max(np.linalg.norm(xy[[29,30,31,32]]-self.b["feet"],axis=1))/self.b["scale"]>MARGIN:
            self._reset_motion()
            return {"seconds":t,"eligible":False,"reason":"stationary_foot_endpoint_gate","event":None,"cue":None}
        self.queue.append(coords);self.queue=self.queue[-3:]
        if len(self.queue)<3:
            return {"seconds":t,"eligible":True,"reason":"causal_smoothing_warmup","event":None,"cue":None}
        smoothed=np.mean(self.queue,axis=0);target=np.array(self.b["target"])
        displacement=float(np.mean(smoothed[:2,1]-target[:2,1]))
        at_target=bool((np.abs(smoothed-target)<=self.b["band"]).all())
        event=None;cue=None
        if self.state=="waiting":
            if displacement>MARGIN:
                self.state="lowering";self.bottom=displacement
        elif self.state=="lowering":
            self.bottom=max(self.bottom,displacement)
            if self.bottom-displacement>MARGIN:
                self.state="rising";self.top=displacement;self.returned=at_target;self.turn=0
        elif self.state=="rising":
            self.top=min(self.top,displacement);self.returned|=at_target
            self.turn=self.turn+1 if displacement-self.top>MARGIN else 0
            if self.turn>=3:
                candidate=None
                if not self.returned:
                    candidate={"component":"personal_target_completion","action_id":"standing_return",
                       "kind":"reference_adjustment","priority":1,"text":CUE,
                       "anatomical_correctness_claim":False,"injury_claim":False,
                       "evidence":{"source":source,"baseline_available_at":self.b["available_at"],
                        "current_time":t,"near_top_projected_displacement":self.top,
                        "new_lowering_displacement":displacement-self.top,
                        "role":"experimental_projected_target_completion_requires_review"}}
                result=self.arbiter.update({"source_video_sha256":source,"last_input_seconds":t,
                  "status":"experimental_target_completion","knee_range":{"measurement_status":"ready"},
                  "evidence_plan":{"numeric_emitted_at_seconds":t},
                  "action_candidates":[candidate] if candidate else []})
                self.events+=1
                event={"index":self.events,"returned_to_projected_target":self.returned,
                       "candidate":candidate,"session":result}
                cue=result["narration"] or None
                self.state="lowering";self.bottom=displacement;self.turn=0
        return {"seconds":t,"eligible":True,"reason":"projected_task_observation",
                "state":self.state,"projected_pelvis_descent":displacement,
                "at_target":at_target,"projected_leg_scale_ratio_diagnostic":scale/self.b["scale"],"event":event,"cue":cue}
