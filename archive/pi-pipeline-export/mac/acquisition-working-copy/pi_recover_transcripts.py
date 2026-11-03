import pathlib,json,hashlib,subprocess,time,fcntl,os,urllib.request,urllib.error,collections,datetime,re
R=pathlib.Path('/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt');A=R/'runs/acquisition-100';O=R/'runs/pi-preprocessing-b-2026-11-02';T=A/'tools/whisper-cpp-v1.9.5';S=R/'runs/split-audit-2026-11-03/family-split-v4.json';SH='d31481cabe32aaf6afad370d10ace4abb06341f305f2f56806a16aa4231c8915'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def atom(p,j):t=p.with_suffix('.tmp');t.write_text(json.dumps(j,indent=2,ensure_ascii=False));os.replace(t,p)
def normalize(items,duration):
 rows=[];discard=[];adjust=[]
 for z in sorted(items,key=lambda x:(x['start'],x['end'])):
  text=z['text'].strip();b=float(z['start']);e=float(z['end'])
  if not text or re.fullmatch(r'[\[(].*[\])]',text) or b>=duration or e<=b:discard.append({'original':z,'reason':'non_speech_or_outside_media'});continue
  row=dict(z,start=max(0,b),end=min(e,duration),original_timing={'start':b,'end':e})
  if rows and text==rows[-1]['text'] and b<rows[-1]['end']:discard.append({'original':z,'reason':'overlapping_duplicate_caption_display'});continue
  rows.append(row)
 for i,s in enumerate(rows):
  if i+1<len(rows) and s['end']>rows[i+1]['start']:
   if rows[i+1]['start']<=s['start']:s['exclude_reason']='simultaneous_ambiguous_caption_event';continue
   old=s['end'];s['end']=rows[i+1]['start'];adjust.append({'id':s['id'],'old_end':old,'new_end':s['end'],'reason':'caption_or_ASR_overlap_resegmented_at_next_event_start; not exact word alignment'})
  if s['end']!=s['original_timing']['end']:adjust.append({'id':s['id'],'original':s['original_timing'],'normalized':{'start':s['start'],'end':s['end']},'reason':'media_boundary_or_overlap_clamp_original_preserved'})
 rows=[s for s in rows if not s.get('exclude_reason') and s['end']>s['start']];return rows,discard,adjust
assert sha(S)==SH;roles={r['source_id']:r for r in json.loads(S.read_text())['roles'] if r['assigned_role']=='training_pool'};readiness=json.loads((O/'training-source-readiness-v2.json').read_text())['entries'];progress={'pid':os.getpid(),'running':True,'split_sha256':SH,'heldout_processed':0,'entries':[]};network_stop=None
# Cache lookup must be bound to actual saved source hash and cover full audio.
lookup=collections.defaultdict(list)
for f in (O/'asr-cache').glob('*/receipt.json'):
 j=json.loads(f.read_text());identity=j.get('identity',{});h=identity.get('source_sha256');dur=j.get('duration_seconds');lookup[h].append((f,j))
