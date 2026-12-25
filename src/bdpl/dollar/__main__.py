"""``python -m bdpl.dollar run``. Exit 0 ok, 1 run check failed, 2 invalid input, 3 run already recorded."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from bdpl.dollar.runner import DEFAULT_PLAN, DollarError, run_plan, write_run


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="bdpl.dollar", description="The stabilization fund held in dollars")
    ap.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    sub = ap.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run", help="run the full plan and record it")
    r.add_argument("--out", type=Path, default=Path("experiments/runs/dollar"), help="run root (never overwritten)")
    args = ap.parse_args(argv)
    try:
        rep = run_plan(args.plan)
        run_dir = write_run(rep, args.out)
    except DollarError as exc:
        custody = "already recorded" in str(exc)
        print(json.dumps({"status": "CUSTODY_ERROR" if custody else "INVALID_INPUT", "error": str(exc)}, indent=2), file=sys.stderr)
        return 3 if custody else 2
    print(json.dumps({"run_id": rep["run_id"], "run_dir": str(run_dir), "status": rep["status"], "failed_checks": [c for c in rep["checks"] if not c["passed"]]}, indent=2))
    return 0 if rep["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
