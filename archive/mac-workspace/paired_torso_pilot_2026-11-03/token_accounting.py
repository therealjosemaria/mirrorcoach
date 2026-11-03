"""Local tokenizer accounting only; no model inference or weight updates."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',PYTHONDONTWRITEBYTECODE='1')
import json,re
from pathlib import Path
from collections import Counter
from transformers import AutoTokenizer
W=Path(__file__).resolve().parent.parent;O=W/'paired_torso_pilot_2026-11-03';P=Path('/Users/josemosciaro/Documents/Codex/2026-11-02/task/acquisition-100/back-dual-view-pilot-v1-delivery/packet.json');rows=[u for u in json.loads(P.read_text())['units']if u['pilot_role']=='fit'];t=AutoTokenizer.from_pretrained(str(W/'training_smoke_2026-11-02/base/qwen3-vl-2b-4bit'),local_files_only=True,trust_remote_code=False)
activity={'squat_transition':'squat','squat':'squat','squat_hold':'hold','standing_setup':'standing','standing_conversation':'standing','unknown':'insufficient_view'};totals=Counter();out=[]
for u in rows:
 target=dict(activity=activity[u['target']['activity']],cue=u['target']['cue'],correction=None,unknown='The full torso is not visible.'if u['unit_id']in {'washington-no-actor-intro','scott-incomplete-pelvis-outro'}else'Necessary correction is not established.');text=json.dumps(target,separators=(',',':'));enc=t(text,return_offsets_mapping=True,add_special_tokens=False);spans={}
 for k in target:
  m=re.search('"'+k+'":("(?:[^"\\\\]|\\\\.)*"|null)',text);spans[k]=m.span(1)
 counts=Counter()
 for start,end in enc['offset_mapping']:
  overlaps=[k for k,(a,b)in spans.items()if max(a,start)<min(b,end)]
  assert len(overlaps)<=1
  counts[overlaps[0]if overlaps else'keys_and_punctuation']+=1
 totals.update(counts);out.append(dict(id=u['unit_id'],tokens=len(enc['input_ids']),field_value_token_counts=dict(counts)))
result=dict(kind='tokenization_only_not_per_field_cross_entropy',rows=out,aggregate=dict(totals),plain_json_tokens=sum(totals.values()),saved_completion_mask_tokens=sum(r['supervised_tokens']for r in json.loads((O/'experiment-run/control/target-mask-token-audit.json').read_text())[:6]),boundary_convention='Tokens overlapping JSON value INCLUDING quotation delimiters assigned to that field;all other tokens to keys/punctuation. Does not isolate semantic-word gradients.')
(O/'token-accounting.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
