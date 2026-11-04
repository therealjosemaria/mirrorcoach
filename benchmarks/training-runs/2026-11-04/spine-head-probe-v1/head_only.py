"""Isolated pinned HMR2 backbone/head. No SMPL body model,training or rendering."""
import ast
import builtins
import collections
import collections.abc
import copy
from functools import partial
import hashlib
from inspect import isfunction
import json
import math
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import cv2
import einops
from einops import rearrange
from einops.layers.torch import Rearrange
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
import torch.utils.checkpoint as checkpoint
import yaml


class Config(dict):
    def __init__(self, value):
        super().__init__({k:Config(v) if isinstance(v,dict) else v for k,v in value.items()})

    def __getattr__(self, name):
        try:return self[name]
        except KeyError as error:raise AttributeError(name) from error


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def to_2tuple(value):
    return value if isinstance(value,collections.abc.Iterable) else (value,value)


def eval_drop_path(x,drop_prob=0.,training=False,scale_by_keep=True):
    """Exact timm inference branch; training is deliberately unsupported."""
    if training and drop_prob:raise RuntimeError('Training DropPath is outside this probe')
    return x


class CpuLinspaceProxy:
    """Only a constructor schedule needs real scalar .item() under meta-init."""
    def __init__(self):self.calls=0
    def __getattr__(self,name):return getattr(torch,name)
    def linspace(self,*args,**kwargs):
        kwargs['device']='cpu';self.calls+=1
        return torch.linspace(*args,**kwargs)


def meta_backbone(factory,scope):
    real=scope['torch'];proxy=CpuLinspaceProxy();scope['torch']=proxy
    try:
        with torch.device('meta'):model=factory()
    finally:scope['torch']=real
    if proxy.calls!=1:raise ValueError('Expected exactly one pinned ViT schedule')
    return model


def isolated_definitions(path, scope, names=None):
    tree=ast.parse(Path(path).read_text())
    nodes=[node for node in tree.body if isinstance(node,(ast.FunctionDef,ast.ClassDef)) and (names is None or node.name in names)]
    if names is not None and {node.name for node in nodes}!=set(names):
        raise ValueError('Pinned definitions missing')
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),scope)
    return scope


def source_scopes(lock_path):
    lock=json.loads(Path(lock_path).read_text());source=Path(lock['source_root'])
    for item in lock['files']:
        if sha(source/item['path'])!=item['sha256']:raise ValueError('Pinned source changed')
    common=dict(globals())
    geometry=isolated_definitions(source/'hmr2/utils/geometry.py',dict(common))
    conditioning=isolated_definitions(source/'hmr2/models/components/t_cond_mlp.py',dict(common))
    transformer=dict(common)
    transformer.update({k:conditioning[k] for k in ['AdaptiveLayerNorm1D','FrequencyEmbedder','normalization_layer']})
    isolated_definitions(source/'hmr2/models/components/pose_transformer.py',transformer)
    head=dict(common,rot6d_to_rotmat=geometry['rot6d_to_rotmat'],aa_to_rotmat=geometry['aa_to_rotmat'],TransformerDecoder=transformer['TransformerDecoder'])
    isolated_definitions(source/'hmr2/models/heads/smpl_head.py',head)
    backbone=dict(common,drop_path=eval_drop_path,trunc_normal_=nn.init.trunc_normal_)
    isolated_definitions(source/'hmr2/models/backbones/vit.py',backbone)
    preprocess=dict(common,CfgNode=Config)
    names={'expand_to_aspect_ratio','rotate_2d','gen_trans_from_patch_cv','generate_image_patch_cv2','convert_cvimg_to_tensor'}
    isolated_definitions(source/'hmr2/datasets/utils.py',preprocess,names)
    def gaussian(*args,**kwargs):
        raise RuntimeError('This probe admits no crop requiring the optional skimage blur branch')
    preprocess['gaussian']=gaussian
    isolated_definitions(source/'hmr2/datasets/vitdet_dataset.py',preprocess,{'ViTDetDataset'})
    return dict(head=head,backbone=backbone,preprocess=preprocess)


