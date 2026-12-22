"""``bdpl geo`` subcommands. JSON on stdout; exit 0 ok, 1 run check failed, 2 invalid input, 3 custody."""

from __future__ import annotations

import argparse
import json
import sys

from bdpl.geo.runner import GeoRunError, commitment, geo, load_plan, run_plan, unseen, write_run


def _case(args: argparse.Namespace) -> dict:
    from bdpl.geo.experiment import describe, run_case
    from bdpl.geo.shocks import expand

    g, _ = geo(load_plan(args.plan))
    cases = {c.case_id: c for f in g.plan.families for c in expand(f)}
    arms = [a.arm_id for a in g.risk.plan.arms]
    if args.case not in cases or args.arm not in arms:
        raise GeoRunError(f"unknown case or rule. Cases {list(cases)}; rules {arms}")
    return {"tape": describe(g, cases[args.case])} | run_case(g, cases[args.case], args.arm, True)


def run(args: argparse.Namespace) -> int:
    try:
        if args.geo_command == "case":
            print(json.dumps(_case(args), indent=2))
            return 0
        if args.geo_command == "commit":
            if not args.file.is_file():
                raise GeoRunError(f"no such file: {args.file}")
            print(json.dumps({"unseen_commitment": commitment(args.file), "note": "Keep the file. Give the author only this digest."}, indent=2))
            return 0
        if args.geo_command == "unseen":
            print(json.dumps(unseen(load_plan(args.plan), args.file), indent=2))
            return 0
        rep = run_plan(args.plan)
        run_dir = write_run(rep, args.out)
    except GeoRunError as exc:
        msg = str(exc)
        custody = "already recorded" in msg
        print(json.dumps({"status": "CUSTODY_ERROR" if custody else "INVALID_INPUT", "error": msg}, indent=2), file=sys.stderr)
        return 3 if custody else 2
    print(json.dumps({"run_id": rep["run_id"], "run_dir": str(run_dir), "status": rep["status"],
                      "failed_checks": [c for c in rep["checks"] if not c["passed"]]}, indent=2))
    return 0 if rep["status"] == "PASS" else 1
