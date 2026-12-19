"""E03: digest custody, verified extraction and immutable records (synthetic archives)."""

import stat
import zipfile

import pytest

from bdpl.baseline.custody import (
    CustodyError,
    build_manifest,
    extract_verified,
    load_manifest,
    verify_archive,
    write_immutable,
)


def make_zip(path, members):
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    return path


@pytest.fixture
def archive(tmp_path):
    return make_zip(tmp_path / "a.zip", {"lab/engine.py": b"x = 1\n", "lab/data.csv": b"d,v\n1,2\n"})


@pytest.fixture
def manifest(archive):
    return build_manifest(archive, name="synthetic", provenance="test fixture")


def test_manifest_roundtrip(tmp_path, manifest):
    p = tmp_path / "MANIFEST.json"
    p.write_text(manifest.model_dump_json())
    assert load_manifest(p) == manifest
    assert [m.path for m in manifest.members] == ["lab/data.csv", "lab/engine.py"]


def test_missing_manifest_rejected(tmp_path):
    with pytest.raises(CustodyError, match="manifest missing"):
        load_manifest(tmp_path / "MANIFEST.json")


def test_malformed_manifest_rejected(tmp_path):
    p = tmp_path / "MANIFEST.json"
    p.write_text('{"name": "x"}')
    with pytest.raises(CustodyError, match="manifest invalid"):
        load_manifest(p)


def test_one_byte_change_changes_digest(archive, manifest):
    data = bytearray(archive.read_bytes())
    data[-1] ^= 0x01
    archive.write_bytes(bytes(data))
    with pytest.raises(CustodyError, match="digest mismatch"):
        verify_archive(archive, manifest)


def test_member_change_detected_even_with_matching_outer_digest(tmp_path, archive, manifest):
    forged = manifest.model_copy(update={"members": (manifest.members[0].model_copy(update={"sha256": "0" * 64}), manifest.members[1])})
    with pytest.raises(CustodyError, match="member digest mismatch"):
        extract_verified(archive, forged, tmp_path / "out")


def test_extra_member_detected(tmp_path, archive, manifest):
    forged = manifest.model_copy(update={"members": manifest.members[:1]})
    with pytest.raises(CustodyError, match="members differ"):
        extract_verified(archive, forged, tmp_path / "out")


def test_extract_is_read_only_and_exact(tmp_path, archive, manifest):
    root = extract_verified(archive, manifest, tmp_path / "out")
    f = root / "lab" / "engine.py"
    assert f.read_bytes() == b"x = 1\n"
    assert not f.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH)


def test_extract_into_non_empty_dir_rejected(tmp_path, archive, manifest):
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "keep").write_text("x")
    with pytest.raises(CustodyError, match="not empty"):
        extract_verified(archive, manifest, tmp_path / "out")


@pytest.mark.parametrize("bad", ["../evil.py", "/abs.py"])
def test_unsafe_member_rejected(tmp_path, bad):
    a = make_zip(tmp_path / "bad.zip", {bad: b"x"})
    with pytest.raises(CustodyError, match="unsafe"):
        build_manifest(a, name="bad", provenance="test")


def test_write_immutable_never_overwrites(tmp_path):
    p = tmp_path / "r" / "report.json"
    write_immutable(p, b"first")
    with pytest.raises(FileExistsError):
        write_immutable(p, b"second")
    assert p.read_bytes() == b"first"
    assert not p.stat().st_mode & stat.S_IWUSR
