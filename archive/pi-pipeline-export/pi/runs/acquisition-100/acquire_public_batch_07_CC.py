import pathlib,json,subprocess,hashlib,datetime,urllib.request,sys
root=pathlib.Path("/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt")
p=root/"runs/acquisition-100"
tool=root/"runs/pi-acquisition-trial/tools/2026.10.26/yt-dlp"
selected=["33Ctiir5xD8","YvTlg_gW4B4","dQJblAyRYhc","nNBjXnRJVAM","AO99m52vrTM","55wCNjNND9o","ZSwJ_6wyHgo","FoQzGbnn9Cg"]
results=[]
def save(): (p/"youtube-batch-07-CC.progress.json").write_text(json.dumps(results,indent=2))
for sid in selected:
 rec={"source_id":sid,"url":"https://www.youtube.com/watch?v="+sid,"rights_status":"unresolved_no_training_admission","training_eligible":False,"split":"reserved_family_holdout_pending_context_review"}
 meta=p/(sid+".metadata.json"); log=p/(sid+".access.log")
 with meta.open("w") as out,log.open("w") as err:
  r=subprocess.run([str(tool),"--skip-download","--dump-single-json","--no-playlist","--retries","0","--socket-timeout","20",rec["url"]],stdout=out,stderr=err,timeout=90)
 if r.returncode:
  rec["state"]="access_failed";rec["reason"]=log.read_text()[-1000:];results.append(rec);save()
  print(json.dumps(rec),flush=True)
  if any(x in rec["reason"].lower() for x in ["403","429","sign in","not a bot","captcha"]): break
  continue
 d=json.loads(meta.read_text())
 rec.update({k:d.get(k) for k in ["title","duration","license","channel","channel_id"]})
 rec["source_family"]=d.get("channel_id") or d.get("channel")
 rec["instruction_language"]="Spanish_source; original_audio_preserved; transcription_or_translation_not_yet_performed"
 if "creative commons" in (d.get("license") or "").lower(): rec.update({"rights_status":"explicit_YouTube_Creative_Commons_attribution_license; provenance_and_version_review_pending","license_evidence":str(meta),"attribution":str(d.get("channel"))+", "+str(d.get("title"))+", "+rec["url"]+"; 480p H264/AAC rendition; no endorsement implied"})
 if "creative commons" not in (d.get("license") or "").lower():
  rec["state"]="license_unverified_no_media_download";results.append(rec);save();continue
 if (d.get("duration") or 0)>360:
  rec["state"]="duration_excluded";results.append(rec);save();continue
 vs=[f for f in d["formats"] if f.get("height") and f["height"]<=480 and f.get("vcodec","").startswith(("avc","h264")) and f.get("protocol")=="https"]
 aus=[f for f in d["formats"] if f.get("acodec","").startswith("mp4a") and f.get("vcodec")=="none" and f.get("protocol")=="https"]
 if not vs or not aus:
  rec["state"]="format_unavailable";results.append(rec);save();continue
 v=max(vs,key=lambda f:(f["height"],f.get("tbr") or 0));a=min(aus,key=lambda f:abs((f.get("abr") or 128)-100))
 target=p/(sid+"-480p.mp4")
 if not target.exists():
  with (p/(sid+".download.log")).open("w") as out:
   r=subprocess.run(["ffmpeg","-nostdin","-v","error","-rw_timeout","20000000","-i",v["url"],"-rw_timeout","20000000","-i",a["url"],"-map","0:v","-map","1:a","-c","copy","-fs","25000000",str(target)],stdout=out,stderr=out,timeout=150)
  if r.returncode:
   rec["state"]="media_download_failed";rec["reason"]=(p/(sid+".download.log")).read_text()[-1000:];results.append(rec);save();print(json.dumps(rec),flush=True)
   if any(x in rec["reason"] for x in ["403","429"]):break
   continue
 probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(target)]))
 decode=subprocess.run(["ffmpeg","-v","error","-i",str(target),"-f","null","-"],capture_output=True,timeout=100)
 actual=float(probe["format"]["duration"])
 rec.update({"state":"downloaded_decode_verified_visual_review_pending","video_path":str(target),"sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"bytes":target.stat().st_size,"duration_seconds":actual,"decode_ok":decode.returncode==0,"duration_complete":abs(actual-d["duration"])<3,"streams":[{k:s.get(k) for k in ["codec_type","codec_name","height","width","channels"]} for s in probe["streams"]],"transcript_status":"not_transcribed","context":"full_recording_retained_including_standing_rest_and_transitions"})
 interval=max(actual/11,1)
 subprocess.run(["ffmpeg","-v","error","-i",str(target),"-vf","fps=1/"+str(interval)+",scale=240:-1,tile=4x3","-frames:v","1",str(p/(sid+".jpg"))],check=True)
 results.append(rec);save();print(json.dumps({k:rec.get(k) for k in ["source_id","title","bytes","duration_seconds","decode_ok","state"]}),flush=True)

