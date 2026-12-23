"""Every rule and amount in every case, and how far ahead somebody could have planned the price.

A producer stands at the end of a month, sees the pump price, the published cost and the size of the fund, and writes down a
price for 3, 6 or 12 months later. Two ways to do it:

* ``today``: the price stays where it is;
* ``informed``: a straight-line fit of the change on the gap between cost and price and on what the fund lacks. It is fitted
  on ordinary TUNING paths, one fit per rule and amount, and never on the paths it is judged on.

The error is actual / planned - 1. Shares are conditional on the models, never probabilities for Bolivia.
"""

from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from multiprocessing import get_context
from typing import Any

import numpy as np

from bdpl.frontier.contracts import FrontierPlan, World
from bdpl.frontier.kernel import Fund
from bdpl.frontier.worlds import Lab, world_paths
from bdpl.planning.contracts import Case, PlanningPlan
from bdpl.planning.kernel import Around, simulate
from bdpl.risk import metrics
from bdpl.scenarios.sampler import Paths

LAST_ORIGIN = 24  # the latest month a forecast is written, so that 12 months ahead still fits in 36


@dataclass(frozen=True)
class Bench:
    plan: PlanningPlan
    lab: Lab  # the S11 inputs under this plan's seeds
    tuning: Lab

    @property
    def base(self) -> FrontierPlan:
        return self.lab.plan


_bench: Bench | None = None


def _start(b: Bench) -> None:
    global _bench
    _bench = b


def contraction(case: Case, onset: np.ndarray, months: int) -> np.ndarray:
    c, out = case.contraction, np.ones((len(onset), months))
    if c is None:
        return out
    since = np.arange(months)[None, :] - onset[:, None]
    left = np.clip(1 - (since - c.months + 1) / (c.recovery_months + 1), 0, 1)  # 1 during it, then down in equal steps
    return np.where(since >= 0, 1 - c.drop * left, 1.0)


def surroundings(case: Case, p: Paths, turn: np.ndarray) -> Around:
    a = Around.usual(p.diesel.shape)
    b = case.border
    neighbour = a.neighbour_usd if b is None else b.neighbour_usd_per_l + b.follows * (p.diesel - p.diesel[:, :1])
    return Around(contraction(case, turn, p.diesel.shape[1]), np.maximum(neighbour, 0.1), a.lost, a.delay_days, b)


@lru_cache(maxsize=3)
def _paths(condition: str, overlay: str, tuning: bool) -> tuple[Paths, np.ndarray, np.ndarray]:
    lab = _bench.tuning if tuning else _bench.lab
    p, drain, _ = world_paths(lab, World(world_id="CASE", title="-", condition=condition, overlay=overlay, role="CRISIS"), 0)
    onsets = np.array(lab.plan.onset_months)  # a contraction starts with the crisis of its path, or when one would have
    return p, drain, onsets[np.arange(len(p)) % len(onsets)]


def run(b: Bench, p: Paths, drain: np.ndarray, around: Around, policy_id: str, amount: float, *, trace: bool = False):
    fund = Fund(amount, max(amount, b.base.base_target_bob))
    return simulate(p, b.lab.frame, b.plan.policy(policy_id), fund, b.plan.setting, b.lab.dollars(drain), around, b.base.months, big_rise=b.base.big_rise_bob, trace=trace)


# --------------------------------------------------------------------------- planning ahead


def _windows(x: np.ndarray, h: int) -> np.ndarray:
    """Mean of the h months after each month of origin."""
    c = np.cumsum(np.hstack([np.zeros((len(x), 1)), x]), axis=1)
    o = np.arange(LAST_ORIGIN + 1)
    return (c[:, o + 1 + h] - c[:, o + 1]) / h


def signals(m: dict[str, np.ndarray], target_bob: float) -> np.ndarray:
    """(paths x origins, 5): what anybody can read on the day the plan is written."""
    o = slice(0, LAST_ORIGIN + 1)
    price, gap = m["price"][:, o], m["cost"][:, o] / m["price"][:, o] - 1
    lacks = np.clip(1 - m["position"][:, o] / target_bob, 0, 1.5)
    return np.stack([np.ones_like(price), gap, np.maximum(gap, 0), lacks, np.maximum(gap, 0) * lacks], axis=-1).reshape(-1, 5)


def outcomes(m: dict[str, np.ndarray], fx: np.ndarray, h: int) -> dict[str, np.ndarray]:
    """Later price over today's: on the day, on average until then, and on the day in dollars."""
    o = np.arange(LAST_ORIGIN + 1)
    now = m["price"][:, o]
    return {"on_the_day": (m["price"][:, o + h] / now).ravel(), "average": (_windows(m["average"], h) / now).ravel(),
            "in_dollars": (m["price"][:, o + h] / fx[:, o + h] / (now / fx[:, o])).ravel()}


def fit(b: Bench, policy_id: str, amount: float) -> dict[tuple[int, str], np.ndarray]:
    p, drain, _ = _paths(b.plan.cases[0].condition, "ORDINARY", True)
    _, m, _ = run(b, p, drain, Around.usual(p.diesel.shape), policy_id, amount)
    x = signals(m, max(amount, b.base.base_target_bob))
    return {(h, k): np.linalg.lstsq(x, y, rcond=None)[0] for h in b.plan.horizons for k, y in outcomes(m, p.fx, h).items()}


def errors(e: np.ndarray) -> dict[str, float]:
    lo, mid, hi = (float(np.quantile(e, q)) for q in (0.1, 0.5, 0.9))
    return {"p10": lo, "p50": mid, "p90": hi, "range_80": hi - lo, "typical": float(np.median(np.abs(e))), "over_10": float((e > 0.1).mean()), "over_25": float((e > 0.25).mean())}


