import pathlib,json,subprocess,itertools,sys,argparse
a=argparse.ArgumentParser();a.add_argument("--base",required=True);a.add_argument("--progress",action="append",required=True);a.add_argument("--fingerprints",required=True);a.add_argument("--report",required=True);args=a.parse_args()
p=pathlib.Path(__file__).resolve().parent
old=json.load(open(p/args.base));new=[];known={e["source_id"] for e in old}
for name in args.progress:
 for e in json.load(open(p/name)):
  if not e.get("decode_ok") or not e.get("duration_complete") or e["source_id"] in known:continue
  hs=[];times=[]
  for frac in [.15,.35,.55,.75,.9]:
   t=e["duration_seconds"]*frac
   b=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-ss",str(t),"-i",e["video_path"],"-frames:v","1","-vf","scale=9:8,format=gray","-f","rawvideo","-"])
   h=0
   if len(b)!=72:continue
   for y in range(8):
    for x in range(8):h=(h<<1)|int(b[y*9+x]>b[y*9+x+1])
   hs.append(format(h,"016x"));times.append(t)
  new.append({"source_id":e["source_id"],"video_path":e["video_path"],"duration_seconds":e["duration_seconds"],"sample_fractions":[.15,.35,.55,.75,.9],"source_sample_timestamps_seconds":times,"dhash64":hs,"family":e.get("source_family")})
  known.add(e["source_id"])
allf=old+new
(p/args.fingerprints).write_text(json.dumps(allf,indent=2));rs=[]
for entry in new:
 scores=[];ah=[int(h,16) for h in entry["dhash64"]]
 for b in allf:
  if b["source_id"]==entry["source_id"] or len(ah)!=5 or len(b["dhash64"])!=5:continue
  bh=[int(h,16) for h in b["dhash64"]]
  best=min(([((ah[i]^bh[j]).bit_count()) for i,j in enumerate(perm)] for perm in itertools.permutations(range(5))),key=sum)
  scores.append({"compared_source":b["source_id"],"mean_hamming_bits":sum(best)/5,"matched_distances":best,"flag":sum(v<=6 for v in best)>=3})
 scores.sort(key=lambda x:x["mean_hamming_bits"])
 rs.append({"source_id":entry["source_id"],"compared_recordings":len(scores),"closest_three":scores[:3],"flagged_pairs":[v for v in scores if v["flag"]]})
receipt={"method":"Five actual fast-seek dHash64 frames and bipartite matching. >=3paired distances<=6flags manual review.","limitations":"Screening only; no guarantee against crops/overlays; supplement with all-duration sheet review. No face recognition.","new_sources":len(new),"results":rs}
(p/args.report).write_text(json.dumps(receipt,indent=2))
print(json.dumps({"new_sources":len(new),"total_fingerprints":len(allf),"flagged_pairs":sum(len(r["flagged_pairs"]) for r in rs),"report":args.report}))

