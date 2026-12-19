"""``bdpl data`` subcommands. JSON on stdout; exit 0 ok, 1 blocked/failed check, 2 bad input, 3 custody."""

from __future__ import annotations

import argparse
import json
import sys

from bdpl.data.asof import RetrospectiveDataError, as_of
from bdpl.data.catalogue import CatalogueError, load, load_catalogue, write_report
from bdpl.data.contracts import SnapshotBinding
from bdpl.data.export import ExportError, export_csv
from bdpl.data.normalize import CsvLayout, NormalizationError, normalize_csv
from bdpl.data.store import RawStore, StoreError


def _err(status: str, msg: str, code: int) -> int:
    print(json.dumps({"status": status, "error": msg}), file=sys.stderr)
    return code


def run(args: argparse.Namespace) -> int:
    try:
        return _COMMANDS[args.data_command](args)
    except (CatalogueError, StoreError) as exc:
        return _err("CUSTODY_ERROR", str(exc), 3)
    except NormalizationError as exc:
        print(json.dumps({"status": "INVALID_INPUT", "problems": exc.problems}, indent=2), file=sys.stderr)
        return 2


def _report(args: argparse.Namespace) -> int:
    loaded = load(args.catalogue, store=args.store)
    run_dir, report = write_report(loaded, args.out)
    print(json.dumps({
        "run_id": report["run_id"],
        "run_dir": str(run_dir),
        "reconciliation": {r["evaluation_id"]: r["status"] for r in report["reconciliation"]},
        "legal_completeness": {t["target_id"]: {"status": t["status"], "label": t["label"]}
                               for t in report["legal_completeness"]},
    }, indent=2))
    return 0


def _acquire(args: argparse.Namespace) -> int:
    import urllib.error

    from bdpl.data.acquire import AcquisitionError, acquire_fred

    try:
        m = acquire_fred(args.fred_id, catalogue=load_catalogue(args.catalogue), store=RawStore(args.store))
    except (AcquisitionError, urllib.error.URLError, OSError, KeyError) as exc:
        return _err("ACQUISITION_FAILED", str(exc), 1)
    print(m.model_dump_json(indent=2))
    return 0


def _ingest(args: argparse.Namespace) -> int:
    cat = load_catalogue(args.catalogue)
    sources = {s.source_id: s for s in cat.sources}
    series = {s.series_id: s for s in cat.series}
    if args.source not in sources or args.series not in series:
        return _err("INVALID_INPUT", f"unknown source {args.source} or series {args.series}", 2)
    if series[args.series].source_id != args.source:
        return _err("INVALID_INPUT", f"series {args.series} is not from source {args.source}", 2)
    data = args.file.read_bytes()
    binding = SnapshotBinding(series_id=args.series, date_column=args.date_column, value_column=args.value_column,
                              unit=args.unit, available_at=args.available_at, vintage=args.vintage)
    # Validate before recording, so an invalid file never enters the store.
    from bdpl.baseline.custody import sha256_bytes

    normalize_csv(data, series=series[args.series],
                  layout=CsvLayout(args.date_column, args.value_column, args.unit),
                  raw_sha256=sha256_bytes(data), available_at=args.available_at, vintage=args.vintage)
    m = RawStore(args.store).ingest(data, source_id=args.source, original_name=args.file.name, media_type="text/csv",
                                    retrieved_at=args.retrieved_at, retrieved_from=args.retrieved_from,
                                    access=sources[args.source].access, binding=binding)
    print(m.model_dump_json(indent=2))
    return 0


def _asof(args: argparse.Namespace) -> int:
    loaded = load(args.catalogue, store=args.store)
    if args.series not in loaded.series:
        return _err("INVALID_INPUT", f"unknown series {args.series}", 2)
    try:
        rows = as_of(loaded.observations, args.at, series=loaded.series[args.series],
                     allow_retrospective=args.allow_retrospective)
    except RetrospectiveDataError as exc:
        return _err("RETROSPECTIVE_ONLY", str(exc), 1)
    ser = loaded.series[args.series]
    print(json.dumps({
        "series_id": args.series,
        "decision_time": args.at.isoformat(),
        "label": ser.vintage_mode.value,
        "evidence_class": ser.evidence_class.value,
        "observations": [o.model_dump(mode="json") for o in rows],
    }, indent=2))
    return 0


def _export(args: argparse.Namespace) -> int:
    loaded = load(args.catalogue, store=args.store)
    wanted = set(args.series or loaded.series)
    obs = [o for o in loaded.observations if o.series_id in wanted]
    try:
        sys.stdout.write(export_csv(obs, series=loaded.series, sources=loaded.sources, redact=not args.strict))
    except ExportError as exc:
        return _err("RESTRICTED", str(exc), 1)
    return 0


_COMMANDS = {"report": _report, "acquire": _acquire, "ingest": _ingest, "asof": _asof, "export": _export}
