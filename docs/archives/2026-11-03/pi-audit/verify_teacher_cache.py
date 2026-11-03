"""Audit cached teacher identities/responses only; never send requests or admit targets."""
import argparse,hashlib,json,pathlib

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=pathlib.Path,default=pathlib.Path(__file__).parent/'pi/runs/pi-preprocessing-b-2026-11-02');a=p.parse_args();rows=[]
    for response in sorted(a.root.rglob('*.response.json')):
        request=response.with_name(response.name.replace('.response.json','.request-provenance.json'));r=json.loads(response.read_text());q=json.loads(request.read_text());identity=q['identity'];variants={hashlib.sha256(json.dumps(identity,sort_keys=True,ensure_ascii=ascii).encode()).hexdigest() for ascii in [True,False]};assert q['cache_key'] in variants;assert r['request_cache_key']==q['cache_key'];raw=r['raw_response'];choice=raw['choices'][0];assert choice['finish_reason']=='stop';text=choice['message']['content'].strip()
        if text.startswith('```'):text='\n'.join(text.splitlines()[1:-1])
        parsed=json.loads(text);assert isinstance(parsed,dict);source=identity.get('source',identity.get('public_trainer_transcript'));assert source['source_id']==r['source_id'];rows.append({'source_id':r['source_id'],'model':raw['model'],'cache_key':q['cache_key'],'records':len(parsed.get('records',[])),'status':'identity_and_json_verified_not_visual_or_translation_admission'})
    print(json.dumps({'cached_responses':len(rows),'unique_source_ids':len({r['source_id'] for r in rows}),'new_requests':0,'rows':rows},indent=2))

if __name__=='__main__':main()
