import argparse,json,hashlib,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mirrorcoach.reference import valid_feature_row
from mirrorcoach.positive_reference import extract_cycle
import cv2,numpy as np
from PIL import Image,ImageDraw
parser=argparse.ArgumentParser(description='Reproduce the fixed DC034 eligibility/evidence audit; no model fit.')
parser.add_argument('--root',type=Path,required=True);parser.add_argument('--output-dir',type=Path,required=True)
args=parser.parse_args();root=args.root;private=root/'benchmarks/private/offline';output=args.output_dir
output.mkdir(parents=True,exist_ok=False)
licensefile=private/'dc020/zenodo-record.json'; z=json.loads(licensefile.read_text());assert z['metadata']['license']['id']=='cc-by-4.0'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
source4=json.loads((private/'dc030/source-manifest.json').read_text())
specs=[('w05','dc020/review/squats-original.mp4','dc020/squats-world','dc020/squats-components.json',json.loads((private/'dc020/mmfit05-squats-wide.json').read_text()),'dc020/review/review-manifest.json'),('w13','dc026/mmfit13-unseen-squats-wide.mp4','dc026/w13-world','dc026/w13-components.json',json.loads((private/'dc026/mmfit13-unseen-squats-wide.json').read_text()),'dc026/mmfit13-unseen-squats-wide.json')]
for x in source4:specs.append((x['id'],f"dc030/{x['id']}.mp4",f"dc030/{x['id']}-world",f"dc030/{x['id']}-components.json",x['source'],'dc030/source-manifest.json'))
records=[]
for sid,video,folder,replay,source,provenance in specs:
 video=private/video
 if not video.exists():raise FileNotFoundError(video)
 meta=private/folder/'world-cache-metadata.json';m=json.loads(meta.read_text());cache=meta.with_name('world-cache.npz');feature=meta.with_name('world-features.json')
 assert sha(video)==m['contract']['video_sha256'];assert sha(cache)==m['cache_sha256']
 if sid!='w05':assert sha(video)==source['sha256']
 else:
  crop_receipt=json.loads((private/provenance).read_text())
  crop=next(c for c in crop_receipt['clips'] if c['id']=='squats')
  assert crop['original']['sha256']==sha(video)
  assert 'crop x280 y20 width360 height520' in crop['transforms']
 rows=json.loads(feature.read_text());rep=json.loads((private/replay).read_text());assert rep['video_sha256']==sha(video);assert rep['query_feature_sha256']==sha(feature)
 cycles=[];reject=[]
 for i,r in enumerate(rep['records']):
  if r['fully_bounded_cycle']:
   try:cycles.append(extract_cycle(rows,r['refined_boundaries'],generated_at=r['generated_at']))
   except ValueError as e:reject.append({'record_index':i,'reason':str(e)})
 with np.load(cache,allow_pickle=False) as n:
  image=n['image'];world=n['world'];times=n['seconds']
  assert len(times)==len(rows)
  feet=image[:,[27,28,29,30,31,32],:2]
  out=((feet<0)|(feet>1)).any(axis=2)
  foot_visibility=np.minimum(image[:,[27,28,29,30,31,32],3],world[:,[27,28,29,30,31,32],3])
 cap=cv2.VideoCapture(str(video));fps=cap.get(cv2.CAP_PROP_FPS);frames=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));duration=frames/fps
 sheet=Image.new('RGB',(960,440),'white');draw=ImageDraw.Draw(sheet);draw.text((8,5),sid+' | existing DEVELOPMENT footage | NOT technique-approved',fill='black');selections=[]
 for i,fraction in enumerate((.125,.275,.425,.575,.725,.875)):
  frame=min(frames-1,round(duration*fraction*fps));cap.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,bgr=cap.read();assert ok
  rgb=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB));rgb.thumbnail((320,180));x=(i%3)*320;y=28+(i//3)*205
  sheet.paste(rgb,(x,y));draw.text((x+4,y+182),f'{frame/fps:.3f}s / frame {frame}',fill='black');selections.append({'frame_index':frame,'seconds':frame/fps})
 cap.release();sheetfile=output/f'{sid}-evidence.png';sheet.save(sheetfile)
 subprocess.run(['/opt/homebrew/bin/ffmpeg','-v','error','-i',str(video),'-f','null','-'],check=True,capture_output=True)
 records.append({'id':sid,'video':str(video),'video_sha256':sha(video),'duration_seconds':duration,'frames':frames,'fps':fps,
  'source_recording':f'mmfit-{sid}','source_url':source['source_url'],'source_window_seconds':[source['requested_start_seconds'],source['requested_start_seconds']+source['requested_duration_seconds']],
  'source_receipt_sha256':sha(private/provenance),'rights':'MM-Fit RGB v2 CC BY4.0 retained original metadata/attribution; local analysis permitted',
  'source_label_evidence':'Earlier cycle selected source interval using dataset squat activity annotations; not technique quality',
  'person_group':'unresolved; workout ID is a recording ID, not a participant ID',
  'known_person_relation':'w05 author test-subject group differs from w16 training group; relation to w20 unaudited' if sid=='w05' else 'No authoritative candidate-to-bank or candidate-to-candidate person mapping recovered',
  'expert_or_user_technique_acceptance':'not_found_in_accessible_review_records',
  'acceptance_audit_basis':'DC020/DC026/DC030 and benchmarks/reviews/evaluation-ledger.json distinguish generated observations from qualified acceptance; manual provenance audit, not automatic technique classification','prior_use':'inspected_development_after_DC020' if sid=='w05' else 'inspected_development_after_DC026' if sid=='w13' else 'inspected_development_after_DC030',
  'fresh_evaluation_eligible':False,'positive_bank_admission':False,
  'valid_four_angle_frames':sum(valid_feature_row(r) for r in rows),'feature_frames':len(rows),
  'generated_complete_eligible_cycles':len(cycles),'rejected_complete_cycles':reject,
  'estimated_foot_point_out_of_frame_fraction':float(out.mean()),'frames_with_any_estimated_foot_point_outside':int(out.any(axis=1).sum()),
  'minimum_estimated_foot_visibility':float(foot_visibility.min()),
  'median_generated_cycle_duration_seconds':float(np.median([c['durations_seconds']['total'] for c in cycles])) if cycles else None,
  'feature_sha256':sha(feature),'cache_sha256':sha(cache),'metadata_sha256':sha(meta),'replay_sha256':sha(private/replay),
  'evidence_sheet':str(sheetfile),'evidence_sheet_sha256':sha(sheetfile),'evidence_frames':selections,
  'measurement_limits':'Generated cycles and estimated visibility/contact coordinates are not count/technique/foot-contact truth; whole-frame review still required.'})
result={'license_metadata':str(licensefile),'license_metadata_sha256':sha(licensefile),'candidates':records,
 'candidate_count':len(records),'source_seconds':sum(r['duration_seconds'] for r in records),'qualified_accepted_candidates':0,'fresh_evaluation_candidates':0,
 'model_comparison_performed':False,'reason':'No prior qualified technique acceptance; all six inspected development and incomplete person mapping. No eligible prospective split.'}
(output/'eligibility.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='candidates'},indent=2))
for r in records:print(r['id'],r['valid_four_angle_frames'],r['feature_frames'],'cycles',r['generated_complete_eligible_cycles'],'foot outside',r['frames_with_any_estimated_foot_point_outside'])
