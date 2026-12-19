"""Raw snapshot store: content-addressed, write-once, tamper-evident."""

import stat

import pytest

from bdpl.data.contracts import Access
from bdpl.data.store import RawStore, StoreError
from s01_helpers import t


def ingest(store, data=b"date,v\n2026-01-01,1\n", source_id="SYN_SRC"):
    return store.ingest(data, source_id=source_id, original_name="x.csv", media_type="text/csv",
                        retrieved_at=t(3), retrieved_from="synthetic://x", access=Access.PUBLIC_REDISTRIBUTABLE)


def test_ingest_records_digest_and_is_read_only(tmp_path):
    store = RawStore(tmp_path)
    m = ingest(store)
    blob = tmp_path / m.sha256[:2] / f"{m.sha256}.blob"
    assert blob.read_bytes() == b"date,v\n2026-01-01,1\n"
    assert not blob.stat().st_mode & stat.S_IWUSR
    assert store.manifest(m.sha256) == m and store.manifests() == [m]


def test_same_bytes_idempotent_other_source_refused(tmp_path):
    store = RawStore(tmp_path)
    assert ingest(store) == ingest(store)
    with pytest.raises(StoreError, match="already recorded"):
        ingest(store, source_id="OTHER_SRC")


def test_tampered_blob_detected(tmp_path):
    store = RawStore(tmp_path)
    m = ingest(store)
    blob = tmp_path / m.sha256[:2] / f"{m.sha256}.blob"
    blob.chmod(0o644)
    blob.write_bytes(b"date,v\n2026-01-01,2\n")
    with pytest.raises(StoreError, match="altered"):
        store.read(m.sha256)


def test_missing_records_reported(tmp_path):
    with pytest.raises(StoreError):
        RawStore(tmp_path).manifest("a" * 64)
    with pytest.raises(StoreError):
        RawStore(tmp_path).read("a" * 64)
    assert RawStore(tmp_path / "absent").manifests() == []
