"""Today's rule, the fund in bolivianos and the fund in dollars on the same futures. Shares hold inside the models only."""

from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from multiprocessing import get_context
from typing import Any

import numpy as np

from bdpl.dollar.contracts import Holding
from bdpl.frontier.kernel import Fund
from bdpl.planning import experiment as planning
from bdpl.today import experiment as today
from bdpl.today.contracts import Rule
from bdpl.today.link import Link
from bdpl.today.paths import costs
from bdpl.today_dollar.contracts import HeldRule, Plan
from bdpl.today_dollar.kernel import simulate

EXTRA = ("filled_days", "empty_days", "lent_usd", "refilled_usd")


@dataclass(frozen=True)
class Bench:
    plan: Plan
    today: today.Bench  # its plan has today's rule and this study's funds
    holdings: dict[str, Holding]


_bench: Bench | None = None


def _start(b: Bench) -> None:
    global _bench
    _bench = b
    today._start(b.today)


def run(b: Bench, s: today.Scene, rule: Rule, link: Link, *, trace: bool = False):
    if not isinstance(rule, HeldRule):
        return today.run(b.today, s, rule, link, trace=trace)
    t = b.today
    lab = t.base.lab
    k = costs(s.diesel, s.paths, t.clock, float(lab.frame.supply.local_cost_bob_per_l), rule.quotations)
    first = np.floor(k.known[0, 0] / (1 - lab.frame.vat) * 100 + 0.5) / 100  # every rule starts at the full cost of the first day
    fund = Fund(rule.contribution_bob, max(rule.contribution_bob, lab.plan.base_target_bob))
    return simulate(s.paths, replace(lab.frame, initial_price=float(first)), t.base.plan.policy(rule.policy), fund, t.base.plan.setting, lab.dollars(s.drain), link, s.around, b.holdings[rule.holding], k, t.clock,
                    lab.plan.months, valve_every=t.plan.valve_every_days, demand_price=lab.frame.initial_price, big_rise=lab.plan.big_rise_bob, trace=trace)


def _gather(b: Bench, scenes: list[today.Scene], rule: Rule, link: Link) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray], np.ndarray]:
    got = [run(b, s, rule, link)[:2] for s in scenes]
    join = lambda i, keys: {k: np.concatenate([x[i][k] for x in got]) for k in keys}
    return join(0, today.KEEP + (EXTRA if isinstance(rule, HeldRule) else ())), join(1, ("price", "cost", "position", "average")), np.concatenate([s.paths.fx for s in scenes])


def _fit(job: tuple[str, str]) -> tuple[tuple[str, str], dict[int, np.ndarray]]:
    """The buyer's forecast of the average price ahead, fitted on other futures than the ones it is judged on."""
    b, (link_id, rule_id) = _bench, job
    p = b.today.plan
    link, rule = next(x for x in p.links if x.link_id == link_id), next(x for x in p.rules if x.rule_id == rule_id)
    _, m, fx = _gather(b, today._scenes(b.today, p.cases[0].case_id, True), rule, link)
    x = planning.signals(m, today._target(b.today, rule))
    return job, {h: np.linalg.lstsq(x, planning.outcomes(m, fx, h)["average"], rcond=None)[0] for h in p.horizons}


def _judge_case(job: tuple[str, today.Coef]) -> list[dict[str, Any]]:
    b, (case_id, coef), rows = _bench, job, []
    p, scenes = b.today.plan, today._scenes(b.today, case_id)
    dear, days = today._dear(scenes), len(b.today.clock.month)
    for link in p.links:
        for rule in p.rules:
            a, m, fx = _gather(b, scenes, rule, link)
            x, ahead = planning.signals(m, today._target(b.today, rule)), []
            for h in p.horizons:
                y = planning.outcomes(m, fx, h)["average"]
                ahead.append({"months_ahead": h, "today": planning.errors(y - 1), "informed": planning.errors(y / np.maximum(x @ coef[link.link_id, rule.rule_id][h], 0.2) - 1)})
            row = {"case": case_id, "link": link.link_id, "rule": rule.rule_id, **today.summarize(b.today, a, dear), "budget": ahead}
            if isinstance(rule, HeldRule) and b.holdings[rule.holding].usd_share:
                row["dollars"] = {"filled_time": float(a["filled_days"].mean() / days), "empty_ever": float((a["empty_days"] > 0).mean()), "lent_musd": float(a["lent_usd"].mean() / 1e6), "refilled_musd": float(a["refilled_usd"].mean() / 1e6)}
            rows.append(row)
    return rows


def compare(plan: Plan, verdicts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Where the answer against today's rule is not the same for the fund in dollars and the fund in bolivianos."""
    by = {(v["case"], v["link"], v["rule"]): v for v in verdicts}
    out = []
    for bob, usd in plan.pairs:
        for (case, link, rule), v in by.items():
            if rule == bob:
                w = by[case, link, usd]
                out += [{"case": case, "link": link, "in_bolivianos": bob, "in_dollars": usd, "test": k, "bolivianos": v[k], "dollars": w[k]} for k in ("useful", "pays", "steadier", "plannable", "supplies") if v[k] != w[k]]
    return out


def run_all(b: Bench, workers: int | None = None) -> list[dict[str, Any]]:
    p = b.today.plan
    with ProcessPoolExecutor(workers or os.cpu_count() or 1, mp_context=get_context("spawn"), initializer=_start, initargs=(b,)) as ex:
        coef: today.Coef = dict(ex.map(_fit, [(x.link_id, r.rule_id) for x in p.links for r in p.rules]))
        return [r for got in ex.map(_judge_case, [(c, coef) for c in today.case_ids(b.today)]) for r in got]


__all__ = ["Bench", "compare", "run", "run_all"]
