"""``bdpl supply`` subcommands. JSON on stdout; exit 0 ok, 1 identity check failed, 2 invalid input, 3 custody."""

from __future__ import annotations

import argparse
import json
import sys

from bdpl.ledger.supply.runner import SupplyRunError, load_tape, run_plan, run_tape, write_run


def _summary(b: dict) -> dict:
    s = b["summary"]
    return {
        "status": b["status"], "claim": b["claim"],
        "failed_checks": [c["id"] for c in b["checks"] if not c["passed"]],
        "unserved_l": s["service"]["unserved_l"], "service_ratio": s["service"]["service_ratio"],
        "stockout_days": s["service"]["stockout_days"], "max_usd_gap": s["fx"]["max_usd_gap"],
        "days_usd_gap_with_bob_to_cover": s["fx"]["days_usd_gap_with_bob_to_cover"],
    }


def run(args: argparse.Namespace) -> int:
    try:
        if args.supply_command == "tape":
            rep = run_tape(load_tape(args.file))
            print(json.dumps(rep if args.full else {"tape_id": rep["tape_id"], **_summary(rep)}, indent=2))
            return 0 if rep["status"] == "PASS" else 1
        rep = run_plan(args.plan)
        if args.dry_run:
            print(json.dumps(rep, indent=2))
            return 0 if rep["status"] == "PASS" else 1
        run_dir = write_run(rep, args.out)
    except SupplyRunError as exc:
        msg = str(exc)
        custody = "already recorded" in msg
        print(json.dumps({"status": "CUSTODY_ERROR" if custody else "INVALID_INPUT", "error": msg}, indent=2),
              file=sys.stderr)
        return 3 if custody else 2
    print(json.dumps({"run_id": rep["run_id"], "run_dir": str(run_dir), "status": rep["status"],
                      "books": {b["tape_id"]: _summary(b) for b in rep["books"]}}, indent=2))
    return 0 if rep["status"] == "PASS" else 1
