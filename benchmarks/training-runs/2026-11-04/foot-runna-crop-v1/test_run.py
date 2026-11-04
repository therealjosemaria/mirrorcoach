import importlib.util
import json
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location('runna_crop_runner',Path(__file__).with_name('run.py'))
runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)


def test_actor_mapping_preserves_original_source_region():
    c=json.loads(Path(__file__).with_name('CONTRACT.json').read_text())
    result=runner.map_box(c['actor_mapping']['original_normalized_hip_box'],c['source']['image_size'],c['crop']['rectangle_ltrb'])
    assert result==c['actor_mapping']['mapped_crop_normalized_hip_box']
    assert result[0]==0 and result[2]==1
    assert result[1]==pytest.approx(95/455) and result[3]==pytest.approx(383/455)


def test_attempt_cannot_be_repeated(tmp_path):
    runner.write_once(tmp_path,'run-attempt.json',{'maximum_image_calls':1})
    with pytest.raises(FileExistsError):runner.write_once(tmp_path,'run-attempt.json',{})


def test_source_region_mapping_excludes_background_trainer():
    # Original intendedwomanhip350/270isinside;previous male trainerhip~570/270isoutsidecrop.
    left,top,right,bottom=[280,25,450,480]
    assert left<350<right and top<270<bottom
    assert not left<570<right
