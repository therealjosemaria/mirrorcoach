"""Transfer only hash-verified section allowlist items; never original source paths."""
import argparse,hashlib,json,os,pathlib,re,subprocess,time,uuid
HOST='jmos0905@100.64.230.61'
ROOT='/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt/runs/acquisition-100/'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def is_section_cache_path(remote):
 p=pathlib.PurePosixPath(remote)
 return remote.startswith(ROOT) and '/cache/' in remote and '..' not in p.parts and bool(re.fullmatch(r'[0-9a-f]{64}\.(?:mp4|mkv)',p.name))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('manifest');ap.add_argument('--dest',required=True);a=ap.parse_args();manifest=json.loads(pathlib.Path(a.manifest).read_text());dest=pathlib.Path(a.dest);dest.mkdir(parents=True,exist_ok=True)
 if manifest.get('full_source_video_transfer_allowed') is not False:raise ValueError('section_only_policy_missing')
 if manifest.get('authoritative_family_split_evidence',{}).get('assigned_role')!='training_pool':raise ValueError('authoritative_training_pool_role_required')
 rows=[];seen=set()
 for x in manifest['video_transfer_allowlist']:
  remote=x['pi_path'];name=pathlib.PurePosixPath(remote).name
  if not is_section_cache_path(remote):raise ValueError('not_a_section_cache_path')
  if remote==manifest['source_path_pi_only'] or not 0<=x['source_start']<x['source_end']:raise ValueError('source_or_invalid_bounds_not_allowed')
  if x['source_sha256']!=manifest['source_sha256']:raise ValueError('source_identity_mismatch')
  if name in seen:continue
  seen.add(name);target=dest/name;cache_hit=target.exists();elapsed=0
  if cache_hit:
   if sha(target)!=x['sha256']:raise ValueError('existing_mac_section_hash_mismatch_preserved')
  else:
   temp=dest/(name+'.'+uuid.uuid4().hex+'.inprogress'+target.suffix);beg=time.monotonic();subprocess.run(['scp','-q',HOST+':'+remote,str(temp)],check=True);elapsed=time.monotonic()-beg
   if temp.stat().st_size!=x['bytes'] or sha(temp)!=x['sha256']:raise ValueError('transferred_section_hash_mismatch_partial_preserved')
   probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(temp)]));dec=subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(temp),'-f','null','-'],capture_output=True)
   if dec.returncode or not any(s['codec_type']=='audio' for s in probe['streams']):raise ValueError('mac_section_decode_or_audio_failure_preserved')
   os.replace(temp,target)
  rows.append(dict(local_section=str(target.resolve()),sha256=x['sha256'],bytes=x['bytes'],source_sha256=x['source_sha256'],source_start=x['source_start'],source_end=x['source_end'],cache_hit=cache_hit,scp_elapsed_seconds=elapsed,decode_audio_verified=True))
 result={'sections':rows,'new_video_payload_bytes':sum(x['bytes'] for x in rows if not x['cache_hit']),'full_source_video_transferred':False,'section_count':len(rows),'new_transfers':sum(not x['cache_hit'] for x in rows),'cache_hits':sum(x['cache_hit'] for x in rows),'source_bytes_if_full_original_had_been_transferred':manifest['source_bytes'],'section_payload_bytes':sum(x['bytes'] for x in rows),'measured_scp_seconds':sum(x['scp_elapsed_seconds'] for x in rows),'full_transfer_speed_baseline_measured':False,'source_time_mapping_manifest':str(pathlib.Path(a.manifest).resolve()),'active_training_dataset_modified':False}
 receipt=dest/('transfer-receipt-cache.json' if not result['new_transfers'] else 'transfer-receipt.json');receipt.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
