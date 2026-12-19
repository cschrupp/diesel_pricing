"""``bdpl ledger`` subcommands. JSON on stdout; exit 0 ok, 1 identity check failed, 2 invalid input, 3 custody."""

from __future__ import annotations

import argparse
import json
import sys

from bdpl.data.catalogue import CatalogueError, load
from bdpl.data.store import StoreError
from bdpl.ledger.engine import SettlementError
from bdpl.ledger.runner import LedgerError, load_tape, run_plan, run_tape, write_run
from bdpl.pricing.engine import PricingError


def _err(status: str, payload: dict, code: int) -> int:
    print(json.dumps({"status": status, **payload}, indent=2), file=sys.stderr)
    return code


def _summary(b: dict) -> dict:
    return {
        "status": b["status"], "claim": b["claim"],
        "failed_checks": [c["id"] for c in b["checks"] if not c["passed"]],
        "outstanding": {o["obligation_id"]: o["outstanding"] for o in b["outstanding"]},
        "nav_bob": {k: b["balance_sheet"][k]["nav_bob_at_mark"] for k in ("FUND", "IMPORTER", "TREASURY")},
    }


def run(args: argparse.Namespace) -> int:
    try:
        if args.ledger_command == "tape":
            # A single tape with explicit costs needs no catalogue; cost_ref needs the plan.
            rep = run_tape(load_tape(args.file))
            print(json.dumps(rep if args.full else {"tape_id": rep["tape_id"], **_summary(rep)}, indent=2))
            return 0 if rep["status"] == "PASS" else 1
        loaded = load(args.catalogue, store=args.store)
        rep = run_plan(args.plan, loaded)
        if args.dry_run:
            print(json.dumps(rep, indent=2))
            return 0 if rep["status"] == "PASS" else 1
        run_dir = write_run(rep, args.out)
    except (SettlementError, PricingError) as exc:
        return _err("UNSETTLEABLE", {"problems": exc.problems}, 2)
    except LedgerError as exc:
        msg = str(exc)
        custody = "already recorded" in msg
        return _err("CUSTODY_ERROR" if custody else "INVALID_INPUT", {"error": msg}, 3 if custody else 2)
    except (CatalogueError, StoreError) as exc:
        return _err("CUSTODY_ERROR", {"error": str(exc)}, 3)
    print(json.dumps({"run_id": rep["run_id"], "run_dir": str(run_dir), "status": rep["status"],
                      "books": {b["tape_id"]: _summary(b) for b in rep["books"]}}, indent=2))
    return 0 if rep["status"] == "PASS" else 1