def read_config(path):
    value=yaml.safe_load(Path(path).read_text())
    if not isinstance(value,dict):raise ValueError('Plain YAML mapping required')
    cfg=Config(value)
    if cfg.MODEL.BACKBONE.TYPE!='vit' or cfg.SMPL.NUM_BODY_JOINTS!=23 or cfg.MODEL.IMAGE_SIZE!=256:
        raise ValueError('Unexpected model contract')
    if 'BBOX_SHAPE' not in cfg.MODEL:cfg.MODEL['BBOX_SHAPE']=[192,256]
    return cfg


EXPECTED_CONFIG_GLOBALS=frozenset({
    'collections.defaultdict','builtins.int','typing.Any',
    'omegaconf.listconfig.ListConfig','omegaconf.nodes.AnyNode',
    'omegaconf.base.ContainerMetadata','omegaconf.base.Metadata',
    'builtins.list','omegaconf.dictconfig.DictConfig','builtins.dict',
})


def metadata_dict(default_factory=None,*args,**kwargs):
    """Ignore an unused config default factory;never invoke it."""
    return dict(*args,**kwargs)


def restricted_checkpoint_load(path):
    """Allow only explicitly audited config container classes,inside this load."""
    unsafe=set(torch.serialization.get_unsafe_globals_in_checkpoint(path))
    if not unsafe<=EXPECTED_CONFIG_GLOBALS:
        raise ValueError('Unreviewed checkpoint globals: '+','.join(sorted(unsafe-EXPECTED_CONFIG_GLOBALS)))
    from omegaconf.base import ContainerMetadata, Metadata
    from omegaconf.dictconfig import DictConfig
    from omegaconf.listconfig import ListConfig
    from omegaconf.nodes import AnyNode
    allowed=[(metadata_dict,'collections.defaultdict'),builtins.int,Any,ListConfig,AnyNode,ContainerMetadata,
             Metadata,builtins.list,DictConfig,builtins.dict]
    with torch.serialization.safe_globals(allowed):
        return torch.load(path,map_location='cpu',weights_only=True,mmap=True)


def checkpoint_parts(path):
    loaded=restricted_checkpoint_load(path)
    state=loaded.get('state_dict') if isinstance(loaded,dict) else None
    if not isinstance(state,dict):raise ValueError('Checkpoint state_dict mapping required')
    parts={prefix:{k[len(prefix)+1:]:v for k,v in state.items() if k.startswith(prefix+'.')} for prefix in ['backbone','smpl_head']}
    if not all(parts.values()):raise ValueError('Complete backbone/head partitions required')
    if not all(isinstance(v,torch.Tensor) for part in parts.values() for v in part.values()):raise ValueError('Tensor-only backbone/head state required')
    return parts


def mean_params_from_head(head_state,path):
    arrays={}
    for output,key,shape in [('pose','init_body_pose',(1,144)),('shape','init_betas',(1,10)),('cam','init_cam',(1,3))]:
        value=head_state.get(key)
        if not isinstance(value,torch.Tensor) or tuple(value.shape)!=shape or value.dtype!=torch.float32 or not torch.isfinite(value).all():
            raise ValueError('Exact finite checkpoint initialization buffer missing: '+key)
        arrays[output]=value.detach().cpu().numpy()[0]
    path=Path(path)
    if path.exists():
        with np.load(path,allow_pickle=False) as saved:
            if set(saved.files)!=set(arrays) or any(not np.array_equal(saved[k],v) for k,v in arrays.items()):
                raise ValueError('Existing mean-parameter file differs')
    else:
        with path.open('xb') as stream:np.savez(stream,**arrays)
    return path


def load_head_only(checkpoint_path,config_path,lock_path,mean_params_path):
    """Constructor/load only. Caller owns the two-image budget and inference call."""
    cfg=read_config(config_path);scopes=source_scopes(lock_path);parts=checkpoint_parts(checkpoint_path)
    cfg.SMPL['MEAN_PARAMS']=str(mean_params_from_head(parts['smpl_head'],mean_params_path))
    torch.manual_seed(42)
    backbone=meta_backbone(lambda:scopes['backbone']['vit'](cfg),scopes['backbone'])
    backbone.load_state_dict(parts['backbone'],strict=True,assign=True)
    with torch.device('meta'):head=scopes['head']['SMPLTransformerDecoderHead'](cfg)
    head.load_state_dict(parts['smpl_head'],strict=True,assign=True)
    model=HeadOnly(backbone,head);model.eval();model.requires_grad_(False)
    if any(p.requires_grad for p in model.parameters()):raise ValueError('Model not frozen')
    if any(v.is_meta for v in list(model.parameters())+list(model.buffers())):raise ValueError('Checkpoint left meta tensors')
    metadata=dict(backbone_state_tensors=len(parts['backbone']),head_state_tensors=len(parts['smpl_head']),
        parameter_count=sum(p.numel() for p in model.parameters()),trainable_parameters=0,
        smpl_body_model_loaded=False,checkpoint_smpl_buffers_used=False,strict_state_load=True,
        eval_drop_path_shim=True,constructor_initialization_overwritten_by_checkpoint=True,
        meta_constructor=True,cpu_linspace_constructor_only=True,no_meta_tensors_remaining=True)
    return model,cfg,scopes['preprocess'],metadata


