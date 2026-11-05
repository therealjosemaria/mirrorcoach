"""Score an explicitly frozen model against the frozen validation packet.

Importing/preparing this module performs no model calls. CLI execution is a root
action after candidate freezing, not automatic approval for another experiment.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

from evaluate import conformity_oracle, evaluate, evaluate_direction_pairs


def independent_regions(snapshot, query):
    """Reconstruct nearest three distinct-family bottom regions independently.

    This never reads candidate outcome, position or interval fields. The frozen
    snapshot, measured lower-body features and empirical calibration define the
    target. It checks implementation conformity, not anatomical truth.
    """
    if not math.isfinite(query['torso_degrees']) or not 0<=query['torso_degrees']<90:
        return dict(admitted=False,reason='measured_bottom_angle_outside_declared_profile')
    selected={}
    for row in snapshot['rows']:
        if row['context']!=query['context'] or row['position']!='bottom' or row['family']==query['family']:
            continue
        delta=[(a-b)/scale['spread'] for a,b,scale in zip(query['features'],row['features'],snapshot['scaling']) if scale['active']]
        if not delta:
            return dict(admitted=False,reason='no_active_features')
        distance=math.sqrt(sum(d*d for d in delta)/len(delta))
        previous=selected.get(row['family'])
        if previous is None or (distance,row['id'])<(previous[0],previous[1]['id']):
            selected[row['family']]=(distance,row)
    neighbours=sorted(selected.values(),key=lambda item:(item[0],item[1]['family'],item[1]['id']))[:3]
    calibration=snapshot.get('calibration') or {}
    limits=calibration.get('class_distance_limits',{}).get(query['context'],{})
    slack=calibration.get('slack_degrees',{}).get(query['context'])
    if len(neighbours)!=3 or slack is None or 'bottom' not in limits:
        return dict(admitted=False,reason='incomplete_compatible_reference_context')
    if max(distance for distance,_ in neighbours)>limits['bottom']+1e-12:
        return dict(admitted=False,reason='outside_calibrated_reference_context')
    intervals=[]
    for _,row in neighbours:
        lo,hi=row.get('torso_interval',[row['torso_degrees']]*2)
        margin=row.get('sensitivity_degrees',0)+query.get('sensitivity_degrees',0)+slack
        intervals.append([max(0,lo-margin),min(89.999999,hi+margin)])
    intervals.sort();union=[]
    for lo,hi in intervals:
        if union and lo<=union[-1][1]:union[-1][1]=max(union[-1][1],hi)
        else:union.append([lo,hi])
    return dict(admitted=True,intervals=union,
                neighbours=[row['id'] for _,row in neighbours],
                **conformity_oracle(query['torso_degrees'],union))


def _flat(position, posture):
    return dict(position=position.get('position'),outcome=(posture or {}).get('outcome'),
                message=(posture or {}).get('message'),direction=(posture or {}).get('direction'))


def score_features(packet, features, model, snapshot, acceptance):
    """Make declared candidate calls; no fitting, perception, retries or filtering."""
    ids={r['id'] for r in packet['rows']}
    feature_rows=features['rows']
    if len({r['id'] for r in feature_rows})!=len(feature_rows) or any(r['id'] not in ids for r in feature_rows):
        raise ValueError('Duplicate or undeclared feature identity')
    by_id={r['id']:r for r in feature_rows};cases=[];predictions={};known={};decisions=[];angles={};oracles={}
    for case in packet['rows']:
        cases.append(dict(id=case['id'],family_id=case['family'],admitted=True,
                          position=case['position'],expected_outcome=case['expected_outcome'],
                          score_posture=case['score_posture']))
        feature=by_id.get(case['id'])
        if feature:
            for key in ('source_id','family','source_role','context','facing','position','source_seconds'):
                if feature[key]!=case[key]:raise ValueError('Feature/frozen packet provenance mismatch: '+key)
        if not feature or not feature.get('usable'):
            decisions.append(dict(id=case['id'],usable=False,reason=(feature or {}).get('reason','missing_features')))
            continue
        # No source position label enters predict(). Known-bottom is a distinct API.
        query={key:feature[key] for key in ('features','torso_degrees','sensitivity_degrees','family','context')}
        try:
            position=model.predict_position(query)
        except ValueError as error:
            position=dict(position=None,admitted=False,reason=str(error))
        posture=None
        if position.get('position')=='bottom' and position.get('admitted'):
            try:posture=model.assess_bottom(query)
            except ValueError as error:posture=dict(outcome=None,message=None,reason=str(error))
        actual=dict(position=position,posture=posture)
        predictions[case['id']]=_flat(actual['position'],actual.get('posture'))
        record=dict(id=case['id'],usable=True,actual_pipeline=actual)
        angles[case['id']]=query['torso_degrees']
        if case['position']=='bottom':
            try:bottom=model.assess_bottom(query)
            except ValueError as error:bottom=dict(outcome=None,message=None,reason=str(error))
            known[case['id']]=dict(position='bottom',outcome=bottom.get('outcome'),message=bottom.get('message'),direction=bottom.get('direction'))
            oracle=independent_regions(snapshot,query);oracles[case['id']]=oracle
            record.update(known_bottom=bottom,independent_oracle=oracle)
        decisions.append(record)
    actual=evaluate(cases,predictions)
    positives=[r for r in cases if r['expected_outcome']=='affirmation']
    known_positive=evaluate(positives,{k:v for k,v in known.items() if k in {r['id'] for r in positives}})
    # Position is supplied here; do not display a manufactured 100% recognition metric.
    known_metrics={k:known_positive[k] for k in ('source_admitted','affirmation_cases','affirmation_accuracy','unsupported_outputs','missing_predictions','per_family','records')}
    guidance=[]
    for case in packet['rows']:
        if case['score_posture'] or case['position']!='bottom':continue
        oracle=oracles.get(case['id'],{})
        if not oracle.get('admitted') or oracle.get('outcome')!='adjustment':continue
        pred=predictions.get(case['id'],{});bottom=known.get(case['id'],{})
        def correct(value):return value.get('outcome')=='adjustment' and value.get('direction')=='less_forward_lean' and value.get('message')=='Lift your chest a little.'
        guidance.append(dict(id=case['id'],family=case['family'],oracle=oracle,
                             actual_pipeline_correct=pred.get('position')=='bottom' and correct(pred),
                             known_bottom_correct=correct(bottom)))
    guidance_families=len({r['family'] for r in guidance})
    def at_least(value,threshold):return value is not None and value>=threshold
    checks=dict(position_overall=at_least(actual['position_accuracy'],acceptance['position_accuracy_overall_min']),
                position_each_class=all(at_least(v,acceptance['position_accuracy_each_class_min']) for v in actual['position_by_class'].values()),
                known_bottom_affirmation=at_least(known_metrics['affirmation_accuracy'],acceptance['accepted_bottom_affirmation_min']),
                positive_panel_size=len(positives)>=acceptance['validation_bottom_images_min'],
                positive_families=len({r['family_id'] for r in positives})>=acceptance['validation_families_min'],
                each_family_known_bottom=all(at_least(r['affirmation_accuracy'],acceptance['per_family_affirmation_min']) for r in known_metrics['per_family'].values()),
                no_unsupported_positive_or_nonbottom_outputs=max(actual['unsupported_outputs'],known_metrics['unsupported_outputs'])<=acceptance['unsupported_emitted_review_panel_cues_max'],
                neutral_silence=actual['neutral_new_posture_decisions']<=acceptance['neutral_new_posture_decisions_max'],
                real_guidance_coverage=len(guidance)>=acceptance['real_guidance_opportunities_target_min'] and guidance_families>=acceptance['real_guidance_families_target_min'],
                all_real_guidance_correct=bool(guidance) and all(r['known_bottom_correct'] for r in guidance))
    # On controls, independent accepted-region matching is checked even when no
    # necessary correction exists. Rejection never removes those four inputs.
    control_membership=[]
    for case in packet['rows']:
        if case['score_posture'] or case['position']!='bottom':continue
        oracle=oracles.get(case['id'],{});pred=predictions.get(case['id'],{})
        expected=oracle.get('outcome') if oracle.get('admitted') else None
        control_membership.append(dict(id=case['id'],oracle=oracle,
            actual_outcome=pred.get('outcome'),known_bottom_outcome=known.get(case['id'],{}).get('outcome'),
            membership_agrees=bool(oracle.get('admitted') and pred.get('outcome')==expected and known.get(case['id'],{}).get('outcome')==expected)))
    return dict(actual_pipeline=actual,known_bottom=known_metrics,
                pipeline_affirmation_informative_not_separate_gate=actual['affirmation_accuracy'],
                target_relative_direction=evaluate_direction_pairs(packet['direction_pairs'],angles),
                independent_control_membership=control_membership,
                real_guidance=dict(cases=len(guidance),families=guidance_families,records=guidance,
                                   coverage_gap=not checks['real_guidance_coverage']),
                checks=checks,panel_passed=all(checks.values()),
                protected_regressions_verified=False,
                cycle_passed=False,
                scope='Panel metrics only; protected-case verification and complete actual-model video delivery remain mandatory.',
                decisions=decisions)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('packet','features','model','contract','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--frozen-model-sha256',required=True)
    args=parser.parse_args()
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if sha(args.model)!=args.frozen_model_sha256:raise ValueError('Explicit frozen candidate hash mismatch')
    features=json.loads(args.features.read_text());packet=json.loads(args.packet.read_text())
    if features['packet_sha256']!=sha(args.packet):raise ValueError('Features do not bind frozen evaluation packet')
    if Path(features['packet']).resolve()!=args.packet.resolve():raise ValueError('Feature packet path mismatch')
    if sha(Path(features['raw_ledger_path']))!=features['raw_ledger_sha256']:raise ValueError('Pose ledger changed')
    if args.output.exists():raise FileExistsError('Evaluation cannot overwrite an earlier score')
    from mirrorcoach.reference_posture import ReferencePostureModel
    model=ReferencePostureModel.load(args.model,expected_sha256=args.frozen_model_sha256)
    contract=json.loads(args.contract.read_text())
    if packet['source_panel_sha256']!=contract['source_panel_sha256']:raise ValueError('Frozen criteria/panel mismatch')
    result=score_features(packet,features,model,model.to_dict(),contract['acceptance'])
    result.update(model_sha256=sha(args.model),features_sha256=sha(args.features),packet_sha256=sha(args.packet),contract_sha256=sha(args.contract))
    with args.output.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps(dict(output=str(args.output),panel_passed=result['panel_passed'],checks=result['checks'])))


if __name__=='__main__':
    main()
