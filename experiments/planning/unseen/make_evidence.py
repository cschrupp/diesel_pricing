"""Run the crises written by the owner and record what happened.

    uv run python experiments/planning/unseen/make_evidence.py docs/studies/unseen-crises/evidence

``LOCKED`` is the test: ``bdpl.planning.unseen.run_unseen`` as it was locked, on ``crises.csv``. Everything else explains it and
judges nothing: ``NO_CRISIS`` is the same paths without a crisis, ``MONTHS`` shows two rules month by month, and
``NO_REPLACEMENT`` reads "cargoes lost" as the author of the crises meant it. In the locked simulator a cargo that never loads
is ordered again five days later, so a partial loss hardly bites; here nothing replaces it until the closure ends.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import os
import sys
import tempfile
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path
from typing import Any

import numpy as np

from bdpl.planning import experiment as e
from bdpl.planning import kernel, unseen
from bdpl.planning.runner import DEFAULT_PLAN, bench, identity, load_plan

HERE = Path(__file__).parent
FORM = HERE / "crises.csv"
WORKBOOK_SHA256 = "51bc2be7fbdbd031c91184466020a6cb0db76f8140a03167826d7fd7847dc1e8"  # the owner's file, as uploaded
SHOWN, SHOWN_AMOUNT, CHUNK = ("CAP_100_SAFE", "AVERAGE_6M_SAFE", "CAP_060_SAFE"), 3e9, 1000
NOTHING = {k: 0.0 for k, _, _ in unseen.NUMBERS.values()} | {"start": 1.0, "lasts": 1.0, "stays": 0.0, "fx_stays": 0.0, "type": ""}
REORDERED = "order = order * (1 - around.lost[:, m])"
NOT_REPLACED = "order = np.where(around.lost[:, m] > 0, np.minimum(order, (1 - around.lost[:, m]) * cycle * ask), order)"


def not_replaced() -> Callable[..., Any]:
    """The locked simulator with one line changed: a closed share of the supply cannot be made up while it is closed."""
    code = inspect.getsource(kernel.simulate)
    assert code.count(REORDERED) == 1
    space = dict(vars(kernel))
    exec(compile("from __future__ import annotations\n" + code.replace(REORDERED, NOT_REPLACED), "not_replaced", "exec"), space)
    return space["simulate"]


def details(b: e.Bench, a: dict[str, np.ndarray]) -> dict[str, Any]:
    """When it breaks, for how long, and how deep."""
    month, hit = np.array(b.lab.frame.month), a["first_break"] >= 0
    q = lambda x, *p: [float(np.quantile(x, i)) for i in p] if len(x) else None
    return {"first_missed_month": q(month[a["first_break"][hit].astype(int)], 0.1, 0.5, 0.9), "missed_days_p50": q(a["broken_days"][hit], 0.5), "owed_most_p50": q(a["max_arrears"][hit], 0.5),
            "owing_at_the_end": float((a["end_arrears"] > b.lab.frame.material_bob).mean()), "lowest_position_p5_p50": q(a["lowest_position"], 0.05, 0.5),
            "largest_rise_p90": q(a["largest_rise"], 0.9), "peak_price_p50": q(a["peak_price"], 0.5), "days_short": float(a["dry_days"].mean()), "days_without_dollars": float(a["usd_blocked_days"].mean())}


def months(b: e.Bench, events: list[dict[str, Any]], policy: str) -> dict[str, Any]:
    p, _, _ = e._paths(b.plan.cases[0].condition, "ORDINARY", False)
    q, outflow, around = unseen.apply(b, events, p)
    month = np.array(b.lab.frame.month)
    lost, asked, price, cost, position = (np.zeros((len(p), month.max() + 1)) for _ in range(5))
    for i in range(0, len(p), CHUNK):
        rows = np.arange(i, min(i + CHUNK, len(p)))
        here = kernel.Around(around.need[rows], around.neighbour_usd[rows], around.lost[rows], around.delay_days[rows], around.border)
        _, m, t = e.run(b, q.take(rows, None), outflow[rows], here, policy, SHOWN_AMOUNT, trace=True)
        for k in range(m["price"].shape[1]):
            on = month[: t["ask"].shape[1]] == k
            lost[rows, k], asked[rows, k] = (t["ask"][:, on] - t["sold"][:, on]).sum(axis=1), t["ask"][:, on].sum(axis=1)
        for x, y in ((price, "price"), (cost, "cost"), (position, "position")):
            x[rows, : m[y].shape[1]] = m[y]
    n = m["price"].shape[1]
    mid = lambda x, d: np.round(np.median(x[:, :n], axis=0), d).tolist()
    return {"price": mid(price, 2), "cost": mid(cost, 2), "fund_bn": mid(position / 1e9, 3), "imports_unserved": np.round((lost[:, :n].sum(axis=0) / asked[:, :n].sum(axis=0)), 4).tolist()}


def one(job: tuple[str, str]) -> tuple[str, str, Any]:
    kind, name = job
    plan = load_plan(DEFAULT_PLAN)
    b = bench(plan)[0]
    e._start(b)
    crises = {"NO CRISIS": [NOTHING]} | unseen.read_form(FORM)
    if kind == "MONTHS":
        return kind, name, {p: months(b, crises[name], p) for p in SHOWN}
    summarize, extra = e.summarize, {}

    def also(b_: e.Bench, a: dict[str, np.ndarray], amount: float) -> dict[str, Any]:
        extra[len(extra)] = details(b_, a)
        return summarize(b_, a, amount)

    e.summarize = also
    if kind == "NO_REPLACEMENT":
        e.simulate = not_replaced()
    if kind == "NO_CRISIS":
        unseen.read_form = lambda _: {name: crises[name]}
    try:
        if kind == "NO_CRISIS":
            got = unseen.run_unseen(b, FORM)
        else:
            head, *lines = FORM.read_text().splitlines()
            with tempfile.TemporaryDirectory() as d:
                own = Path(d) / "one.csv"
                own.write_text("\n".join([head, *(x for x in lines if x.startswith(name + ","))]) + "\n")
                got = unseen.run_unseen(b, own)
    finally:
        e.summarize, e.simulate = summarize, kernel.simulate
    return kind, name, [r | {"details": extra[i]} for i, r in enumerate(got["rows"])]


def rounded(x: Any) -> Any:
    if isinstance(x, dict):
        return {k: rounded(v) for k, v in x.items()}
    if isinstance(x, list):
        return [rounded(v) for v in x]
    return float(f"{x:.9g}") if isinstance(x, float) else x


def main() -> None:
    out = Path(sys.argv[1])
    names = list(unseen.read_form(FORM))
    closed = [n for n, v in unseen.read_form(FORM).items() if any(x["lost"] for x in v)]
    jobs = [("LOCKED", n) for n in names] + [("NO_CRISIS", "NO CRISIS")] + [("NO_REPLACEMENT", n) for n in closed] + [("MONTHS", n) for n in ["NO CRISIS", *names]]
    with ProcessPoolExecutor(os.cpu_count(), mp_context=get_context("spawn"), max_tasks_per_child=1) as ex:
        got = list(ex.map(one, jobs))
    plan = load_plan(DEFAULT_PLAN)
    rep: dict[str, Any] = {"locked_run_id": identity(plan, bench(plan)[1])[0], "form_sha256": hashlib.sha256(FORM.read_bytes()).hexdigest(), "workbook_sha256": WORKBOOK_SHA256,
                           "crises": unseen.read_form(FORM)}
    for kind in ("LOCKED", "NO_CRISIS", "NO_REPLACEMENT"):
        rep[kind.lower()] = [r for k, _, x in got if k == kind for r in x]
    rep["months"] = {n: x for k, n, x in got if k == "MONTHS"}
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(rounded(rep), sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
