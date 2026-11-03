"""Export project text evidence only. No Git, media/weights, credentials or network."""
import collections, datetime, hashlib, json, os, pathlib, re, shutil, subprocess, tarfile, urllib.parse
R=pathlib.Path('/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt')
D=R/'runs/portable-pipeline-handoff-2026-11-03';E=D/'export';E.mkdir(parents=True,exist_ok=True)
roots=['runs/acquisition-100','runs/pi-preprocessing-b-2026-11-02','runs/split-audit-2026-11-03','runs/activity-training-2026-11-02','runs/lora-smoke-2026-11-02','runs/weighted-activity-training-2026-11-03']
code_ext={'.py','.sh','.md','.toml','.yaml','.yml'};text_ext=code_ext|{'.json','.jsonl','.json3','.txt','.log','.sha256','.srt'}
secret=re.compile(r'-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----|\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{24,}|AKIA[A-Z0-9]{16})\b')
deny={'authorization','api_key','apikey','access_token','refresh_token','cookie','cookies','http_headers','headers','password','secret','token','formats','requested_formats','automatic_captions','subtitles','thumbnails','entries_raw','image_url'}
redactions=collections.Counter()
def sha(b):return hashlib.sha256(b).hexdigest()
def urlclean(u):
 try:
  p=urllib.parse.urlsplit(u)
  if p.scheme not in ('http','https'):return u
  host=p.hostname or '';query=urllib.parse.parse_qs(p.query)
  q=urllib.parse.urlencode({'v':query['v'][0]}) if host.endswith('youtube.com') and 'v' in query else ''
  result=urllib.parse.urlunsplit((p.scheme,host+((':'+str(p.port)) if p.port else ''),p.path,q,''))
  if result!=u:redactions['url_credentials_query_fragment']+=1
  return result
 except ValueError:redactions['unparseable_url']+=1;return '[URL omitted]'
def clean(v):
 if isinstance(v,dict):
  out={}
  for k,x in v.items():
   if k.lower() in deny:redactions['field_'+k.lower()]+=1;out[k]='[OMITTED_IN_PORTABLE_EXPORT]'
   else:out[k]=clean(x)
  return out
 if isinstance(v,list):return [clean(x) for x in v]
 if isinstance(v,str):
  if v.startswith('data:'):redactions['inline_data']+=1;return '[INLINE_DATA_OMITTED]'
  v=re.sub(r'https?://[^\s\"<>]+',lambda m:urlclean(m.group()),v)
  return re.sub(r'(?i)(Bearer\s+)[A-Za-z0-9_.\-/+=]{12,}',r'\1[REDACTED]',v)
 return v
records=[];excluded=[]
for rel in roots:
 base=R/rel
 if not base.exists():excluded.append({'path':rel,'reason':'root_missing'});continue
 for p in sorted(base.rglob('*')):
  if not p.is_file() or p.is_symlink():continue
  rp=p.relative_to(R);parts=rp.parts
  if '__pycache__' in parts or '.git' in parts:continue
  if 'tools' in parts:
   allowed=p.name in ['installation-receipt.json','upstream-model-list.json','model-sha256.txt','upstream-tag.txt','build.log','configure.log','LICENSE'] and ('whisper-cpp-v1.9.5' in parts)
   if not allowed:continue
  if p.suffix not in text_ext:
   excluded.append({'path':str(rp),'bytes':p.stat().st_size,'reason':'media_weights_binary_or_nontext_not_exported'});continue
  if any(s in p.name for s in ['.metadata.json','.preview-metadata.json','.screening-metadata.json']):
   excluded.append({'path':str(rp),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes()),'reason':'raw_platform_metadata_may_contain_signed_urls_use_canonical_registry_projection'});continue
  if p.stat().st_size>4_000_000:excluded.append({'path':str(rp),'bytes':p.stat().st_size,'reason':'oversize_text_review_required'});continue
  raw=p.read_bytes()
  try:s=raw.decode('utf-8')
  except UnicodeDecodeError:excluded.append({'path':str(rp),'reason':'not_utf8'});continue
  if secret.search(s):excluded.append({'path':str(rp),'sha256':sha(raw),'reason':'credential_pattern_review_required_no_contents_exported'});continue
  kind='byte_identical_original';out=raw
  try:
   if p.suffix in {'.json','.json3'}:
    obj=json.loads(s);sanitized=clean(obj)
    if obj!=sanitized:out=(json.dumps(sanitized,indent=2,ensure_ascii=False)+'\n').encode();kind='sanitized_projection_original_preserved_on_pi'
   elif p.suffix=='.jsonl':
    rows=[json.loads(line) for line in s.splitlines() if line.strip()];sanitized=clean(rows)
    if rows!=sanitized:out=(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in sanitized)).encode();kind='sanitized_projection_original_preserved_on_pi'
   elif p.suffix not in code_ext:
    new=clean(s)
    if new!=s:out=new.encode();kind='sanitized_log_original_preserved_on_pi'
  except (ValueError,TypeError):excluded.append({'path':str(rp),'sha256':sha(raw),'reason':'parse_error_needs_manual_review'});continue
  assert not secret.search(out.decode())
  dest=E/'pi'/rp;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(out)
  records.append({'source_path':str(p),'archive_path':str(dest.relative_to(E)),'original_sha256':sha(raw),'export_sha256':sha(out),'original_bytes':len(raw),'export_bytes':len(out),'representation':kind,'historical_cleanup_script_do_not_rerun':p.suffix=='.py' and any(x in p.name for x in ['delete_','trash_'])})
