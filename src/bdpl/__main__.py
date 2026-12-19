"""BDPL command line: ``status`` (default) and ``reproduce`` (S00)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from bdpl.status import ProjectStatus

DEFAULT_ARCHIVE = Path("legacy/v0.1/Bolivia_Diesel_Lab_v0.1.zip")
DEFAULT_OUT = Path("experiments/runs")

EXIT_FAIL = 1
EXIT_CUSTODY = 3


def _reproduce(args: argparse.Namespace) -> int:
    from bdpl.baseline.custody import CustodyError
    from bdpl.baseline.reproduce import reproduce

    manifest = args.manifest or args.archive.with_name("MANIFEST.json")
    try:
        run_dir, report = reproduce(args.archive, manifest, args.out)
    except CustodyError as exc:
        print(json.dumps({"status": "CUSTODY_ERROR", "error": str(exc)}), file=sys.stderr)
        return EXIT_CUSTODY
    summary = {
        "status": report["status"],
        "run_dir": str(run_dir),
        "failed_checks": [c["id"] for c in report["checks"] if not c["passed"]],
        "max_abs_diff": {k: v["max_abs_diff"] for k, v in report["diffs"].items()},
    }
    print(json.dumps(summary, indent=2))
    return 0 if report["status"] == "PASS" else EXIT_FAIL


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bdpl", description=__doc__)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("status", help="print gate status (default)")
    rep = sub.add_parser("reproduce", help="S00: verify and re-run the frozen v0.1 prototype")
    rep.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    rep.add_argument("--manifest", type=Path, default=None, help="default: MANIFEST.json beside the archive")
    rep.add_argument("--out", type=Path, default=DEFAULT_OUT, help="run records root (never overwritten)")
    args = parser.parse_args(argv)
    if args.command == "reproduce":
        return _reproduce(args)
    print(ProjectStatus().model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
