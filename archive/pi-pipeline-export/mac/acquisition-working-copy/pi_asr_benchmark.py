import pathlib,json,hashlib,subprocess,time,datetime,fcntl,os,resource
R=pathlib.Path('/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt');T=R/'runs/acquisition-100/tools/whisper-cpp-v1.9.5';O=R/'runs/pi-preprocessing-b-2026-11-02';S=R/'runs/split-audit-2026-11-03/family-split-v4.json';H='d31481cabe32aaf6afad370d10ace4abb06341f305f2f56806a16aa4231c8915'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(S)==H; assert sha(T/'ggml-base-q5_1.bin')=='422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898'
rows={r['source_id']:r for r in json.loads(S.read_text())['roles'] if r['assigned_role']=='training_pool'}; results=[]
with open(O/'asr-worker.lock','a+') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 for sid,lang in [('_cejdPlc4qw','en'),('aUpuffoGm_A','es')]:
  r=rows[sid];src=pathlib.Path(r['video_path']);assert sha(src)==r['sha256'];identity={'source_sha256':r['sha256'],'offset_seconds':0,'duration_limit_seconds':30,'model_sha256':sha(T/'ggml-base-q5_1.bin'),'runtime_commit':'d1be6fde11ac6e0407606b4e42fe72d34add8037','language':lang,'threads':4,'processors':1,'segment_timestamps_only':True};key=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest();d=O/'asr-cache'/key;d.mkdir(parents=True,exist_ok=True);receipt=d/'receipt.json'
  if receipt.exists():results.append(json.loads(receipt.read_text()));continue
  wav=d/'audio.wav';
  if not wav.exists():subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(src),'-t','30','-vn','-ac','1','-ar','16000','-c:a','pcm_s16le','-n',str(wav)],check=True)
  duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(wav)]));cmd=[str(T/'build/bin/whisper-cli'),'-m',str(T/'ggml-base-q5_1.bin'),'-f',str(wav),'-l',lang,'-t','4','-p','1','-ng','-ojf','-osrt','-of',str(d/'transcript')];start=time.monotonic()
  with open(d/'stdout.txt','w') as so,open(d/'stderr.txt','w') as se:subprocess.run(cmd,stdout=so,stderr=se,check=True)
  elapsed=time.monotonic()-start;raw=json.loads((d/'transcript.json').read_text());segments=raw['transcription'];prev=0
  for s in segments:
   b=s['offsets']['from']/1000;e=s['offsets']['to']/1000;assert 0<=b<=e<=duration+0.05 and b>=prev;prev=e
  rss=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
  result={'source_id':sid,'identity':identity,'source_path_pi':str(src),'audio_sha256':sha(wav),'duration_seconds':duration,'elapsed_seconds':elapsed,'realtime_factor':elapsed/duration,'maximum_children_rss_kib':rss,'rss_measurement':'Python RUSAGE_CHILDREN high-water mark including FFmpeg; conservative process bound, not isolated Whisper peak','segment_count':len(segments),'timestamps_monotonic_in_bounds':True,'transcript_json':str(d/'transcript.json'),'transcript_sha256':sha(d/'transcript.json'),'language':raw.get('result',{}).get('language'),'quality_status':'machine transcript, not human-reference validated; no observed-motion labels','created_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()};receipt.write_text(json.dumps(result,indent=2));results.append(result);print(json.dumps(result),flush=True)
 (O/'asr-benchmark-results.json').write_text(json.dumps({'split_sha256':H,'heldout_processed':0,'results':results},indent=2))
