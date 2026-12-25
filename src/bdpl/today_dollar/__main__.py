"""``python -m bdpl.today_dollar run``. Exit 0 ok, 1 a run check failed, 2 invalid input."""

import argparse
import json
import sys
from pathlib import Path

from bdpl.today_dollar.runner import DEFAULT_PLAN, TodayDollarError, run_plan, write_run


def main() -> int:
    ap = argparse.ArgumentParser(prog="bdpl.today_dollar", description=__doc__)
    ap.add_argument("command", choices=["run"])
    ap.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    ap.add_argument("--out", type=Path, default=Path("experiments/runs/today_dollar"))
    a = ap.parse_args()
    try:
        rep = run_plan(a.plan)
        where = write_run(rep, a.out)
    except TodayDollarError as exc:
        print(json.dumps({"status": "INVALID_INPUT", "error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps({"run_id": rep["run_id"], "run_dir": str(where), "status": rep["status"]}, indent=2))
    return 0 if rep["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
