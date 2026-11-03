"""Fail-closed orchestration checks for the frozen repaired-task experiment."""
import ast
import hashlib
import json
from pathlib import Path

from .packet_contract import validate_schedule


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def verify_freeze(root, repo):
    evaluation = json.loads((root / 'EVALUATION_LOCK.json').read_text())
    for name, expected in evaluation['files'].items():
        if sha(root / name) != expected:
            raise ValueError('Frozen evaluation changed: ' + name)
    lock = json.loads((root / 'frozen/freeze-lock.json').read_text())
    for name, expected in lock['inputs'].items():
        path = Path(name) if Path(name).is_absolute() else repo / name
        if sha(path) != expected:
            raise ValueError('Frozen input changed: ' + name)
    for name, expected in lock['outputs'].items():
        if sha(root / 'frozen' / name) != expected:
            raise ValueError('Frozen packet changed: ' + name)
    if sha(repo / 'mirrorcoach/packet_contract.py') != lock['contract_code_sha256']:
        raise ValueError('Frozen scorer/template changed')
    packet = json.loads((root / 'frozen/packet.json').read_text())
    settings = json.loads((root / 'PROPOSED_SETTINGS.json').read_text())
    order = json.loads((root / 'frozen/training-order.json').read_text())
    fit = [r for r in packet['records'] if r['local_role'] == 'fit']
    diagnostics = [r for r in packet['records'] if r['local_role'] == 'exposed_diagnostic']
    validate_schedule(order, [r['id'] for r in fit], [r['id'] for r in packet['replay']],
                      [r['id'] for r in packet['protected_monitoring']] + [r['id'] for r in diagnostics], 2)
    if len(fit) != 9 or len(packet['replay']) != 38 or len(order) != 94:
        raise ValueError('Frozen optimization counts changed')
    return packet, settings, order


def isolated_helpers(path, expected, names, scope):
    if sha(path) != expected:
        raise ValueError('Mechanics helper identity changed')
    tree = ast.parse(Path(path).read_text())
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    if {n.name for n in nodes} != set(names):
        raise ValueError('Missing mechanics helper')
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), 'exec'), scope)
    return scope


def retention_pass(rows, keep, standing):
    by_id = {r['id']: r for r in rows}
    return all(by_id.get(k, {}).get('activity_correct') is True for k in keep) and all(
        by_id.get(k, {}).get('standing_nocue') is True for k in standing)


def fit_pass(rows, fit):
    by_id = {r['id']: r for r in rows}
    return len(by_id) == len(fit) and all(by_id.get(r['id'], {}).get('complete') is True for r in fit)


def grid_check(grid, frames):
    expected = [[frames // 2, 12, 24]]
    if frames not in (4, 6, 8) or grid != expected:
        raise ValueError('Postprocessor grid differs from approved prediction')
    return sum(t*h*w//4 for t,h,w in grid)


def relative_ticks(times):
    if not times:
        raise ValueError('Source times required')
    ticks = [round((t-times[0])*1e6) for t in times]
    if not ticks or ticks[0] != 0 or any(a >= b for a,b in zip(ticks,ticks[1:])):
        raise ValueError('Distinct chronological source times required')
    return ticks


def diagnostic_pass(rows, cases):
    by_id = {r['id']:r for r in rows}
    positives = [c for c in cases if c['accepted_cues']]
    nulls = [c for c in cases if not c['accepted_cues']]
    return (len(rows)==len(by_id)==8 and len(positives)==6 and len(nulls)==2
            and sum(by_id.get(c['id'],{}).get('complete') is True for c in positives)>=5
            and all(by_id.get(c['id'],{}).get('complete') is True for c in nulls)
            and all(by_id.get(c['id'],{}).get('activity_correct') is True for c in cases)
            and all(r.get('format_valid') and r.get('correction_null') and r.get('unknown_verified')
                    and r.get('cue_status') in {'supported','appropriate_silence'} for r in rows))
