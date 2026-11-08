import json
from pathlib import Path

import pytest

from mirrorcoach.stance_response import assess


def checked(value, **kwargs):
    return assess(value, reference_id="selected-front-stance", evidence_id="visible-setup",
                  placement_confirmed=True, **kwargs)


@pytest.mark.parametrize("value,relation,distance", [(.8,"below",.1),(.9,"inside",0),
    (1.,"inside",0),(1.1,"inside",0),(1.2,"above",.1)])
def test_band_and_inclusive_boundaries(value, relation, distance):
    out = checked(value)
    assert out["relation"] == relation
    assert out["distance"] == pytest.approx(distance)
    assert bool(out["correction"]) != bool(out["affirmation"])


def test_opposite_actions_move_toward_selected_target():
    assert checked(.8)["correction"] == "Move your feet a little farther apart."
    assert checked(1.2)["correction"] == "Bring your feet a little closer together."
    assert checked(1)["affirmation"] == "Good stance."


@pytest.mark.parametrize("value", [None,0,-1,True,"1",float("nan"),float("inf")])
def test_bad_measurements_never_become_fault_or_praise(value):
    out=checked(value)
    assert out["relation"] == "unavailable"
    assert out["correction"] is out["affirmation"] is out["distance"] is None
    json.dumps(out, allow_nan=False)


@pytest.mark.parametrize("kwargs", [{"observable":False},{"comparable_view":False}])
def test_unadmitted_view_or_observation_has_no_direction(kwargs):
    assert checked(.5,**kwargs)["relation"] == "unavailable"


def test_pixel_jitter_cannot_confirm_new_placement():
    for value in (.4,1,1.6):
        out=assess(value,reference_id="target",evidence_id="frame")
        assert out["reason"] == "placement_not_confirmed"
        assert out["correction"] is out["affirmation"] is None


@pytest.mark.parametrize("lower,upper", [(1.1,1.2),(0,1.1),(.9,.8),(1,1),
    (float("nan"),1.1),(.9,float("inf"))])
def test_bad_configuration_raises(lower,upper):
    with pytest.raises(ValueError):
        checked(1,lower=lower,upper=upper)


def test_cached_healthfx_frozen_labels():
    root=Path(__file__).resolve().parents[1]
    contract=json.loads((root/"benchmarks/training-runs/2026-11-09/technique-response-v1/stance/CONTRACT.json").read_text())
    samples=json.loads((root/"benchmarks/training-runs/2026-11-04/four-component-measurement-v2/MEASUREMENTS.json").read_text())["samples"]
    for case in contract["real_cases"]:
        sample=next(x for x in samples if abs(x["source_pts_seconds"]-case["time"])<1e-7)
        out=assess(sample["stance"].get("relative_ratio"),
                   reference_id=contract["reference_id"],evidence_id=sample["id"],
                   placement_confirmed=case["placement_confirmed"],
                   comparable_view=case.get("comparable_view",True))
        assert out["relation"] == case["expected"]
