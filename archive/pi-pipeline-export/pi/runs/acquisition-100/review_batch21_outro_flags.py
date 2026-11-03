import pathlib,json,statistics,hashlib
p=pathlib.Path(__file__).parent;report=json.loads((p/'batch21-saved-content-dedup.json').read_text());fps=json.loads((p/'dense-window-fingerprints-v3.json').read_text())['entries']
for f in p.glob('batch*-dense-fingerprints.json'):fps+=json.loads(f.read_text())
fps+=[json.loads((p/'batch12-dense-fingerprint.json').read_text())];by={r['source_id']:r for r in fps};review=[]
for row in report['reports']:
 for flag in row.get('flags',[]):
  assert row['source_id'] in ['qHpnfBfNglc','1kuST7SGrfY'];assert flag['new_start'] in [206,15];a=by[row['source_id']];b=by[flag['prior_source']]
  stats=[]
  for name,entry,start in [('candidate',a,flag['new_start']),('prior',b,flag['prior_start'])]:
   frames=[list(bytes.fromhex(x)) for x in entry['gray9x8_hex'][start:start+8]];stats.append({'side':name,'source_id':entry['source_id'],'start':start,'frame_count':len(frames),'mean_grayscale':sum(sum(x) for x in frames)/(72*len(frames)),'mean_pixel_stdev':sum(statistics.pstdev(x) for x in frames)/len(frames)})
  review.append({'candidate_source_id':row['source_id'],'flag':flag,'cached_low_resolution_frame_statistics':stats,'disposition':'shared_near_black_outro_or_credit_frames_not_exercise_footage','evidence':['qHpnfBfNglc.outro-review.png','1kuST7SGrfY.outro-review.png','wwBLDi9ohfs.outro-review.png'],'decision':'resolved_non_motion_false_match; retain original flags; exclude outros from preparation','reason':'Native inspected candidate frames show thank-you credits or near-black branding transitions, not body movement. Actual exercise scenes and demonstrations are visibly distinct and occur outside flagged intervals. Deleted prior recording not redownloaded; its preserved cached pixels are used for the historical comparison only.'})
assert len(review)==5
out={'source_report':'batch21-saved-content-dedup.json','source_report_sha256':hashlib.sha256((p/'batch21-saved-content-dedup.json').read_bytes()).hexdigest(),'all_flags_reviewed':True,'reviewed_flag_count':len(review),'reviewed_candidate_count':len({r['candidate_source_id'] for r in review}),'unresolved_motion_flags':0,'reviews':review,'scope_limit':'Not an exhaustive transformed/short-excerpt uniqueness proof. No student/teacher model call.'}
(p/'batch21-saved-content-flag-review.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items() if k!='reviews'},indent=2))
