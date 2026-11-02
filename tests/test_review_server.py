from functools import partial
from http.server import ThreadingHTTPServer
import importlib.util
from pathlib import Path
import threading
import urllib.error
import urllib.request

import pytest

spec = importlib.util.spec_from_file_location('review_server', Path(__file__).parents[1] / 'scripts/serve_squat_review.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_range_boundaries():
    assert module.byte_range('bytes=2-4', 10) == (2, 4)
    assert module.byte_range('bytes=8-', 10) == (8, 9)
    assert module.byte_range('bytes=-3', 10) == (7, 9)
    assert module.byte_range('bytes=0-100', 10) == (0, 9)
    for value in ['bytes=10-', 'bytes=4-2', 'bytes=-0', 'bytes=0-1,3-4', 'bogus']:
        with pytest.raises(ValueError):
            module.byte_range(value, 10)


def test_bind_is_private_and_explicit():
    assert module.private_bind('127.0.0.1') == '127.0.0.1'
    assert module.private_bind('100.64.230.61') == '100.64.230.61'
    for value in ['0.0.0.0', '8.8.8.8', '192.168.1.1', '::', '::1']:
        with pytest.raises(ValueError):
            module.private_bind(value)


def test_serves_exact_partial_content_and_rejects_outside_range(tmp_path):
    (tmp_path / 'video.mp4').write_bytes(b'0123456789')
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(module.ReviewHandler, directory=str(tmp_path)))
    thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
    url = f'http://127.0.0.1:{server.server_port}/video.mp4'
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'Range':'bytes=2-4'})) as response:
            assert response.status == 206
            assert response.headers['Content-Range'] == 'bytes 2-4/10'
            assert response.headers['Accept-Ranges'] == 'bytes'
            assert response.read() == b'234'
        with urllib.request.urlopen(url) as response:
            assert response.status == 200 and response.read() == b'0123456789'
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(urllib.request.Request(url, headers={'Range':'bytes=20-'}))
        assert error.value.code == 416
    finally:
        server.shutdown();server.server_close();thread.join()
