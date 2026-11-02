import copy
import json
from urllib.error import HTTPError
import pytest
from mirrorcoach.transcript_prep import PreparationQueue, validate_packet, validate_output


def packet():
 return dict(source_id='clip1',source_family='family1',split='development',rights_status='synthetic',segments=[dict(id='s1',start=1,end=3,text='Stay low for this pulse drill.',asr_uncertainty='synthetic')])

def output():
 return dict(records=[dict(segment_id='s1',support='Stay low',instruction_paraphrase='Keep the pulse low.',exercise='squat',variant='pulse',phase='bottom',applicability='selected pulse drill only',uncertainty='synthetic example')],abstentions=[])

def response():
 return dict(model='campus-qwen',choices=[dict(finish_reason='stop',message=dict(content=json.dumps(output())))])

def test_source_span_and_timestamp():
 r=validate_output(output(),packet())['records'][0]
 assert (r['start'],r['end'],r['asr_uncertainty'])==(1,3,'synthetic')

@pytest.mark.parametrize('change',[{'support':'Lock knees'}, {'segment_id':'invented'}])
def test_reject_unfaithful_support(change):
 o=output();o['records'][0].update(change)
 with pytest.raises(ValueError):validate_output(o,packet())

def test_incomplete_and_duplicate_coverage():
 for o in (dict(records=[],abstentions=[]),dict(records=output()['records'],abstentions=[dict(segment_id='s1',reason='duplicate')])):
  with pytest.raises(ValueError):validate_output(o,packet())

@pytest.mark.parametrize('field,value',[('split','test'),('source_family','')])
def test_provenance_split_guard(field,value):
 p=packet();p[field]=value
 with pytest.raises(ValueError):validate_packet(p)

def test_nonfinite_timestamp():
 p=packet();p['segments'][0]['end']=float('nan')
 with pytest.raises(ValueError):validate_packet(p)

def test_cache_offline_and_no_secret(tmp_path):
 q=PreparationQueue(tmp_path,base_url='https://example.invalid/v1',model='fixture',max_requests=1)
 r=q.run(packet(),api_key='secret-fixture',transport=lambda *_:response())
 assert not r['cache_hit']
 cached=PreparationQueue(tmp_path,base_url='https://example.invalid/v1',model='fixture',max_requests=0)
 assert cached.run(packet(),api_key='',transport=lambda *_:pytest.fail('network'))['cache_hit']
 assert all('secret-fixture' not in p.read_text() for p in tmp_path.iterdir())

def test_family_and_model_cache_isolation(tmp_path):
 q=PreparationQueue(tmp_path,base_url='https://example.invalid',model='a',max_requests=2)
 q.run(packet(),api_key='',transport=lambda *_:response())
 p=packet();p['source_family']='family2'
 assert not q.run(p,api_key='',transport=lambda *_:response())['cache_hit']
 other=PreparationQueue(tmp_path,base_url='https://example.invalid',model='b',max_requests=0)
 with pytest.raises(RuntimeError):other.run(packet(),api_key='')

def test_budget_preserves_queue(tmp_path):
 q=PreparationQueue(tmp_path,base_url='https://example.invalid',model='a',max_requests=0)
 with pytest.raises(RuntimeError):q.run(packet(),api_key='')
 assert list(tmp_path.glob('*.pending.json'))
 assert not list(tmp_path.glob('*.result.json'))

def test_rate_limit_bounded_retry(tmp_path):
 calls=[];sleeps=[]
 def limited(*_):
  calls.append(1)
  raise HTTPError('https://example.invalid',429,'limited',{},None)
 q=PreparationQueue(tmp_path,base_url='https://example.invalid',model='a',max_requests=2)
 with pytest.raises(RuntimeError):q.run(packet(),api_key='',transport=limited,sleep=sleeps.append)
 assert len(calls)==2 and sleeps==[1]
 assert len(list(tmp_path.glob('*.attempt-*.json')))==2

def test_no_fake_fallback_truncation(tmp_path):
 q=PreparationQueue(tmp_path,base_url='https://example.invalid',model='a')
 r=response();r['choices'][0]['finish_reason']='length'
 with pytest.raises(ValueError):q.run(packet(),api_key='',transport=lambda *_:r)
 assert not list(tmp_path.glob('*.result.json'))


def test_invalid_response_retains_provenance_not_credentials(tmp_path):
 q=PreparationQueue(tmp_path,base_url='https://example.invalid',model='a',max_requests=1)
 r=response();o=output();o['records'][0]['support']='invented';r['choices'][0]['message']['content']=json.dumps(o)
 with pytest.raises(ValueError):q.run(packet(),api_key='never-persist-this',transport=lambda *_:r)
 files=list(tmp_path.glob('*.invalid-*.json'));assert len(files)==1
 audit=json.loads(files[0].read_text());assert audit['status']=='rejected_output_not_training_admitted'
 assert audit['response']==r and audit['identity']['packet']==packet()
 assert audit['validation_reason']=='Support is not a faithful short source span'
 assert 'never-persist-this' not in files[0].read_text()
 assert not list(tmp_path.glob('*.result.json'))