with open(O/'asr-worker.lock','a+') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 for e in readiness:
  sid=e['source_id'];r=roles[sid];dest=O/'training-transcripts-v2'/sid;dest.mkdir(parents=True,exist_ok=True);out=dest/'raw-asr.json';row={'source_id':sid,'source_sha256':r['sha256']}
  try:
   assert sha(S)==SH and sha(pathlib.Path(r['video_path']))==r['sha256'];dur=float(e['duration_seconds']);md=json.loads(pathlib.Path(e['metadata_path']).read_text()) if e['metadata_path'] else {};native=(md.get('language') or 'unknown').split('-')[0];items=None;provenance={};lang=None
   if out.exists():
    j=json.loads(out.read_text());assert j['source_video_sha256']==r['sha256'];row.update(status=j['preparation_status'],path=str(out),segments=len(j['raw_asr']['segments']));progress['entries'].append(row);atom(O/'transcript-recovery-progress.json',progress);continue
   # Reuse original source-bound prior ASR (never a translated caption misidentified as original speech).
   prior=O/'training-transcripts'/sid/'raw-asr.json'
   if prior.exists():
    j=json.loads(prior.read_text());kind=j['provenance']['kind']
    if kind=='reused_source_bound_cached_asr':items=j['raw_asr']['segments'];lang=j['raw_asr'].get('language');provenance={'kind':'reused_source_bound_cached_asr','path':str(prior),'sha256':sha(prior)}
   if items is None:
    for receipt,j in lookup[r['sha256']]:
     identity=j.get('identity',{});full=identity.get('whole_source') or (identity.get('offset_seconds')==0 and float(j.get('duration_seconds',0))>=dur-.05)
     if full and (receipt.parent/'transcript.json').exists():
      p=receipt.parent/'transcript.json';raw=json.loads(p.read_text());items=[{'id':i,'start':s['offsets']['from']/1000,'end':s['offsets']['to']/1000,'text':s['text']} for i,s in enumerate(raw['transcription'])];lang=raw.get('result',{}).get('language');provenance={'kind':'pi_whisper_cpp_base_q5_1','raw_path':str(p),'raw_sha256':sha(p),'receipt':str(receipt)};break
   if items is None and not network_stop and native!='unknown':
    keys=[k for k in md.get('automatic_captions',{}) if k.endswith('-orig') and k.split('-')[0]==native];options=[(k,v) for k in keys for v in md['automatic_captions'][k] if v.get('ext')=='json3']
    if options:
     k,v=options[0]
     try:
      with urllib.request.urlopen(urllib.request.Request(v['url'],headers={'User-Agent':'Mozilla/5.0'}),timeout=20) as response:data=response.read(10_000_000)
      p=dest/'captions-native-original-audio.json';p.write_bytes(data);raw=json.loads(data);items=[]
      for i,z in enumerate(raw.get('events',[])):
       text=''.join(s.get('utf8','') for s in z.get('segs',[])).strip()
       if text:items.append({'id':i,'start':z.get('tStartMs',0)/1000,'end':(z.get('tStartMs',0)+z.get('dDurationMs',0))/1000,'text':text})
      lang=k;provenance={'kind':'caption_matching_declared_original_audio_language','caption_language':k,'source_declared_language':md.get('language'),'raw_path':str(p),'raw_sha256':sha(p),'caption_timestamps':'display segments, overlap normalized; not exact word alignment'}
     except urllib.error.HTTPError as ex:
      if ex.code in [401,403,429]:network_stop={'http_status':ex.code,'source_id':sid,'route':'caption endpoint; no retry; existing local media ASR remains permitted'}
     except Exception as ex:provenance={'caption_failure':type(ex).__name__,'no_caption_retry':True}
   if items is None:
    cache=dest/'native-asr';cache.mkdir(exist_ok=True);wav=cache/'audio.wav';p=cache/'transcript.json'
    if not wav.exists():subprocess.run(['ffmpeg','-nostdin','-v','error','-i',r['video_path'],'-vn','-ac','1','-ar','16000','-c:a','pcm_s16le','-n',str(wav)],check=True)
    if not p.exists():
     with open(cache/'stdout.txt','w') as so,open(cache/'stderr.txt','w') as se:subprocess.run([str(T/'build/bin/whisper-cli'),'-m',str(T/'ggml-base-q5_1.bin'),'-f',str(wav),'-l','auto','-t','4','-p','1','-ng','-ojf','-osrt','-of',str(cache/'transcript')],stdout=so,stderr=se,check=True)
    raw=json.loads(p.read_text());items=[{'id':i,'start':s['offsets']['from']/1000,'end':s['offsets']['to']/1000,'text':s['text']} for i,s in enumerate(raw['transcription'])];lang=raw.get('result',{}).get('language');provenance={'kind':'pi_whisper_cpp_base_q5_1_auto_language','raw_path':str(p),'raw_sha256':sha(p),'source_audio_sha256':sha(wav),'runtime_commit':'d1be6fde11ac6e0407606b4e42fe72d34add8037','model_sha256':sha(T/'ggml-base-q5_1.bin')}
   segments,discarded,adjustments=normalize(items,dur);prev=0
   for s in segments:assert 0<=s['start']<s['end']<=dur and s['start']>=prev;prev=s['end']
   text=' '.join(s['text'] for s in segments);status='no_spoken_instruction_detected_needs_onscreen_review' if not segments else 'low_information_machine_transcript_needs_review' if len(text.split())<6 else 'source_transcript_normalized_requires_English_translation_and_instruction_alignment';j={'source_video_sha256':r['sha256'],'source_id':sid,'raw_asr':{'language':lang,'segments':segments},'provenance':provenance,'preparation_status':status,'normalization':{'discarded_events':discarded,'timing_adjustments':adjustments,'original_source_files_unchanged':True,'no_new_word_times_invented':True},'English_training_only':True,'unknown_original_language':'Do not infer spoken language from title or unsupported ASR fragment'};atom(out,j);row.update(status=status,path=str(out),segments=len(segments),language=lang,timing_adjustments=len(adjustments),discarded_non_speech_events=len(discarded))
  except Exception as ex:row.update(status='still_blocked_preserved',error_type=type(ex).__name__,reason=str(ex)[:160])
  progress['entries'].append(row);progress['caption_network_stop']=network_stop;progress['updated_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();atom(O/'transcript-recovery-progress.json',progress);print(json.dumps(row),flush=True)
 progress['running']=False;atom(O/'transcript-recovery-progress.json',progress)
