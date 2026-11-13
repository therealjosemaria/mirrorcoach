"""Apply existing posture criteria to the new native-frame pose cache."""
import json,sys,statistics,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'benchmarks/training-runs/2026-11-06/reference-posture-run-v1')]
from features import extract
from mirrorcoach.stance_reference import measure as stance_measure
from mirrorcoach.stance_response import assess as stance_assess
from mirrorcoach.locked_hip_leg import LockedHipLeg
from mirrorcoach.hip_response import assess as hip_assess
from mirrorcoach.torso_response import assess_regions
from mirrorcoach.reference_posture import ReferencePostureModel

SIZE=[640,360]
RULES=dict(minimum_visibility=.8,image_margin_pixels=2,minimum_segment_pixels=10)
STANCE_RULES=dict(minimum_visibility=.6,minimum_shoulder_span_pixels=20,minimum_ankle_span_pixels=10)
BANK_SHA='6950ba79483915c595fdfe214e1b6e1afa794e8774febc16e18f7ccbd4764a74'
def unavailable(component,eid,reason):
    return dict(component=component,relation='unavailable',evidence_id=eid,reason=reason)
def view_at(t):return 'front' if t<35.6 else 'transition' if t<37.2 else 'side'
def main():
    source=json.loads((HERE/'CONTRACT.json').read_text())['source']
    bank=ReferencePostureModel.load(ROOT/'benchmarks/private/reference-posture-run-v1/candidate/model.json',BANK_SHA)
    target=json.loads((ROOT/'benchmarks/training-runs/2026-11-04/stance-reference-run-v2/reference.json').read_text())['measurement']['ratio']
    rows=[json.loads(s) for s in (HERE/'POSE.jsonl').read_text().splitlines()]
    setup=[];placement=None;leg=None;anchor=None;previous=None;out=[]
    for row in rows:
        started=time.perf_counter();t=row['end'];p=row['points'];view=view_at(t);eid=f'washington:{t:.6f}'
        result=dict(end=t,native_index=row['native_index'],view=view,points=p,assessments=[],geometry={},processing_seconds=row['processing_seconds'])
        stance=unavailable('stance',eid,'not_front_view')
        if view=='front':
            current=stance_measure(p,SIZE,STANCE_RULES);result['geometry']['stance_current']=current
            if placement is None and current['observable']:
                setup.append(dict(time=t,**current))
                if len(setup)==3:
                    placement=dict(ratio=statistics.median(x['ratio'] for x in setup),confirmed_at=t,setup=setup.copy())
            if placement is not None:
                stance=stance_assess(placement['ratio']/target,reference_id='royal-navy-selected-stance-v2',evidence_id=eid,
                    lower=.9,upper=1.1,observable=True,comparable_view=True,placement_confirmed=True)
                stance.update(continuity='reviewed_planted_setup_until_view_change',placement_confirmed_at=placement['confirmed_at'])
                result['geometry']['stance']=dict(current_ratio=current.get('ratio'),retained_ratio=placement['ratio'],
                    target_ratio=target,relative_width=placement['ratio']/target,accepted_relative=[.9,1.1])
        hip=unavailable('hips',eid,'not_admitted_side_lowering');torso=unavailable('torso',eid,'not_compatible_side_reference')
        if view=='side' and p is not None:
            if leg is None:
                try:
                    proposed=LockedHipLeg(p,SIZE,RULES)
                    if proposed.setup_measurement['knee_internal_degrees']>=150:leg=proposed
                except ValueError:pass
            if leg is not None:
                m=leg.measure(p,SIZE);result['geometry']['hip_measurement']=m;result['geometry']['locked_leg']=leg.side
                if m['observable']:
                    if m['knee_internal_degrees']>=150:
                        anchor=dict(m,time=t)
                    elif (anchor is not None and previous is not None and previous.get('observable')
                        and m['knee_internal_degrees']<previous['knee_internal_degrees']
                        and m['hip_y_pixels']-anchor['hip_y_pixels']>=3):
                        hip=hip_assess(anchor,m,facing='image_left',phase='lowering',reference_id='hip-start-source-guidance-v1',
                            evidence_id=eid,context_compatible=True,minimum_bend=10)
                        result['geometry']['hip_anchor']=anchor
                    previous=m
                else:previous=None
                try:
                    f=extract(p,SIZE,facing='image_left',side=leg.side)
                    query=dict(f,context='unloaded-bodyweight-nearside-bottom-v1',family=source['family'])
                    result['geometry']['features']=f
                    assessed=bank.assess_bottom(query);result['geometry']['torso_bank']=assessed
                    assert all(n['family']!=source['family'] for n in assessed['neighbours'])
                    intervals=assessed.get('accepted_intervals')
                    if intervals and 0<=f['torso_degrees']<90:
                        ref=dict(id='torso-bank-'+BANK_SHA[:8],exercise='bodyweight_squat',view_context='side',position_context='comparable_reference_pose',
                            accepted_intervals=intervals)
                        torso=assess_regions(f['torso_degrees'],ref,evidence_id=eid,view_context='side',position_context='comparable_reference_pose')
                except ValueError as error:result['geometry']['torso_unavailable']=str(error)
        result['assessments']=[stance,hip,torso]
        result['processing_seconds']+=time.perf_counter()-started
        out.append(result)
    with (HERE/'MEASUREMENTS.json').open('x') as f:json.dump(out,f,indent=2,allow_nan=False);f.write('\n')
    summary=dict(samples=len(out),pose_found=sum(r['points'] is not None for r in out),stance_setup=placement,
        counts={c:{k:sum(a['relation']==k for r in out for a in r['assessments'] if a['component']==c)
               for k in ('inside','below','above','unavailable')} for c in ('stance','hips','torso')})
    with (HERE/'MEASUREMENT_SUMMARY.json').open('x') as f:json.dump(summary,f,indent=2);f.write('\n')
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