class HeadOnly(nn.Module):
    def __init__(self,backbone,head):
        super().__init__();self.backbone=backbone;self.smpl_head=head

    def forward(self,image):
        if tuple(image.shape)!=(1,3,256,256) or image.dtype!=torch.float32:raise ValueError('Batch-one256-square fp32 input required')
        if self.training or any(p.requires_grad for p in self.parameters()):raise ValueError('Frozen eval only')
        features=self.backbone(image[:,:,:,32:-32])
        pose,camera,_=self.smpl_head(features)
        return dict(global_orient=pose['global_orient'],body_pose=pose['body_pose'],camera=camera)


def preprocess_array(bgr,box,cfg,scope):
    box=np.asarray(box,dtype=np.float32)
    if bgr.dtype!=np.uint8 or bgr.ndim!=3 or bgr.shape[2]!=3 or box.shape!=(4,) or not np.isfinite(box).all():
        raise ValueError('Native uint8 BGR image and finite xyxy box required')
    if not (0<=box[0]<box[2]<=bgr.shape[1] and 0<=box[1]<box[3]<=bgr.shape[0]):raise ValueError('Positive in-image person box required')
    row=scope['ViTDetDataset'](cfg,bgr,box[None],train=False)[0]
    image=torch.from_numpy(np.ascontiguousarray(row['img']))[None]
    if tuple(image.shape)!=(1,3,256,256) or not torch.isfinite(image).all():raise ValueError('Invalid prepared image')
    receipt=dict(box_xyxy=box.tolist(),box_center=row['box_center'].tolist(),box_size=float(row['box_size']),
        original_size_wh=[bgr.shape[1],bgr.shape[0]],input_shape=list(image.shape),
        tensor_sha256=hashlib.sha256(image.numpy().tobytes()).hexdigest(),crop_recipe='Pinned ViTDetDataset;no augmentation;RGB normalized;256square then backbone center192columns')
    return image,receipt


def rotation_angle_degrees(matrix):
    value=torch.as_tensor(matrix,dtype=torch.float64)
    if tuple(value.shape)!=(3,3) or not torch.isfinite(value).all():raise ValueError('Finite3x3 rotation required')
    if not torch.allclose(value.T@value,torch.eye(3,dtype=torch.float64),atol=5e-4,rtol=0) or abs(float(torch.linalg.det(value))-1)>1e-3:
        raise ValueError('Proper orthonormal rotation required')
    cosine=max(-1.,min(1.,float((torch.trace(value)-1)/2)))
    return math.degrees(math.acos(cosine))


def extract_rotations(output):
    body=output['body_pose'];root=output['global_orient']
    if tuple(body.shape)!=(1,23,3,3) or tuple(root.shape)!=(1,1,3,3):raise ValueError('Unexpected predicted pose shape')
    rows={}
    for name,index in [('spine1',2),('spine2',5),('spine3',8)]:
        matrix=body[0,index].detach().cpu()
        rows[name]=dict(body_pose_index=index,smpl_global_joint_index=index+1,
            local_rotation_matrix=matrix.tolist(),local_angle_from_identity_degrees=rotation_angle_degrees(matrix))
    global_matrix=root[0,0].detach().cpu()
    return dict(global_orientation_matrix=global_matrix.tolist(),global_angle_from_identity_degrees=rotation_angle_degrees(global_matrix),
        local_spine_rotations=rows,meaning='Image-inferred local SMPL rig rotations only;no3Djoint coordinates,vertebral curvature or coaching correctness')
