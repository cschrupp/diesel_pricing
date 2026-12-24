"""The dollar fund study again under four readings of how many dollars the importer can buy.

    uv run python experiments/dollar/dollar_limit_check.py docs/studies/dollar-fund/evidence/dollar_limit_check.json

The recorded run assumes that the central bank rations dollars when its reserves fall. A later check against 2022 to 2025 found that reading wrong
about 2025, and that the past fits several others (study "Today's price rule beside the fund", pull request 33, whose readings are used here).
The study's code is not changed: its simulator is read, the line with the dollar limit is replaced in memory, and the copy is run on the same
paths. With the recorded reading it must give the numbers of the recorded run. Written after the results of the recorded run were known.
"""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

LINE = "limit = np.minimum(np.where(np.isnan(own), np.inf, own), np.where(level >= r.comfort_musd, np.inf, np.round(r.full_quota_usd * part)))"
NEW = """own_limit, by_reserves = np.where(np.isnan(own), np.inf, own), np.where(level >= r.comfort_musd, np.inf, np.round(r.full_quota_usd * part))
            limit = own_limit if READING["free"] else np.minimum(own_limit, np.minimum(np.maximum(by_reserves, READING["least"]), READING["most"]))"""
INF = float("inf")
READINGS = {"RECORDED": {"free": False, "least": 0.0, "most": INF}, "FITTED": {"free": False, "least": 4.5e6, "most": INF},
            "STEADY": {"free": False, "least": 4.9e6, "most": 4.9e6}, "FREE": {"free": True, "least": 0.0, "most": INF}}
MAIN = ("BOB", "USD_BCB")
MORE = ("USD_NEW", "BOB_NEW", "USD_BCB_25M", "USD_BCB_NEVER", "USD_BCB_OWN_USE", "USD_BCB_ALWAYS", "USD_NEW_OWN_USE", "USD_NEW_ALWAYS")
DETAIL = ("ORDINARY", "DOLLARS", "BOTH", "H01", "H08", "S13")
KEEP = ("unserved_share", "overdue_share", "big_rises", "filled_time", "refilled_musd_year", "waiting_loss_musd", "lowest_reserves_p50", "limited_days", "end_fund_usd_p50")


def setup():
    from bdpl.dollar import experiment, kernel, runner

    source = Path(kernel.__file__).read_text()
    assert source.count(LINE) == 1
    exec(compile(source.replace(LINE, NEW), "dollar_kernel_with_reading", "exec"), kernel.__dict__)  # noqa: S102  the lab's own source, one line changed
    experiment.simulate = kernel.simulate
    b, _ = runner.bench(runner.load_plan(runner.DEFAULT_PLAN))
    experiment._start(b)
    return experiment, kernel, b


def one(case):
    experiment, kernel, b = setup()
    p, drain, around = experiment.world(b, *case)
    detail, rows = case[1].split()[0] in DETAIL, []
    for name, reading in READINGS.items():
        kernel.READING = reading
        jobs = [(x, h) for x in b.plan.policies for h in MAIN + (MORE if detail else ())] + [("CAP_100", h) for h in MAIN if detail]
        for policy, h in jobs:
            if name == "RECORDED" and not detail:
                continue  # in the recorded run
            a, m, _ = experiment.run(b, p, drain, around, policy, b.plan.holding(h), b.plan.main_bob)
            x = experiment.summarize(b, a, m, b.plan.main_bob)
            rows.append({"reading": name, "case": case[1], "policy": policy, "holding": h, "broken_share": x["broken"]["share"], "broken_high": x["broken"]["high"], **{k: x[k] for k in KEEP}})
    return rows


def main():
    from bdpl.dollar import runner

    b, digests = runner.bench(runner.load_plan(runner.DEFAULT_PLAN))
    run_id = runner.identity(b.plan, digests)[0]
    with ProcessPoolExecutor(os.cpu_count(), mp_context=get_context("spawn"), max_tasks_per_child=4) as ex:
        rows = [r for got in ex.map(one, b.cases) for r in got]
    old = {(r["case"], r["policy"], r["holding"]): r for r in json.loads(Path(f"docs/studies/dollar-fund/evidence/{run_id}/report.json").read_text())["rows"] if r["contribution"] == b.plan.main_bob}
    seen = [abs(r[k] - old[r["case"], r["policy"], r["holding"]][k]) for r in rows if r["reading"] == "RECORDED" for k in KEEP]
    assert seen and max(seen) < 1e-6, max(seen)
    clean = [{k: round(v, 9) if isinstance(v, float) else v for k, v in r.items()} for r in rows]
    Path(sys.argv[1]).write_text(json.dumps({"run_id": run_id, "largest_gap_to_the_recorded_run": round(max(seen), 9), "readings": {k: {x: (None if y == INF else y) for x, y in v.items()} for k, v in READINGS.items()},
                                             "rows": clean}, indent=0) + "\n")


if __name__ == "__main__":
    main()
