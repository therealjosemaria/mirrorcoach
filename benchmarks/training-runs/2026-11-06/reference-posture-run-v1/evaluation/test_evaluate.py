import importlib.util
from pathlib import Path

import pytest

spec=importlib.util.spec_from_file_location('reference_evaluate',Path(__file__).with_name('evaluate.py'))
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)


def case(identity,position='bottom',outcome='affirmation',**extra):
    return dict(dict(id=identity,family_id='family-'+identity,position=position,admitted=True,
                     expected_outcome=outcome),**extra)


def test_rejections_and_missing_outputs_stay_in_denominator():
    result=mod.evaluate([case('a'),case('b')],{'a':dict(position='bottom',outcome='affirmation')})
    assert result['source_admitted']==2 and result['affirmation_accuracy']==.5
    assert result['position_accuracy']==.5 and result['missing_predictions']==1


def test_always_affirm_does_not_pass_guidance_or_neutral_controls():
    rows=[case('a'),case('b',outcome='adjustment'),case('c',position='neutral',outcome=None)]
    preds={r['id']:dict(position=r['position'],outcome='affirmation',message='Good.') for r in rows}
    result=mod.evaluate(rows,preds)
    assert result['affirmation_accuracy']==1
    assert result['guidance_accuracy']==0 and result['unsupported_outputs']==2
    assert result['neutral_new_posture_decisions']==1


def test_adjustment_requires_the_frozen_direction_and_words():
    rows=[case('a',outcome='adjustment',expected_direction='less_forward_lean',expected_message='Lift your chest a little.')]
    result=mod.evaluate(rows,{'a':dict(position='bottom',outcome='adjustment',message='Lift your chest a little.',direction='more_forward_lean')})
    assert result['guidance_accuracy']==0
    result=mod.evaluate(rows,{'a':dict(position='bottom',outcome='adjustment',message='Lift your chest a little.',direction='less_forward_lean')})
    assert result['guidance_accuracy']==1 and result['unsupported_outputs']==0


def test_position_and_posture_are_separate_and_source_exclusions_are_explicit():
    rows=[case('a'),case('b',admitted=False)]
    result=mod.evaluate(rows,{'a':dict(position='standing',outcome='affirmation')})
    assert result['source_admitted']==1 and result['source_excluded']==1
    assert result['position_accuracy']==0 and result['affirmation_accuracy']==1


def test_duplicate_or_unfrozen_predictions_rejected():
    with pytest.raises(ValueError):mod.evaluate([case('a'),case('a')],{})
    with pytest.raises(ValueError):mod.evaluate([case('a')],{'other':{}})


def test_any_compatible_region_affirms_even_if_outside_another():
    assert mod.conformity_oracle(40,[(20,30),(35,45)])['outcome']=='affirmation'
    assert mod.conformity_oracle(45,[(20,30),(35,45)])['deviation_degrees']==0
    result=mod.conformity_oracle(50,[(20,30),(35,45)])
    assert result==dict(outcome='adjustment',direction='less_forward',deviation_degrees=5)
    assert mod.conformity_oracle(32,[(20,30),(35,45)])['outcome'] is None
    with pytest.raises(ValueError):mod.conformity_oracle(float('nan'),[(20,30)])
    with pytest.raises(ValueError):mod.conformity_oracle(20,[])


def test_target_relative_direction_is_not_global_fault_label():
    pairs=[dict(id='pair',query_id='q',target_id='t',expected_direction='less_forward')]
    result=mod.evaluate_direction_pairs(pairs,{'q':40,'t':30})
    assert result['correct']==1 and result['necessary_global_corrections_validated'] is False
    assert mod.evaluate_direction_pairs(pairs,{'q':20,'t':30})['correct']==0
    assert mod.evaluate_direction_pairs(pairs,{'q':None,'t':30})['correct']==0
    assert mod.conformity_oracle(40,[(20,45)])['outcome']=='affirmation'


def test_direction_control_does_not_force_global_silence():
    rows=[case('a',outcome=None,score_posture=False)]
    result=mod.evaluate(rows,{'a':dict(position='bottom',outcome='affirmation',message='Good.')})
    assert result['position_accuracy']==1 and result['unsupported_outputs']==0