def planning(b: Bench, m: dict[str, np.ndarray], fx: np.ndarray, coef: dict[tuple[int, str], np.ndarray], amount: float) -> list[dict[str, Any]]:
    x, out = signals(m, max(amount, b.base.base_target_bob)), []
    for h in b.plan.horizons:
        for k, y in outcomes(m, fx, h).items():
            out.append({"months_ahead": h, "what": k, "today": errors(y - 1), "informed": errors(y / np.maximum(x @ coef[h, k], 0.2) - 1)})
    return out


# --------------------------------------------------------------------------- jobs


def summarize(b: Bench, a: dict[str, np.ndarray], amount: float) -> dict[str, Any]:
    years = b.base.months / 12
    served = a["requested_l"] - a["unserved_l"]
    return {"broken": metrics.share(a["first_break"] >= 0, b.base.confidence), "unserved_share": float((a["unserved_l"] / a["requested_l"]).mean()),
            "leaked_share": float((a["leaked_l"] / served).mean()), "leaked_ml": float(a["leaked_l"].mean() / 1e6), "big_rises": float(a["big_rises"].mean() / years),
            "largest_rise_p50": float(np.median(a["largest_rise"])), "average_price": float((a["paid_bob"] / served).mean()), "usd_bought_musd": float(a["usd_bought"].mean() / 1e6),
            "end_position_p50": float(np.median(a["end_position"])), "end_position_p5": float(np.quantile(a["end_position"], 0.05)),
            "end_below_contribution": float((a["end_position"] < amount).mean()), "valve_never": float((a["valve"] + a["midmonth"] == 0).mean())}


def _job(policy_id: str, amount: float) -> list[dict[str, Any]]:
    b, rows = _bench, []
    coef = fit(b, policy_id, amount)
    for case in b.plan.cases:
        p, drain, turn = _paths(case.condition, case.overlay, False)
        a, m, _ = run(b, p, drain, surroundings(case, p, turn), policy_id, amount)
        rows.append({"case": case.case_id, "policy": policy_id, "contribution": amount, **summarize(b, a, amount), "planning": planning(b, m, p.fx, coef, amount)})
    return rows


def _job_star(x: tuple[str, float]) -> list[dict[str, Any]]:
    return _job(*x)


def judge(plan: PlanningPlan, r: dict[str, Any], best_unserved: float) -> dict[str, Any]:
    """Must-pass limits, as in S11: the fund pays, and shortages stay close to those of the best rule and amount in the same case."""
    pays, supplies = r["broken"]["high"] < plan.limits.broken_share_max, r["unserved_share"] - best_unserved <= plan.limits.extra_unserved_max
    return r | {"pays": pays, "supplies": supplies, "feasible": pays and supplies}


def main_range(plan: PlanningPlan, row: dict[str, Any]) -> float:
    return next(x["informed"]["range_80"] for x in row["planning"] if x["months_ahead"] == plan.main_horizon and x["what"] == "average")


def choose(plan: PlanningPlan, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Per amount: the rules that pass every case, and who is left when the criteria apply one after the other (ordinary years)."""
    value = {"SHORTAGES": (lambda r: r["unserved_share"], plan.rank.unserved_share), "PLANNING": (lambda r: main_range(plan, r), plan.rank.range_80),
             "PRICE": (lambda r: r["average_price"], plan.rank.average_price), "JUMPS": (lambda r: r["big_rises"], plan.rank.big_rises)}
    out = []
    for amount in plan.contributions_bob:
        by = {p.policy_id: [r for r in rows if r["contribution"] == amount and r["policy"] == p.policy_id] for p in plan.policies}
        ok = {k: v[0] for k, v in by.items() if all(r["feasible"] for r in v)}
        left_by_order = {}
        for name, criteria in plan.orders.items():
            left = dict(ok)
            for c in criteria:
                f, eps = value[c]
                best = min(map(f, left.values()), default=0)
                left = {k: r for k, r in left.items() if f(r) <= best + eps}
            left_by_order[name] = sorted(left)
        out.append({"contribution": amount, "pass_every_case": sorted(ok), "left": left_by_order,
                    "fails": {k: {"pay": [r["case"] for r in v if not r["pays"]], "supply": [r["case"] for r in v if not r["supplies"]]} for k, v in by.items() if k not in ok}})
    return out


def run_all(b: Bench, workers: int | None = None) -> dict[str, Any]:
    jobs = [(p.policy_id, c) for c in reversed(b.plan.contributions_bob) for p in b.plan.policies]
    workers = workers or min(os.cpu_count() or 1, len(jobs))
    if workers == 1:
        _start(b)
        got = [_job_star(j) for j in jobs]
    else:
        with ProcessPoolExecutor(workers, mp_context=get_context("spawn"), initializer=_start, initargs=(b,)) as ex:
            got = list(ex.map(_job_star, jobs))
    order = {p.policy_id: i for i, p in enumerate(b.plan.policies)}
    cases = {c.case_id: i for i, c in enumerate(b.plan.cases)}
    rows = sorted((r for g in got for r in g), key=lambda r: (cases[r["case"]], r["contribution"], order[r["policy"]]))
    best = {c: min(r["unserved_share"] for r in rows if r["case"] == c) for c in cases}
    rows = [judge(b.plan, r, best[r["case"]]) for r in rows]
    return {"rows": rows, "choice": choose(b.plan, rows)}


__all__ = ["Bench", "choose", "contraction", "errors", "fit", "judge", "outcomes", "planning", "run", "run_all", "signals", "surroundings"]
