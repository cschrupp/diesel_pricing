"""``bdpl hedge`` subcommands. JSON on stdout; exit 0 ok, 1 run check failed, 2 invalid input, 3 custody."""

from __future__ import annotations

import argparse
import json
import sys

from bdpl.hedge.runner import HedgeRunError, lab, load_plan, load_tape, run_plan, tape_report, write_run


def _path(args: argparse.Namespace) -> dict:
    from bdpl.hedge.experiment import random_path, stress_tape

    x, _ = lab(load_plan(args.plan))
    arms, progs = {a.arm_id: a for a in x.arms}, {p.programme_id: p for p in x.plan.programmes}
    tapes = {t.tape_id: t for t in (*x.risk.plan.stress, *x.plan.extra_stress)}
    known = args.name in tapes or (args.name.isdigit() and int(args.name) < x.plan.paths)
    if not known or args.arm not in arms or args.programme not in progs:
        raise HedgeRunError(f"unknown path, rule or programme. Tapes {list(tapes)} or a path number; rules {list(arms)}; programmes {list(progs)}")
    if args.name in tapes:
        return stress_tape(x, tapes[args.name], arms[args.arm], progs[args.programme])
    return random_path(x, int(args.name), arms[args.arm], progs[args.programme])


def run(args: argparse.Namespace) -> int:
    try:
        if args.hedge_command == "tape":
            print(json.dumps(tape_report(load_tape(args.file), full=args.full), indent=2))
            return 0
        if args.hedge_command == "path":
            print(json.dumps(_path(args), indent=2))
            return 0
        rep = run_plan(args.plan)
        run_dir = write_run(rep, args.out)
    except HedgeRunError as exc:
        msg = str(exc)
        custody = "already recorded" in msg
        print(json.dumps({"status": "CUSTODY_ERROR" if custody else "INVALID_INPUT", "error": msg}, indent=2), file=sys.stderr)
        return 3 if custody else 2
    print(json.dumps({"run_id": rep["run_id"], "run_dir": str(run_dir), "status": rep["status"], "failed_checks": [c for c in rep["checks"] if not c["passed"]]}, indent=2))
    return 0 if rep["status"] == "PASS" else 1
