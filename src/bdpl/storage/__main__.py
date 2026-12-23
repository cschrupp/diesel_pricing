"""``python -m bdpl.storage [plan] [--out DIR]``. Exit 0 ok, 1 run check failed, 2 invalid input, 3 run already recorded.

It has its own entry point so that the shared command line, edited by S09 and S10, stays untouched.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from bdpl.storage.runner import DEFAULT_PLAN, StorageError, run_plan, write_run


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="bdpl.storage", description="Refill timing and tank storage study")
    ap.add_argument("plan", type=Path, nargs="?", default=DEFAULT_PLAN)
    ap.add_argument("--out", type=Path, default=Path("experiments/runs/storage"), help="run root (never overwritten)")
    args = ap.parse_args(argv)
    try:
        rep = run_plan(args.plan)
        run_dir = write_run(rep, args.out)
    except StorageError as exc:
        custody = "already recorded" in str(exc)
        print(json.dumps({"status": "CUSTODY_ERROR" if custody else "INVALID_INPUT", "error": str(exc)}, indent=2), file=sys.stderr)
        return 3 if custody else 2
    print(json.dumps({"run_id": rep["run_id"], "run_dir": str(run_dir), "status": rep["status"], "failed_checks": [c for c in rep["checks"] if not c["passed"]]}, indent=2))
    return 0 if rep["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
