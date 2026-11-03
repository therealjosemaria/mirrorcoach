"""Publish visually reviewed paired frame bundles without training or split edits."""
import hashlib,json,pathlib,tarfile
from collections import Counter
from PIL import Image
R=pathlib.Path('/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt');D=R/'runs/pi-preprocessing-b-2026-11-02/back-dual-view-pilot-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert not (D/'packet.json').exists(),'Already published; inspect instead of overwriting.'
p=json.loads((D/'candidate-packet.json').read_text());assert len(p['units'])==12
families={u['source_id']:u['family'] for u in p['units'] if u.get('parent_packet_sha256')}
for u in p['units']:
 u['family']=families[u['source_id']]
 assert u['original_assigned_role']=='training_pool'
 for condition in ['control_streams','treatment_streams']:
  streams=u[condition];assert len(streams)==2
  for stream in streams:
   fs=stream['frames'];assert len(fs)==4
   assert [f['source_pts_seconds'] for f in fs]==u['source_pts_seconds']
   assert len(set(f['source_frame_index'] for f in fs))==4
   for f in fs:
    path=D/f['path'];assert sha(path)==f['sha256']
    with Image.open(path) as im:assert im.size==(384,192);im.load()
    assert f['transform']['output_wh']==[384,192]
 assert u['control_streams'][0]['frames']==u['control_streams'][1]['frames']==u['treatment_streams'][0]['frames']
 assert [f['source_native_frame_sha256'] for f in u['treatment_streams'][0]['frames']]==[f['source_native_frame_sha256'] for f in u['treatment_streams'][1]['frames']]
 u['visual_qa_status']='reviewed_all_four_actual_rendered_pairs_same_actor_or_explicit_no_actor_control'
 u['caption_qa_status']='Both actual rendered streams visually checked: no printed posture answer or subtitle; publisher logos and background writing may remain.'
 u['shoulder_pelvis_qa']='Both regions visible at all selected timestamps; fixed native ROI also reviewed against dense source previews.' if not u.get('visibility_control_exception') else 'Natural visibility exception, not a complete torso example.'
 u['intermediate_frame_qa_limit']='Dense previews up to48 real frames/interval inspected; no exhaustive per-frame tracking or pose estimation claimed. Final inputs contain only the four specified timestamps.'
fit={u['family'] for u in p['units'] if u['pilot_role']=='fit'};dev={u['family'] for u in p['units'] if u['pilot_role']=='development_validation'};assert not fit&dev
assert len(fit)==4 and len(dev)==3
p.update({'readiness':'CHECKED_PAIRED_FRAME_PACKET_PREPARATION_COMPLETE_ANCESTRY_AUDIT_PENDING','source_sections':12,'unique_source_videos':7,'publisher_families':7,'pilot_role_counts':dict(Counter(u['pilot_role'] for u in p['units'])),'positive_maintenance_sections':8,'visible_standing_no_applicable_cue_sections':2,'natural_incomplete_pelvis_contexts':1,'no_person_animation_controls':1,'observed_defect_correction_examples':0,'weight_updates':0,'final_test_processed':0,'unseen_validation_claim':False,'canonical_dataset_split_modified':False,'no_cue_vs_invisibility_separate':True,'evaluation_limits':['Pilot development sources retain original training_pool assignment; no unseen claim until step152 ancestry audit.','Only four fit-source families and three development families; sections and paired views are not independent source videos.','Fit visibility control is an easy no-person animation; no naturally cropped-person fit visibility example was found in this audited allocation. Development partial-pelvis control differs, so visibility-generalization evidence is limited.','Crop scale, letterbox width and background removal are treatment confounds. Printed posture answers were absent in reviewed final frames; logos remain possible family shortcuts.','Normal positive maintenance prescriptions do not establish ability to detect back defects, hidden bracing, precise curvature or clinical correctness.'],'reviewed_recuts_not_in_this_pilot':['UCLA35.4..38.5 still includes a later source camera turn/edit; earlier continuous front portion requires narrower boundaries.','Hawkes51.6..54.0 front and57.8..59.18 side show complete held bodies;54.8..57.0 has cropped shoulders. Not in agreed fit/development allocations.','Fitness4Life67.4..70.2 held interval preserves feet/torso; not in agreed allocation.']})
for condition in ['control','treatment']:
 rows=[]
 for u in p['units']:
  streams=u[condition+'_streams'];frames=[f for s in streams for f in s['frames']]
  rows.append({'unit_id':u['unit_id'],'source_id':u['source_id'],'family':u['family'],'pilot_role':u['pilot_role'],'condition':condition,'training_input':{'task':u['task'],'frames':frames},'target':u['target'],'stream_boundaries':[0,4,8],'source_pts_seconds_per_stream':u['source_pts_seconds'],'cue_null_reason':u.get('cue_null_reason'),'source_split_sha256':p['split_sha256'],'provenance_in_packet_only':True})
 (D/(condition+'-units.jsonl')).write_text(''.join(json.dumps(r)+'\n' for r in rows))
(D/'packet.json').write_text(json.dumps(p,indent=2)+'\n');(D/'packet.sha256').write_text(sha(D/'packet.json')+'  packet.json\n')
paths=sorted({f['path'] for u in p['units'] for s in u['treatment_streams'] for f in s['frames']});assert len(paths)==96
bundle=D/'checked-paired-frame-bundle.tar'
with tarfile.open(bundle,'w') as tar:
 for path in paths+['packet.json','packet.sha256','control-units.jsonl','treatment-units.jsonl']:tar.add(D/path,arcname=path,recursive=False)
receipt={'packet_sha256':sha(D/'packet.json'),'bundle_path':str(bundle),'bundle_sha256':sha(bundle),'bundle_bytes':bundle.stat().st_size,'source_sections':12,'source_videos':7,'unique_prepared_jpegs':96,'decoded_frames_per_example':8,'control_treatment_targets_and_pts_equal':True,'image_dimensions_verified':True,'image_decode_and_hash_verified':True,'control_duplicate_frames_exact':True,'pilot_family_overlap':0,'active_worker_sessions_after_publication':0}
(D/'verification.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
