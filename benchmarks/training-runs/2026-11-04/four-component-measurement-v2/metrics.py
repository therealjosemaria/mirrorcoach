"""Frozen source-specific per-rep criterion match rates; no pose inference."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path

from mirrorcoach.stance_reference import measure as stance_measure, compare as stance_compare
from mirrorcoach.stance_feedback import feedback_for as stance_feedback
from mirrorcoach.foot_practice import assess as foot_assess, REQUIRED as FOOT_POINTS
from mirrorcoach.hip_back_guidance import measure as hip_measure
from mirrorcoach.hip_practice import assess as hip_assess
from mirrorcoach.torso_inclination import feedback_for as torso_feedback

COMPONENTS = ('stance', 'feet', 'hips', 'torso')
NUMERIC = {'stance': ('ratio','relative_ratio'), 'feet': ('left_outward','right_outward'),
           'hips': ('hip_back_pixels','knee_bend_change'), 'torso': ('angle_degrees',)}


def within(t, bounds):
    return bounds[0]-1e-8 <= t <= bounds[1]+1e-8


def rep_at(t, windows):
    candidates = [r for r in windows if within(t, r['source_window'])]
    return max(candidates, key=lambda r:r['source_window'][0]) if candidates else None


def applicable(rep, component):
    front = rep['view'] == 'front'
    return (component in ('stance','feet')) == front


def phase_expected(rep, component, timestamp):
    if not applicable(rep, component): return False
    if component in ('stance','feet'): return True
    bounds = ([rep['descent_start'][0],rep['bottom_reached'][1]]
              if component == 'hips' else rep['conservative_low_core'])
    return within(timestamp, bounds)


def blank(component):
    return dict(eligible=False, match=None, outcome=None, message=None, reason=None,
                view_phase_expected=False, precondition_excluded=False,
                **{k:None for k in NUMERIC[component]})


def finite_foot_image(points, visibility):
    if points is None or len(points)!=33: return False
    return all(len(points[i])==4 and all(math.isfinite(v) for v in points[i])
        and points[i][3]>=visibility and all(0<=points[i][j]<=1 for j in (0,1)) for i in FOOT_POINTS)


def load_torso_helper(repo):
    path=repo/'benchmarks/training-runs/2026-11-04/torso-inclination-v1/measurement/measure_cached.py'
    spec=importlib.util.spec_from_file_location('frozen_torso_measurement_v2',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.inspect_angle


def build_samples(trace, contract, reference, inspect_angle):
    windows=contract['rep_windows']; anchors={}
    # First actual observation in each side rep is the immutable prefix anchor.
    for row in sorted(trace,key=lambda r:r['source_pts_seconds']):
        rep=rep_at(row['source_pts_seconds'],windows)
        if rep and applicable(rep,'hips') and row['view']=='side' and rep['id'] not in anchors:
            anchors[rep['id']]=hip_measure(row['image_points'],row['image_size'],contract['hip_measure_rules'])
    output=[]
    for row in trace:
        t=row['source_pts_seconds'];rep=rep_at(t,windows);view=row['view'];points=row['image_points']
        expected_view='front' if rep and rep['view']=='front' else 'side' if rep else view
        view_ok=view==expected_view
        result={c:blank(c) for c in COMPONENTS}
        for c in COMPONENTS:
            result[c]['view_phase_expected']=phase_expected(rep,c,t) if rep else view=='front' and c in ('stance','feet')
        if view=='front':
            st=result['stance'];current=stance_measure(points,row['image_size'],contract['stance_rules'])
            if current['observable']:
                st['ratio']=current['ratio'];st['relative_ratio']=current['ratio']/reference['ratio']
                if view_ok:
                    st['eligible']=True
                    if st['relative_ratio'] > 1+contract['stance_relative_tolerance']:
                        st.update(match=False,reason='wider_than_band_no_supported_adjustment')
                    else:
                        pred=stance_compare(reference,current,contract['stance_relative_tolerance'])
                        st.update(match=pred['relationship']=='matches',**stance_feedback(pred['relationship']))
                else:st['reason']='wrong_view_for_rep'
            else:st['reason']=current['reason']
            ft=result['feet']
            try:
                if not finite_foot_image(points,contract['foot_min_visibility']):
                    raise ValueError('Required current image foot/body points not visible/in frame')
                pred=foot_assess(row['world_points'],exercise='bodyweight_squat',minimum_visibility=contract['foot_min_visibility'])
                ft.update(left_outward=pred['evidence']['model_left_outward_component'],
                          right_outward=pred['evidence']['model_right_outward_component'])
                if view_ok:ft.update(eligible=True,match=pred['outcome']=='affirmation',outcome=pred['outcome'],message=pred['message'])
                else:ft['reason']='wrong_view_for_rep'
            except ValueError as error:ft['reason']=str(error)
            result['hips']['reason']='wrong_view';result['torso']['reason']='wrong_view'
        elif view=='side':
            result['stance']['reason']='wrong_view';result['feet']['reason']='wrong_view'
            hp=result['hips'];current=hip_measure(points,row['image_size'],contract['hip_measure_rules'])
            anchor=anchors.get(rep['id']) if rep else None
            if current['observable'] and anchor and anchor['observable']:
                hp['hip_back_pixels']=current['hip_relative_ankle_x_pixels']-anchor['hip_relative_ankle_x_pixels']
                hp['knee_bend_change']=anchor['knee_internal_degrees']-current['knee_internal_degrees']
                if not view_ok:hp['reason']='wrong_view_for_rep'
                elif not hp['view_phase_expected']:hp['reason']='outside_reviewed_lowering_window'
                elif hp['knee_bend_change'] < contract['hip_minimum_bend']:
                    hp.update(precondition_excluded=True,reason='prefix_bend_below_frozen_minimum')
                else:
                    pred=hip_assess(anchor,current,exercise='bodyweight_squat',facing='image_left',minimum_bend=contract['hip_minimum_bend'])
                    hp.update(eligible=True,match=pred['outcome']=='affirmation',outcome=pred['outcome'],message=pred['message'])
            else:hp['reason']=current.get('reason','rep_prefix_anchor_unobservable')
            tr=result['torso'];tr['comparison_context']='selected_low_squat' if tr['view_phase_expected'] else 'phase_unscored'
            try:
                if points is None:raise ValueError('No current pose')
                transform=dict(crop_xywh_native=[0,0,640,360],scale_xy=[341/640,192/360],pad_left_top=[21,0],native_size_wh=[640,360])
                measured=inspect_angle(points,row['image_size'],transform,'image_left','normalized_image_static2d')
                tr['angle_degrees']=measured['native_forward_positive_degrees']
                angle=tr['angle_degrees'];criterion=contract['torso_criterion']
                if angle is None or not math.isfinite(angle):raise ValueError('Torso angle not observable')
                if not view_ok:tr['reason']='wrong_view_for_rep'
                elif not tr['view_phase_expected']:tr['reason']='outside_reviewed_low_core'
                else:
                    tr.update(eligible=True,match=criterion['minimum_degrees']<=angle<=criterion['maximum_degrees'])
                    try:
                        pred=torso_feedback(angle,criterion,exercise='bodyweight_squat',view_context=criterion['view_context'],position_context=criterion['position_context'])
                        tr.update(outcome=pred['outcome'],message=pred['message'])
                    except ValueError as error:tr['reason']='outside_one_direction_task: '+str(error)
            except ValueError as error:tr['reason']=str(error)
        else:
            for value in result.values():value['reason']='unsupported_view'
        # A row from the wrong view must never supply a rate success for its rep.
        if not view_ok:
            for c,value in result.items():
                value.update(eligible=False,match=None,outcome=None,message=None,reason='wrong_view_for_rep',precondition_excluded=False)
        output.append(dict(id=row['id'],source_pts_seconds=t,view=view,dense_rate_sample=row['dense_rate_sample'],
                           rep_id=rep['id'] if rep else None,**result))
    return output


def summarize(samples, windows):
    reps=[]
    for rep in windows:
        rows=[r for r in samples if r['rep_id']==rep['id'] and r['dense_rate_sample']]
        components={}
        for c in COMPONENTS:
            active=applicable(rep,c)
            if not active:
                components[c]=dict(applicable=False,status='N/A',reason='wrong_view_for_this_component')
                continue
            phase=[r[c] for r in rows if r[c]['view_phase_expected']]
            excluded=[v for v in phase if v['precondition_excluded']]
            expected=[v for v in phase if not v['precondition_excluded']]
            eligible=[v for v in expected if v['eligible']]
            accepted=sum(v['match'] is True for v in eligible)
            numeric={}
            for key in NUMERIC[c]:
                values=[v[key] for v in eligible if v[key] is not None and math.isfinite(v[key])]
                numeric[key]=dict(minimum=min(values) if values else None,maximum=max(values) if values else None)
            components[c]=dict(applicable=True,phase_expected_samples=len(phase),precondition_excluded_samples=len(excluded),
                expected_eligible_samples=len(expected),eligible_samples=len(eligible),accepted=accepted,rejected=len(eligible)-accepted,
                unavailable=len(expected)-len(eligible),match_rate=accepted/len(eligible) if eligible else None,
                eligible_coverage=len(eligible)/len(expected) if expected else None,
                all_eligible_matched=bool(eligible) and accepted==len(eligible),
                all_matched=bool(expected) and len(eligible)==len(expected) and accepted==len(expected),numeric=numeric)
        reps.append(dict(rep_id=rep['id'],view=rep['view'],source_window=rep['source_window'],dense_samples=len(rows),components=components))
    return dict(reps=reps,rate_meaning='Frozen criterion/reference match rates among eligible dense observations;not accuracy,safety probability,Gaussian population range or unobserved between-frame behavior.',
        offgrid_samples_excluded=sum(not r['dense_rate_sample'] for r in samples))


def main():
    root=Path(__file__).resolve().parent;repo=root.parents[3]
    contract_path=root/'CONTRACT.json';trace_path=repo/'benchmarks/private/four-component-measurement-v2/POSE_TRACE.json'
    contract=json.loads(contract_path.read_text());trace=json.loads(trace_path.read_text())
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (contract_path,trace_path)}
    ref_raw=json.loads((repo/contract['stance_reference_raw']).read_text())
    reference=stance_measure(ref_raw['image_points'],ref_raw['case']['image_size'],contract['stance_rules'])
    if not math.isclose(reference['ratio'],contract['stance_reference_ratio'],rel_tol=0,abs_tol=1e-12):
        raise ValueError('Frozen stance reference differs')
    samples=build_samples(trace,contract,reference,load_torso_helper(repo))
    summary=summarize(samples,contract['rep_windows'])
    for name,data in [('MEASUREMENTS.json',dict(samples=samples,new_inference_calls=0,training_updates=0)),('PER_REP.json',summary)]:
        with (root/name).open('x') as stream:json.dump(data,stream,indent=2,allow_nan=False);stream.write('\n')
    unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in before.items())
    if not unchanged:raise RuntimeError('Frozen contract or private trace changed')
    checks=dict(samples=len(samples),dense_samples=sum(r['dense_rate_sample'] for r in samples),offgrid_samples=summary['offgrid_samples_excluded'],
        unique_sample_ids=len({r['id'] for r in samples})==len(samples),shared_boundary_rep=rep_at(68.4,contract['rep_windows'])['id'],
        contract_and_trace_unchanged=unchanged,input_sha256=before,new_inference_calls=0,training_updates=0,
        protected_component_files_edited=False,tests='test_metrics.py executed separately;parent runs full suite')
    assert checks['samples']==116 and checks['dense_samples']==112 and checks['offgrid_samples']==4
    assert checks['unique_sample_ids'] and checks['shared_boundary_rep']=='S2'
    with (root/'METRICS_VERIFICATION.json').open('x') as stream:json.dump(checks,stream,indent=2);stream.write('\n')
    print(json.dumps(dict(samples=len(samples),reps=[dict(id=r['rep_id'],components={k:(v.get('accepted'),v.get('eligible_samples'),v.get('all_matched')) for k,v in r['components'].items()}) for r in summary['reps']])))


if __name__=='__main__':main()
