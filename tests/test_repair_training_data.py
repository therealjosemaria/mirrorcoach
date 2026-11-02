import copy
import pytest
from scripts.repair_training_data import rebuild
from test_training_repair import example,ROLES


def test_rebuild_retains_targets_and_original_control():
    e=example();repair=e.pop('repair');e['record']['phase']='old_unverified_phase';e['record']['target']={'cue':'Source-supported words'};original=copy.deepcopy(e)
    overlay=[dict(example_id=e['id'],kind=e['kind'],restored_hold=False,repaired_phase='movement_episode',repair=repair)]
    out=rebuild([e],[],overlay,ROLES)
    assert e==original and out[0]['record']['target']==original['record']['target']
    assert out[0]['record']['phase']=='movement_episode'
    bad=copy.deepcopy(overlay);bad[0]['example_id']='unknown'
    with pytest.raises(ValueError):rebuild([e],[],bad,ROLES)


def test_restored_holds_keep_original_training_partition():
    repair=example()['repair'];repair['phase_annotation_kind']='held_pose_only'
    row=dict(id='hold',source_id='source',source_family='family',split='train',activity_state='squat_hold_instruction',conditional_teaching_target=dict(cue=None),phase='old')
    overlay=[dict(example_id='hold-coach',kind='replay',restored_hold=True,repaired_phase='held_pose_only',repair=repair)]
    out=rebuild([], [row],overlay,ROLES);assert out[0]['restored_hold'] and out[0]['task']=='coach'
    row['split']='validation'
    with pytest.raises(ValueError):rebuild([], [row],overlay,ROLES)
