"""The dollar fund of pull request 32 under this study's four readings of the dollar limit.

    git worktree add --detach FOLDER cb826fb
    cd FOLDER && uv run python REPO/experiments/today/dollar_fund_links.py REPO/experiments/today/today.json OUT.json

Nothing of that study is changed: its simulator is read, one line (the dollar limit) is replaced in memory, and the copy is run.
With the limit of S11 the numbers are those of its recorded run.
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

LINE = "limit = np.minimum(np.where(np.isnan(own), np.inf, own), np.where(level >= r.comfort_musd, np.inf, np.round(r.full_quota_usd * part)))"
CASES = (("STUDY", "ORDINARY"), ("STUDY", "DOLLARS"), ("STUDY", "BOTH"), ("OWNER", "H08 Sri Lanka FX crisis"), ("OWNER", "S13"), ("OWNER", "H01 1973 oil embargo"))
HOLDINGS = ("BOB", "USD_BCB", "USD_NEW", "BOB_NEW")
POLICIES = ("CAP_100_SAFE", "AVERAGE_6M_SAFE")


def setup():
    from bdpl.dollar import experiment, kernel, runner

    source = Path(kernel.__file__).read_text()
    assert source.count(LINE) == 1
    source = source.replace(LINE, f"{LINE}\n            limit = np.where(np.isnan(own), np.inf, own) if LINK['free'] else np.minimum(np.where(np.isnan(own), np.inf, own), "
                                  "np.minimum(np.maximum(np.where(level >= r.comfort_musd, np.inf, np.round(r.full_quota_usd * part)), LINK['least']), LINK['most']))")
    exec(compile(source, "dollar_kernel_with_link", "exec"), kernel.__dict__)  # noqa: S102  the lab's own source, one line changed
    experiment.simulate = kernel.simulate
    plan = runner.load_plan(runner.DEFAULT_PLAN)
    b = runner.bench(plan)
    b = b[0] if isinstance(b, tuple) else b
    experiment._start(b)
    return experiment, kernel, b


def job(args):
    links, wanted = args
    experiment, kernel, b = setup()
    names = [x for x in b.cases if x[0] == wanted[0] and (x[1] == wanted[1] or wanted[0] == "OWNER" and x[1].startswith(wanted[1]))]
    assert len(names) == 1, (wanted, [c for _, c in b.cases])
    p, drain, around = experiment.world(b, *names[0])
    rows = []
    for link in links:
        kernel.LINK = {"free": not link.get("binds", True), "least": link.get("least_usd", 0.0), "most": link.get("most_usd", float("inf"))}
        for policy in POLICIES:
            for h in HOLDINGS:
                a, m, _ = experiment.run(b, p, drain, around, policy, b.plan.holding(h), b.plan.main_bob)
                x = experiment.summarize(b, a, m, b.plan.main_bob)
                rows.append({"case": names[0][1], "link": link["link_id"], "policy": policy, "holding": h, "broken": x["broken"], "unserved_share": x["unserved_share"], "overdue_share": x["overdue_share"],
                             "big_rises": x.get("big_rises")})
    return rows


if __name__ == "__main__":
    links = json.loads(Path(sys.argv[1]).read_text())["links"]
    with ProcessPoolExecutor(3, mp_context=get_context("spawn")) as ex:
        rows = [r for got in ex.map(job, [(links, c) for c in CASES]) for r in got]
    Path(sys.argv[2]).write_text(json.dumps(rows, indent=1) + "\n")
