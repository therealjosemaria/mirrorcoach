import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("view_gate", Path(__file__).with_name("check_cached_view.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def evidence():
    return dict(condition_assessments=[dict(group=g, status="documented") for g in module.GROUPS])


ROWS = [dict(source_id="xqvCmoLULNY", packet_frame_index=0),
        dict(source_id="Ul2idJKmpAc", packet_frame_index=25)]


def test_each_missing_condition_prevents_a_metric_claim_without_judging_form():
    for status in ("partial", "missing"):
        for index in range(7):
            data = evidence()
            data["condition_assessments"][index]["status"] = status
            result = module.audit(data, ROWS)
            assert result["documented_metric_input_rows"] == 0
            assert not result["source_form_assessed"] and result["new_spoken_response"] is None


def test_complete_documentation_is_not_coaching_validation():
    result = module.audit(evidence(), ROWS)
    assert result["documented_metric_input_rows"] == 2 and not result["blockers"]
    assert not result["coaching_promoted"] and not result["source_form_assessed"]


@pytest.mark.parametrize("kind", ["missing_group", "duplicate_group", "status", "source", "duplicate_row"])
def test_malformed_or_expanded_scope_stops(kind):
    data, rows = evidence(), ROWS[:]
    if kind == "missing_group": data["condition_assessments"].pop()
    elif kind == "duplicate_group": data["condition_assessments"][1] = data["condition_assessments"][0]
    elif kind == "status": data["condition_assessments"][0]["status"] = "assumed"
    elif kind == "source": rows[0] = dict(source_id="another-video", packet_frame_index=0)
    else: rows.append(rows[0])
    with pytest.raises(ValueError): module.audit(data, rows)
