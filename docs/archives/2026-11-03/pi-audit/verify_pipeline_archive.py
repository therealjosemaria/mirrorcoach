"""Offline text/archive verification; optional mapped original-media checks. No network."""
import argparse, ast, collections, hashlib, json, pathlib, re

def sha(p):
    with p.open('rb') as f:
        h=hashlib.sha256()
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=pathlib.Path,default=pathlib.Path(__file__).parent);ap.add_argument('--pi-root',type=pathlib.Path);a=ap.parse_args();root=a.root.resolve();index=json.loads((root/'export-index.json').read_text());checked=0
    for row in index['records']:
        p=root/row['archive_path'];assert p.resolve().is_relative_to(root);assert sha(p)==row['export_sha256'],str(p);checked+=1
    for row in json.loads((root/'mac-export-index.json').read_text()):assert sha(root/row['archive_path'])==row['sha256'];checked+=1
    forbidden=re.compile(r'-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----|\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{24,}|AKIA[A-Z0-9]{16})\b')
    findings=[];parsed=0
    for p in root.rglob('*'):
        if not p.is_file() or '__pycache__' in p.parts:continue
        if p.suffix in {'.mp4','.mkv','.wav','.mp3','.jpg','.png','.safetensors','.bin','.tar','.gz'}:findings.append({'path':str(p),'reason':'unexpected_binary_payload'});continue
        try:s=p.read_text()
        except UnicodeDecodeError:findings.append({'path':str(p),'reason':'unexpected_non_utf8'});continue
        if forbidden.search(s):findings.append({'path':str(p),'reason':'credential_pattern'})
        if p.suffix=='.py':ast.parse(s,filename=str(p));parsed+=1
    assert not findings,json.dumps(findings)
    source_count=None
    if a.pi_root:
        summary=json.loads((root/'audit-summary.json').read_text());prefix='/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt/';source_count=0
        for row in summary['source_files']:
            assert row['path'].startswith(prefix);p=a.pi_root/row['path'][len(prefix):];assert sha(p)==row['expected_sha256'],str(p);source_count+=1
    result={'export_and_mac_file_hashes_verified':checked,'python_sources_parsed':parsed,'credential_pattern_findings':findings,'binary_payload_findings':0,'original_source_media_verified_this_invocation':source_count,'limits':'Pattern scan is not a universal guarantee; unknown credentials require integration-owner review. No training/network/cleanup performed.'};print(json.dumps(result,indent=2))

if __name__=='__main__':main()
