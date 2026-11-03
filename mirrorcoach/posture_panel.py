"""Admission checks for a frozen corrective-posture feasibility panel."""
from collections import Counter


def admission(panel):
    cases=panel['cases']
    if len(cases)!=10 or len({c['id'] for c in cases})!=10:
        raise ValueError('Ten unique case IDs required')
    counts=Counter(c['slot'] for c in cases)
    if counts!={'opportunity_candidate':6,'acceptable_variation':2,'standing_transition':1,'insufficient_view':1}:
        raise ValueError('Preserve the declared six/two/one/one allocation')
    windows={(c.get('source_id',c['source_sha256']),tuple(c['source_window_seconds'])) for c in cases}
    if len(windows)!=10:raise ValueError('Do not duplicate the same source window under another ID')
    for c in cases:
        if c['source_role'] not in {'training_pool','exposed_reference'}:
            raise ValueError('No validation or sealed source admission')
        a,b=c['source_window_seconds']
        if not 0<=a<b or b-a>8.01:raise ValueError('Bounded positive source range required')
        if c['correction_needed'] is True and not (c['visible_correction_evidence'] and c['label_status']=='supported'):
            raise ValueError('Narration alone cannot establish a needed correction')
    admitted=sum(c['slot']=='opportunity_candidate' and c['correction_needed'] is True and c['label_status']=='supported' for c in cases)
    controls=sum(c['slot']!='opportunity_candidate' and c['label_status']=='supported'
                 and c.get('expected_decision')==('insufficient_evidence' if c['slot']=='insufficient_view' else 'no_adjustment')
                 and (c['slot']=='insufficient_view' or c['correction_needed'] is False) for c in cases)
    return dict(structurally_valid=True,case_count=10,unique_recordings=len({c['source_sha256'] for c in cases}),
                correction_opportunities_required=6,correction_opportunities_admitted=admitted,
                control_cases_required=4,control_cases_admitted=controls,
                ready_for_model_testing=admitted==6 and controls==4,
                blocker=None if admitted==6 and controls==4 else 'Supported opportunities/controls are incomplete; do not score silence as coaching success or relabel teaching as a fault.')


def validate_source_plan(cases):
    if len(cases)!=10 or len({c['id'] for c in cases})!=10:raise ValueError('Exactly ten unique clips required')
    if sum(c['end']-c['start'] for c in cases)>60:raise ValueError('Review packet exceeds60seconds')
    for c in cases:
        if not 0<=c['start']<c['end'] or c['end']-c['start']>8.01:raise ValueError('Invalid clip bounds')
    return True
