"""Every way of holding the fund, in every case, on the same paths. Shares are conditional on the models, never probabilities for Bolivia."""

from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from multiprocessing import get_context
from pathlib import Path
from typing import Any

import numpy as np

from bdpl.dollar.contracts import DollarPlan, Holding, Surrounding
from bdpl.dollar.kernel import simulate
from bdpl.frontier.kernel import Dollars, Fund
from bdpl.frontier.worlds import flat
from bdpl.planning import experiment as pe
from bdpl.planning import unseen
from bdpl.planning.kernel import Around
from bdpl.scenarios.sampler import Paths

NOTHING = {k: 0.0 for k, _, _ in unseen.NUMBERS.values()} | {"start": 1.0, "lasts": 1.0, "stays": 0.0, "fx_stays": 0.0, "type": ""}


@dataclass(frozen=True)
class Bench:
    plan: DollarPlan
    old: pe.Bench  # rules, cases and inputs of the S11 follow-up, on this plan's paths
    crises: dict[str, list[dict[str, Any]]]

    @property
    def cases(self) -> list[tuple[str, str]]:
        """(kind, id) in the order of the report."""
        return ([("STUDY", c.case_id) for c in self.old.plan.cases] + [("OWNER", k) for k in self.crises] + [("LONG", c.case_id) for c in self.plan.long_shortages])


_bench: Bench | None = None


def _start(b: Bench) -> None:
    global _bench
    _bench = b
    pe._start(b.old)
    pe._paths.cache_clear()


def world(b: Bench, kind: str, case_id: str) -> tuple[Paths, np.ndarray, Around]:
    if kind == "STUDY":
        case = next(c for c in b.old.plan.cases if c.case_id == case_id)
        p, drain, turn = pe._paths(case.condition, case.overlay, False)
        return p, drain, pe.surroundings(case, p, turn)
    p, _, _ = pe._paths(b.old.plan.cases[0].condition, "ORDINARY", False)
    if kind == "OWNER":
        return unseen.apply(b.old, b.crises[case_id], p)
    c = next(x for x in b.plan.long_shortages if x.case_id == case_id)
    q, drain, _ = unseen.apply(b.old, [NOTHING | {"start": c.start, "lasts": c.months, "outflow": c.outflow_musd, "fx": 100 * c.fx_rise, "fx_stays": 1.0}], p)
    return q, drain, Around.usual(p.diesel.shape)


def run(b: Bench, p: Paths, drain: np.ndarray, around: Around, policy_id: str, h: Holding, amount: float, *, other: Surrounding | None = None, trace: bool = False):
    base, setting, d = b.old.base, b.old.plan.setting, b.old.lab.dollars(drain)
    if other:
        rule = d.rule.model_copy(update={k: v for k, v in (("comfort_musd", other.comfort_musd), ("floor_musd", other.floor_musd)) if v is not None})
        d = Dollars(rule, d.opening_musd if other.opening_musd is None else other.opening_musd, drain, d.base_landed)
        if other.credit_used is not None:
            setting = setting.model_copy(update={"credit_used": other.credit_used})
    fund = Fund(amount, max(amount, base.base_target_bob))
    return simulate(p, b.old.lab.frame, b.old.plan.policy(policy_id), fund, setting, d, around, h, base.months, big_rise=base.big_rise_bob, trace=trace)


