import json

import pytest

from mirrorcoach.repaired_run import diagnostic_pass, fit_pass, grid_check, isolated_helpers, relative_ticks, retention_pass, sha


def test_same_case_retention_cannot_swap_in_other_correct_cases():
    rows = [dict(id='a', activity_correct=False), dict(id='b', activity_correct=True),
            dict(id='standing', activity_correct=True, standing_nocue=True)]
    assert not retention_pass(rows, ['a','standing'], ['standing'])
    rows[0]['activity_correct'] = True
    assert retention_pass(rows, ['a','standing'], ['standing'])
    rows[-1]['standing_nocue'] = False
    assert not retention_pass(rows, ['a','standing'], ['standing'])


def test_incomplete_fit_does_not_open_diagnostic_gate():
    fit = [dict(id='a'), dict(id='b')]
    assert not fit_pass([dict(id='a',complete=True)],fit)
    assert not fit_pass([dict(id='a',complete=True),dict(id='b',complete=False)],fit)
    assert fit_pass([dict(id='a',complete=True),dict(id='b',complete=True)],fit)


def test_grid_mismatch_stops_instead_of_adjusting_budget():
    assert grid_check([[3,12,24]],6)==216
    with pytest.raises(ValueError): grid_check([[3,14,28]],6)
    with pytest.raises(ValueError): grid_check([[2,12,24],[2,12,24]],4)


def test_source_clock_is_relative_microseconds_not_fake_native_fps():
    assert relative_ticks([12.16,12.8,13.48]) == [0,640000,1320000]
    for times in ([],[1.,1.],[2.,1.]):
        with pytest.raises(ValueError): relative_ticks(times)


def test_helper_selection_does_not_run_top_level_training(tmp_path):
    path = tmp_path/'historical.py'
    path.write_text('raise RuntimeError("never execute top level")\ndef chosen(): return 42\n')
    scope = isolated_helpers(path,sha(path),{'chosen'},{})
    assert scope['chosen']()==42
    with pytest.raises(ValueError): isolated_helpers(path,'changed',{'chosen'},{})
    with pytest.raises(ValueError): isolated_helpers(path,sha(path),{'missing'},{})


def test_exposed_gate_cannot_hide_a_wrong_activity_or_unsupported_addition():
    cases=[dict(id=str(i),accepted_cues=['cue'] if i<6 else []) for i in range(8)]
    rows=[dict(id=str(i),complete=True,activity_correct=True,format_valid=True,
               correction_null=True,unknown_verified=True,cue_status='supported' if i<6 else 'appropriate_silence') for i in range(8)]
    assert diagnostic_pass(rows,cases)
    rows[0].update(complete=False,cue_status='appropriate_silence')
    assert diagnostic_pass(rows,cases)  # Exactly one missed positive opportunity allowed.
    rows[0]['activity_correct']=False
    assert not diagnostic_pass(rows,cases)
    rows[0].update(activity_correct=True,cue_status='unverified_or_unsupported')
    assert not diagnostic_pass(rows,cases)
