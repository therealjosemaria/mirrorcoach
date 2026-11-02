import hashlib
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location('progress_review', Path(__file__).parents[1] / 'scripts/build_progress_review.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def fixture(tmp_path):
    (tmp_path / 'clip.mp4').write_bytes(b'fixture')
    media = {'file': 'clip.mp4', 'sha256': hashlib.sha256(b'fixture').hexdigest()}
    return {'clips': [{'display_name': 'White T-shirt — 28 seconds <script>bad</script>',
                       'description': 'Unreviewed footage', 'original': dict(media), 'diagnostic': dict(media),
                       'review_role': 'pending_high_level_review', 'source_url': 'https://example.org/video',
                       'attribution': 'Creator', 'transforms': 'Crop, unchanged clock'}]}


def test_named_review_escapes_content_and_never_approves_examples(tmp_path):
    manifest = fixture(tmp_path)
    page = module.build(tmp_path, manifest)
    assert '<script>bad</script>' not in page
    assert 'White T-shirt' in page and 'no timestamps needed' in page
    assert 'ORIGINAL — review this first' in page
    assert '<input' not in page and '<script' not in page
    manifest['clips'][0]['review_role'] = 'already_reviewed_anchor'
    assert 'no repeated review requested' in module.build(tmp_path, manifest)
    for role in ('accepted_training_reference','accepted_evaluation_example'):
        manifest['clips'][0]['review_role']=role
        page=module.build(tmp_path,manifest)
        assert 'All clips in this batch have been accepted' in page
        assert 'When available, reply using this clip name' not in page
        assert 'no repeated review requested' in page
    manifest['clips'][0]['review_role']='unreviewed_evidence_only'
    page=module.build(tmp_path,manifest)
    assert 'No response is requested' in page and 'All clips in this batch have been accepted' not in page
    assert 'Reply in the chat when available' not in page


def test_rejects_changed_media_or_path_escape(tmp_path):
    manifest = fixture(tmp_path)
    manifest['clips'][0]['original']['sha256'] = '0' * 64
    with pytest.raises(ValueError, match='hash mismatch'):
        module.build(tmp_path, manifest)
    manifest['clips'][0]['original']['file'] = '../outside.mp4'
    with pytest.raises(ValueError):
        module.build(tmp_path, manifest)
