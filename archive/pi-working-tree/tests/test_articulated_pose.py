"""Synthetic geometry/masking mechanics; no technique-quality labels."""
import numpy as np
import pytest
from mirrorcoach.articulated_pose import extract_articulated_features


def points():
    world=np.zeros((1,33,4));world[:,:,3]=.95
    coordinates={11:(-.2,1.,0),12:(.2,1.,0),13:(-.3,.7,.1),14:(.3,.7,.1),15:(-.3,.5,.3),16:(.3,.5,.3),
                 23:(-.15,.6,0),24:(.15,.6,0),25:(-.2,.3,.1),26:(.2,.3,.1),27:(-.2,0,0),28:(.2,0,0),
                 29:(-.2,0,-.1),30:(.2,0,-.1),31:(-.2,0,.2),32:(.2,0,.2)}
    for k,p in coordinates.items():world[0,k,:3]=p
    image=np.full((1,33,4),.5);image[:,:,3]=.95
    return world,image


def test_separate_components_are_finite_and_inputs_not_mutated():
    w,i=points();before=w.copy();r=extract_articulated_features(w,i)
    assert len(r['groups'])==6 and sum(g['values'].shape[1] for g in r['groups'].values())==36
    assert all(g['valid'].all() and np.isfinite(g['values']).all() for g in r['groups'].values())
    np.testing.assert_array_equal(w,before)
    assert 'quality_score' not in r


def test_translation_and_uniform_scale_preserve_features_but_not_raw_lengths():
    w,i=points();a=extract_articulated_features(w,i);x=w.copy();x[:,:,:3]=x[:,:,:3]*2.5+[3,-2,7];b=extract_articulated_features(x,i)
    for k in a['groups']:np.testing.assert_allclose(a['groups'][k]['values'],b['groups'][k]['values'],atol=1e-8)
    np.testing.assert_allclose(b['quality_diagnostics']['estimated_leg_scale'],2.5*a['quality_diagnostics']['estimated_leg_scale'])


def test_rigid_rotation_preserves_angles_but_camera_offsets_keep_orientation():
    w,i=points();a=extract_articulated_features(w,i);x=w.copy();rotation=np.array([[0,-1,0],[1,0,0],[0,0,1]])
    x[:,:,:3]=x[:,:,:3]@rotation.T;b=extract_articulated_features(x,i)
    for k in a['groups']:
        if k!='pelvis_centered_scaled_joint_offsets':np.testing.assert_allclose(a['groups'][k]['values'],b['groups'][k]['values'],atol=1e-8)
    assert not np.allclose(a['groups']['pelvis_centered_scaled_joint_offsets']['values'],b['groups']['pelvis_centered_scaled_joint_offsets']['values'])


def test_missing_toe_masks_foot_only_without_planted_or_pressure_claim():
    w,i=points();i[0,31,0]=-.1;r=extract_articulated_features(w,i)
    assert not r['groups']['shank_foot_direction_angles']['valid'].any()
    assert np.isnan(r['groups']['shank_foot_direction_angles']['values']).all()
    assert r['groups']['torso_pelvis_axis_angles']['valid'].all() and r['groups']['torso_thigh_coordination']['valid'].all()


def test_low_wrist_visibility_is_component_local():
    w,i=points();i[0,15,3]=.2;r=extract_articulated_features(w,i)
    assert not r['groups']['elbow_angles']['valid'].any()
    assert r['groups']['torso_pelvis_axis_angles']['valid'].all()


def test_degenerate_and_nonfinite_geometry_abstain():
    w,i=points();w[:,:,:3]=0;r=extract_articulated_features(w,i)
    assert all(not g['valid'].any() for g in r['groups'].values())
    w,i=points();w[0,31,0]=np.nan;r=extract_articulated_features(w,i)
    assert not r['groups']['shank_foot_direction_angles']['valid'].any()
    assert r['groups']['torso_thigh_coordination']['valid'].all()


def test_bend_change_is_not_erased_by_scale_normalization():
    w,i=points();a=extract_articulated_features(w,i);w[0,25,2]+=.2;b=extract_articulated_features(w,i)
    assert not np.allclose(a['groups']['torso_thigh_coordination']['values'],b['groups']['torso_thigh_coordination']['values'])
    assert not np.allclose(a['groups']['stance_and_knee_spans']['values'],b['groups']['stance_and_knee_spans']['values'])


def test_invalid_shapes_threshold_and_visibility_range_rejected_or_masked():
    w,i=points()
    with pytest.raises(ValueError):extract_articulated_features(w[:,:32],i)
    with pytest.raises(ValueError):extract_articulated_features(w,i,visibility_threshold=float('nan'))
    w[0,11,3]=2;r=extract_articulated_features(w,i)
    assert not r['groups']['torso_pelvis_axis_angles']['valid'].any()



def test_migrated_output_guard_rejects_archive_symlink(tmp_path):
    import json
    from scripts.articulated_pose_feasibility import validate_output_location
    root=tmp_path/'workspace';root.mkdir();archive=tmp_path/'archive';archive.mkdir()
    (root/'private').symlink_to(archive,target_is_directory=True)
    (root/'migration-path-map.json').write_text(json.dumps({'new_output_root':str(root/'runs')}))
    validate_output_location(root,root/'runs/new')
    with pytest.raises(ValueError):validate_output_location(root,root/'private/new')
