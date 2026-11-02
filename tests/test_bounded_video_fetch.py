import importlib.util
import io
import json
import sys
from pathlib import Path

import pytest

spec=importlib.util.spec_from_file_location('bounded_video',Path(__file__).parents[1]/'scripts/fetch_video_excerpt.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


def test_budget_never_reads_beyond_cap():
    response=io.BytesIO(b'a'*100);budget=m.Budget(31)
    assert len(budget.read(response))==31 and response.tell()==31
    with pytest.raises(ValueError):budget.read(response)
    assert response.tell()==31


def test_exact_and_open_byte_ranges_are_validated():
    assert m.byte_range('bytes=3-7',10)==(3,7)
    assert m.byte_range('bytes=3-',10)==(3,9)
    assert m.byte_range(None,10)==(0,9)
    for invalid in ('bytes=-10','bytes=2-1','bytes=10-','bytes=0-1,3-4'):
        with pytest.raises(ValueError):m.byte_range(invalid,10)


def test_eof_consumes_no_extra_payload():
    budget=m.Budget(30);response=io.BytesIO(b'abc')
    assert budget.read(response)==b'abc'
    assert budget.read(response)==b'' and budget.used==3


def test_failed_decoder_retains_budget_and_failure_reason(tmp_path,monkeypatch):
    class Server:
        server_port=1234
        def __init__(self,*args):pass
        def serve_forever(self):pass
        def shutdown(self):pass
        def server_close(self):pass
    def fail(*args,**kwargs):raise RuntimeError('fixture decoder rejection')
    monkeypatch.setattr(m,'ThreadingHTTPServer',Server)
    monkeypatch.setattr(m.subprocess,'run',fail)
    output=tmp_path/'failed.mp4'
    monkeypatch.setattr(sys,'argv',['fetch','--source-url','https://example.org/video','--source-size','100','--start','0','--duration','1','--max-bytes','30','--output',str(output)])
    with pytest.raises(RuntimeError,match='fixture decoder rejection'):m.main()
    report=json.loads(output.with_suffix('.failure.json').read_text())
    assert report['upstream_payload_bytes']==0 and report['max_upstream_payload_bytes']==30
    assert report['status']=='failed_excerpt_not_admitted_to_inference'
    assert 'fixture decoder rejection' in report['error']
