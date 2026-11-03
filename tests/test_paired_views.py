import copy
import pytest
from mirrorcoach.paired_views import validate_paired_unit, validate_paired_split


def unit():
    frames=[]
    for t in [0.,1.,2.,3.]:
        view=dict(actor_id='person1',source_time=t,canvas=[384,192],aspect_preserved=True,
                  sha256='hash',reviewed=True,answer_text_leakage=False,shoulders_and_pelvis_visible=True)
        frames.append(dict(source_time=t,context=copy.deepcopy(view),torso=copy.deepcopy(view)))
    return dict(official_role='training_pool',pilot_role='fit',language='en',target=dict(cue='Keep your chest up.',correction=None),source_sha256='sourcehash',actor_id='person1',observation=dict(spinal_curvature=None),frames=frames,cue_role='maintenance',related_component_id='family1')


def test_matched_control_reuses_context_and_paired_keeps_order():
    u=unit();a=validate_paired_unit(u)
    assert a['control'][0]==a['control'][1]
    assert a['paired'][0][0] is u['frames'][0]['context']
    assert a['paired'][1][0] is u['frames'][0]['torso']


@pytest.mark.parametrize('field,value',[('official_role','sealed_final_test'),('language','es'),('pilot_role','unspecified')])
def test_rejects_wrong_role_or_language(field,value):
    u=unit();u[field]=value
    with pytest.raises(ValueError):validate_paired_unit(u)


@pytest.mark.parametrize('field,value',[('source_time',.1),('actor_id','person2'),('canvas',[192,384]),('aspect_preserved',False),('reviewed',False),('answer_text_leakage',True)])
def test_rejects_actual_view_mismatch(field,value):
    u=unit();u['frames'][0]['torso'][field]=value
    with pytest.raises(ValueError):validate_paired_unit(u)


def test_positive_crop_must_keep_shoulders_and_pelvis():
    u=unit();u['frames'][1]['torso']['shoulders_and_pelvis_visible']=False
    with pytest.raises(ValueError):validate_paired_unit(u)


def test_invisible_null_context_is_retained():
    u=unit();u['target']['cue']=None;u['cue_role']='visibility_context'
    for f in u['frames']:f['torso']['shoulders_and_pelvis_visible']=False
    validate_paired_unit(u)


@pytest.mark.parametrize('times',[[0,1,1,2],[0,2,1,3],[0,1,float('nan'),3]])
def test_rejects_bad_temporal_order(times):
    u=unit()
    for f,t in zip(u['frames'],times):f['source_time']=t
    with pytest.raises(ValueError):validate_paired_unit(u)


def test_related_component_cannot_cross_local_split():
    a=unit();b=unit();b['pilot_role']='development_holdout'
    with pytest.raises(ValueError):validate_paired_split([a,b])


def test_no_invented_defect_or_spinal_precision():
    for key in ['correction','spinal_curvature']:
        u=unit()
        (u['target'] if key=='correction' else u['observation'])[key]='fault'
        with pytest.raises(ValueError):validate_paired_unit(u)