def summarize(b: Bench, a: dict[str, np.ndarray], m: dict[str, np.ndarray], amount: float) -> dict[str, Any]:
    out = pe.summarize(b.old, a, amount)
    out.pop("end_below_contribution")  # in bolivianos; says little about a fund in dollars
    years, month, hit = b.old.base.months / 12, np.array(b.old.lab.frame.month), a["first_break"] >= 0
    mid = lambda x: float(np.median(x)) if len(x) else None
    held = m["fund_usd"][:, -1] / 1e6
    return out | {
        "first_break_month_p50": mid(month[a["first_break"][hit].astype(int)]), "broken_days_p50": mid(a["broken_days"][hit]), "owed_most_p50": mid(a["max_arrears"][hit]),
        "owing_at_the_end": float((a["end_arrears"] > b.old.lab.frame.material_bob).mean()),
        "unserved_p90": float(np.quantile(a["unserved_l"] / a["requested_l"], 0.9)), "days_short": float(a["dry_days"].mean()), "overdue_share": float((a["overdue_days"] > 0).mean()),
        "overdue_days": float(a["overdue_days"].mean()), "peak_price_p50": mid(a["peak_price"]), "largest_rise_p90": float(np.quantile(a["largest_rise"], 0.9)),
        "end_position_usd_p50": mid(a["end_position_usd"] / 1e6), "end_fund_usd_p50": mid(held), "end_fund_usd_p10": float(np.quantile(held, 0.1)),
        "lent_musd": float(a["lent_usd"].mean() / 1e6), "paid_in_usd_musd": float(a["paid_in_usd"].mean() / 1e6), "refilled_musd_year": float(a["refilled_usd"].mean() / 1e6 / years),
        "refill_month_max_p50": mid(a["refill_month_max"] / 1e6), "refill_month_max_p90": float(np.quantile(a["refill_month_max"] / 1e6, 0.9)),
        "waiting_max_p50": mid(a["waiting_max_usd"] / 1e6), "waiting_max_p90": float(np.quantile(a["waiting_max_usd"] / 1e6, 0.9)), "waiting_loss_musd": float(a["waiting_loss_usd"].mean() / 1e6),
        "filled_time": float(a["filled_days"].mean() / len(month)), "empty_ever": float((a["empty_days"] > 0).mean()),
        "limited_days": float(a["limited_days"].mean()), "lowest_reserves_p50": mid(a["lowest_reserves_musd"]), "end_reserves_p50": mid(m["reserves"][:, -1])}


def fit(b: Bench, policy_id: str, h: Holding, amount: float) -> dict[tuple[int, str], np.ndarray]:
    p, drain, _ = pe._paths(b.old.plan.cases[0].condition, "ORDINARY", True)
    _, m, _ = run(b, p, drain, Around.usual(p.diesel.shape), policy_id, h, amount)
    x = pe.signals(m, max(amount, b.old.base.base_target_bob))
    return {(k, w): np.linalg.lstsq(x, y, rcond=None)[0] for k in b.old.plan.horizons for w, y in pe.outcomes(m, p.fx, k).items()}


def ahead(b: Bench, m: dict[str, np.ndarray], fx: np.ndarray, coef: dict[tuple[int, str], np.ndarray], amount: float) -> dict[str, dict[str, float]]:
    """Error of a plan of the average price, per months ahead."""
    return {str(x["months_ahead"]): {k: x["informed"][k] for k in ("p10", "p90", "range_80", "over_10")} for x in pe.planning(b.old, m, fx, coef, amount) if x["what"] == "average"}


MONTHLY = ("price", "cost", "fund_usd", "waiting", "reserves")


def _case_job(kind: str, case_id: str, jobs: list[tuple[str, str, float]]) -> list[dict[str, Any]]:
    b, rows = _bench, []
    p, drain, around = world(b, kind, case_id)
    for policy, holding, amount in jobs:
        h = b.plan.holding(holding)
        a, m, _ = run(b, p, drain, around, policy, h, amount)
        row = {"kind": kind, "case": case_id, "policy": policy, "holding": holding, "contribution": amount, **summarize(b, a, m, amount)}
        if kind == "STUDY" and case_id == b.old.plan.cases[0].case_id:
            row["planning"] = ahead(b, m, p.fx, fit(b, policy, h, amount), amount)
        if amount == b.plan.main_bob and holding in (b.plan.reference, *b.plan.main):
            row["months"] = {k: [float(np.median(x)) for x in m[k].T] for k in MONTHLY}
        rows.append(row)
    return rows


def _surrounding_job(surrounding_id: str, case_id: str) -> list[dict[str, Any]]:
    b, rows = _bench, []
    s = next(x for x in b.plan.surroundings if x.surrounding_id == surrounding_id)
    kind = next(k for k, c in b.cases if c == case_id)
    p, drain, around = world(b, kind, case_id)
    for policy in b.plan.policies:
        for holding in b.plan.surrounding_holdings:
            a, m, _ = run(b, p, drain, around, policy, b.plan.holding(holding), b.plan.main_bob, other=s)
            rows.append({"surrounding": surrounding_id, "case": case_id, "policy": policy, "holding": holding, "contribution": b.plan.main_bob, **summarize(b, a, m, b.plan.main_bob)})
    return rows


