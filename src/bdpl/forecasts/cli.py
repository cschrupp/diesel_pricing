"""``bdpl forecast`` subcommands. JSON on stdout; exit 0 ok, 1 run check failed, 2 invalid input, 3 custody."""

from __future__ import annotations

import argparse
import json
import sys

from bdpl.forecasts.runner import ForecastRunError, forward_report, load_plan, observations, run_plan, stored, write_run


def _scores(args: argparse.Namespace) -> dict:
    from bdpl.forecasts.backtest import report

    plan = load_plan(args.plan)
    obs, series, _ = observations(plan)
    rep = report(obs, series, plan.forecast)
    return {k: rep[k] for k in ("series_id", "vintage_mode", "months", "origins", "champion", "retention", "scores")}


def run(args: argparse.Namespace) -> int:
    try:
        if args.forecast_command == "scores":
            print(json.dumps(_scores(args), indent=2))
            return 0
        if args.forecast_command == "curve":
            print(json.dumps(forward_report(load_plan(args.plan), args.plan.parent), indent=2))
            return 0
        rep = run_plan(args.plan)
        if args.dry_run:
            print(json.dumps(stored(rep), indent=2))
            return 0 if rep["status"] == "PASS" else 1
        run_dir = write_run(rep, args.out)
    except ForecastRunError as exc:
        msg = str(exc)
        custody = "already recorded" in msg
        print(json.dumps({"status": "CUSTODY_ERROR" if custody else "INVALID_INPUT", "error": msg}, indent=2), file=sys.stderr)
        return 3 if custody else 2
    print(json.dumps({"run_id": rep["run_id"], "run_dir": str(run_dir), "status": rep["status"],
                      "champion": rep["backtest"]["champion"], "verdicts": rep["ablation"]["verdicts"]}, indent=2))
    return 0 if rep["status"] == "PASS" else 1
