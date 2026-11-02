import importlib.util
from pathlib import Path
import struct
import zlib

import pytest

spec = importlib.util.spec_from_file_location('fetch_squat', Path(__file__).parents[1] / 'scripts/fetch_squat_sample.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def member(name='train/Good/test.jpg'):
    data = b'example image bytes'
    compressor = zlib.compressobj(wbits=-15)
    packed = compressor.compress(data) + compressor.flush()
    encoded = name.encode()
    crc = zlib.crc32(data)
    header = struct.pack('<4s5H3L2H', b'PK\x03\x04', 20, 0, 8, 0, 0, crc,
                         len(packed), len(data), len(encoded), 0)
    return header + encoded + packed, {'name': name, 'compressed': len(packed),
                                      'size': len(data), 'crc': crc, 'method': 8}


def test_extracts_and_checks_member():
    blob, item = member()
    assert module.decode_member(blob, item) == b'example image bytes'
    with pytest.raises(ValueError, match='checksum'):
        module.decode_member(blob, {**item, 'crc': 1})
    with pytest.raises(ValueError, match='Truncated'):
        module.decode_member(blob[:-1], item)


def test_rejects_unsafe_or_mismatched_names():
    blob, item = member('../escape.jpg')
    with pytest.raises(ValueError, match='unsafe'):
        module.decode_member(blob, item)
    blob, item = member()
    with pytest.raises(ValueError, match='Unexpected'):
        module.decode_member(blob, {**item, 'name': 'other.jpg'})
