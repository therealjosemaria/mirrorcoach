"""Verify portable text/code archive mappings without external media or credentials."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path


def verify_record(repo: Path, relative: str, expected: str) -> str | None:
    root = repo.resolve()
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        return 'path escapes repository'
    if not path.is_file():
        return 'missing archived file'
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        return 'SHA-256 mismatch'
    return None


def verify(repo: Path) -> dict:
    folder = repo / 'docs/archives/2026-11-03'
    checks = []
    excluded = 0
    for name, key in [('MAC_TEXT_ARTIFACT_MAP.json', 'sources'),
                      ('PI_WORKING_TREE_MAP.json', 'files'),
                      ('PI_PIPELINE_EXPORT_MAP.json', 'files')]:
        for row in json.loads((folder / name).read_text())[key]:
            if row.get('repository_path'):
                checks.append((name, row['repository_path'], row['sha256']))
            else:
                excluded += 1
    for row in json.loads((folder / 'LEGACY_EVIDENCE_MAP.json').read_text())['files']:
        if row['archive_state'] == 'stage_existing_project_evidence':
            checks.append(('LEGACY_EVIDENCE_MAP.json', row['path'], row['sha256']))
        else:
            excluded += 1
    for row in json.loads((folder / 'pi-audit/DELIVERY_INDEX.json').read_text()):
        checks.append(('pi-audit/DELIVERY_INDEX.json', row['path'], row['source_sha256']))
    network = folder / 'NETWORK_FOLLOWTHROUGH_INDEX.json'
    if network.exists():
        for row in json.loads(network.read_text())['files']:
            checks.append(('NETWORK_FOLLOWTHROUGH_INDEX.json', row['repository_path'], row['sha256']))
    errors = []
    for manifest, path, expected in checks:
        if reason := verify_record(repo, path, expected):
            errors.append(dict(manifest=manifest, path=path, reason=reason))
    return dict(mapped_references_checked=len(checks),
                distinct_repository_files=len({path for _, path, _ in checks}),
                intentional_external_exclusions=excluded,
                errors=errors,
                no_external_assets_or_network_required=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    result = verify(args.repo)
    print(json.dumps(result, indent=2))
    return bool(result['errors'])


if __name__ == '__main__':
    raise SystemExit(main())
