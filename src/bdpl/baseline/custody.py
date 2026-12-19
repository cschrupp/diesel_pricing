"""Archive custody: digest manifests, verified extraction and immutable records."""

from __future__ import annotations

import hashlib
import json
import os
import stat
import zipfile
from pathlib import Path, PurePosixPath
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Sha256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
_CHUNK = 1 << 20


class CustodyError(RuntimeError):
    """Raised when an archive, manifest or record fails a custody check."""


class MemberDigest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    path: str
    sha256: Sha256
    bytes: int = Field(ge=0)


class ArchiveManifest(BaseModel):
    """Expected identity of a frozen archive and every member it contains."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    schema_version: int = 1
    name: str
    archive: str
    sha256: Sha256
    bytes: int = Field(gt=0)
    members: tuple[MemberDigest, ...] = Field(min_length=1)
    provenance: str


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(_CHUNK):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json(obj: object) -> bytes:
    """Deterministic JSON encoding used for every digest in S00."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def _safe_member(name: str) -> PurePosixPath:
    p = PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or not p.parts or "\\" in name:
        raise CustodyError(f"unsafe archive member path: {name!r}")
    return p


def build_manifest(archive: Path, *, name: str, provenance: str) -> ArchiveManifest:
    """Describe an archive as it is now. Use once, when custody is first taken."""
    members = []
    with zipfile.ZipFile(archive) as zf:
        for info in sorted(zf.infolist(), key=lambda i: i.filename):
            if info.is_dir():
                continue
            _safe_member(info.filename)
            data = zf.read(info)
            members.append(MemberDigest(path=info.filename, sha256=sha256_bytes(data), bytes=len(data)))
    return ArchiveManifest(
        name=name,
        archive=archive.name,
        sha256=sha256_file(archive),
        bytes=archive.stat().st_size,
        members=tuple(members),
        provenance=provenance,
    )


def load_manifest(path: Path) -> ArchiveManifest:
    """Load a manifest; a missing or malformed manifest is a custody failure."""
    if not path.is_file():
        raise CustodyError(f"manifest missing: {path}")
    try:
        return ArchiveManifest.model_validate_json(path.read_bytes())
    except ValueError as exc:
        raise CustodyError(f"manifest invalid: {path}: {exc}") from exc


def verify_archive(archive: Path, manifest: ArchiveManifest) -> None:
    if not archive.is_file():
        raise CustodyError(f"archive missing: {archive}")
    actual = sha256_file(archive)
    if actual != manifest.sha256:
        raise CustodyError(f"archive digest mismatch: expected {manifest.sha256}, got {actual}")
    if archive.stat().st_size != manifest.bytes:
        raise CustodyError("archive size mismatch")


def extract_verified(archive: Path, manifest: ArchiveManifest, dest: Path) -> Path:
    """Verify the archive and every member, then extract read-only into an empty dest."""
    verify_archive(archive, manifest)
    if dest.exists() and any(dest.iterdir()):
        raise CustodyError(f"extraction target not empty: {dest}")
    dest.mkdir(parents=True, exist_ok=True)
    expected = {m.path: m for m in manifest.members}
    with zipfile.ZipFile(archive) as zf:
        infos = [i for i in zf.infolist() if not i.is_dir()]
        names = [i.filename for i in infos]
        if len(names) != len(set(names)) or set(names) != set(expected):
            raise CustodyError("archive members differ from manifest")
        for info in infos:
            rel = _safe_member(info.filename)
            data = zf.read(info)
            m = expected[info.filename]
            if len(data) != m.bytes or sha256_bytes(data) != m.sha256:
                raise CustodyError(f"member digest mismatch: {info.filename}")
            target = dest.joinpath(*rel.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            target.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    return dest


def write_immutable(path: Path, data: bytes) -> None:
    """Create a new file exclusively and make it read-only. Never overwrites."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    path.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
