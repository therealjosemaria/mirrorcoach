import ast
from pathlib import Path
import pytest
from scripts.training.run_field_balanced_pilot import helper_definitions, HELPERS, memory_free, verify_roles


def test_only_pinned_function_definitions_are_reused():
    tree = helper_definitions(Path('scripts/training/run_paired_torso_pilot.py'))
    assert all(isinstance(node, ast.FunctionDef) for node in tree.body)
    assert {n.name for n in tree.body} == set(HELPERS)
    assert 'loss' not in HELPERS and 'main' not in HELPERS


def test_actual_memory_output_is_parsed_and_missing_measurement_fails():
    assert memory_free('System-wide memory free percentage: 71%') == 71
    with pytest.raises(ValueError): memory_free('unavailable')


def test_final_or_hash_mismatched_sources_cannot_enter_the_run():
    packet = {'units': [{'source_id': 'a', 'source_sha256': 'x'}]}
    authority = {'roles': [{'source_id': 'a', 'sha256': 'x', 'assigned_role': 'training_pool'}]}
    verify_roles(packet, authority)
    authority['roles'][0]['assigned_role'] = 'final_test'
    with pytest.raises(ValueError): verify_roles(packet, authority)
    authority['roles'][0].update(assigned_role='training_pool', sha256='other')
    with pytest.raises(ValueError): verify_roles(packet, authority)