def _reverse_job() -> list[dict[str, Any]]:
    """The smallest lasting rise of diesel that breaks the fund, for each lasting rise of the dollar in the same month."""
    b, rows, r = _bench, [], _bench.plan.reverse
    d, f = (x.ravel() for x in np.meshgrid(r.diesel_levels, r.fx_levels, indexing="ij"))
    p, drain = flat(b.old.lab, d, f, np.full(len(d), b.old.base.months + 1), r.onset_month)
    for policy in b.plan.reverse_policies:
        for holding in b.plan.reverse_holdings:
            a, _, _ = run(b, p, drain, Around.usual(p.diesel.shape), policy, b.plan.holding(holding), b.plan.main_bob)
            for level in r.fx_levels:
                on = f == level
                broken = sorted(float(x) for x in d[on][a["first_break"][on] >= 0])
                rows.append({"policy": policy, "holding": holding, "fx_rise": level, "breaks_at_diesel_rise": broken[0] if broken else None,
                             "all_larger_break": broken == [x for x in r.diesel_levels if broken and x >= broken[0]],
                             "unserved": {str(x): float(y) for x, y in zip(d[on], (a["unserved_l"] / a["requested_l"])[on])}})
    return rows


def _do(job: tuple[str, tuple[Any, ...]]) -> tuple[str, list[dict[str, Any]]]:
    kind, args = job
    return kind, {"rows": _case_job, "surroundings": _surrounding_job, "reverse": _reverse_job}[kind](*args)


def judge(b: Bench, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The limits of S11. Shortages are compared with the fund in bolivianos in the same case, rule and amount: did holding dollars make them better or worse?"""
    limits = b.old.plan.limits
    ref = {(r["case"], r["policy"], r["contribution"]): r["unserved_share"] for r in rows if r["holding"] == b.plan.reference}
    out = []
    for r in rows:
        base = ref.get((r["case"], r["policy"], r["contribution"]))
        out.append(r | {"pays": r["broken"]["high"] < limits.broken_share_max, "unserved_change": None if base is None else r["unserved_share"] - base,
                        "no_shorter": None if base is None else r["unserved_share"] - base <= limits.extra_unserved_max})
    return out


def run_all(b: Bench, workers: int | None = None) -> dict[str, Any]:
    every = b.plan.jobs()
    parts = [every[i::3] for i in range(3)] if len(every) > 12 else [every]
    jobs: list[tuple[str, tuple[Any, ...]]] = [("rows", (k, c, part)) for k, c in b.cases for part in parts]
    jobs += [("surroundings", (s.surrounding_id, c)) for s in b.plan.surroundings for c in b.plan.surrounding_cases] + [("reverse", ())]
    workers = workers or os.cpu_count() or 1
    if workers == 1:
        _start(b)
        got = [_do(j) for j in jobs]
    else:
        with ProcessPoolExecutor(workers, mp_context=get_context("spawn"), initializer=_start, initargs=(b,)) as ex:
            got = list(ex.map(_do, jobs))
    out: dict[str, list[dict[str, Any]]] = {"rows": [], "surroundings": [], "reverse": []}
    for kind, rows in got:
        out[kind] += rows
    order = {c: i for i, (_, c) in enumerate(b.cases)}
    place = {j: i for i, j in enumerate(every)}
    out["rows"].sort(key=lambda r: (order[r["case"]], place[r["policy"], r["holding"], r["contribution"]]))
    return out | {"rows": judge(b, out["rows"])}


def equals_locked(b: Bench, rows: int = 200) -> dict[str, float]:
    """A fund in bolivianos: this simulator against the locked one, largest difference per rule and case."""
    _start(b)
    gaps, h = {}, b.plan.holding(b.plan.reference)
    for kind, case in (("STUDY", "BOTH_BORDER_10"), ("OWNER", next(iter(b.crises)))):
        p, drain, around = world(b, kind, case)
        i = np.arange(min(rows, len(p)))
        p, drain, around = p.take(i, None), drain[i], replace(around, need=around.need[i], neighbour_usd=around.neighbour_usd[i], lost=around.lost[i], delay_days=around.delay_days[i])
        for policy in b.plan.policies:
            a, _, _ = run(b, p, drain, around, policy, h, b.plan.main_bob)
            o, _, _ = pe.run(b.old, p, drain, around, policy, b.plan.main_bob)
            gaps[f"{policy} {case}"] = max(float(np.abs(a[k] - o[k]).max()) for k in o if k != "infeasible")
    return gaps


def load_crises(path: str) -> dict[str, list[dict[str, Any]]]:
    return unseen.read_form(Path(path))


__all__ = ["Bench", "ahead", "equals_locked", "fit", "judge", "load_crises", "run", "run_all", "summarize", "world"]
