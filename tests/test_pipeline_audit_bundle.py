import hashlib
import io
import tarfile
import pytest
from scripts.audit_instruction_pipeline import checked_member, ordinal_member


def bundle():
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode='w') as tar:
        item = tarfile.TarInfo('one/frame-01.jpg'); item.size = 3
        tar.addfile(item, io.BytesIO(b'abc'))
        link = tarfile.TarInfo('one/link.jpg'); link.type = tarfile.SYMTYPE; link.linkname = '/etc/passwd'; tar.addfile(link)
    stream.seek(0)
    return tarfile.open(fileobj=stream)


def test_only_the_hash_verified_selected_regular_member_is_read():
    with bundle() as tar:
        assert checked_member(tar, 'one/frame-01.jpg', hashlib.sha256(b'abc').hexdigest()) == b'abc'
        with pytest.raises(ValueError): checked_member(tar, 'one/frame-01.jpg', 'wrong')
        with pytest.raises(ValueError): checked_member(tar, 'one/link.jpg', 'wrong')


def test_traversal_and_absolute_frame_paths_are_rejected():
    with bundle() as tar:
        for path in ('../frame.jpg', '/one/frame.jpg'):
            with pytest.raises(ValueError): checked_member(tar, path, 'wrong')


def test_bundle_names_follow_selected_order_not_original_file_name():
    assert ordinal_member('one', 1) == 'one/frame-02.jpg'
    for uid in ('../one', '/one', 'one/two'):
        with pytest.raises(ValueError): ordinal_member(uid, 0)
