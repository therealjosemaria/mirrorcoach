import json
from pathlib import Path
import pytest
from mirrorcoach.squat_teaching import SquatTeachingSession


def test_known_standing_gets_introduction_without_stand_command():
    teacher=SquatTeachingSession('bodyweight_squat')
    messages=teacher.begin(standing=True)
    contract=json.loads(Path('benchmarks/training-runs/2026-11-07/squat-teaching-intro-v1/CONTRACT.json').read_text())
    assert messages==contract['intro']
    assert all('stand up to get ready' not in m for m in messages)
    assert teacher.begin(standing=True)==[]


def test_not_standing_gets_setup_instruction_before_foot_placement():
    messages=SquatTeachingSession('bodyweight_squat').begin(standing=False)
    assert messages[1]=="Let's stand up to get ready."
    assert messages[2].startswith('Place your feet')


def test_unknown_posture_is_not_claimed_and_invalid_input_does_not_consume_session():
    teacher=SquatTeachingSession('bodyweight_squat')
    with pytest.raises(ValueError):teacher.begin(standing='not sure')
    assert len(teacher.begin())==4
    with pytest.raises(ValueError):SquatTeachingSession('curl')
