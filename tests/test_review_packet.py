import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location('review_builder', Path(__file__).parents[1] / 'scripts/build_squat_review.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def prepare(root, filename='example.mp4'):
    (root / 'review').mkdir()
    (root / 'download-manifest.json').write_text(json.dumps({'clips': [{'id': 's', 'source_url': 'https://example.com', 'license': 'fixture', 'artist_html': '</script><b>test</b>'}]}))
    (root / 'review/clips.json').write_text(json.dumps([{'id': 'c', 'source_id': 's', 'path': str(root / 'review' / filename), 'sha256': 'a'*64, 'source_start_seconds': 18, 'source_end_seconds': 35}]))


def test_builds_local_unreviewed_packet_and_escapes_script_content(tmp_path):
    prepare(tmp_path)
    page = module.build(tmp_path)
    assert '__CONFIG__' not in page
    assert 'example.mp4' in page and 'source_start": 18' in page
    assert '</script><b>test' not in page
    assert 'timing_status' in page and "?'reviewed':'draft'" in page
    assert 'No form label is assumed' in page


def test_rejects_media_outside_review_directory(tmp_path):
    prepare(tmp_path, '../outside.mp4')
    with pytest.raises(ValueError):
        module.build(tmp_path)


def test_preserves_source_notice_and_editing_context_without_expected_count(tmp_path):
    prepare(tmp_path)
    manifest = tmp_path / 'download-manifest.json'
    data = json.loads(manifest.read_text())
    data['clips'][0]['notice'] = 'No endorsement </script>'
    manifest.write_text(json.dumps(data))
    clips = tmp_path / 'review/clips.json'
    data = json.loads(clips.read_text())
    data[0]['review_context'] = 'Edited hold; exclude natural-tempo labels'
    data[0]['display_name'] = 'Marine Bodyweight Squat — 14 seconds'
    clips.write_text(json.dumps(data))
    page = module.build(tmp_path)
    assert 'No endorsement' in page and 'No endorsement </script>' not in page
    assert 'Edited hold; exclude natural-tempo labels' in page
    assert 'Marine Bodyweight Squat' in page
    assert 'option.textContent=c.display_name' in page
    assert "el('notice').textContent=current.notice" in page
    assert 'draft visual estimate' not in page
