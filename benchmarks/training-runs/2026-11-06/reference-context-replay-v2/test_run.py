import importlib.util
from pathlib import Path

spec=importlib.util.spec_from_file_location('context_replay',Path(__file__).with_name('run.py'))
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)


def test_endpoint_diagnostic_does_not_block_supported_reference_cue():
    class Model:
        def predict_position(self,query):return dict(position=None,admitted=False,reason='family_votes_disagree')
        def assess_bottom(self,query):return dict(outcome='affirmation',message='Good. Keep your chest lifted.')
    result=mod.context_prediction(Model(),{'context':'known squat'})
    assert result['posture']['outcome']=='affirmation'
    assert result['position']['position']=='known squat'
    assert result['position_diagnostic']['admitted'] is False


def test_adjustment_remains_measured_reference_output_not_fabricated_text():
    class Model:
        def predict_position(self,query):return dict(position='neutral',admitted=False)
        def assess_bottom(self,query):
            return dict(outcome='adjustment',message='Lift your chest a little.',measured_degrees=40,target_degrees=35)
    result=mod.context_prediction(Model(),{})
    assert result['posture']['message']=='Lift your chest a little.'
    assert result['posture']['target_degrees']<result['posture']['measured_degrees']


def test_unsupported_instruction_direction_does_not_invent_a_correction():
    class Model:
        def predict_position(self,query):return dict(position='standing',admitted=True)
        def assess_bottom(self,query):return dict(outcome=None,message=None,reason='outside_supported_instruction_direction')
    assert mod.context_prediction(Model(),{})['posture']['message'] is None


def test_missing_current_stance_sample_does_not_fabricate_judgement():
    assert mod.stance_summary(None)=='Known squat setup; no new stance judgement on this sample.'
    assert '0.95' in mod.stance_summary(dict(relative_ratio=.95,relationship='within_band',retained_relationship='within_band'))


def test_upright_return_outside_profile_preserves_angle_without_fault_claim():
    class Model:
        def predict_position(self,query):return dict(position='standing',admitted=True)
        def assess_bottom(self,query):raise ValueError('Finite admitted forward torso inclination required')
    result=mod.context_prediction(Model(),dict(torso_degrees=-.5))
    assert result['posture']['outcome'] is None
    assert result['posture']['measured_degrees']==-.5
    assert 'no posture fault inferred' in result['posture']['reason']


def test_only_recorded_initiation_samples_get_hip_start_annotation():
    decisions=dict(hip_start_observations=[dict(source_seconds=64.6,evidence=dict(hip_back_change_pixels=6.1))])
    assert mod.hip_start_evidence(decisions,64.6)['hip_back_change_pixels']==6.1
    assert mod.hip_start_evidence(decisions,64.8) is None
