import hashlib

import pytest

from scripts.build_guidance_demo import build


def test_demo_names_scope_and_hashes_without_claiming_validation(tmp_path):
    (tmp_path/'demo.mp4').write_bytes(b'demo')
    clip={'title':'White T-shirt <script>bad</script>','file':'demo.mp4','sha256':hashlib.sha256(b'demo').hexdigest(),
          'source_seconds':28,'prototype_seconds':28,'note':'Already accepted source; draft narration','original_url':'https://example.com/original'}
    page=build(tmp_path,{'clips':[clip]})
    assert '<script>bad</script>' not in page and 'White T-shirt' in page
    assert 'overall knee-bend range only' in page and 'No response or timestamp marking' in page
    assert 'not independently labelled bad-form video' in page
    clip['sha256']='0'*64
    with pytest.raises(ValueError):build(tmp_path,{'clips':[clip]})
