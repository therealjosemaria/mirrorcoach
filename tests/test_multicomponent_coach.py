import copy

import pytest

from mirrorcoach.multicomponent_coach import compile_review
from scripts.run_component_visual_observer import parse_object


def inputs():
    numeric={'video_sha256':'a','cycles':[{'generated_at':5.,'measurement':{'standing_reached':5.,'features_degrees':{'left_knee_bend':85.,'right_knee_bend':95.}},
              'guidance':{'status':'reference_range_reinforcement','reference_source_id':'accepted'},'tempo_seconds':{'descent':1.,'ascent':1.}}]}
    visual={'source_video_sha256':'a','last_input_seconds':5.,'parse_errors':{},
            'observations':{'visibility':{'shoes':'visible','floor':'visible'},
             'posture':{'state':'controlled','observation':'Torso moves with hips and knees.'},
             'feet':{'position':'stable','toes':'appears_outward','image_left_contact':'appears_planted','image_right_contact':'appears_planted',
                     'same_surface':'appears_same','surface_geometry':'appears_flat_continuous','observation':'Both shoes appear supported by one continuous floor.'}}}
    return numeric,visual


def test_pt_review_covers_knees_torso_stance_and_apparent_contact():
    numeric,visual=inputs();r=compile_review(numeric,visual)
    assert r['knee_range']['estimated_mean_excursion_degrees']==90.
    assert 'chest steady' in r['narration'] and 'knee bend' in r['narration']
    assert 'same flat surface' in r['narration'] and r['foot_position']['toe_direction']=='appears_outward'
    assert r['review_mode']=='offline_retrospective'


def test_hidden_feet_cannot_be_declared_planted_even_if_model_contradicts_itself():
    numeric,visual=inputs();visual['observations']['visibility']['shoes']='hidden'
    r=compile_review(numeric,visual)
    assert r['contradictory_foot_evidence'] and r['foot_contact']['image_left_contact']=='unclear'
    assert 'look planted' not in r['narration'] and 'Show your whole feet' in r['narration']


def test_future_or_stale_numeric_cycle_is_not_used_and_sources_must_match():
    numeric,visual=inputs();numeric['cycles'][0]['generated_at']=6.
    assert compile_review(numeric,visual)['knee_range']['state']=='unmeasured'
    numeric['video_sha256']='other'
    with pytest.raises(ValueError):compile_review(numeric,visual)


def test_visible_heel_lift_and_unlevel_surface_get_specific_draft_cues():
    numeric,visual=inputs();visual['observations']['feet']['image_left_contact']='visible_heel_lift'
    assert 'heel and forefoot down' in compile_review(numeric,visual)['narration']
    visual['observations']['feet']['surface_geometry']='visible_step_or_slope'
    assert 'stable support' in compile_review(numeric,visual)['narration']
    assert parse_object('{"state":"controlled"}')['state']=='controlled'


def test_hidden_floor_overrides_surface_and_contact_claims():
    numeric,visual=inputs();visual['observations']['visibility']['floor']='hidden'
    visual['observations']['feet']['surface_geometry']='visible_step_or_slope'
    r=compile_review(numeric,visual)
    assert set(r['foot_contact'].values())=={'unclear'}
    assert 'clearer floor view' in r['narration']
    assert 'stable support' not in r['narration']
