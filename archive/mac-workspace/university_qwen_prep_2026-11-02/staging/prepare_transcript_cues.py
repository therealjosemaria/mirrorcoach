#!/usr/bin/env python3
"""Explicit text-only preparation CLI; credentials supplied by existing process env."""
import argparse
import json
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mirrorcoach.transcript_prep import PreparationQueue


def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--packet',type=Path,required=True)
 p.add_argument('--cache',type=Path,required=True)
 p.add_argument('--base-url',required=True)
 p.add_argument('--model',required=True)
 p.add_argument('--api-key-env',default='ELEC5620_API_KEY')
 p.add_argument('--max-requests',type=int,default=0,help='Default zero permits cache reads only; max10')
 p.add_argument('--max-output-tokens',type=int,default=1200)
 p.add_argument('--allow-text-upload',action='store_true',help='Explicitly authorize this packet for selected provider')
 a=p.parse_args()
 if a.max_requests and not a.allow_text_upload:p.error('Network use requires explicit --allow-text-upload')
 q=PreparationQueue(a.cache,base_url=a.base_url,model=a.model,max_requests=a.max_requests,max_output_tokens=a.max_output_tokens)
 try:r=q.run(json.loads(a.packet.read_text()),api_key=os.environ.get(a.api_key_env,''))
 except Exception as e:
  # Do not expose exception bodies/headers or credentials.
  p.exit(1,'Preparation failed ('+type(e).__name__+'); queue preserved.\n')
 print(json.dumps({'cache_hit':r['cache_hit'],'response_model':r['response_model'],'records':len(r['output']['records']),'abstentions':len(r['output']['abstentions']),'requests':q.attempts}))

if __name__=='__main__':main()
