"""Synthetic completion mechanics only, not real cue usefulness labels."""
import copy
import numpy as np
import pytest
from mirrorcoach.standing_return import make_baseline,StandingReturnSession,CUE,descriptor
from mirrorcoach.bodyweight_mode import OBSERVED_CONTEXT

def frame(t,theta=0,shift=(0,0),scale=1):
    a=np.full((33,4),.5);a[:,3]=1
    for hip,knee,ankle,heel,toe,x in [(23,25,27,29,31,.35),(24,26,28,30,32,.65)]:
        a[ankle,:2]=[x,.8];a[knee,:2]=[x+.3*540/960*np.sin(theta),.8-.3*np.cos(theta)]
        a[hip,:2]=[x,.8-.6*np.cos(theta)]
        a[heel,:2]=[x-.02,.82];a[toe,:2]=[x+.04,.82]
    a[:,:2]=a[:,:2]*scale+shift
    return {"seconds":t,"image":a,"world":a.copy()}

def baseline(**kwargs):
    return make_baseline([frame(t,**kwargs) for t in (0,.0625,.125)],source="person",
                         width=960,height=540,standing_evidence="synthetic positive target")

def run(minimum=.5,cycles=7,context=None,view=True,change=None,**kwargs):
    s=StandingReturnSession(baseline(**kwargs));out=[];t=.125
    for _ in range(cycles):
        path=np.r_[np.linspace(minimum,1.0,10),np.linspace(1.0,minimum,10)]
        for theta in path:
            t+=.0625;f=frame(t,theta,**kwargs)
            if change:change(f)
            out.append(s.update(f,context=OBSERVED_CONTEXT if context is None else context,declared_fixed_view=view,source="person"))
    return out

def test_repeated_incomplete_target_has_one_action_after_distinct_events():
    rows=run();ev=[r for r in rows if r["event"]];cues=[r for r in rows if r["cue"]]
    assert len(ev)>=2 and len(cues)>=1
    assert all(r["cue"]==CUE for r in cues)
    assert ev[0]["cue"] is None
    assert all(b["seconds"]-a["seconds"]>=8 for a,b in zip(cues,cues[1:]))
    assert all(len(r["event"]["session"]["pt_cues"])<=1 for r in ev)

def test_completed_positive_motion_never_cues():
    rows=run(minimum=0)
    assert any(r["event"] for r in rows)
    assert not any(r["cue"] for r in rows)
    assert all(r["event"]["returned_to_projected_target"] for r in rows if r["event"])

@pytest.mark.parametrize("field,value",[("range_mode","pulses"),("range_mode","partial"),("loading","weighted"),("intentional_drill","hold"),("exercise","unknown")])
def test_excluded_contexts_abstain(field,value):
    c=dict(OBSERVED_CONTEXT);c[field]=value
    assert not any(r["cue"] or r["event"] for r in run(context=c))

def test_unknown_view_and_occluded_points_cannot_cue():
    assert not any(r["cue"] for r in run(view=False))
    def hide(f):f["image"][31,3]=.1
    rows=run(change=hide)
    assert all(not r["eligible"] for r in rows)

def test_clipped_or_camera_moving_evidence_abstains():
    def clip(f):f["image"][31,0]=1.1
    assert all(not r["eligible"] for r in run(change=clip))
    def move(f):f["image"][:,:2]+=[.1,0]
    assert all(not r["eligible"] for r in run(change=move))

def test_static_transform_preserves_behavior():
    original=run();transformed=run(scale=.7,shift=(.1,.1))
    assert [r["cue"] for r in original]==[r["cue"] for r in transformed]
    assert [bool(r["event"]) for r in original]==[bool(r["event"]) for r in transformed]

def test_prefix_replay_is_exact():
    frames=[frame(.125+i/16,.5+.25*(1-np.cos(i*.3))) for i in range(1,150)]
    def replay(fs):
        s=StandingReturnSession(baseline())
        return [s.update(f,context=OBSERVED_CONTEXT,declared_fixed_view=True,source="person") for f in fs]
    whole=replay(frames)
    assert replay(frames[:53])==whole[:53]

def test_duplicate_clock_wrong_source_and_future_baseline():
    s=StandingReturnSession(baseline())
    with pytest.raises(ValueError):s.update(frame(.1),context=OBSERVED_CONTEXT,declared_fixed_view=True,source="person")
    with pytest.raises(ValueError):s.update(frame(.2),context=OBSERVED_CONTEXT,declared_fixed_view=True,source="other")

def test_baseline_requires_visible_stable_positive_target():
    frames=[frame(t) for t in (0,.0625,.125)]
    frames[0]["image"][31,3]=.2
    with pytest.raises(ValueError):make_baseline(frames,source="person",width=960,height=540,standing_evidence="synthetic")
    with pytest.raises(ValueError):make_baseline([frame(t) for t in (0,.1,.5)],source="person",width=960,height=540,standing_evidence="synthetic")

def test_small_noisy_standing_motion_never_becomes_reversal_event():
    s=StandingReturnSession(baseline());rng=np.random.default_rng(42)
    for i in range(1,100):
        f=frame(.125+i/16);f["image"][:,:2]+=rng.uniform(-.001,.001,(33,2))
        r=s.update(f,context=OBSERVED_CONTEXT,declared_fixed_view=True,source="person")
        assert r["cue"] is None and r["event"] is None

def test_fixed_camera_projection_change_is_not_leg_length_or_camera_error():
    # A rigid 3D segment turning into depth shortens its 2D projection.
    angles=np.linspace(0,1.0,30)
    bone=np.array([[0,.3*np.cos(t),.3*np.sin(t)] for t in angles])
    np.testing.assert_allclose(np.linalg.norm(bone,axis=1),.3)
    assert np.ptp(np.linalg.norm(bone[:,:2],axis=1))/.3>.1
    s=StandingReturnSession(baseline());rows=[];t=.125
    for _ in range(7):
        for theta in np.r_[np.linspace(.5,1.,10),np.linspace(1.,.5,10)]:
            t+=.0625;f=frame(t,theta)
            # Frontal orthographic projection: knee travels in depth, not image x.
            for k,a in [(25,27),(26,28)]:f["image"][k,0]=f["image"][a,0]
            rows.append(s.update(f,context=OBSERVED_CONTEXT,declared_fixed_view=True,source="person"))
    assert all(r["eligible"] for r in rows)
    assert any(r["cue"] for r in rows)
    assert min(r.get("projected_leg_scale_ratio_diagnostic",1) for r in rows)<.8

def test_evidence_gap_resets_candidate_confirmation():
    s=StandingReturnSession(baseline())
    r=s.update(frame(1,.5),context=OBSERVED_CONTEXT,declared_fixed_view=True,source="person")
    assert not r["eligible"] and r["reason"]=="observation_gap"
    assert not s.arbiter.streaks

def test_current_speech_occupancy_blocks_new_completion_voice():
    s=StandingReturnSession(baseline());s.arbiter.busy_until=100
    t=.125;events=[]
    for _ in range(5):
        for theta in np.r_[np.linspace(.5,1,10),np.linspace(1,.5,10)]:
            t+=1/16
            r=s.update(frame(t,theta),context=OBSERVED_CONTEXT,declared_fixed_view=True,source="person")
            if r["event"]:events.append(r)
            assert r["cue"] is None
    assert len(events)>=2
