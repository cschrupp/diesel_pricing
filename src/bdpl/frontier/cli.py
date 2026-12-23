"""``bdpl frontier`` subcommands. JSON on stdout; exit 0 ok, 1 run check failed, 2 invalid input, 3 custody."""

from __future__ import annotations

import argparse
import json
import secrets
import sys

from bdpl.frontier.experiment import story
from bdpl.frontier.runner import FrontierRunError, candidate_digest, code_digests, lab, load_plan, run_plan, write_run
from bdpl.scenarios.seeds import HoldoutRelease, commitment


def _release(args: argparse.Namespace) -> tuple[str | None, HoldoutRelease | None]:
    if args.release is None:
        return None, None
    try:
        return sys.stdin.readline().rstrip("\n"), HoldoutRelease.model_validate_json(args.release.read_bytes())
    except (OSError, ValueError) as exc:
        raise FrontierRunError(f"release: {exc}") from exc


def run(args: argparse.Namespace) -> int:
    try:
        if args.frontier_command == "challenge":
            secret = secrets.token_hex(32)
            print(json.dumps({"secret": secret, "challenge_commitment": commitment(secret), "candidate_digest": candidate_digest(load_plan(args.plan), code_digests()),
                              "note": "Nothing is stored. The reviewer keeps the secret and gives only the commitment."}, indent=2))
            return 0
        if args.frontier_command == "story":
            plan = load_plan(args.plan)
            if args.policy not in {p.policy_id for p in plan.policies}:
                raise FrontierRunError(f"unknown rule {args.policy}. Rules: {[p.policy_id for p in plan.policies]}")
            plan = plan.model_copy(update={"story_bob": args.contribution * 1e9} if args.contribution is not None else {})
            print(json.dumps(story(lab(plan)[0], args.policy), indent=2))
            return 0
        secret, release = _release(args)
        rep = run_plan(args.plan, secret=secret, release=release)
        run_dir = write_run(rep, args.out)
    except FrontierRunError as exc:
        msg = str(exc)
        custody = "already recorded" in msg
        print(json.dumps({"status": "CUSTODY_ERROR" if custody else "INVALID_INPUT", "error": msg}, indent=2), file=sys.stderr)
        return 3 if custody else 2
    print(json.dumps({"run_id": rep["run_id"], "run_dir": str(run_dir), "status": rep["status"], "failed_checks": [c for c in rep["checks"] if not c["passed"]]}, indent=2))
    return 0 if rep["status"] == "PASS" else 1
