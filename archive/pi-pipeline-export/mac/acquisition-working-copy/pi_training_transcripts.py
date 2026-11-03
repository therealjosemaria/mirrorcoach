import pathlib,json,hashlib,subprocess,time,datetime,fcntl,os,urllib.request,urllib.error,resource
R=pathlib.Path('/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt');A=R/'runs/acquisition-100';O=R/'runs/pi-preprocessing-b-2026-11-02';T=A/'tools/whisper-cpp-v1.9.5';S=R/'runs/split-audit-2026-11-03/family-split-v4.json';H='d31481cabe32aaf6afad370d10ace4abb06341f305f2f56806a16aa4231c8915';MH='422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def atom(p,v):t=p.with_suffix('.tmp');t.write_text(json.dumps(v,indent=2,ensure_ascii=False));os.replace(t,p)
def norm(raw):
 return [{'id':i,'start':s['offsets']['from']/1000,'end':s['offsets']['to']/1000,'text':s['text'].strip()} for i,s in enumerate(raw['transcription']) if s['text'].strip()]
assert sha(S)==H and sha(T/'ggml-base-q5_1.bin')==MH
roles={r['source_id']:r for r in json.loads(S.read_text())['roles'] if r['assigned_role']=='training_pool'};ready=json.loads((O/'training-source-readiness-v2.json').read_text());status={'split_sha256':H,'training_sources':70,'heldout_processed':0,'entries':[],'pid':os.getpid(),'running':True};caption_block=None
with open(O/'asr-worker.lock','a+') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 for e in sorted(ready['entries'],key=lambda x:(not x['cached_asr_source_bound_ready'],bool(x['native_automatic_caption_languages']),x['source_id'])):
  sid=e['source_id'];r=roles[sid];assert sha(S)==H;src=pathlib.Path(r['video_path']);assert sha(src)==r['sha256'];d=O/'training-transcripts'/sid;d.mkdir(parents=True,exist_ok=True);out=d/'raw-asr.json';row={'source_id':sid,'source_sha256':r['sha256'],'assigned_role':'training_pool'}
  try:
   if out.exists():
    j=json.loads(out.read_text());assert j['source_video_sha256']==r['sha256'];row.update(status='cached_normalized_transcript',path=str(out),segment_count=len(j['raw_asr']['segments']));status['entries'].append(row);atom(O/'transcript-progress.json',status);continue
   if e['cached_asr_source_bound_ready']:
    c=next(x for x in e['cached_asr'] if x['source_hash_bound'] and x['segment_count']);j=json.loads(pathlib.Path(c['path']).read_text());raw=j.get('raw_asr',j);wrapper={'source_video_sha256':r['sha256'],'raw_asr':raw,'provenance':{'kind':'reused_source_bound_cached_asr','original_path':c['path'],'original_sha256':c['sha256'],'no_new_model_call':True}}
   else:
    m=json.loads(pathlib.Path(e['metadata_path']).read_text()) if e['metadata_path'] else {};raw=None;caption_note=None
    if not caption_block:
     candidates=[]
     for field,keys in [('subtitles',e['creator_subtitle_languages']),('automatic_captions',e['native_automatic_caption_languages'])]:
      for lang in keys:
       candidates.extend((lang,v) for v in m.get(field,{}).get(lang,[]) if v.get('ext')=='json3')
     if candidates:
      lang,v=candidates[0]
      try:
       with urllib.request.urlopen(urllib.request.Request(v['url'],headers={'User-Agent':'Mozilla/5.0'}),timeout=20) as response:data=response.read(10_000_000)
       cap=json.loads(data);segments=[]
       for i,ev in enumerate(cap.get('events',[])):
        text=''.join(x.get('utf8','') for x in ev.get('segs',[])).strip();b=ev.get('tStartMs',0)/1000;end=b+ev.get('dDurationMs',0)/1000
        if text and end>b:segments.append({'id':i,'start':b,'end':min(end,float(e['duration_seconds'])),'text':text})
       if segments:raw={'language':lang,'segments':segments};(d/'captions-native.json').write_bytes(data);caption_note={'status':'retrieved_native_json3','language':lang,'raw_sha256':sha(d/'captions-native.json')}
       else:caption_note={'status':'empty_caption_response_use_local_asr'}
      except urllib.error.HTTPError as ex:
       caption_note={'status':'caption_http_error','http_status':ex.code,'no_retry':True}
       if ex.code in [401,403,429]:caption_block={'source_id':sid,'http_status':ex.code,'policy':'stop_caption_network_route_no_retry; ASR already stored media locally'}
      except Exception as ex:caption_note={'status':'caption_retrieval_failed_no_retry','error_type':type(ex).__name__}
    if raw:wrapper={'source_video_sha256':r['sha256'],'raw_asr':raw,'provenance':{'kind':'native_platform_caption','uncertainty':'automatic or creator captions; timing is segment-level, not visible-motion proof','caption':caption_note}}
    else:
     lang=(m.get('language') or 'auto').split('-')[0];lang=lang if lang in ['en','es','pt','de','fr','it','id','auto'] else 'auto';identity={'source_sha256':r['sha256'],'model_sha256':MH,'runtime_commit':'d1be6fde11ac6e0407606b4e42fe72d34add8037','language':lang,'whole_source':True,'threads':4,'processors':1};key=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest();cache=O/'asr-cache'/key;cache.mkdir(exist_ok=True);wav=cache/'audio.wav';rawpath=cache/'transcript.json'
     if not rawpath.exists():
      if not wav.exists():subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(src),'-vn','-ac','1','-ar','16000','-c:a','pcm_s16le','-n',str(wav)],check=True)
      start=time.monotonic()
      with open(cache/'stdout.txt','w') as so,open(cache/'stderr.txt','w') as se:subprocess.run([str(T/'build/bin/whisper-cli'),'-m',str(T/'ggml-base-q5_1.bin'),'-f',str(wav),'-l',lang,'-t','4','-p','1','-ng','-ojf','-osrt','-of',str(cache/'transcript')],stdout=so,stderr=se,check=True)
      atom(cache/'receipt.json',{'identity':identity,'elapsed_seconds':time.monotonic()-start,'audio_sha256':sha(wav),'transcript_sha256':sha(rawpath),'maximum_children_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss})
     j=json.loads(rawpath.read_text());raw={'language':j.get('result',{}).get('language',lang),'segments':norm(j)};wrapper={'source_video_sha256':r['sha256'],'raw_asr':raw,'provenance':{'kind':'pi_whisper_cpp_base_q5_1','identity':identity,'raw_transcript_path':str(rawpath),'raw_transcript_sha256':sha(rawpath),'caption_attempt':caption_note,'caption_network_stop':caption_block,'uncertainty':'machine ASR; segment timestamps only, no observed defect or phase inferred; silent/music hallucinations require screening'}}
   segments=wrapper['raw_asr']['segments'];prev=0
   for s in segments:
    assert 0<=s['start']<=s['end']<=float(e['duration_seconds'])+.1 and s['start']>=prev;prev=s['end']
   atom(out,wrapper);row.update(status='transcript_prepared_requires_instruction_alignment',path=str(out),segment_count=len(segments),kind=wrapper['provenance']['kind'])
  except Exception as ex:row.update(status='failed_preserved_for_inspection',error_type=type(ex).__name__,reason=str(ex)[:220])
  status['entries'].append(row);status['caption_route_stop']=caption_block;status['updated_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();atom(O/'transcript-progress.json',status);print(json.dumps(row),flush=True)
 status['running']=False;atom(O/'transcript-progress.json',status)
