"""``bdpl measures`` subcommands. JSON on stdout; exit 0 ok, 1 run check failed, 2 invalid input, 3 custody."""

from __future__ import annotations

import argparse
import json
import sys

from bdpl.measures.runner import MeasuresError, bridge_part, context, incidence_part, ledger_part, load_plan, plain, run_plan, tax_part, write_run


def run(args: argparse.Namespace) -> int:
    try:
        if args.measures_command != "run":
            plan = load_plan(args.plan)
            g, _ = context(plan)
            got = (bridge_part(plan) if args.measures_command == "bridge" else tax_part(plan, g) if args.measures_command == "tax"
                   else {"programmes": ledger_part(plan), "incidence": incidence_part(plan, g)})
            print(json.dumps(plain(got), indent=2))
            return 0
        rep = run_plan(args.plan)
        run_dir = write_run(rep, args.out)
    except MeasuresError as exc:
        msg = str(exc)
        custody = "already recorded" in msg
        print(json.dumps({"status": "CUSTODY_ERROR" if custody else "INVALID_INPUT", "error": msg}, indent=2), file=sys.stderr)
        return 3 if custody else 2
    print(json.dumps({"run_id": rep["run_id"], "run_dir": str(run_dir), "status": rep["status"],
                      "failed_checks": [c for c in rep["checks"] if not c["passed"]]}, indent=2))
    return 0 if rep["status"] == "PASS" else 1
