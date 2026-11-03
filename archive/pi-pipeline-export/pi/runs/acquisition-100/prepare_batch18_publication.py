import pathlib,json,hashlib
p=pathlib.Path(__file__).parent
snap={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in list(p.glob('reference-preparation-manifest-v*.json'))+[p/'private-preparation-manifest-v1.json']}
assert not (p/'collection-manifest-v20.json').exists(), 'inspect existing publication before retry'
(p/'batch18-existing-preparation-snapshot-hashes.json').write_text(json.dumps(snap,indent=2))
