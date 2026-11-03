import pathlib,json,subprocess,hashlib,sys
p=pathlib.Path(__file__).resolve().parent
selected=["CZgPa5khKWU","VsOpvBmVOv0","6WKPr5jsBBk"];progress=p/"youtube-batch-11-CC.progress.json";rows=[]
def save():progress.write_text(json.dumps(rows,indent=2))
def nbytes(f,duration):
 return f.get("filesize") or f.get("filesize_approx") or ((f.get("tbr") or f.get("abr") or 0)*duration*125)
for sid in selected:
 meta=p/(sid+".screening-metadata.json");d=json.load(open(meta));r={"source_id":sid,"url":"https://www.youtube.com/watch?v="+sid,"title":d.get("title"),"duration":d.get("duration"),"license":d.get("license"),"channel":d.get("channel"),"channel_id":d.get("channel_id"),"source_family":d.get("channel_id"),"license_evidence":str(meta),"instruction_language":"French_source; narration evidenced by teaching description/auto-caption availability, original-language ASR pending","training_eligible":False,"split":"new_development_publisher; preserve frozen existing allocations"}
 if "creative commons" not in (d.get("license") or "").lower() or (d.get("duration") or 9999)>600:r["state"]="license_or_duration_preflight_rejected";rows.append(r);save();continue
 vs=[f for f in d["formats"] if f.get("height") in [360,480] and (f.get("vcodec") or "").startswith(("avc","h264")) and f.get("protocol")=="https"]
 aa=[f for f in d["formats"] if (f.get("acodec") or "").startswith("mp4a") and f.get("vcodec")=="none" and f.get("protocol")=="https"]
 choices=[(v,a) for v in vs for a in aa if 0<nbytes(v,d["duration"])+nbytes(a,d["duration"])<24500000]
 if not choices:r["state"]="no_min360p_complete_master_within25MB";rows.append(r);save();continue
 v,a=max(choices,key=lambda c:(c[0]["height"],-abs((c[1].get("abr") or 128)-128),-(nbytes(c[0],d["duration"])+nbytes(c[1],d["duration"]))))
 target=p/(sid+"-max480p.mp4")
 if target.exists():r["state"]="existing_file_not_overwritten";rows.append(r);save();continue
 args=["ffmpeg","-nostdin","-v","error"]
 for f in [v,a]:
  args+=["-rw_timeout","20000000"]
  ua=(f.get("http_headers") or {}).get("User-Agent")
  if ua:args+=["-user_agent",ua]
  args+=["-i",f["url"]]
 args+=["-map","0:v","-map","1:a","-c","copy","-fs","25000000",str(target)]
 with (p/(sid+".download.log")).open("w") as out:
  try:dl=subprocess.run(args,stdout=out,stderr=out,timeout=240)
  except subprocess.TimeoutExpired:
   r.update({"state":"bounded_download_timeout_partial_preserved_no_retry","partial_path":str(target)});rows.append(r);save();print(sid,r["state"],flush=True);continue
 if dl.returncode:
  err=(p/(sid+".download.log")).read_text()
  r.update({"state":"media_access_denied_no_retry" if "403" in err or "429" in err else "media_download_failed","reason":"403Forbidden" if "403" in err else ("429rate_limit" if "429" in err else err[-200:])})
  rows.append(r);save();print(sid,r["state"],r["reason"],flush=True)
  if "403" in err or "429" in err:break
  continue
 probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(target)]));duration=float(probe["format"]["duration"])
 dec=subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(target),"-f","null","-"],capture_output=True,timeout=120)
 r.update({"state":"complete_decode_verified_context_pending","video_path":str(target),"sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"bytes":target.stat().st_size,"duration_seconds":duration,"duration_complete":abs(duration-d["duration"])<3,"decode_ok":dec.returncode==0,"selected_video_height":v["height"],"streams":[{k:s.get(k) for k in ["codec_type","codec_name","width","height","channels"]} for s in probe["streams"]],"attribution":str(d["channel"])+", "+str(d["title"])+", "+r["url"]+"; CC Attribution declaration; original complete H264/AAC streams, max480p; no endorsement","context":"Full source retained, including standing/rest/transitions, instruction and contrasting variations; no whole-video positive label","transcript_status":"French original audio retained; original-language ASR/alignment pending; do not force English-only ASR"})
 subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(target),"-vf","fps=1/"+str(max(duration/15,1))+",scale=240:-1,tile=4x4","-frames:v","1",str(p/(sid+".jpg"))],check=True)
 rows.append(r);save();print(json.dumps({k:r.get(k) for k in ["source_id","bytes","duration_seconds","duration_complete","decode_ok","selected_video_height"]}),flush=True)

