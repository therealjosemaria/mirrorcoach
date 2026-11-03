import copy
import pytest
from scripts.run_stance_transfer import validate_card


def card():
    return dict(source={'assigned_role':'training_pool'},images={k:{'sha256':k} for k in ['reference','narrower','matched']},cases=[dict(id='T1',current='narrower'),dict(id='T2',current='matched')])


def test_transfer_rejects_identity_shortcut_and_ineligible_source():
    c=card();validate_card(c)
    c['images']['matched']['sha256']='reference'
    with pytest.raises(ValueError,match='nonidentical'):validate_card(c)
    c=card();c['source']['assigned_role']='sealed_final'
    with pytest.raises(ValueError,match='training-pool'):validate_card(c)


def test_transfer_preserves_case_order():
    c=card();c['cases'].reverse()
    with pytest.raises(ValueError,match='order'):validate_card(c)
