"""The S01 evidence catalogue: registries, tracked snapshots and the report run."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bdpl import __version__
from bdpl.baseline.custody import canonical_json, sha256_bytes, sha256_file, write_immutable
from bdpl.data.contracts import (
    Acquisition,
    Ident,
    LegalInstrument,
    Observation,
    ReplayTarget,
    Series,
    Sha256,
    SnapshotBinding,
    Source,
    UtcDatetime,
)
from bdpl.data.legal import completeness
from bdpl.data.normalize import CsvLayout, normalize_csv
from bdpl.data.quality import reconcile, series_quality
from bdpl.data.store import RawStore

DEFAULT_CATALOGUE = Path("data/catalogue/catalogue.json")
DEFAULT_STORE = Path("data/raw")


class CatalogueError(RuntimeError):
    """The catalogue is inconsistent or a tracked snapshot does not match its digest."""


class TrackedSnapshot(BaseModel):
    """A snapshot committed to the repository (owner-approved fixture)."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    path: str
    sha256: Sha256
    source_id: Ident
    retrieved_at: UtcDatetime
    retrieved_from: str
    binding: SnapshotBinding
    note: str = ""


class ReconciliationSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    candidate_series: Ident
    reference_series: Ident
    evaluation_id: str


class Catalogue(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    schema_version: int = 1
    as_of: str
    note: str = ""
    sources: tuple[Source, ...]
    series: tuple[Series, ...]
    instruments: tuple[LegalInstrument, ...]
    targets: tuple[ReplayTarget, ...]
    snapshots: tuple[TrackedSnapshot, ...] = ()
    reconciliations: tuple[ReconciliationSpec, ...] = ()

    @model_validator(mode="after")
    def _integrity(self) -> Catalogue:
        problems: list[str] = []
        for name, ids in (
            ("source", [s.source_id for s in self.sources]),
            ("series", [s.series_id for s in self.series]),
            ("instrument", [i.instrument_id for i in self.instruments]),
            ("target", [t.target_id for t in self.targets]),
        ):
            dup = sorted({i for i in ids if ids.count(i) > 1})
            if dup:
                problems.append(f"duplicate {name} IDs {dup}")
        src = {s.source_id for s in self.sources}
        ser = {s.series_id: s for s in self.series}
        inst = {i.instrument_id for i in self.instruments}
        for s in self.series:
            if s.source_id not in src:
                problems.append(f"series {s.series_id} cites unknown source {s.source_id}")
        for i in self.instruments:
            for sup in i.supersedes:
                if sup not in inst:
                    problems.append(f"{i.instrument_id} supersedes unknown {sup}")
        for t in self.targets:
            for r in t.requirements:
                for x in r.needs_instruments:
                    if x not in inst:
                        problems.append(f"{t.target_id}/{r.requirement_id}: unknown instrument {x}")
                for x in r.needs_sources:
                    if x not in src:
                        problems.append(f"{t.target_id}/{r.requirement_id}: unknown source {x}")
                for x in r.needs_series:
                    if x not in ser:
                        problems.append(f"{t.target_id}/{r.requirement_id}: unknown series {x}")
        for snap in self.snapshots:
            b = snap.binding
            if b.series_id not in ser:
                problems.append(f"snapshot {snap.path}: unknown series {b.series_id}")
            elif ser[b.series_id].source_id != snap.source_id:
                problems.append(f"snapshot {snap.path}: series {b.series_id} is not from {snap.source_id}")
        for rc in self.reconciliations:
            for x in (rc.candidate_series, rc.reference_series):
                if x not in ser:
                    problems.append(f"reconciliation cites unknown series {x}")
        if problems:
            raise ValueError("; ".join(problems))
        return self


def load_catalogue(path: Path = DEFAULT_CATALOGUE) -> Catalogue:
    try:
        return Catalogue.model_validate_json(path.read_bytes())
    except FileNotFoundError as exc:
        raise CatalogueError(f"catalogue missing: {path}") from exc
    except ValueError as exc:
        raise CatalogueError(f"catalogue invalid: {exc}") from exc


class Loaded(BaseModel):
    """Catalogue plus everything read from tracked snapshots and the local raw store."""

    model_config = ConfigDict(arbitrary_types_allowed=True, frozen=True)

    catalogue: Catalogue
    sources: dict[str, Source]
    series: dict[str, Series]
    instruments: dict[str, LegalInstrument]
    observations: list[Observation]
    snapshot_records: list[dict[str, Any]]
    flags: list[str] = Field(default_factory=list)


def _observations(data: bytes, sha: str, series: Series, b: SnapshotBinding):
    layout = CsvLayout(b.date_column, b.value_column, b.unit, b.date_format)
    return normalize_csv(data, series=series, layout=layout, raw_sha256=sha, available_at=b.available_at, vintage=b.vintage)


def load(catalogue_path: Path = DEFAULT_CATALOGUE, *, repo_root: Path = Path("."), store: Path | None = None) -> Loaded:
    """Verify every snapshot digest, normalize it, and mark sources with archived bytes."""
    cat = load_catalogue(catalogue_path)
    series = {s.series_id: s for s in cat.series}
    archived: set[str] = set()
    obs: list[Observation] = []
    records: list[dict[str, Any]] = []
    flags: list[str] = []
    for snap in cat.snapshots:
        p = repo_root / snap.path
        if not p.exists():
            raise CatalogueError(f"tracked snapshot missing: {snap.path}")
        actual = sha256_file(p)
        if actual != snap.sha256:
            raise CatalogueError(f"tracked snapshot {snap.path} digest {actual} != recorded {snap.sha256}")
        res = _observations(p.read_bytes(), actual, series[snap.binding.series_id], snap.binding)
        obs += res.observations
        flags += [f"{snap.path}: {f}" for f in res.flags]
        archived.add(snap.source_id)
        records.append({"origin": "tracked", "path": snap.path, "sha256": actual, "source_id": snap.source_id,
                        "series_id": snap.binding.series_id, "vintage": snap.binding.vintage,
                        "observations": len(res.observations)})
    if store is not None:
        rs = RawStore(store)
        for m in rs.manifests():
            if m.binding is None or m.binding.series_id not in series:
                continue
            data = rs.read(m.sha256)
            res = _observations(data, m.sha256, series[m.binding.series_id], m.binding)
            obs += res.observations
            flags += [f"raw {m.sha256[:12]}: {f}" for f in res.flags]
            archived.add(m.source_id)
            records.append({"origin": "raw_store", "path": None, "sha256": m.sha256, "source_id": m.source_id,
                            "series_id": m.binding.series_id, "vintage": m.binding.vintage,
                            "observations": len(res.observations)})
    sources = {}
    for s in cat.sources:
        if s.source_id in archived and s.acquisition is not Acquisition.ARCHIVED:
            s = s.model_copy(update={"acquisition": Acquisition.ARCHIVED})
        sources[s.source_id] = s
    return Loaded(
        catalogue=cat,
        sources=sources,
        series=series,
        instruments={i.instrument_id: i for i in cat.instruments},
        observations=obs,
        snapshot_records=records,
        flags=flags,
    )


def build_report(loaded: Loaded) -> dict[str, Any]:
    cat = loaded.catalogue
    by_series: dict[str, list[Observation]] = {}
    for o in loaded.observations:
        by_series.setdefault(o.series_id, []).append(o)
    quality = [series_quality(s, by_series.get(s.series_id, [])).model_dump(mode="json") for s in cat.series]
    recs = []
    for rc in cat.reconciliations:
        ref = by_series.get(rc.reference_series)
        src = loaded.sources[loaded.series[rc.reference_series].source_id]
        reason = None if ref else f"{rc.reference_series} not acquired (source {src.source_id} {src.acquisition.value})"
        r = reconcile(by_series.get(rc.candidate_series, []), ref, blocked_reason=reason)
        recs.append({"evaluation_id": rc.evaluation_id, **r.model_dump(mode="json")})
    legal = [
        completeness(t, instruments=loaded.instruments, series=loaded.series, sources=loaded.sources).model_dump(mode="json")
        for t in cat.targets
    ]
    inventory = {
        "sources": [s.model_dump(mode="json") for s in loaded.sources.values()],
        "series": [s.model_dump(mode="json") for s in cat.series],
        "instruments": [i.model_dump(mode="json") for i in cat.instruments],
        "snapshots": loaded.snapshot_records,
    }
    return {
        "inventory": inventory,
        "quality": {"series": quality, "flags": loaded.flags},
        "reconciliation": recs,
        "legal_completeness": legal,
    }


def report_digest(loaded: Loaded) -> str:
    """Run ID: catalogue content, snapshot digests, ``bdpl.data`` source and version. Same inputs, same ID."""
    code = {p.name: sha256_file(p) for p in sorted(Path(__file__).parent.glob("*.py"))}
    payload = {
        "code": code,
        "catalogue": loaded.catalogue.model_dump(mode="json"),
        "snapshots": sorted(r["sha256"] for r in loaded.snapshot_records),
        "bdpl": __version__,
        "report_schema": 1,
    }
    return sha256_bytes(canonical_json(payload))[:16]


def summary_markdown(run_id: str, report: dict[str, Any]) -> str:
    lines = [f"# S01 data and legal evidence report `{run_id}`", ""]
    lines += ["## Series quality", "", "| Series | Class | Vintage | Obs | Missing | Gaps | Range |", "|---|---|---|---|---|---|---|"]
    for q in report["quality"]["series"]:
        rng = f"{q['first_period']} – {q['last_period']}" if q["first_period"] else "not acquired"
        lines.append(f"| {q['series_id']} | {q['evidence_class']} | {q['vintage_mode']} | {q['observations']} | "
                     f"{q['missing_values']} | {len(q['calendar_gaps'])} | {rng} |")
    lines += ["", "## Reconciliation", ""]
    for r in report["reconciliation"]:
        extra = r["blocked_reason"] or f"{r['matched']}/{r['compared']} matched, {len(r['differences'])} differences"
        lines.append(f"- {r['evaluation_id']} {r['candidate_series']} vs {r['reference_series']}: **{r['status']}** ({extra})")
    lines += ["", "## Legal and source completeness", ""]
    for t in report["legal_completeness"]:
        lines.append(f"- {t['target_id']} ({', '.join(t['evaluation_ids'])}): **{t['status']}**, results must be labelled `{t['label']}`")
        for req in t["requirements"]:
            if not req["met"]:
                lines.append(f"  - {req['requirement_id']}: " + "; ".join(req["gaps"]))
    return "\n".join(lines) + "\n"


def write_report(loaded: Loaded, out_root: Path) -> tuple[Path, dict[str, Any]]:
    """Write ``<out_root>/<run_id>/`` once: report.json, SUMMARY.md, SHA256SUMS. Never overwrites."""
    run_id = report_digest(loaded)
    run_dir = out_root / run_id
    if run_dir.exists():
        raise CatalogueError(f"report {run_id} already recorded at {run_dir}")
    report = {"run_id": run_id, "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
              "bdpl_version": __version__, **build_report(loaded)}
    files = {
        "report.json": (json.dumps(report, indent=2, sort_keys=True) + "\n").encode(),
        "SUMMARY.md": summary_markdown(run_id, report).encode(),
    }
    sums = "".join(f"{sha256_bytes(b)}  {n}\n" for n, b in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir, report
