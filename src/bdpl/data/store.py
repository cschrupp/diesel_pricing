"""Content-addressed raw snapshot store. Blobs and manifests are written once, read-only."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from bdpl import __version__
from bdpl.baseline.custody import sha256_bytes, sha256_file, write_immutable
from bdpl.data.contracts import Access, RawManifest, SnapshotBinding


class StoreError(RuntimeError):
    """A raw blob or manifest is missing, altered or would be overwritten."""


def _write_once(path: Path, data: bytes) -> None:
    try:
        write_immutable(path, data)
    except FileExistsError as exc:
        raise StoreError(f"refusing to overwrite {path}") from exc


class RawStore:
    """``<root>/<sha[:2]>/<sha>.blob`` plus ``<sha>.manifest.json``."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def _paths(self, sha: str) -> tuple[Path, Path]:
        d = self.root / sha[:2]
        return d / f"{sha}.blob", d / f"{sha}.manifest.json"

    def ingest(
        self,
        data: bytes,
        *,
        source_id: str,
        original_name: str,
        media_type: str,
        retrieved_at: datetime,
        retrieved_from: str,
        access: Access,
        binding: SnapshotBinding | None = None,
        derived_from: str | None = None,
        note: str = "",
    ) -> RawManifest:
        """Store bytes once. Re-ingesting identical bytes returns the existing manifest."""
        sha = sha256_bytes(data)
        blob, man = self._paths(sha)
        if man.exists():
            existing = self.manifest(sha)
            if existing.source_id != source_id:
                raise StoreError(f"{sha} already recorded for source {existing.source_id}")
            return existing
        manifest = RawManifest(
            sha256=sha,
            bytes=len(data),
            source_id=source_id,
            original_name=original_name,
            media_type=media_type,
            retrieved_at=retrieved_at,
            retrieved_from=retrieved_from,
            access=access,
            ingest_code_version=__version__,
            binding=binding,
            derived_from=derived_from,
            note=note,
        )
        if not blob.exists():
            _write_once(blob, data)
        _write_once(man, manifest.model_dump_json(indent=2).encode() + b"\n")
        return manifest

    def manifest(self, sha: str) -> RawManifest:
        _, man = self._paths(sha)
        if not man.exists():
            raise StoreError(f"no raw manifest for {sha}")
        return RawManifest.model_validate_json(man.read_bytes())

    def manifests(self) -> list[RawManifest]:
        if not self.root.is_dir():
            return []
        return [RawManifest.model_validate_json(p.read_bytes()) for p in sorted(self.root.glob("*/*.manifest.json"))]

    def read(self, sha: str) -> bytes:
        """Return blob bytes after re-verifying their digest."""
        blob, _ = self._paths(sha)
        if not blob.exists():
            raise StoreError(f"raw blob missing for {sha}")
        actual = sha256_file(blob)
        if actual != sha:
            raise StoreError(f"raw blob {sha} altered: now {actual}")
        return blob.read_bytes()
