import pathlib,json,subprocess,itertools,collections
p=pathlib.Path(__file__).resolve().parent
m=json.load(open(p/"collection-manifest-v10.json"))
qualified=json.load(open(p/"reference-preparation-manifest-v3.json"))["entries"]
ids={e["source_id"] for e in qualified}|{"548443","517502"}
entries=[e for e in m["entries"] if e.get("source_id") in ids]
for b in [10,11]:entries+=json.load(open(p/("youtube-batch-%02d-CC.progress.json"%b)))
out=[]
for e in entries:
 f=e.get("video_path") or e.get("path")
 if not f or not pathlib.Path(f).is_file():continue
 r=subprocess.run(["ffmpeg","-nostdin","-v","error","-i",f,"-vf","fps=1,scale=9:8,format=gray","-f","rawvideo","-"],capture_output=True,timeout=120)
 if r.returncode: print("decode-failed",e.get("source_id"),flush=True);continue
 frames=[r.stdout[i:i+72] for i in range(0,len(r.stdout),72) if len(r.stdout[i:i+72])==72]
 hs=[]
 for raw in frames:
  h=0
  for y in range(8):
   for x in range(8):h=(h<<1)|int(raw[y*9+x]>raw[y*9+x+1])
  hs.append(h)
 out.append({"source_id":e["source_id"],"video_path":f,"frame_hashes":[format(h,"016x") for h in hs],"gray9x8_hex":[b.hex() for b in frames]})
 print("dense-fingerprinted",e["source_id"],len(frames),flush=True)
(p/"dense-window-fingerprints-v3.json").write_text(json.dumps({"sample_fps":1,"time_alignment_uncertainty_seconds":0.5,"entries":out}))
flags=[]
for ai,a in enumerate(out):
 ah=[int(h,16) for h in a["frame_hashes"]];ar=[bytes.fromhex(v) for v in a["gray9x8_hex"]]
 for b in out[ai+1:]:
  bh=[int(h,16) for h in b["frame_hashes"]];br=[bytes.fromhex(v) for v in b["gray9x8_hex"]]
  offs=collections.defaultdict(list)
  for i,h in enumerate(ah):
   for j,k in enumerate(bh):
    if (h^k).bit_count()<=8:offs[j-i].append(i)
  best=None
  for off,is_ in offs.items():
   if len(is_)<6:continue
   for start in is_:
    overlap=[i for i in range(start,min(start+8,len(ah))) if 0<=i+off<len(bh)]
    if len(overlap)<6:continue
    match=sum((ah[i]^bh[i+off]).bit_count()<=8 for i in overlap)
    if match<6:continue
    mae=sum(abs(x-y) for i in overlap for x,y in zip(ar[i],br[i+off]))/(72*len(overlap))
    if mae<=3 and (best is None or mae<best["mean_gray_difference_0_255"]):
     best={"source_a":a["source_id"],"source_b":b["source_id"],"a_start_seconds":start,"b_start_seconds":start+off,"duration_seconds":len(overlap),"hash_matches":match,"mean_gray_difference_0_255":mae,"state":"content_match_candidate_requires_source_review"}
  if best:flags.append(best)
rec={"method":"Dense1fps 9x8gray signatures; slide8second windows across all offsets; >=6of8dHash distances<=8and mean gray difference<=3/255 flags review. No face recognition.","scope":"Prior16preparation candidates, canonical548443/duplicate517502, completed records in batches10and11. Global inventory not exhaustively screened.","limitations":"Coarse1fps can miss temporal resampling, crops or changed framing. Threshold flags are not automatic independent-source rejection without review.","flags":flags}
(p/"dense-window-dedup-v3.json").write_text(json.dumps(rec,indent=2))
print(json.dumps(rec,indent=2),flush=True)

