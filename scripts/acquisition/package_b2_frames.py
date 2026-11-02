import pathlib,json,tarfile,hashlib,io
R=pathlib.Path('/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt');D=R/'runs/pi-preprocessing-b-2026-11-02/checked-b-packet-v2-reviewed-additions';p=D/'packet.json';j=json.loads(p.read_text());h=hashlib.sha256(p.read_bytes()).hexdigest();units=[]
for u in j['units']:
 frames=[{'relative_path':u['unit_id']+f'/frame-{i:02d}.jpg','sha256':f['sha256'],'source_pts_seconds':f['source_pts_seconds']} for i,f in enumerate(u['training_input']['frames'],1)];units.append({'unit_id':u['unit_id'],'source_id':u['source_id'],'family':u['family'],'source_sha256':u['source_sha256'],'target_language':'en','task':u['training_input']['task'],'frames':frames,'target':u['target'],'cue_categories':u['cue_categories'],'speech_act':u['speech_act'],'support_load':u['support_load'],'intended_person':u['intended_person'],'applicability':u['applicability'],'evidence_packet_sha256':h,'source_split_sha256':j['source_split_sha256']})
manifest=''.join(json.dumps(u)+'\n' for u in units).encode();tarpath=D/'checked-training-frame-bundle.tar'
if not tarpath.exists():
 with tarfile.open(tarpath,'x') as tf:
  for u,unit in zip(j['units'],units):
   for f,r in zip(u['training_input']['frames'],unit['frames']):tf.add(f['path'],arcname=r['relative_path'],recursive=False)
  item=tarfile.TarInfo('student-supervision-units.jsonl');item.size=len(manifest);tf.addfile(item,io.BytesIO(manifest))
report={'archive':str(tarpath),'sha256':hashlib.sha256(tarpath.read_bytes()).hexdigest(),'bytes':tarpath.stat().st_size,'packet_sha256':h,'units':len(units),'actual_checked_frames':sum(len(u['frames']) for u in units),'full_source_media_included':False,'native_source_quotes_in_model_inputs':False,'target_language':'English only','full_source_bytes_for_sources':j['full_source_bytes_for_these_sources'],'frame_archive_payload_reduction_fraction':1-tarpath.stat().st_size/j['full_source_bytes_for_these_sources'],'full_transfer_speed_baseline_measured':False,'clips_retained_Pi':True,'schema_mapping_by_training_owner_required':True};(D/'training-frame-bundle-receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
