"""``bdpl control`` subcommands. JSON on stdout; exit 0 ok, 1 identity check failed, 2 invalid input, 3 custody."""

from __future__ import annotations

import argparse
import json
import sys

from bdpl.policies.stabilize.runner import (
    DEFAULT_PLAN,
    ControlRunError,
    load_control,
    run_control,
    run_plan,
    stored,
    write_run,
)


def _summary(b: dict) -> dict:
    return {"status": b["status"],
            "arms": {a["arm_id"]: {"failed_checks": [c["id"] for c in a["checks"] if not c["passed"]], **a["summary"]}
                     for a in b["arms"]}}


def run(args: argparse.Namespace) -> int:
    try:
        if args.control_command == "tape":
            rep = run_control(load_control(args.file), DEFAULT_PLAN.parent)
            print(json.dumps(rep if args.full else {"tape_id": rep["tape_id"], **_summary(rep)}, indent=2))
            return 0 if rep["status"] == "PASS" else 1
        rep = run_plan(args.plan)
        if args.dry_run:
            print(json.dumps(stored(rep), indent=2))
            return 0 if rep["status"] == "PASS" else 1
        run_dir = write_run(rep, args.out)
    except ControlRunError as exc:
        msg = str(exc)
        custody = "already recorded" in msg
        print(json.dumps({"status": "CUSTODY_ERROR" if custody else "INVALID_INPUT", "error": msg}, indent=2),
              file=sys.stderr)
        return 3 if custody else 2
    print(json.dumps({"run_id": rep["run_id"], "run_dir": str(run_dir), "status": rep["status"],
                      "tapes": {b["tape_id"]: b["status"] for b in rep["books"]}}, indent=2))
    return 0 if rep["status"] == "PASS" else 1
