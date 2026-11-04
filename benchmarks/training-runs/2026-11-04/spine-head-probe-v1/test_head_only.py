import importlib.util
import collections
import math
from pathlib import Path
import sys

import numpy as np
import pytest
import torch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('mirrorpt_head_only',HERE/'head_only.py')
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)


class UnreviewedCheckpointObject:
    pass


def test_eval_drop_path_is_exact_and_training_prohibited():
    x=torch.arange(5.)
    assert h.eval_drop_path(x,.55,False) is x
    with pytest.raises(RuntimeError):h.eval_drop_path(x,.55,True)
    assert h.to_2tuple(3)==(3,3)
    assert h.to_2tuple((2,4))==(2,4)


def test_rotation_angles_and_spine_indices():
    angle=math.radians(30);r=torch.tensor([[1.,0,0],[0,math.cos(angle),-math.sin(angle)],[0,math.sin(angle),math.cos(angle)]])
    body=torch.eye(3).repeat(1,23,1,1);body[0,5]=r
    result=h.extract_rotations(dict(body_pose=body,global_orient=torch.eye(3).reshape(1,1,3,3)))
    assert result['local_spine_rotations']['spine2']['smpl_global_joint_index']==6
    assert result['local_spine_rotations']['spine2']['local_angle_from_identity_degrees']==pytest.approx(30,abs=1e-5)
    assert result['local_spine_rotations']['spine1']['local_angle_from_identity_degrees']==0
    with pytest.raises(ValueError):h.rotation_angle_degrees(torch.zeros(3,3))


def test_exact_mean_buffer_recovery_and_no_zero_fallback(tmp_path):
    state={'init_body_pose':torch.arange(144,dtype=torch.float32)[None],
           'init_betas':torch.arange(10,dtype=torch.float32)[None],'init_cam':torch.arange(3,dtype=torch.float32)[None]}
    path=h.mean_params_from_head(state,tmp_path/'means.npz')
    with np.load(path,allow_pickle=False) as x:assert np.array_equal(x['pose'],np.arange(144,dtype=np.float32))
    assert h.mean_params_from_head(state,path)==path
    with pytest.raises(ValueError):h.mean_params_from_head({},tmp_path/'missing.npz')


def test_pinned_source_isolation_and_synthetic_preprocess_only():
    scopes=h.source_scopes(HERE/'SOURCE_LOCK.json')
    assert 'SMPLTransformerDecoderHead' in scopes['head'] and 'vit' in scopes['backbone']
    assert 'smplx' not in sys.modules and 'hmr2.models' not in sys.modules
    cfg=h.Config({'MODEL':{'IMAGE_SIZE':256,'IMAGE_MEAN':[.485,.456,.406],'IMAGE_STD':[.229,.224,.225],'BBOX_SHAPE':[192,256]}})
    bgr=np.full((256,256,3),[10,20,30],dtype=np.uint8)
    image,receipt=h.preprocess_array(bgr,[32,0,224,256],cfg,scopes['preprocess'])
    expected=(np.array([30,20,10],np.float32)-255*np.array([.485,.456,.406]))/(255*np.array([.229,.224,.225]))
    np.testing.assert_allclose(image[0,:,100,100].numpy(),expected,atol=1e-6)
    assert receipt['input_shape']==[1,3,256,256]
    with pytest.raises(ValueError):h.preprocess_array(bgr,[0,0,0,20],cfg,scopes['preprocess'])


def test_meta_constructor_and_strict_assign_without_neural_forward():
    scopes=h.source_scopes(HERE/'SOURCE_LOCK.json');scope=scopes['backbone'];vit=scope['ViT']
    kw=dict(img_size=(32,32),patch_size=16,embed_dim=16,depth=2,num_heads=2,drop_path_rate=.55)
    cpu=vit(**kw);state=cpu.state_dict()
    model=h.meta_backbone(lambda:vit(**kw),scope)
    assert all(p.is_meta for p in model.parameters())
    assert scope['torch'] is torch
    model.load_state_dict(state,strict=True,assign=True)
    assert not any(p.is_meta for p in model.parameters())
    for k,v in model.state_dict().items():assert torch.equal(v,state[k])


def test_scoped_omegaconf_load_and_reject_unknown_global(tmp_path):
    from omegaconf import OmegaConf
    original=set(torch.serialization.get_safe_globals())
    path=tmp_path/'known.ckpt'
    torch.save(dict(state_dict={'backbone.weight':torch.ones(1),'smpl_head.weight':torch.zeros(1)},
                    cfg=OmegaConf.create({'name':'tiny','values':[1,2]}),
                    ignored_metadata=collections.defaultdict(int,{'count':7})),path)
    loaded=h.restricted_checkpoint_load(path)
    assert type(loaded['ignored_metadata']) is dict
    assert loaded['ignored_metadata']=={'count':7}
    parts=h.checkpoint_parts(path)
    assert torch.equal(parts['backbone']['weight'],torch.ones(1))
    assert torch.equal(parts['smpl_head']['weight'],torch.zeros(1))
    assert set(torch.serialization.get_safe_globals())==original
    bad=tmp_path/'unknown.ckpt';torch.save(dict(payload=UnreviewedCheckpointObject()),bad)
    with pytest.raises(ValueError,match='Unreviewed checkpoint globals'):
        h.restricted_checkpoint_load(bad)
    assert set(torch.serialization.get_safe_globals())==original


def test_metadata_alias_never_invokes_factory():
    def forbidden():raise AssertionError('Factory must never be called')
    assert h.metadata_dict(forbidden,{'count':7})=={'count':7}
