import copy

import pytest

from mirrorcoach.positive_reference import PHASES, PositiveReferenceMemory, extract_cycle
from mirrorcoach.reference import KEYS


def sample(name='one', source='a', offset=0., excursion=60.):
    shape=[0,.25,.5,.75,1,1,1,.75,.5,.25,0]
    return {'id':name,'source_id':source,'video_sha256':source,
            'poses':[[170+offset-excursion*x]*4 for x in shape],
            'phase_names':list(PHASES),'anchor_visibility':[.9]*11,
            'context':{'variation':'bodyweight_squat','loading':'bodyweight','range_mode':'continuous_full_cycle'},
            'view_status':'reviewed_adequate_demo_view','quality_provenance':'whole-clip Jose acceptance; generated phases',
            'role':'accepted_reference_development','rights_status':'permitted_local_reference_analysis',
            'durations_seconds':{'descent':1.,'bottom_hold':.1,'ascent':1.,'total':2.1}}


def test_standing_offset_normalization_does_not_erase_excursion_or_invent_verdict():
    memory=PositiveReferenceMemory([sample()]);query=sample('query','b',offset=-10)
    result=memory.describe(query)
    assert result['nearest']['distance_degrees']==pytest.approx(0)
    assert memory.describe(query,relative=False)['nearest']['distance_degrees']==pytest.approx(10)
    assert memory.describe(sample('query','b',excursion=30))['nearest']['distance_degrees']>0
    assert not {'correct','safe','fault','probability','correction'} & result.keys()


def test_multiple_positive_modes_are_retained_without_accepting_their_average():
    memory=PositiveReferenceMemory([sample('short','a',excursion=30),sample('deep','b',excursion=90)])
    assert memory.describe(sample('q','c',excursion=30))['nearest']['distance_degrees']==0
    assert memory.describe(sample('q','c',excursion=90))['nearest']['distance_degrees']==0
    assert memory.describe(sample('q','c',excursion=60))['nearest']['distance_degrees']>0


@pytest.mark.parametrize('change',[{'role':'accepted_evaluation_only'},{'rights_status':'unresolved'},
                                  {'quality_provenance':''},{'view_status':'unknown'}])
def test_reference_admission_requires_positive_quality_rights_and_fit_role(change):
    with pytest.raises(ValueError):PositiveReferenceMemory([{**sample(),**change}])


def test_context_and_visibility_abstain_and_cycle_exclusion_is_explicit():
    s=sample();memory=PositiveReferenceMemory([s]);query=sample('q','q')
    for key,value in [('loading','dumbbell'),('range_mode','pulses'),('variation','half_squat')]:
        q=copy.deepcopy(query);q['context'][key]=value
        assert memory.describe(q)['status']=='unsupported_context_or_no_reference'
    q=copy.deepcopy(query);q['anchor_visibility'][3]=.2
    assert memory.describe(q)['status']=='insufficient_features_or_context'
    assert memory.describe(s,exclude_ids=['one'])['comparisons']==[]


def test_memory_preserves_inputs_and_repeated_comparison():
    original=sample();memory=PositiveReferenceMemory([original]);query=sample('q','q')
    result=memory.describe(query)
    original['poses'][0][0]=0
    assert memory.describe(query)==result
    assert query['poses'][0][0]==170


def test_mirror_coordinate_comparison_does_not_claim_physical_side_and_tempo_is_separate():
    s=sample();s['poses']=[[p[0],p[1]+2,p[2],p[3]+3] for p in s['poses']]
    q=copy.deepcopy(s);q['id']='q';q['poses']=[[p[1],p[0],p[3],p[2]] for p in s['poses']]
    q['durations_seconds']={k:2*v for k,v in s['durations_seconds'].items()}
    result=PositiveReferenceMemory([s]).describe(q,relative=False)
    assert result['nearest']['distance_degrees']==0
    assert result['nearest']['orientation']=='left_right_swapped'
    assert result['timing']['total']==pytest.approx(4.2)


def rows():
    return [{'seconds':i*.1,**dict(zip(KEYS,[170-40*min(i,10-i)/5]*4)),
             **{k.replace('_degrees','_visibility'):.9 for k in KEYS}} for i in range(11)]


def test_phase_sampling_preserves_clock_and_rejects_gaps_and_stale_or_missing_endpoints():
    marks={'descent_start':0.,'bottom_reached':.5,'ascent_start':.5,'standing_reached':1.}
    result=extract_cycle(rows(),marks,generated_at=1.)
    assert len(result['poses'])==11 and result['durations_seconds']['total']==1
    assert result['durations_seconds']['bottom_hold']==0
    for bad in [rows()[:3]+rows()[8:],rows()[:5]+[{**rows()[5],'left_knee_visibility':.1}]+rows()[6:]]:
        with pytest.raises(ValueError):extract_cycle(bad,marks,generated_at=1.)
    with pytest.raises(ValueError):extract_cycle(rows(),marks,generated_at=2.)
    with pytest.raises(ValueError):extract_cycle(rows(),{**marks,'standing_reached':None},generated_at=1.)
