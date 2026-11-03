import pathlib,json,hashlib,collections,importlib.util,datetime,os
root=pathlib.Path('/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt');acq=root/'runs/acquisition-100';out=root/'runs/pi-preprocessing-b-2026-11-02';out.mkdir(exist_ok=True)
policy=json.loads((acq/'future-transfer-policy.json').read_text());authority=pathlib.Path(policy['authoritative_family_split']);digest=hashlib.sha256(authority.read_bytes()).hexdigest();assert digest==policy['authoritative_family_split_sha256'];split=json.loads(authority.read_text());approved={r['source_id']:r for r in split['roles'] if r['assigned_role']=='training_pool'}
meta=json.loads((acq/'source-preparation-100-manifest.json').read_text());byid={e['source_id']:e for e in meta['entries']};allpaths=list((root/'runs').rglob('raw-asr.json'));rows=[]
for sid,r in approved.items():
 e=byid[sid];caches=[]
 for f in allpaths:
  if sid not in f.parts:continue
  j=json.loads(f.read_text());b=j.get('raw_asr',j);bound=j.get('source_video_sha256')
  if not bound:
   receipt=f.parent/'source-receipt.json'
   if receipt.exists():
    v=json.loads(receipt.read_text());bound=v.get('sha256') or v.get('source_sha256') or (v.get('source') or {}).get('sha256')
  segments=b.get('segments',[])
  caches.append({'path':str(f),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'source_hash_bound':bound==r['sha256'],'binding_present':bool(bound),'segment_count':len(segments),'language':b.get('language'),'teacher_packet':str(f.parent/'teacher-packet.json') if (f.parent/'teacher-packet.json').exists() else None,'teacher_selection':str(f.parent/'teacher-extraction.json') if (f.parent/'teacher-extraction.json').exists() else None})
 md=next((f for f in [acq/(sid+'.preview-metadata.json'),acq/(sid+'.metadata.json')] if f.exists()),None);captions=[];manual=[]
 if md:
  m=json.loads(md.read_text());captions=[k for k in m.get('automatic_captions',{}) if k.endswith('-orig')];manual=list(m.get('subtitles',{}))
  if not captions and m.get('language'):captions=[k for k in m.get('automatic_captions',{}) if k.split('-')[0]==m['language'].split('-')[0]]
 ready=any(c['source_hash_bound'] and c['segment_count'] for c in caches)
 rows.append({'source_id':sid,'family':r['source_family_id'],'publisher':r['publisher'],'assigned_role':'training_pool','source_sha256':r['sha256'],'source_path_pi':r['video_path'],'duration_seconds':r.get('source_duration') or e.get('duration_seconds'),'metadata_path':str(md) if md else None,'cached_asr':caches,'cached_asr_source_bound_ready':ready,'native_automatic_caption_languages':captions,'creator_subtitle_languages':manual,'status':'cached_transcript_available' if ready else 'caption_metadata_available_retrieval_pending' if captions or manual else 'pi_asr_or_timestamped_onscreen_instruction_needed','no_new_source_processing_performed':True,'teacher_axes_priority':['stance_feet','knees','back_torso'],'arms':'secondary_only','pressure_or_muscle_activation_ground_truth':'excluded_from_visual_training_targets','alignment_gate':'Narration is instruction intent, not proof of visible squat motion. Preserve standing/rest and separate actual movement phases.'})
counts=collections.Counter(x['status'] for x in rows);duration=sum(float(x['duration_seconds'] or 0) for x in rows)
result={'created_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'authoritative_split':str(authority),'authoritative_split_sha256':digest,'approved_training_sources_inspected':len(rows),'sealed_or_validation_media_or_transcripts_read':0,'readiness_counts':dict(counts),'total_approved_training_duration_seconds':duration,'all_audio_wav16k_mono_pcm16_bytes_if_needed':round(duration*32000),'new_100_source_extension_processing':'blocked_until_accepted_by_integration_owner','no_installation_or_model_calls':True,'collection_stopped_at100':True,'entries':rows}
t=out/'training-source-readiness.tmp';t.write_text(json.dumps(result,indent=2));os.replace(t,out/'training-source-readiness-v1.json');print(json.dumps({k:v for k,v in result.items() if k!='entries'},indent=2))
