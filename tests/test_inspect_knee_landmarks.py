import pytest
import json
from scripts.inspect_knee_landmarks import CHAINS,projected_angle,load_spec,sha


def points(triple):
    p=[[0.,0.,0.,1.] for _ in range(33)]
    for index,xy in zip(CHAINS['left'],triple):p[index]=[*xy,0.,1.]
    return p


def test_projected_angle_and_fixed_side():
    p=points([(0.,0.),(.5,.5),(1.,0.)])
    assert projected_angle(p,200,100,'left')==pytest.approx(126.86989765)
    assert CHAINS['left']==(23,25,27) and CHAINS['right']==(24,26,28)
    with pytest.raises(ValueError):projected_angle(p,200,100,'auto')


def test_low_visibility_and_out_of_frame_do_not_return_angle():
    p=points([(0.,0.),(.5,.5),(1.,0.)]);p[25][3]=.59
    assert projected_angle(p,200,100,'left') is None
    p[25]=[2.,.5,0.,1.]
    assert projected_angle(p,200,100,'left') is None


def test_straighter_and_bent_geometry_are_distinct():
    assert projected_angle(points([(.5,0),(.5,.5),(.5,1)]),100,100,'left')==pytest.approx(180)
    assert projected_angle(points([(.5,0),(.5,.5),(1,.5)]),100,100,'left')==pytest.approx(90)


def test_explicit_pair_identity_title_and_hash_guard(tmp_path):
    images={}
    for label in ('A','B'):
        p=tmp_path/(label+'.jpg');p.write_bytes(label.encode())
        images[label]=dict(path=str(p),sha256=sha(p),source_pts_seconds=1.)
    spec=tmp_path/'spec.json';spec.write_text(json.dumps(dict(images=images,clip_name='Different recording')))
    assert load_spec(spec)==(images,'Different recording')
    (tmp_path/'B.jpg').write_bytes(b'changed')
    with pytest.raises(ValueError,match='Fixed image changed'):load_spec(spec)


def test_pair_rejects_extra_images_or_same_image(tmp_path):
    p=tmp_path/'A.jpg';p.write_bytes(b'A');info=dict(path=str(p),sha256=sha(p),source_pts_seconds=1.)
    spec=tmp_path/'spec.json'
    spec.write_text(json.dumps(dict(images={'A':info,'B':info,'C':info})))
    with pytest.raises(ValueError,match='Exactly two'):load_spec(spec)
    spec.write_text(json.dumps(dict(images={'A':info,'B':info})))
    with pytest.raises(ValueError,match='Distinct image'):load_spec(spec)
