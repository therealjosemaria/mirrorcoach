"""Pi-owned, immutable-source section cache. Stdlib + existing ffmpeg/ffprobe only.
Does not modify collection, alignment, training data, model weights or originals.
"""
import argparse,bisect,fcntl,hashlib,json,math,os,pathlib,subprocess,time,uuid
RECIPE='h264-crf20-veryfast-flac-mkv-frame-aligned-v1'
FROZEN={'0KtrNQre5rQ','alMQkEhX0I8','548443','517502'}
def sha(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def atom(path,obj):
 tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp');tmp.write_text(json.dumps(obj,indent=2));os.replace(tmp,path)
def probe(path):return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(path)]))
def frame_pts(path):
 j=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=best_effort_timestamp_time','-of','json',str(path)]));return [float(x['best_effort_timestamp_time']) for x in j['frames'] if 'best_effort_timestamp_time' in x]
def merge_ranges(records,duration,padding=1.5):
 if padding<0:raise ValueError('negative_padding')
 ranges=[]
 for i,r in enumerate(records):
  s,e=float(r['start']),float(r['end'])
  if not (0<=s<e<=duration+.001):raise ValueError('selection_outside_source')
  ranges.append({'start':max(0.,s-padding),'end':min(duration,e+padding),'selection_ids':[r.get('segment_id') or r.get('id') or str(i)]})
 merged=[]
 for r in sorted(ranges,key=lambda x:(x['start'],x['end'])):
  if merged and r['start']<=merged[-1]['end']+.000001:
   merged[-1]['end']=max(merged[-1]['end'],r['end']);merged[-1]['selection_ids']=list(dict.fromkeys(merged[-1]['selection_ids']+r['selection_ids']))
  else:merged.append(r)
 return merged
def check_selection(packet,teacher):
 records=teacher['output']['records'];segments={x['id']:x for x in packet['segments']}
 if teacher.get('identity',{}).get('packet')!=packet:raise ValueError('teacher_packet_identity_mismatch')
 for r in records:
  s=segments[r['segment_id']]
  if float(r['start'])!=float(s['start']) or float(r['end'])!=float(s['end']):raise ValueError('teacher_invented_timestamp')
  norm=lambda t:' '.join(t.split()).casefold()
  if not r.get('support') or norm(r['support']) not in norm(s['text']):raise ValueError('teacher_unsupported_text')
 return records
def check_partition(source,plan):
 sid=source['source_id']
 if sid in FROZEN or sid in plan.get('reserved_no_ASR_no_teacher_no_derivatives',[]) or sid in plan.get('evaluation_roles',{}):raise ValueError('reserved_evaluation_source')
 if 'roles' in plan:
  names={str(source.get(k)) for k in ['source_family','channel','channel_id','source_family_channel_id','split_family'] if source.get(k)}
  matches=[r for r in plan['roles'] if r['source_id']==sid]
  if not matches:
   related=[r for r in plan['roles'] if r.get('source_family_id') in names or r.get('publisher') in names]
   inherited={r['assigned_role'] for r in related}
   if inherited=={'training_pool'}:raise ValueError('new_source_requires_versioned_split_assignment')
   raise ValueError('authoritative_split_blocks_training_section_'+','.join(sorted(inherited or {'unassigned'})))
  for r in matches:
   expected=r.get('sha256') or r.get('source_sha256')
   if expected and source.get('sha256') and expected!=source['sha256']:raise ValueError('authoritative_source_hash_mismatch')
  roles={r['assigned_role'] for r in matches}
  if roles!={'training_pool'}:raise ValueError('authoritative_split_blocks_training_section_'+','.join(sorted(roles or {'unassigned'})))
  return 'training_pool'
 if sid not in plan.get('entries',{}) and sid not in plan.get('prepare_development',[]):raise ValueError('source_missing_from_partition_owner_plan')
 if not (str(plan.get('partition','')).startswith('development_preparation') or sid in plan.get('prepare_development',[])):raise ValueError('development_allocation_not_established')
