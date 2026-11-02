import copy

import pytest

from mirrorcoach.contextual_coach import compile_contextual_review,tempo_guidance
from scripts.run_component_visual_observer import inference_identity
from test_multicomponent_coach import inputs


def target():
    return {'clip_id':'marine-bodyweight','status':'reviewed_first_repetition_only','durations_seconds':{'descent':1.1,'bottom_hold':.1,'ascent':1.1,'total':2.3}}


def reports():
    numeric,visual=inputs();numeric['cycles'][0]['tempo_seconds']={'descent':.8,'bottom_hold':.1,'ascent':.9,'total':1.8}
    visual['observations']['activity']={'state':'bodyweight_squat','observation':'Standing, lowering, standing.','evidence_frames':[1,2,3]}
    return numeric,visual


def review(n,v,context='marine_full_squat'):
    return compile_contextual_review(n,v,reference_context=context,tempo_target=target())


def test_squat_retains_specific_posture_and_adds_spoken_measured_tempo():
    n,v=reports();r=review(n,v)
    assert [x['component'] for x in r['pt_cues']]==['knee_range','posture','feet','tempo']
    assert '0.8 seconds down' in r['narration'] and '1.1 seconds down' in r['narration']
    assert 'chest steady' in r['narration'] and 'same flat surface' in r['narration']


def test_non_squat_and_unclear_activity_emit_no_squat_cues_even_with_good_numeric_range():
    n,v=reports()
    for state in ('other_activity','unclear'):
        v['observations']['activity']['state']=state
        r=review(n,v);assert r['pt_cues']==[] and r['narration']==''


def test_half_squat_is_not_a_full_squat_shortfall():
    n,v=reports();n['cycles'][0]['guidance']['status']='reference_knee_bend_suggestion'
    r=review(n,v,'cdc_half_squat')
    assert 'half-squat' in r['narration'] and 'more knee bend' not in r['narration']
    assert r['knee_range']['estimated_mean_excursion_degrees'] is None
    assert not any(c['component']=='tempo' for c in r['pt_cues'])


def test_stale_future_or_incomplete_timings_do_not_become_spoken_tempo():
    for change in ('future','stale','missing'):
        n,v=reports()
        if change=='future':n['cycles'][0]['generated_at']=6.
        elif change=='stale':n['cycles'][0]['measurement']['standing_reached']=3.
        else:n['cycles'][0]['measurement']=None
        assert not any(c['component']=='tempo' for c in review(n,v)['pt_cues'])


def test_known_timing_scale_changes_only_tempo_comparison_not_correctness():
    original={'descent':1.1,'bottom_hold':.1,'ascent':1.1,'total':2.3}
    for scale in (.7,1.,1.5):
        cue=tempo_guidance({k:x*scale for k,x in original.items()},target())
        assert all(r==pytest.approx(scale) for r in cue['phase_ratios_to_target'].values())
        assert not any(word in cue['text'].lower() for word in ('wrong','unsafe','perfect','too fast','too slow'))
    with pytest.raises(ValueError):tempo_guidance(dict(original,total=0.),target())


def test_identity_and_activity_evidence_cannot_be_assumed():
    n,v=reports();v['source_video_sha256']='mismatch'
    with pytest.raises(ValueError):review(n,v)
    n,v=reports();del v['observations']['activity']
    with pytest.raises(ValueError):review(n,v)
    n,v=reports();v['observations']['activity']['evidence_frames']=[4]
    with pytest.raises(ValueError):review(n,v)
    assert inference_identity('a','b','c')!=inference_identity('different','b','c')
    assert inference_identity('a','b','c')!=inference_identity('a','different','c')
