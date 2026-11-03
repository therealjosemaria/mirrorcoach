"""Optional NumPy research observables, not anatomical correctness or a coach.

Inputs are estimated MediaPipe world/image arrays, not motion-capture truth.
Outputs remain separate by component/units. Never combine these mixed-unit groups
into an uncalibrated global quality score. No model fit, narration or action here.
"""
import math
import numpy as np

SCHEMA_VERSION='articulated_kinematic_observables_v1'


def extract_articulated_features(world,image,*,visibility_threshold=.6):
    if isinstance(visibility_threshold,bool) or not isinstance(visibility_threshold,(int,float)) or not math.isfinite(visibility_threshold) or not 0<=visibility_threshold<=1:
        raise ValueError('Finite visibility threshold in [0,1] required')
    world=np.asarray(world,dtype=np.float64);image=np.asarray(image,dtype=np.float64)
    if world.ndim!=3 or world.shape[1:]!=(33,4) or image.shape!=world.shape or not len(world):
        raise ValueError('Nonempty matching N x33 x4 world/image arrays required')
    w=world[:,:,:3]
    def support(ids):
        a=world[:,ids];b=image[:,ids]
        finite=np.isfinite(a).all(axis=(1,2))&np.isfinite(b).all(axis=(1,2))
        visible=((a[:,:,3]>=visibility_threshold)&(a[:,:,3]<=1)&(b[:,:,3]>=visibility_threshold)&(b[:,:,3]<=1)).all(axis=1)
        inside=((b[:,:,:2]>=0)&(b[:,:,:2]<=1)).all(axis=(1,2))
        return finite,visible,inside,np.minimum(a[:,:,3],b[:,:,3]).min(axis=1)
    def angle(a,b):
        length=np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)
        valid=(length>1e-8)&np.isfinite(length)
        result=np.full(len(w),np.nan)
        result[valid]=np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i',a[valid],b[valid])/length[valid],-1,1)))
        return result
    with np.errstate(invalid='ignore',divide='ignore',over='ignore'):
        hip=(w[:,23]+w[:,24])/2;shoulder=(w[:,11]+w[:,12])/2
        trunk=shoulder-hip;pelvis=w[:,24]-w[:,23];shoulder_axis=w[:,12]-w[:,11]
        thigh_l=w[:,25]-w[:,23];thigh_r=w[:,26]-w[:,24]
        shin_l=w[:,25]-w[:,27];shin_r=w[:,26]-w[:,28]
        foot_l=w[:,31]-w[:,29];foot_r=w[:,32]-w[:,30]
        lengths=np.stack([np.linalg.norm(x,axis=1) for x in (thigh_l,shin_l,thigh_r,shin_r)],axis=1)
        leg=lengths.sum(axis=1)/2
        ids=[11,12,23,24,25,26,27,28]
        normalized=((w[:,ids]-hip[:,None,:])/np.maximum(leg[:,None,None],1e-8)).reshape(len(w),-1)
        definitions={
          'torso_pelvis_axis_angles':(np.stack([angle(trunk,pelvis),angle(shoulder_axis,pelvis)],axis=1),[11,12,23,24],'degrees'),
          'torso_thigh_coordination':(np.stack([angle(trunk,thigh_l),angle(trunk,thigh_r),angle(thigh_l,thigh_r)],axis=1),[11,12,23,24,25,26],'degrees'),
          'pelvis_centered_scaled_joint_offsets':(normalized,ids,'estimated_leg_length_units_camera_axes'),
          'stance_and_knee_spans':(np.stack([np.linalg.norm(w[:,27]-w[:,28],axis=1)/np.maximum(leg,1e-8),np.linalg.norm(w[:,25]-w[:,26],axis=1)/np.maximum(leg,1e-8)],axis=1),[23,24,25,26,27,28],'estimated_leg_length_units'),
          'shank_foot_direction_angles':(np.stack([angle(shin_l,foot_l),angle(shin_r,foot_r),angle(foot_l,foot_r)],axis=1),[25,26,27,28,29,30,31,32],'degrees_not_clinical_ankle_dorsiflexion'),
          'elbow_angles':(np.stack([angle(w[:,11]-w[:,13],w[:,15]-w[:,13]),angle(w[:,12]-w[:,14],w[:,16]-w[:,14])],axis=1),[11,12,13,14,15,16],'degrees')}
    groups={}
    for name,(values,ids,units) in definitions.items():
        finite,visible,inside,confidence=support(ids)
        geometry=np.isfinite(values).all(axis=1)
        if name in ('pelvis_centered_scaled_joint_offsets','stance_and_knee_spans'):geometry &= np.isfinite(leg)&(leg>1e-8)
        valid=finite&visible&inside&geometry
        values=values.copy();values[~valid]=np.nan
        groups[name]={'values':values,'valid':valid,'minimum_estimated_visibility':confidence,
                      'support_masks':{'finite_input':finite,'visible':visible,'in_frame':inside,'nondegenerate_geometry':geometry},
                      'required_landmark_ids':ids,'units':units}
    return {'schema_version':SCHEMA_VERSION,'groups':groups,
            'quality_diagnostics':{'estimated_segment_lengths':lengths,'estimated_leg_scale':leg},
            'limits':'Monocular geometry estimates only. Per-component support is not calibrated accuracy. No gravity/floor/pressure/load/spine diagnosis; normalization cannot repair pose error. Camera-axis offsets intentionally retain orientation. No global quality score.'}
