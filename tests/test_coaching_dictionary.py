import pytest
from mirrorcoach.coaching_dictionary import CUES, choose
from mirrorcoach.natural_squat_teaching import feedback


def test_all_conditions_have_source_grounding_and_distinct_variants():
    assert len(CUES) == 6
    for (component, state), group in CUES.items():
        assert group.condition and len(group.sources) >= 2
        assert len(set(group.phrases)) == 3
        for i, phrase in enumerate(group.phrases):
            assert choose(component, state, variant=i) == phrase
            assert feedback(**{component:state}, variant=i) == phrase


def test_supported_correction_is_not_hidden_by_another_component_match():
    assert feedback(stance='matches', hips='needs_back') == 'As you lower, move your hips back.'
    assert feedback(hips='matches', torso='needs_lift') == 'Lift your chest a little.'
    assert feedback(stance='narrower', torso='needs_lift') == 'Move your feet a little farther apart.'


def test_torso_adjustment_requests_a_change_rather_than_maintaining_an_unattained_state():
    for phrase in CUES['torso', 'needs_lift'].phrases:
        assert phrase.startswith(('Lift ', 'Bring ', 'Raise '))


@pytest.mark.parametrize('value', ['unknown', 'occluded', 'too_wide', [], {}])
def test_missing_or_unsupported_measurement_is_not_converted_to_praise(value):
    with pytest.raises(ValueError): feedback(stance='matches', hips=value)
    assert feedback() is None


@pytest.mark.parametrize('variant', [-1, 3, True, 1.0])
def test_variant_validation(variant):
    with pytest.raises(ValueError): choose('hips', 'matches', variant=variant)
