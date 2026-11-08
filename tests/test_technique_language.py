import pytest
from mirrorcoach.technique_language import PRACTICES, adjustment


@pytest.mark.parametrize('component,relation',list(PRACTICES))
def test_reminders_vary_but_preserve_component_direction(component,relation):
    initial='Source-supported initial action'
    first=adjustment(component,relation,'reminder',initial,reminders_delivered=0)
    second=adjustment(component,relation,'reminder',initial,reminders_delivered=1)
    assert first!=second and first!=initial and second!=initial
    assert adjustment(component,relation,'reminder',initial,reminders_delivered=99)==second
    progress=adjustment(component,relation,'improving_still_outside',initial)
    assert progress.startswith('Better.') and not progress.startswith("That's it")
    terms=('wider','widen') if (component,relation)==('stance','below') else ('closer','narrow') if component=='stance' else ('back',) if component=='hips' else ('chest',)
    assert all(any(term in p.lower() for term in terms) for p in (first,second,progress))


def test_no_invented_reverse_and_no_vague_overshoot():
    assert adjustment('hips','above','overcorrected','Recorded sourced base')=='Recorded sourced base'
    with pytest.raises(ValueError):adjustment('hips','above','overcorrected',None)
    text='Bring your feet a little closer together.'
    assert adjustment('stance','above','overcorrected',text)==text
    assert 'closer' in text
