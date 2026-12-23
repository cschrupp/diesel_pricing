"""``python -m bdpl.planning run|unseen FILE``. Exit 0 ok, 1 run check failed, 2 invalid input, 3 run already recorded."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from bdpl.planning.runner import DEFAULT_PLAN, PlanningError, bench, load_plan, run_plan, write_run
from bdpl.planning.unseen import FormError, read_form, run_unseen


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="bdpl.planning", description="S11 follow-up: planning ahead, a recession, the borders and unseen crises")
    ap.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    sub = ap.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run", help="run the full plan and record it")
    r.add_argument("--out", type=Path, default=Path("experiments/runs/planning"), help="run root (never overwritten)")
    u = sub.add_parser("unseen", help="crises from a filled-in form, saved as CSV (JSON, nothing written)")
    u.add_argument("file", type=Path)
    u.add_argument("--check", action="store_true", help="only read the form")
    args = ap.parse_args(argv)
    try:
        if args.command == "unseen":
            got = {"crises": {k: len(v) for k, v in read_form(args.file).items()}} if args.check else run_unseen(bench(load_plan(args.plan))[0], args.file)
            print(json.dumps(got, indent=2))
            return 0
        rep = run_plan(args.plan)
        run_dir = write_run(rep, args.out)
    except (PlanningError, FormError) as exc:
        custody = "already recorded" in str(exc)
        print(json.dumps({"status": "CUSTODY_ERROR" if custody else "INVALID_INPUT", "error": str(exc)}, indent=2), file=sys.stderr)
        return 3 if custody else 2
    print(json.dumps({"run_id": rep["run_id"], "run_dir": str(run_dir), "status": rep["status"], "failed_checks": [c for c in rep["checks"] if not c["passed"]]}, indent=2))
    return 0 if rep["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
