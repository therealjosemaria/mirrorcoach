"""Normalize checked Pi evidence only;never select/recut new footage or train."""
import json,hashlib,sys,copy
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parent;W=ROOT.parent;REPO=Path('/Users/josemosciaro/meta_pt');sys.path.insert(0,str(REPO))
from mirrorcoach.clipped_training import attach_section_receipt,load_section_packet
P=ROOT/'packet-v1/packet.json';assert hashlib.sha256(P.read_bytes()).hexdigest()=='7cf419142702e735cd0be2c5725f89f9a37b95c364b9bf2d442fa7fe15b0a2e5'
AUTH=REPO/'benchmarks/training-runs/2026-11-03/family-split-v4.json';AH='d31481cabe32aaf6afad370d10ace4abb06341f305f2f56806a16aa4231c8915';assert hashlib.sha256(AUTH.read_bytes()).hexdigest()==AH
p=json.loads(P.read_text());roles={x['source_id']:x for x in json.loads(AUTH.read_text())['roles']};rows=[];evidence=[]
activity={'standing_setup':'standing','squat_transition':'transition','squat':'squat','squat_hold':'hold'}
for u in p['units']:
 intent='setup_instruction' if u['target']['activity']=='standing_setup' else 'maintenance_instruction' if u['target']['activity']=='squat_hold' else 'movement_coaching'
 s=u['section'];captions=[dict(id=v['id'],text=v['text'],start=v['source_start'],end=v['source_end']) for v in s['transcript_links']];support=[]
 for quote in u['instruction_evidence']['original_quotes']:
  match=[v for v in captions if quote in v['text']];assert match,(u['unit_id'],quote)
  support.append(dict(segment_id=match[0]['id'],text=quote))
 start,end=u['visual_window_source_seconds'];r=dict(id=u['unit_id'],source_id=u['source_id'],source_family=u['family'],source_sha256=u['source_sha256'],source_path=roles[u['source_id']]['video_path'],source_duration=roles[u['source_id']]['source_duration'],start=start,end=end,exercise='bodyweight_squat',variant='ordinary_bodyweight',phase=u['target']['phase'],visible_applicability=u['visual_alignment_evidence'],requested_intent=intent,role='setup' if intent=='setup_instruction' else 'positive_demonstration',selection_state='admitted',split='train',target_language='en',target=dict(activity=activity[u['target']['activity']],intent=intent,cue=u['target']['cue'],correction=None,unknown='Necessary correction is not established.'),caption_segments=captions,instruction_support=support,target_person=u['intended_person'],support_load=u['support_load'],cue_categories=u['cue_categories'],speech_act=u['speech_act'])
 r=attach_section_receipt(r,s,ROOT/'packet-v1'/(u['unit_id']+'.mkv'))
 r['checked_frames']=[]
 for i,f in enumerate(u['training_input']['frames']):
  path=ROOT/'packet-v1/frames'/u['unit_id']/(str(i)+'.jpg');assert hashlib.sha256(path.read_bytes()).hexdigest()==f['sha256'];r['checked_frames'].append(dict(path=str(path),sha256=f['sha256'],source_time=f['source_pts_seconds'],section_time=f['section_pts_seconds']))
 assert all(start<=f['source_time']<end for f in r['checked_frames'])
 rows.append(r);evidence.append(dict(id=r['id'],target=r['target'],source_quotes=u['instruction_evidence']['original_quotes'],categories=u['cue_categories'],phase=r['phase'],scope='affirmative instruction/maintenance,not verified observed fault',native_activity=u['target']['activity'],mapped_activity=r['target']['activity']))
manifest=ROOT/'admitted-B-segments-v1.jsonl';manifest.write_text(''.join(json.dumps(r)+'\n' for r in rows));assert len(load_section_packet(manifest,AUTH,expected_authority_sha256=AH))==5
old=json.loads((W/'pressure_removal_training_2026-11-03/training-examples.json').read_text());replay=[];translation=[]
for e in old:
 if e['kind']!='replay':continue
 e=copy.deepcopy(e);r=e['record'];before=r.get('target_language','en');cue=r['conditional_teaching_target'].get('cue')
 if before=='es':
  if cue is not None:
   assert cue=='Flexiona las piernas y lleva la cadera hacia atrás.'
   r['conditional_teaching_target']['cue']='Bend your legs and move your hips back.'
  translation.append(dict(id=e['id'],original_language=before,original_cue=cue,english_cue=r['conditional_teaching_target'].get('cue'),note='Faithful translation;null cues unchanged;unknown rendered in English by runner.'))
 r['target_language']='en';e['task']='coach';replay.append(e)
(ROOT/'english-replay-v1.json').write_text(json.dumps(replay,indent=2)+'\n');(ROOT/'english-replay-translation-audit.json').write_text(json.dumps(translation,indent=2)+'\n');(ROOT/'B-target-evidence-audit.json').write_text(json.dumps(evidence,indent=2)+'\n')
counts=dict(new_units=len(rows),replay_rows=len(replay),total_rows=len(rows)+len(replay),source_videos=len({r['source_id'] for r in rows}|{e['record']['source_id'] for e in replay}),families=len({r['source_family'] for r in rows}|{e['record']['source_family'] for e in replay}),spanish_output_rows=0,translated_replay_rows=len(translation),new_phase_counts=dict(Counter(r['phase'] for r in rows)),new_category_counts=dict(Counter(c for r in rows for c in r['cue_categories'])),status='checked;not_frozen_or_trained',authority_sha256=AH,packet_sha256=hashlib.sha256(P.read_bytes()).hexdigest(),new_manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),replay_sha256=hashlib.sha256((ROOT/'english-replay-v1.json').read_bytes()).hexdigest())
(ROOT/'integration-counts.json').write_text(json.dumps(counts,indent=2)+'\n');print(json.dumps(counts,indent=2))
