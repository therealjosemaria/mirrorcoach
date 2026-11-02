"""Fetch bounded image ranges from the CC-BY-4.0 Teng squat dataset.

Requires the ZIP index produced during inspection, never fetches the full ZIP.
Images are for an exploratory form classifier; subject-disjointness is unknown.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path, PurePosixPath
import random
import struct
import urllib.request
import zlib

URL = 'https://zenodo.org/api/records/17558630/files/Dataset.zip/content'


def decode_member(blob, item):
    if len(blob) < 30 or blob[:4] != b'PK\x03\x04':
        raise ValueError('Invalid ZIP member header')
    fields = struct.unpack('<4s5H3L2H', blob[:30])
    name_length, extra_length = fields[-2:]
    name = blob[30:30 + name_length].decode('utf8')
    if name != item['name'] or PurePosixPath(name).is_absolute() or '..' in PurePosixPath(name).parts:
        raise ValueError('Unexpected or unsafe ZIP member name')
    if fields[3] != item['method']:
        raise ValueError('ZIP method mismatch')
    start = 30 + name_length + extra_length
    packed = blob[start:start + item['compressed']]
    if len(packed) != item['compressed']:
        raise ValueError('Truncated ZIP member')
    if item['method'] == 8:
        data = zlib.decompress(packed, -15)
    elif item['method'] == 0:
        data = packed
    else:
        raise ValueError('Unsupported ZIP method')
    if len(data) != item['size'] or zlib.crc32(data) != item['crc']:
        raise ValueError('ZIP checksum or size mismatch')
    return data


def fetch(item, root):
    # Bounded allowance for filename/extra header; validated before extraction.
    start = item['offset']
    end = start + item['compressed'] + 4096
    req = urllib.request.Request(URL, headers={'Range': f'bytes={start}-{end}'})
    with urllib.request.urlopen(req, timeout=45) as response:
        if response.status != 206 or not response.headers.get('Content-Range', '').startswith(f'bytes {start}-'):
            raise ValueError('Server must honour the bounded range')
        blob = response.read(end - start + 1)
    data = decode_member(blob, item)
    path = root / item['name']
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return {**item, 'sha256': hashlib.sha256(data).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--train-per-class', type=int, default=36)
    parser.add_argument('--test-per-class', type=int, default=12)
    args = parser.parse_args()
    if min(args.train_per_class, args.test_per_class) < 1:
        raise ValueError('Sample sizes must be positive')
    index = json.loads((args.root / 'index.json').read_text())
    groups = {}
    for item in index:
        if item['name'].lower().endswith('.jpg'):
            groups.setdefault(str(PurePosixPath(item['name']).parent), []).append(item)
    rng = random.Random(42)
    selected = []
    for group, items in sorted(groups.items()):
        count = args.train_per_class if group.startswith('train/') else args.test_per_class
        selected.extend(rng.sample(items, min(count, len(items))))
    with ThreadPoolExecutor(max_workers=4) as executor:
        records = list(executor.map(lambda item: fetch(item, args.root / 'images'), selected))
    manifest = {'doi': '10.5281/zenodo.17558630', 'creator': 'Christopher Teng',
                'license': 'CC-BY-4.0', 'source_url': URL, 'seed': 42,
                'limits': 'Provided train/test split; subject and recording independence unknown.',
                'images': records}
    (args.root / 'sample-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'images': len(records), 'image_bytes': sum(x['size'] for x in records)}))


if __name__ == '__main__':
    main()
