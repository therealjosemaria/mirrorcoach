import pathlib,json,time,hashlib,os
os.environ.update(HF_HUB_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
import mlx_whisper
r=pathlib.Path(__file__).resolve().parent;model=r.parent/'acquisition_batch_01_2026-11-02/whisper-small-en-mlx';rows=json.loads((r/'local-asr-queue.json').read_text());report=[]
for e in rows:
 d=r/e['source_id'];f=d/'raw-local-asr.json'
 if f.exists():report.append(dict(source_id=e['source_id'],status='existing_notrepeated'));continue
 wav=d/'audio16k.wav';assert hashlib.sha256(wav.read_bytes()).hexdigest()==e['audio_sha256'];t=time.monotonic()
 raw=mlx_whisper.transcribe(str(wav),path_or_hf_repo=str(model),language='en',temperature=0,word_timestamps=True,condition_on_previous_text=False,verbose=None)
 out=dict(source_id=e['source_id'],audio_sha256=e['audio_sha256'],raw_asr=raw,seconds=time.monotonic()-t,expected_language=e['expected_language'],language_caveat='English-only model,source context expects English;not independent language detection. Hindi-caption source excluded. Reject non-English/no-speech hallucinations during alignment.',review_status='machine ASR not subjectively listened;not automatic training admission;preserve raw uncertainty')
 f.write_text(json.dumps(out,indent=2));row=dict(source_id=e['source_id'],seconds=out['seconds'],segments=len(raw.get('segments',[])),text=raw.get('text'));report.append(row);(r/'local-asr-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(row),flush=True)