def transcript_segments(raw,source_sha):
 if raw.get('source_video_sha256') and raw['source_video_sha256']!=source_sha:raise ValueError('transcript_source_hash_mismatch')
 body=raw.get('raw_asr',raw);segments=body.get('segments',[])
 if not segments and body.get('events'):
  for i,e in enumerate(body['events']):
   text=''.join(x.get('utf8','') for x in e.get('segs',[])).strip()
   if text and e.get('dDurationMs',0)>0:segments.append({'id':'caption-'+str(i),'start':e['tStartMs']/1000,'end':(e['tStartMs']+e['dDurationMs'])/1000,'text':text})
 if not segments:raise ValueError('timestamped_transcript_missing')
 return segments
def snap_range(r,source_probe,source_frames):
 origin=float(source_probe['format'].get('start_time',0));rel=[t-origin for t in source_frames];i=bisect.bisect_left(rel,r['start']-.000001);j=bisect.bisect_left(rel,r['end']-.000001)
 if i>=j:raise ValueError('no_source_frames_in_range')
 return dict(r,requested_start=r['start'],requested_end=r['end'],start=rel[i],end=rel[j] if j<len(rel) else float(source_probe['format']['duration']),first_frame=i,last_frame_exclusive=j)
def extract_one(source,r,cache,source_probe,source_frames):
 s,e=r['start'],r['end'];identity={'source_sha256':source['sha256'],'start_us':round(s*1e6),'end_us':round(e*1e6),'recipe':RECIPE};crop=source.get('frame_crop');identity.update({'frame_crop':crop} if crop else {});key=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest();cache.mkdir(parents=True,exist_ok=True);target=cache/(key+'.mkv');receipt=cache/(key+'.json')
 with open(cache/(key+'.lock'),'a+') as lk:
  fcntl.flock(lk,fcntl.LOCK_EX)
  if target.exists() and receipt.exists():
   out=json.loads(receipt.read_text())
   if sha(target)!=out['section_sha256'] or out['identity']!=identity:raise ValueError('cache_identity_or_hash_mismatch')
   return dict(out,cache_hit=True,section_path=str(target))
  if target.exists() or receipt.exists():raise ValueError('partial_cache_state_preserved_inspect_before_retry')
  work=cache/(key+'.'+uuid.uuid4().hex+'.inprogress.mkv');beg=time.monotonic()
  vf=f"trim=start_frame={r['first_frame']}:end_frame={r['last_frame_exclusive']},setpts=PTS-STARTPTS";af=f'atrim=start={s:.9f}:end={e:.9f},asetpts=PTS-STARTPTS'
  if crop:
   v=next(x for x in source_probe['streams'] if x['codec_type']=='video');assert all(isinstance(crop[k],int) for k in ['x','y','width','height']);assert 0<=crop['x'] and 0<=crop['y'] and crop['width']>0 and crop['height']>0 and crop['x']+crop['width']<=v['width'] and crop['y']+crop['height']<=v['height']
   vf+=f",crop={crop['width']}:{crop['height']}:{crop['x']}:{crop['y']}"
  args=['ffmpeg','-nostdin','-n','-v','error','-i',source['video_path'],'-filter_complex',f'[0:v:0]{vf}[v];[0:a:0]{af}[a]','-map','[v]','-map','[a]','-c:v','libx264','-preset','veryfast','-crf','20','-fps_mode','passthrough','-c:a','flac',str(work)]
  run=subprocess.run(args,capture_output=True,timeout=300)
  if run.returncode:raise RuntimeError('section_encode_failed_partial_preserved')
  q=probe(work);dec=subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(work),'-f','null','-'],capture_output=True,timeout=120)
  if dec.returncode or not any(x['codec_type']=='audio' for x in q['streams']):raise ValueError('section_decode_or_audio_failed')
  origin=float(source_probe['format'].get('start_time',0));expected=[t-origin for t in source_frames if s-.000001<=t-origin<e-.000001];actual=frame_pts(work)
  if len(expected)!=len(actual) or not actual:raise ValueError('frame_count_mapping_failed_partial_preserved')
  offset=expected[0]-actual[0];error=max(abs(a+offset-b) for a,b in zip(actual,expected))
  if error>.002:raise ValueError('source_time_mapping_error_partial_preserved')
  audio=next(x for x in q['streams'] if x['codec_type']=='audio');audio_origin=math.ceil(s*int(audio['sample_rate']))/int(audio['sample_rate']);audio_offset=audio_origin-float(audio.get('start_time',0));container_duration=float(q['format']['duration']);audio_frames=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_frames','-show_entries','frame=best_effort_timestamp_time,nb_samples','-of','json',str(work)]))['frames'];assert audio_frames
  decoded_audio_end=max(float(z['best_effort_timestamp_time'])+int(z['nb_samples'])/int(audio['sample_rate']) for z in audio_frames);decoded_video_end=actual[-1]+(e-expected[-1]);duration=max(decoded_audio_end,decoded_video_end)
  if abs(duration-(e-s))>.08:raise ValueError('section_duration_mismatch_partial_preserved')
  out={'identity':identity,'source_id':source['source_id'],'source_sha256':source['sha256'],'source_url':source.get('url'),'source_family':source.get('source_family'),'source_start':s,'source_end':e,'section_path':str(target),'section_sha256':sha(work),'bytes':work.stat().st_size,'duration_seconds':duration,'container_duration_seconds':container_duration,'decoded_audio_end_seconds':decoded_audio_end,'decoded_video_end_seconds':decoded_video_end,'container_duration_note':'FLAC final-block metadata can overstate duration; actual decoded sample count and full source video PTS are verified','decode_ok':True,'audio_ok':True,'video_frames':len(actual),'source_time_mapping':{'video':'source_normalized_seconds = section_video_pts_seconds + video_offset_seconds','video_offset_seconds':offset,'max_frame_mapping_error_seconds':error,'source_container_start_time_seconds':origin,'audio':'source_normalized_seconds = section_audio_pts_seconds + audio_offset_seconds','audio_offset_seconds':audio_offset,'audio_boundary_uncertainty_seconds':max(.001,1/int(audio['sample_rate'])),'audio_encoder':'flac_no_AAC_priming','container':'matroska','asr_phase_uncertainty_preserved':True},'encoding_seconds':time.monotonic()-beg,'recipe':RECIPE,'frame_crop_from_original':crop,'cache_hit':False}
  os.replace(work,target);atom(receipt,out);return out