# Source files are read/hash-verified, never exported as media.
split=R/'runs/split-audit-2026-11-03/family-split-v4.json';sj=json.loads(split.read_text());assert sha(split.read_bytes())=='d31481cabe32aaf6afad370d10ace4abb06341f305f2f56806a16aa4231c8915'
sourcechecks=[]
for r in sj['roles']:
 p=pathlib.Path(r['video_path']);exists=p.exists();actual=sha(p.read_bytes()) if exists else None
 sourcechecks.append({'source_id':r['source_id'],'canonical_family':r['source_family_id'],'known_related_component_id':r.get('known_related_component_id'),'assigned_role':r['assigned_role'],'path':str(p),'bytes':p.stat().st_size if exists else None,'expected_sha256':r['sha256'],'actual_sha256':actual,'verified':actual==r['sha256']})
reg=json.loads((R/'runs/acquisition-100/acquisition-registry.json').read_text());progress=json.loads((R/'runs/pi-preprocessing-b-2026-11-02/transcript-recovery-progress.json').read_text())
packets=[]
for p in (R/'runs/pi-preprocessing-b-2026-11-02').rglob('packet.json'):
 j=json.loads(p.read_text());units=j.get('units',[])
 packets.append({'path':str(p),'sha256':sha(p.read_bytes()),'units':len(units),'source_ids':sorted({u['source_id'] for u in units}),'family_count':len({str(u.get('family')) for u in units}),'readiness':j.get('readiness'),'reuse_warning':'Overlapping/derived focused packets; do not add unit totals across packets as independent videos.'})
teacher=[]
for p in (R/'runs/pi-preprocessing-b-2026-11-02').rglob('*.response.json'):
 j=json.loads(p.read_text());rr=j.get('raw_response',j);choices=rr.get('choices',[])
 teacher.append({'path':str(p),'sha256':sha(p.read_bytes()),'model':rr.get('model',j.get('response_model')),'finish_reason':choices[0].get('finish_reason') if choices else None,'no_new_request_made_by_archive':True})
index={'created_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'roots':roots,'exported_files':len(records),'exported_bytes':sum(r['export_bytes'] for r in records),'byte_identical_files':sum(r['representation']=='byte_identical_original' for r in records),'redaction_counts':dict(redactions),'records':records,'excluded':excluded,'no_git_writes':True,'no_media_or_weights_copied':True,'no_new_teacher_or_asr_calls':True}
(E/'export-index.json').write_text(json.dumps(index,indent=2)+'\n')
summary={'canonical_split_sha256':sha(split.read_bytes()),'canonical_counts':sj['counts'],'source_hashes_verified':sum(s['verified'] for s in sourcechecks),'source_count':len(sourcechecks),'source_media_bytes':sum(s['bytes'] or 0 for s in sourcechecks),'source_check_failures':[s for s in sourcechecks if not s['verified']],'registry_record_count':len(reg),'registry_status_counts':dict(collections.Counter(r['status'] for r in reg)),'registry_candidates_are_not_pending_collection_authorization':True,'collection_complete_stop_new_acquisition':True,'transcript_status_counts':dict(collections.Counter(r['status'] for r in progress['entries'])),'transcript_worker_record_running':progress['running'],'teacher_response_files':len(teacher),'teacher_responses':teacher,'prepared_packets':packets,'source_files':sourcechecks,'disk_free_bytes':shutil.disk_usage(R).free,'limitations':['GitHub CLI unauthenticated on Mac and unavailable on Pi; live private-main comparison delegated to integration owner.','Raw platform metadata and signed URLs not exported; source identity, URLs, hashes and rights/provenance retained in registry/manifests.','Prepared image/media bundles are external Pi/Mac assets; Git contains recipes and manifests, not pixels/weights.']}
(E/'audit-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
bundle=D/'portable-pipeline-text-evidence.tar.gz'
with tarfile.open(bundle,'w:gz') as tar:tar.add(E,arcname='portable-pipeline-evidence',recursive=True)
(D/'portable-pipeline-text-evidence.sha256').write_text(sha(bundle.read_bytes())+'  '+bundle.name+'\n')
print(json.dumps({k:index[k] for k in ['exported_files','exported_bytes','byte_identical_files']}));print(json.dumps({k:summary[k] for k in ['source_hashes_verified','source_count','registry_record_count','registry_status_counts','transcript_status_counts','teacher_response_files']}));print('BUNDLE',bundle.stat().st_size,sha(bundle.read_bytes()))
