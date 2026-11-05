from copy import deepcopy
import json

import pytest

from mirrorcoach.reference_posture import ReferencePostureModel

NAMES=['knee','hip_height','segment_ratio']


def row(family, position='bottom', offset=.035, angle=27.):
    base={'standing':0.,'bottom':10.,'neutral':20.}[position]
    result=dict(id=family+'-'+position,source_id=family,family=family,
                context='unloaded_nearside',position=position,source_role='training_pool',
                features=[base+offset,1.,base*.2])
    if position=='bottom':result.update(torso_degrees=angle,sensitivity_degrees=1.)
    return result


def reference_rows():
    return [row('fit'+str(i),p,i*.01) for i in range(8) for p in ('standing','bottom','neutral')]


def calibration_rows():
    return [row('cal'+str(i),p) for i in range(4) for p in ('standing','bottom','neutral')]


def model():
    return ReferencePostureModel(NAMES).fit(reference_rows()).calibrate(calibration_rows())


def test_three_positions_and_two_spoken_outcomes():
    m=model()
    for p in ('standing','bottom','neutral'):
        result=m.predict_position(row('query',p))
        assert result['position']==p
        assert result['admitted']==(p!='neutral')
        assert len({n['family'] for n in result['neighbours']})==3
    assert m.predict(row('query','standing'))['posture'] is None
    assert m.assess_bottom(row('query',angle=27))['outcome']=='affirmation'
    corrected=m.assess_bottom(row('query',angle=40))
    assert corrected['message']=='Lift your chest a little.'
    assert corrected['target_degrees']<40
    assert m.assess_bottom(row('query',angle=10))['outcome'] is None


def test_torso_angle_cannot_select_its_own_neighbours():
    m=model();a=row('query',angle=20);b=row('query',angle=70)
    assert m.assess_bottom(a)['neighbours']==m.assess_bottom(b)['neighbours']
    with pytest.raises(ValueError):ReferencePostureModel(['knee','torso_angle'])


def test_family_balancing_and_leave_query_family_out():
    rows=reference_rows()
    for i in range(20):
        extra=deepcopy(rows[1]);extra['id']='duplicate-family-'+str(i);rows.append(extra)
    m=ReferencePostureModel(NAMES).fit(rows).calibrate(calibration_rows())
    ns=m.predict_position(row('fit0'))['neighbours']
    assert len({n['family'] for n in ns})==3
    assert 'fit0' not in {n['family'] for n in ns}


@pytest.mark.parametrize('which',['role','family','source','minimum'])
def test_calibration_rejects_leakage_and_insufficient_data(which):
    m=ReferencePostureModel(NAMES).fit(reference_rows());rows=calibration_rows()
    if which=='role':rows[0]['source_role']='validation'
    if which=='family':rows[0]['family']='fit0'
    if which=='source':rows[0]['source_id']='fit0'
    if which=='minimum':rows=[r for r in rows if r['family']!='cal3']
    with pytest.raises(ValueError):m.calibrate(rows)
    assert m.calibration is None


def test_single_fit_single_calibration_and_frozen_scaling():
    m=model();scaling=deepcopy(m.scaling)
    with pytest.raises(ValueError):m.fit(reference_rows())
    with pytest.raises(ValueError):m.calibrate(calibration_rows())
    m.assess_bottom(row('query',angle=40))
    assert m.scaling==scaling
    assert m.scaling[1]['active'] is False


def test_calibration_slack_is_max_family_95th_residual_not_probability():
    rows=calibration_rows()
    for r in rows:
        if r['position']=='bottom':r['torso_degrees']=32.
    m=ReferencePostureModel(NAMES).fit(reference_rows()).calibrate(rows)
    # Reference27 +/-1 and query guard1 => upper29;32 exceeds it by3.
    assert m.calibration['slack_degrees']['unloaded_nearside']==pytest.approx(3.)
    assert m.assess_bottom(row('query',angle=32))['outcome']=='affirmation'
    assert 'not a probability' in m.calibration['meaning']


def test_context_distance_and_neighbour_coverage_reject_without_praise():
    m=model();query=row('query');query['context']='different_camera'
    assert not m.predict_position(query)['admitted']
    assert m.assess_bottom(query)['outcome'] is None
    far=row('far');far['features'][0]=1000
    assert m.predict_position(far)['position'] is None
    assert m.assess_bottom(far)['outcome'] is None


def test_position_and_known_bottom_assessment_are_separate():
    m=model();query=row('query','standing');query['torso_degrees']=27
    assert m.predict(query)['posture'] is None
    # The supplied-bottom API still requires a bottom-compatible context vector.
    assert m.assess_bottom(query)['outcome'] is None


def test_save_load_hash_roundtrip_and_no_overwrite(tmp_path):
    m=model();path=tmp_path/'candidate.json';digest=m.save(path)
    restored=ReferencePostureModel.load(path,expected_sha256=digest)
    assert restored.predict(row('query'))==m.predict(row('query'))
    with pytest.raises(FileExistsError):m.save(path)
    data=json.loads(path.read_text());data['neighbours']=9;path.write_text(json.dumps(data))
    with pytest.raises(ValueError,match='hash'):ReferencePostureModel.load(path,expected_sha256=digest)


@pytest.mark.parametrize('change',[{'features':[float('nan'),1,2]}, {'torso_degrees':float('inf')}, {'sensitivity_degrees':-1}])
def test_nonfinite_input_never_becomes_advice(change):
    m=model();query=row('query');query.update(change)
    with pytest.raises(ValueError):m.assess_bottom(query)


def test_slightly_negative_upright_angle_does_not_block_position_recognition():
    m=model();query=row('query','standing');query['torso_degrees']=-2
    assert m.predict(query)['position']['position']=='standing'
    assert m.predict(query)['posture'] is None


def test_unfitted_model_cannot_be_saved_as_candidate(tmp_path):
    with pytest.raises(ValueError):ReferencePostureModel(NAMES).save(tmp_path/'empty.json')


def test_exact_pooled_family_weighted_median_and_iqr():
    rows=[]
    for family,values in [('a',[0,10]),('b',[100])]:
        for i,value in enumerate(values):
            r=row(family,'standing');r['id']+=str(i);r['features']=[value,1.,value]
            rows.append(r)
    # Add six equally weighted families at100. Each family totals one despite
    # family a having two samples. The weighted CDF quartiles are all100,so
    # use a second varying feature to permit this scaler-only fit fixture.
    for j in range(6):
        r=row('extra'+str(j),'standing');r['features']=[100,1.,200+j*100];rows.append(r)
    m=ReferencePostureModel(NAMES).fit(rows)
    assert m.scaling[0]==dict(centre=100,spread=0,active=False)
    # Repeated rows in a large family must not dominate pooled quartiles.
    from mirrorcoach.reference_posture import _family_quantile
    small=rows[:3]
    assert _family_quantile(small,0,.25)==0
    assert _family_quantile(small,0,.5)==10
    assert _family_quantile(small,0,.75)==100
