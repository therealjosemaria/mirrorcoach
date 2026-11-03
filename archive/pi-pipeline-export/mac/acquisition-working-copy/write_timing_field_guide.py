import pathlib,json,hashlib
R=pathlib.Path('/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt');O=R/'runs/pi-preprocessing-b-2026-11-02';names=['checked-b-packet-v2-reviewed-additions','back-only-pilot-v1','back-only-expansion-v2','foot-only-fallback-v1'];parents=[]
for name in names:
 p=O/name/'packet.json';data=p.read_bytes();j=json.loads(data);affected=[]
 for u in j['units']:
  if u.get('original_instruction_windows') and u.get('original_spoken_instruction_segments'):
   affected.append({'unit_id':u['unit_id'],'native_spoken_intervals':[{'id':s['id'],'start':s['start'],'end':s['end']} for s in u['original_instruction_windows']]})
 parents.append({'packet':str(p),'sha256':hashlib.sha256(data).hexdigest(),'units_with_native_window_field':affected})
guide={'schema_version':1,'clarification':'A historical field name original_spoken_instruction_segments may contain locally derived alignment-packet visual intervals, not native utterance timestamps. The native timings were preserved separately; no frames or targets are changed by this clarification.','native_spoken_time_authority':'original_instruction_windows when present, otherwise the source-hash-bound raw transcript identified by the unit; do not infer word times from a recut alignment packet.','visual_time_authority':'visual_window_source_seconds and training_input.frames[].source_pts_seconds, plus section.source_time_mapping. These are actual source-frame timestamps.','new_foot_v2_fields':'foot-only-expansion-v2 separates source_alignment_packet_visual_segments from original_spoken_instruction_segments, which now copies native original_instruction_windows.','packets_unchanged':parents,'no_training_data_frames_targets_or_packet_bytes_changed':True}
p=O/'timing-provenance-field-guide-v1.json';p.write_text(json.dumps(guide,indent=2));print(str(p))
