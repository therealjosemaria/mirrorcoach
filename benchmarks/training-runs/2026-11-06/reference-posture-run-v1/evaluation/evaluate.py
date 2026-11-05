"""Frozen case scoring with source-admitted denominators, no model inference."""
from collections import defaultdict
import math


def conformity_oracle(angle, intervals):
    """Independent membership arithmetic; intervals are already frozen fitted regions.

    This checks conformity, not universal technique. A larger angle means more
    forward inclination from vertical. Unsupported opposite direction stays explicit.
    """
    if not math.isfinite(angle) or not intervals:
        raise ValueError('Finite measured angle and compatible frozen intervals required')
    bounds=[]
    for lower, upper in intervals:
        if not all(math.isfinite(x) for x in (lower,upper)) or lower>upper:
            raise ValueError('Ordered finite intervals required')
        bounds.append((lower,upper))
    if any(lower<=angle<=upper for lower,upper in bounds):
        return dict(outcome='affirmation',direction=None,deviation_degrees=0)
    nearest=min((edge for pair in bounds for edge in pair),key=lambda edge:abs(angle-edge))
    return dict(outcome='adjustment' if angle>max(upper for _,upper in bounds) else None,
                direction='less_forward' if angle>max(upper for _,upper in bounds) else None,
                deviation_degrees=abs(angle-nearest))


def evaluate_direction_pairs(pairs, measurements):
    """Source-frozen target-relative direction, not a necessary global correction."""
    rows=[]
    for pair in pairs:
        query=measurements.get(pair['query_id'])
        target=measurements.get(pair['target_id'])
        usable=(query is not None and target is not None and
                math.isfinite(query) and math.isfinite(target))
        correct=bool(usable and query>target and pair['expected_direction']=='less_forward')
        rows.append(dict(id=pair['id'],correct=correct,query_angle=query,target_angle=target))
    return dict(cases=len(rows),correct=sum(r['correct'] for r in rows),records=rows,
                necessary_global_corrections_validated=False)


def evaluate(cases, predictions):
    """Score a prediction map against pre-frozen source labels.

    cases: id, family_id, admitted, position and optional expected_outcome/message.
    predictions[id]: position and optional outcome/message/direction.
    Candidate rejection never removes a case. Non-admitted cases are reported.
    """
    ids=[r['id'] for r in cases]
    if len(ids)!=len(set(ids)):
        raise ValueError('Unique frozen case identities required')
    if set(predictions)-set(ids):
        raise ValueError('Predictions contain undeclared cases')
    records=[];families=defaultdict(list)
    for case in cases:
        if case['position'] not in ('standing','bottom','neutral'):
            raise ValueError('Frozen position label required')
        pred=predictions.get(case['id']) or {}
        admitted=case.get('admitted') is True
        position_ok=pred.get('position')==case['position']
        expected=case.get('expected_outcome')
        if expected not in (None,'affirmation','adjustment'):
            raise ValueError('Unknown expected coaching outcome')
        output=pred.get('outcome')
        spoken=output is not None or bool(pred.get('message'))
        posture_ok=(output==expected if expected else not spoken)
        if expected and case.get('expected_message') is not None:
            posture_ok=posture_ok and pred.get('message')==case['expected_message']
        if expected=='adjustment' and case.get('expected_direction'):
            posture_ok=posture_ok and pred.get('direction')==case['expected_direction']
        score_posture=case.get('score_posture',True)
        record=dict(id=case['id'],family_id=case['family_id'],admitted=admitted,
                    score_posture=score_posture,
                    position=case['position'],expected_outcome=expected,
                    predicted_position=pred.get('position'),outcome=output,
                    message=pred.get('message'),direction=pred.get('direction'),
                    position_correct=position_ok,posture_correct=posture_ok,
                    missing_prediction=case['id'] not in predictions,
                    unsupported_output=score_posture and spoken and not posture_ok,
                    neutral_new_posture_decision=case['position']=='neutral' and spoken)
        records.append(record)
        if admitted:families[case['family_id']].append(record)
    admitted=[r for r in records if r['admitted']]

    def ratio(rows, key):
        return sum(bool(r[key]) for r in rows)/len(rows) if rows else None

    endpoints=[r for r in admitted if r['position'] in ('standing','bottom')]
    positive=[r for r in admitted if r['expected_outcome']=='affirmation']
    guidance=[r for r in admitted if r['expected_outcome']=='adjustment']
    return dict(source_admitted=len(admitted),source_excluded=len(records)-len(admitted),
                position_accuracy=ratio(endpoints,'position_correct'),
                position_by_class={p:ratio([r for r in endpoints if r['position']==p],'position_correct')
                                   for p in ('standing','bottom')},
                affirmation_cases=len(positive),affirmation_accuracy=ratio(positive,'posture_correct'),
                guidance_cases=len(guidance),guidance_accuracy=ratio(guidance,'posture_correct'),
                guidance_families=len({r['family_id'] for r in guidance}),
                unsupported_outputs=sum(r['unsupported_output'] for r in admitted),
                neutral_new_posture_decisions=sum(r['neutral_new_posture_decision'] for r in admitted),
                missing_predictions=sum(r['missing_prediction'] for r in admitted),
                per_family={f:dict(cases=len(rows),
                                  affirmation_cases=sum(r['expected_outcome']=='affirmation' for r in rows),
                                  affirmation_accuracy=ratio([r for r in rows if r['expected_outcome']=='affirmation'],'posture_correct'))
                            for f,rows in families.items()},
                records=records,
                denominator='All pre-frozen source-admitted cases,including candidate rejection and missing output.')
