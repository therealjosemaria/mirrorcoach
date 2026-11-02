import copy
import pytest
from mirrorcoach.positive_transfer import METRICS, TransferReferenceMemory, compare_positive_cycles
from test_positive_reference import sample


def test_source_disjoint_retrieval_excludes_recording_and_derivative_aliases():
    a=sample('a','source-a'); alias=sample('alias','different-label'); alias['video_sha256']=a['video_sha256']
    b=sample('b','source-b',excursion=80)
    result=TransferReferenceMemory([a,alias,b]).describe(sample('query','source-a'))
    assert {r['reference_source_id'] for r in result['comparisons']}=={'source-b'}
    assert result['corrective_action'] is None
    assert result['support']=='insufficient_independent_person_calibration_no_accept_reject_threshold'
    assert TransferReferenceMemory([a]).describe(sample('query','source-a'))['comparisons']==[]


def test_same_recording_diagnostic_requires_explicit_opt_in_and_still_excludes_self():
    a=sample('a','source'); b=sample('b','source')
    memory=TransferReferenceMemory([a,b])
    assert memory.describe(a)['comparisons']==[]
    assert memory.describe(a,exclude_query_recording=False)['nearest']['reference_id']=='b'


def test_bilateral_descriptor_preserves_unaveraged_side_evidence():
    a=sample(); q=sample('q','b')
    for i,p in enumerate(q['poses']):
        if 0<i<10:
            p[0]+=8;p[1]-=8;p[2]+=4;p[3]-=4
    result=compare_positive_cycles(q,a,'bilateral_mean')
    assert result['distance_degrees']==pytest.approx(0)
    assert result['query_components']['signed_left_minus_right_degrees'][5]==[16,8]
    assert compare_positive_cycles(q,a,'four_angles')['distance_degrees']>0
    assert result['verdict']=='descriptive_only_no_correctness_or_corrective_action'


def test_warp_is_endpoint_locked_banded_monotone_and_never_crosses_phase():
    a=sample(); q=sample('q','b')
    q['poses'][1]=list(a['poses'][2]);q['poses'][2]=list(a['poses'][3])
    result=compare_positive_cycles(q,a,'four_angles_phase_warp')
    assert result['distance_degrees']<compare_positive_cycles(q,a,'four_angles')['distance_degrees']
    for name,lo,hi in [('descent',0,4),('bottom_hold',5,5),('ascent',6,10)]:
        path=result['alignment_path'][name]
        assert path[0]==[lo,lo] and path[-1]==[hi,hi]
        assert all(lo<=i<=hi and lo<=j<=hi and abs(i-j)<=1 for i,j in path)
        assert all(c>=a and d>=b for (a,b),(c,d) in zip(path,path[1:]))


@pytest.mark.parametrize('metric',METRICS)
def test_no_metric_erases_range_or_timing_or_mutates_inputs(metric):
    a=sample(); q=sample('q','b',excursion=30); before=copy.deepcopy(q)
    q['durations_seconds']={k:2*v for k,v in q['durations_seconds'].items()}; before=copy.deepcopy(q)
    result=compare_positive_cycles(q,a,metric)
    assert result['distance_degrees']>0
    assert result['query_components']['four_joint_excursions_degrees']==[30]*4
    assert result['query_components']['durations_seconds']['total']==pytest.approx(4.2)
    assert q==before
    assert compare_positive_cycles(q,a,metric)==result


def test_admission_context_visibility_and_unknown_metrics_remain_guarded():
    memory=TransferReferenceMemory([sample()]); q=sample('q','b')
    q['context']['range_mode']='pulses'
    assert memory.describe(q)['comparisons']==[]
    with pytest.raises(ValueError):compare_positive_cycles(q,sample())
    q=sample('q','b');q['anchor_visibility'][1]=.2
    assert memory.describe(q)['status']=='insufficient_features_or_context'
    with pytest.raises(ValueError):memory.describe(sample(),metric='unbounded_warp')
    q=sample();q['role']='evaluation_only'
    with pytest.raises(ValueError):TransferReferenceMemory([q])


def test_joint_angles_already_remove_uniform_scale_translation_and_rigid_rotation():
    from scripts.audit_world_pose import angle3
    points=[(1.,0.,0.),(0.,0.,0.),(.5,1.,.25)]
    original=angle3(*points)
    # 90-degree rigid rotation around z, uniform size change and translation.
    transformed=[(-3*y+9,3*x-4,3*z+2) for x,y,z in points]
    assert angle3(*transformed)==pytest.approx(original)


def provisional():
    p=sample('p','provisional-source')
    p.update(role='provisional_demonstration_development',use_scope='exploratory_typical_motion_only',
             quality_status='exercise_label_and_visual_suitability_not_expert_validated',
             exercise_label_provenance='licensed activity interval receipt',
             visual_suitability_provenance='assistant sampled-frame audit, not expert approval')
    return p


def test_provisional_examples_require_explicit_exploratory_class_and_preserve_quality():
    from mirrorcoach.positive_transfer import ExploratoryTransferMemory
    p=provisional()
    with pytest.raises(ValueError):TransferReferenceMemory([p])
    memory=ExploratoryTransferMemory([p]);result=memory.describe(sample('q','query-source'))
    assert result['status']=='exploratory_typical_motion_similarity_only'
    assert result['nearest']['reference_quality_role']=='provisional_demonstration_development'
    assert not result['validated_best_practice_claim'] and not result['person_independent_evaluation']
    assert result['corrective_action'] is None
    assert p['role']=='provisional_demonstration_development'
    p['poses'][0][0]=0
    assert memory.describe(sample('q','query-source'))==result


@pytest.mark.parametrize('change',[{'rights_status':'unresolved'},{'use_scope':'production'},
                                  {'quality_status':'correct'},{'visual_suitability_provenance':''},
                                  {'exercise_label_provenance':''},{'role':'evaluation_only'}])
def test_exploratory_admission_does_not_bypass_rights_scope_or_evidence(change):
    from mirrorcoach.positive_transfer import ExploratoryTransferMemory
    with pytest.raises(ValueError):ExploratoryTransferMemory([{**provisional(),**change}])


def test_exploratory_source_context_visibility_and_serialization_guards():
    import json
    from mirrorcoach.positive_transfer import ExploratoryTransferMemory
    p=provisional();memory=ExploratoryTransferMemory([p]);q=sample('q','query')
    assert ExploratoryTransferMemory(json.loads(json.dumps([p]))).describe(q)==memory.describe(q)
    q['video_sha256']=p['video_sha256']
    assert memory.describe(q)['comparisons']==[]
    q=sample('q','query');q['context']['loading']='dumbbell'
    assert memory.describe(q)['comparisons']==[]
    q=sample('q','query');q['anchor_visibility'][5]=.1
    assert memory.describe(q)['status']=='insufficient_features_or_context'
