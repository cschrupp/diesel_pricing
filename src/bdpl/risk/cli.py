"""``bdpl risk`` subcommands. JSON on stdout; exit 0 ok, 1 run check failed, 2 invalid input, 3 custody."""

from __future__ import annotations

import argparse
import json
import secrets
import sys

from bdpl.risk.runner import RiskRunError, candidate_digest, code_digests, context, load_plan, run_plan, stored, write_run
from bdpl.scenarios.seeds import HoldoutRelease, commitment


def _path(args: argparse.Namespace) -> dict:
    from bdpl.risk.experiment import replay

    plan = load_plan(args.plan)
    ctx, _ = context(plan)
    arms = {a.arm_id: a for a in plan.arms}
    names = {c.condition_id for c in plan.conditions}
    if args.condition not in names or args.arm not in arms or not 0 <= args.path < plan.monte_carlo.paths:
        raise RiskRunError(f"unknown condition, arm or path. Conditions {sorted(names)}; arms {list(arms)}; paths 0 to {plan.monte_carlo.paths - 1}")
    return replay(ctx, "DRILLDOWN", f"{args.condition}_{args.path}", plan.condition(args.condition), args.path, None, arms[args.arm], args.exact)


def _release(args: argparse.Namespace) -> tuple[str | None, HoldoutRelease | None]:
    if args.release is None:
        return None, None
    try:
        return sys.stdin.readline().rstrip("\n"), HoldoutRelease.model_validate_json(args.release.read_bytes())
    except (OSError, ValueError) as exc:
        raise RiskRunError(f"release: {exc}") from exc


def run(args: argparse.Namespace) -> int:
    try:
        if args.risk_command == "path":
            print(json.dumps(_path(args), indent=2))
            return 0
        if args.risk_command == "challenge":
            plan = load_plan(args.plan)
            secret = secrets.token_hex(32)
            print(json.dumps({"secret": secret, "challenge_commitment": commitment(secret), "candidate_digest": candidate_digest(plan, code_digests()),
                              "note": "Nothing is stored. The reviewer keeps the secret and gives only the commitment."}, indent=2))
            return 0
        secret, release = _release(args)
        rep = run_plan(args.plan, secret=secret, release=release)
        if args.dry_run:
            print(json.dumps(stored(rep), indent=2))
            return 0 if rep["status"] == "PASS" else 1
        run_dir = write_run(rep, args.out)
    except RiskRunError as exc:
        msg = str(exc)
        custody = "already recorded" in msg
        print(json.dumps({"status": "CUSTODY_ERROR" if custody else "INVALID_INPUT", "error": msg}, indent=2), file=sys.stderr)
        return 3 if custody else 2
    print(json.dumps({"run_id": rep["run_id"], "run_dir": str(run_dir), "status": rep["status"],
                      "failed_checks": [c for c in rep["checks"] if not c["passed"]]}, indent=2))
    return 0 if rep["status"] == "PASS" else 1