def build(request_path,outdir):
 request_path=pathlib.Path(request_path);req=json.loads(request_path.read_text());source=req['source'];src=pathlib.Path(source['video_path']);before=sha(src)
 if before!=source['sha256']:raise ValueError('source_hash_mismatch')
 pp=pathlib.Path(req['partition_manifest']);plan=json.loads(pp.read_text());check_partition(source,plan)
 policy_path=pathlib.Path(__file__).resolve().parent/'future-transfer-policy.json';policy=json.loads(policy_path.read_text()) if policy_path.exists() else {}
 split_path=pathlib.Path(policy.get('authoritative_family_split',str(pathlib.Path(__file__).resolve().parent.parent/'split-audit-2026-11-03/family-split-v1.json')))
 if not split_path.exists():raise ValueError('authoritative_family_split_missing')
 if policy.get('authoritative_family_split_sha256') and sha(split_path)!=policy['authoritative_family_split_sha256']:raise ValueError('authoritative_split_hash_changed_requires_policy_reconciliation')
 role=check_partition(source,json.loads(split_path.read_text()))
 tp=pathlib.Path(req['teacher_packet']);ep=pathlib.Path(req['teacher_selection']);packet=json.loads(tp.read_text());teacher=json.loads(ep.read_text());records=check_selection(packet,teacher)
 if packet['source_id']!=source['source_id']:raise ValueError('packet_source_mismatch')
 transcript=pathlib.Path(req['timestamped_transcript']);raw=json.loads(transcript.read_text());segments=transcript_segments(raw,before);sp=probe(src);duration=float(sp['format']['duration']);ranges=merge_ranges(records,duration,req.get('context_padding_seconds',1.5));outdir=pathlib.Path(outdir).resolve();cache=outdir/'cache';frames=frame_pts(src);sections=[]
 for r in ranges:
  r=snap_range(r,sp,frames)
  x=extract_one(source,r,cache,sp,frames);x['selection_ids']=r['selection_ids'];x['transcript_links']=[]
  for z in segments:
   if float(z['start'])>=r['end'] or float(z['end'])<=r['start']:continue
   vo=x['source_time_mapping']['video_offset_seconds'];ao=x['source_time_mapping']['audio_offset_seconds'];a=max(float(z['start']),r['start']);b=min(float(z['end']),r['end'])
   link={'id':z['id'],'source_start':z['start'],'source_end':z['end'],'included_source_start':a,'included_source_end':b,'text':z['text'],'section_audio_start':max(0,a-ao),'section_audio_end':min(x['duration_seconds'],b-ao),'section_video_start':max(0,a-vo),'section_video_end':min(x['duration_seconds'],b-vo),'asr_uncertainty':z.get('asr_uncertainty',packet.get('segments',[{}])[0].get('asr_uncertainty','machine transcript; not independent ground truth'))}
   link['words']=[dict(w,section_audio_start=max(0,float(w['start'])-ao),section_audio_end=min(x['duration_seconds'],float(w['end'])-ao)) for w in z.get('words',[]) if float(w['start'])<r['end'] and float(w['end'])>r['start']];x['transcript_links'].append(link)
  if not x['transcript_links']:raise ValueError('section_has_no_timestamped_transcript_link')
  sections.append(x)
 if sha(src)!=before:raise ValueError('source_changed_during_extraction')
 result={'schema_version':1,'purpose':'future_section_only_transfer; not active frozen training data admission','source_id':source['source_id'],'source_sha256':before,'source_bytes':src.stat().st_size,'source_path_pi_only':str(src),'source_family':source.get('source_family'),'source_context':source.get('context'),'partition_evidence':{'path':str(pp),'sha256':sha(pp)},'transcript_evidence':{'path':str(transcript),'sha256':sha(transcript)},'teacher_evidence':{'packet':str(tp),'packet_sha256':sha(tp),'selection':str(ep),'selection_sha256':sha(ep),'response_model':teacher.get('response_model') or teacher.get('identity',{}).get('requested_model'),'new_university_requests':0,'cached_selection_reused':True},'requested_instruction_ranges':len(records),'context_padding_seconds':req.get('context_padding_seconds',1.5),'merged_section_count':len(sections),'sections':sections,'section_payload_bytes':sum(x['bytes'] for x in sections),'video_transfer_allowlist':[{'pi_path':x['section_path'],'sha256':x['section_sha256'],'bytes':x['bytes'],'source_sha256':before,'source_start':x['source_start'],'source_end':x['source_end']} for x in sections],'full_source_video_transfer_allowed':False,'original_preserved':True,'active_training_dataset_modified':False}
 result['authoritative_family_split_evidence']={'path':str(split_path),'sha256':sha(split_path),'assigned_role':role};result['transcript_link_count']=sum(len(x['transcript_links']) for x in sections);result['payload_reduction_bytes']=result['source_bytes']-result['section_payload_bytes'];result['payload_reduction_percent']=100*result['payload_reduction_bytes']/result['source_bytes'];outdir.mkdir(parents=True,exist_ok=True);atom(outdir/'section-transfer-manifest.json',result);return result
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('request');ap.add_argument('--out',required=True);a=ap.parse_args();r=build(a.request,a.out);print(json.dumps({k:v for k,v in r.items() if k not in ['sections','video_transfer_allowlist']},indent=2))
