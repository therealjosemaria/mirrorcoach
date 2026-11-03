"""Synthetic mechanics/support checks, not anatomical-quality examples."""
import copy
import json
import numpy as np
import pytest
from mirrorcoach.articulated_pose import SCHEMA_VERSION
from mirrorcoach.component_reference import COMPONENTS,ComponentReferenceMemory,align_components
from test_positive_reference import sample as legacy_sample


def sample(name='a',source='a',offset=0):
    s=legacy_sample(name,source)
    s.update(recording_group=source,component_schema_version=SCHEMA_VERSION,
             anchor_times_seconds=[0,.125,.25,.375,.5,.5,.5,.625,.75,.875,1.],registered_coordinate_frame_id='synthetic-registered-frame')
    s['durations_seconds']={'descent':.5,'bottom_hold':0.,'ascent':.5,'total':1.}
    s['components']={name:{'status':'supported','units':units,'values':[[offset+i*.5+j*.1 for j in range(dim)] for i in range(11)],
                           'minimum_visibility':.9,'coordinate_frame_id':'synthetic-registered-frame' if needs else None}
                     for name,(dim,units,needs) in COMPONENTS.items()}
    return s


def arrays(times):
    a={}
    for name,(dim,_,_) in COMPONENTS.items():
        a[name+'__values']=np.arange(dim)[None,:]+times[:,None]
        a[name+'__valid']=np.ones(len(times),dtype=bool);a[name+'__visibility']=np.full(len(times),.9)
    return a


def test_phase_alignment_masks_missing_between_anchors_and_preserves_units():
    times=np.linspace(0,1,21);a=arrays(times);a['shank_foot_direction_angles__valid'][1]=False
    r=align_components(times,a,sample(),generated_at=1.1)
    assert r['shank_foot_direction_angles']['status']=='unsupported'
    assert r['torso_thigh_coordination']['status']=='supported'
    assert np.asarray(r['torso_thigh_coordination']['values']).shape==(11,3)
    assert r['torso_thigh_coordination']['values'][2][0]==pytest.approx(.25)


def test_gaps_stale_future_and_schema_errors_not_silently_interpolated():
    times=np.array([0.,.1,.2,.8,.9,1.]);r=align_components(times,arrays(times),sample(),generated_at=1.)
    assert all(e['status']=='unsupported' for e in r.values())
    for clock in [.9,2.]:
        with pytest.raises(ValueError):align_components(np.linspace(0,1,11),arrays(np.linspace(0,1,11)),sample(),generated_at=clock)
    bad=sample();bad['durations_seconds']['total']=2.
    with pytest.raises(ValueError):align_components(np.linspace(0,1,11),arrays(np.linspace(0,1,11)),bad,generated_at=1.)
    a=arrays(np.linspace(0,1,11));a['elbow_angles__values']=np.zeros((11,3))
    with pytest.raises(ValueError):align_components(np.linspace(0,1,11),a,sample(),generated_at=1.)


def test_source_group_hash_aliases_and_reference_counts_are_protected():
    a=sample();alias=sample('alias','alias',offset=2);alias['recording_group']='a';alias['video_sha256']='derivative'
    b=sample('b','b',offset=10);m=ComponentReferenceMemory([a,alias,b]);q=sample('q','renamed',offset=3)
    q['recording_group']='a';q['video_sha256']='another-derived-hash'
    r=m.describe(q)
    assert all(e['nearest']['reference_recording_group']=='b' for e in r['components'].values())
    q=sample('q','new',offset=3);q['video_sha256']='a'
    r=m.describe(q);assert all(e['nearest']['reference_recording_group']=='b' for e in r['components'].values())
    q=sample('q','new',offset=3);r=m.describe(q)
    assert all(e['reference_recordings']==2 for e in r['components'].values())
    c=sample('c','c');c['video_sha256']='a'
    with pytest.raises(ValueError):ComponentReferenceMemory([a,c])


def test_save_load_immutability_repeatability_and_timing_kept_separate():
    a=sample();m=ComponentReferenceMemory([a]);q=sample('q','q');q['durations_seconds']={k:2*v for k,v in q['durations_seconds'].items()}
    r=m.describe(q);a['components']['elbow_angles']['values'][0][0]=999
    assert m.describe(q)==r
    restored=ComponentReferenceMemory.load(json.loads(json.dumps(m.export(),allow_nan=False)))
    assert restored.describe(q)==r
    assert r['timing_seconds']['total']==pytest.approx(2.)
    assert all(e['nearest']['distance_native_units']==0 for e in r['components'].values())
    assert r['global_quality_score'] is None and r['corrective_action'] is None


def test_component_missing_or_low_confidence_does_not_invent_body_correction():
    a=sample();a['components']['shank_foot_direction_angles']={'status':'unsupported','reason':'incomplete_component_support','units':COMPONENTS['shank_foot_direction_angles'][1]}
    q=sample('q','q');r=ComponentReferenceMemory([a]).describe(q)
    assert r['components']['shank_foot_direction_angles']['status']=='no_supported_disjoint_reference'
    assert r['components']['torso_thigh_coordination']['status']=='component_resemblance_only'
    q['components']['elbow_angles']['minimum_visibility']=.2;r=ComponentReferenceMemory([a]).describe(q)
    assert r['components']['elbow_angles']['status']=='unsupported_query_component'
    assert r['corrective_action'] is None


def test_context_loading_range_and_camera_registration_abstain():
    a=sample();m=ComponentReferenceMemory([a])
    for key,value in [('loading','dumbbell'),('range_mode','pulses'),('variation','other')]:
        q=sample('q','q');q['context'][key]=value;r=m.describe(q)
        assert all(not e['comparisons'] for e in r['components'].values())
    q=sample('q','q');q['components']['pelvis_centered_scaled_joint_offsets']['coordinate_frame_id']=None
    r=m.describe(q)
    assert r['components']['pelvis_centered_scaled_joint_offsets']['status']=='unsupported_coordinate_frame'
    assert r['components']['torso_thigh_coordination']['comparisons']


def test_units_quality_roles_and_version_are_not_promoted_or_guessed():
    a=sample();a['components']['elbow_angles']['units']='radians'
    with pytest.raises(ValueError):ComponentReferenceMemory([a])
    a=sample();a['role']='evaluation_only'
    with pytest.raises(ValueError):ComponentReferenceMemory([a])
    a=sample();a['rights_status']='unresolved'
    with pytest.raises(ValueError):ComponentReferenceMemory([a])
    with pytest.raises(ValueError):ComponentReferenceMemory.load({'model_kind':'unknown'})


def test_distinct_positive_modes_not_replaced_with_average_or_amplitude_normalized():
    m=ComponentReferenceMemory([sample('lo','lo',0),sample('hi','hi',20)])
    q=sample('q','q',10);r=m.describe(q)
    assert all(e['nearest']['distance_native_units']==pytest.approx(10) for e in r['components'].values())
