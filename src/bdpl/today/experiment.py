"""Every rule on the same daily prices, under every reading of the dollar shortage. Shares hold inside the models only."""

from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from multiprocessing import get_context
from typing import Any

import numpy as np

from bdpl.frontier.contracts import World
from bdpl.frontier.kernel import Fund
from bdpl.frontier.worlds import Lab, world_paths
from bdpl.planning import experiment as planning
from bdpl.planning import unseen
from bdpl.planning.kernel import Around
from bdpl.risk import metrics
from bdpl.scenarios.sampler import NO_REGIME, Paths
from bdpl.today.contracts import Case, Rule, TodayPlan
from bdpl.today.kernel import TodayRule, simulate
from bdpl.today.link import Link
from bdpl.today.paths import Clock, DailyHistory, costs, daily_diesel, history_windows

DEAR_USD = 1.3  # mean Gulf price over the study above which a path counts as one of dear diesel
KEEP = ("first_break", "unserved_l", "requested_l", "big_rises", "largest_rise", "paid_bob", "changes", "bob_short_days", "overdue_days", "worst_gap", "end_gap_bob", "end_position", "end_price",
        "peak_price", "usd_bought", "max_arrears")


@dataclass(frozen=True)
class Bench:
    plan: TodayPlan
    base: planning.Bench  # the planning study's inputs with this plan's seeds
    history: DailyHistory
    clock: Clock
    crises: dict[str, list[dict[str, Any]]]


@dataclass(frozen=True)
class Scene:
    """One batch of futures of one case."""

    paths: Paths  # monthly, with the crisis
    diesel: np.ndarray  # daily
    drain: np.ndarray
    around: Around


_bench: Bench | None = None


def _start(b: Bench) -> None:
    global _bench
    _bench = b
    planning._start(b.base)


def split(case_id: str) -> tuple[str, str | None]:
    a, _, b = case_id.partition("/")
    return a, b or None


def case_ids(b: Bench) -> list[str]:
    return [x for c in b.plan.cases for x in ([f"{c.case_id}/{n}" for n in b.crises] if c.kind == "CRISES" else [c.case_id])]


def _world(b: Bench, lab: Lab, c: Case, overlay: str, batch: int) -> tuple[Paths, np.ndarray]:
    p, drain, _ = world_paths(lab, World(world_id="CASE", title="-", condition=c.condition, overlay=overlay, role="CRISIS"), batch)
    return p, drain


def scene(case_id: str, batch: int, tuning: bool = False) -> Scene:
    b = _bench
    name, crisis = split(case_id)
    c = next(x for x in b.plan.cases if x.case_id == name)
    lab = b.base.tuning if tuning else b.base.lab
    start = lab.geo.risk.plan.start
    if c.kind == "REAL_HISTORY":
        days = len(b.clock.month)
        diesel, _ = history_windows(b.history, start.start, days, start.diesel_usd_per_l)
        shape = (len(diesel), b.clock.month[-1] + 1)
        full = lambda v: np.full(shape, float(v))
        p = Paths(full(start.diesel_usd_per_l), full(start.fx_bob_per_usd), full(np.nan), full(start.logistics_usd_per_l), np.full(shape, NO_REGIME))
        return Scene(p, diesel, np.zeros(shape), Around.usual(shape))
    calm, drain = _world(b, lab, c, "ORDINARY", batch)
    p, around = calm, Around.usual(calm.diesel.shape)
    if crisis:
        p, drain, around = unseen.apply(b.base, b.crises[crisis], calm)
    elif c.overlay != "ORDINARY":
        p, drain = _world(b, lab, c, c.overlay, batch)
    diesel = daily_diesel(calm, b.history, b.clock, p.diesel / calm.diesel)
    if c.diesel_start:
        diesel = diesel * (c.diesel_start / start.diesel_usd_per_l)
    if c.fx_start:
        p = replace(p, fx=np.round(p.fx * (c.fx_start / start.fx_bob_per_usd), 4))
    return Scene(p, diesel, drain, around)


def run(b: Bench, s: Scene, rule: Rule, link: Link, *, trace: bool = False):
    lab, local = b.base.lab, float(b.base.lab.frame.supply.local_cost_bob_per_l)
    k = costs(s.diesel, s.paths, b.clock, local, rule.quotations)
    first = np.floor(k.known[0, 0] / (1 - lab.frame.vat) * 100 + 0.5) / 100  # every rule starts at the full cost of the first day
    frame = replace(lab.frame, initial_price=float(first))
    today = None if rule.policy else TodayRule(rule.quotations, rule.band, rule.follows_rate)
    policy = b.base.plan.policy(rule.policy or "PASS")
    fund = Fund(rule.contribution_bob, max(rule.contribution_bob, lab.plan.base_target_bob))
    return simulate(s.paths, frame, policy, fund, b.base.plan.setting, lab.dollars(s.drain), link, s.around, k, b.clock, lab.plan.months, today=today,
                    valve_every=b.plan.valve_every_days, demand_price=lab.frame.initial_price, big_rise=lab.plan.big_rise_bob, trace=trace)


def _scenes(b: Bench, case_id: str, tuning: bool = False) -> list[Scene]:
    real = next(c for c in b.plan.cases if c.case_id == split(case_id)[0]).kind == "REAL_HISTORY"
    return [scene(case_id, i, tuning) for i in range(1 if real else b.plan.paths // b.plan.batch)]


def _dear(scenes: list[Scene]) -> np.ndarray:
    return np.concatenate([s.diesel.mean(axis=1) for s in scenes]) > DEAR_USD


def _gather(b: Bench, scenes: list[Scene], rule: Rule, link: Link) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray], np.ndarray]:
    got = [run(b, s, rule, link)[:2] for s in scenes]
    join = lambda i, keys: {k: np.concatenate([x[i][k] for x in got]) for k in keys}
    return join(0, KEEP), join(1, got[0][1]), np.concatenate([s.paths.fx for s in scenes])


def summarize(b: Bench, a: dict[str, np.ndarray], dear: np.ndarray) -> dict[str, Any]:
    years = b.base.base.months / 12
    q = lambda k, p: float(np.quantile(a[k], p))
    missing = lambda k: float((a["unserved_l"][k] / a["requested_l"][k]).mean()) if k.any() else 0.0
    return {"dear_paths": float(dear.mean()), "unserved_dear": missing(dear), "unserved_not_dear": missing(~dear), "paths": len(a["first_break"]), "broken": metrics.share(a["first_break"] >= 0, b.base.base.confidence), "unserved_share": float((a["unserved_l"] / a["requested_l"]).mean()),
            "big_rises": float(a["big_rises"].mean() / years), "changes": float(a["changes"].mean() / years), "largest_rise_p50": q("largest_rise", 0.5), "largest_rise_p95": q("largest_rise", 0.95),
            "average_price": float((a["paid_bob"] / (a["requested_l"] - a["unserved_l"])).mean()), "peak_price_p50": q("peak_price", 0.5),
            "importer_short": float((a["bob_short_days"] > 0).mean()), "bills_late": float((a["overdue_days"] > 0).mean()), "worst_gap_p50": q("worst_gap", 0.5), "worst_gap_p5": q("worst_gap", 0.05),
            "end_gap_mean": float(a["end_gap_bob"].mean()), "end_position_p50": q("end_position", 0.5), "usd_bought_musd": float(a["usd_bought"].mean() / 1e6)}


Coef = dict[tuple[str, str], dict[int, np.ndarray]]


def _target(b: Bench, rule: Rule) -> float:
    return max(rule.contribution_bob, b.base.base.base_target_bob)


def _fit(link_id: str) -> Coef:
    """The buyer's forecast of the average price ahead, fitted on other futures than the ones it is judged on."""
    b, out = _bench, {}
    link, scenes = next(x for x in b.plan.links if x.link_id == link_id), _scenes(b, b.plan.cases[0].case_id, True)
    for rule in b.plan.rules:
        _, m, fx = _gather(b, scenes, rule, link)
        x = planning.signals(m, _target(b, rule))
        out[link_id, rule.rule_id] = {h: np.linalg.lstsq(x, planning.outcomes(m, fx, h)["average"], rcond=None)[0] for h in b.plan.horizons}
    return out


def _judge_case(job: tuple[str, Coef]) -> list[dict[str, Any]]:
    b, (case_id, coef), rows = _bench, job, []
    scenes = _scenes(b, case_id)
    dear = _dear(scenes)
    for link in b.plan.links:
        for rule in b.plan.rules:
            a, m, fx = _gather(b, scenes, rule, link)
            x, ahead = planning.signals(m, _target(b, rule)), []
            for h in b.plan.horizons:
                y = planning.outcomes(m, fx, h)["average"]
                ahead.append({"months_ahead": h, "today": planning.errors(y - 1), "informed": planning.errors(y / np.maximum(x @ coef[link.link_id, rule.rule_id][h], 0.2) - 1)})
            rows.append({"case": case_id, "link": link.link_id, "rule": rule.rule_id, **summarize(b, a, dear), "budget": ahead})
    return rows


def width(row: dict[str, Any], months: int, how: str = "informed") -> float:
    return next(x[how]["range_80"] for x in row["budget"] if x["months_ahead"] == months)


def judge(plan: TodayPlan, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Each fund against today's rule in the same case with the same dollars."""
    by = {(r["case"], r["link"], r["rule"]): r for r in rows}
    windows = {c.case_id for c in plan.cases if c.kind == "REAL_HISTORY"}  # a few hundred overlapping spans: no share can be shown to be below 1%, so none may break
    funds, out = {r.rule_id for r in plan.rules if r.contribution_bob}, []
    for r in rows:
        if r["rule"] not in funds:
            continue
        t, w = by[r["case"], r["link"], plan.comparator], plan.worth
        fewer = 1 - r["big_rises"] / t["big_rises"] if t["big_rises"] else 0.0
        narrower = width(t, w.months) - width(r, w.months)
        x = {"case": r["case"], "link": r["link"], "rule": r["rule"], "fewer_rises": fewer, "narrower_budget": narrower, "extra_price": r["average_price"] - t["average_price"],
             "extra_unserved": r["unserved_share"] - t["unserved_share"], "pays": r["broken"]["share"] == 0 if r["case"] in windows else r["broken"]["high"] < plan.broken_share_max, "steadier": fewer >= w.fewer_rises,
             "plannable": narrower >= w.narrower_budget, "supplies": r["unserved_share"] - t["unserved_share"] <= w.extra_unserved_max}
        out.append(x | {"useful": all(x[k] for k in ("pays", "steadier", "plannable", "supplies"))})
    return out


def run_all(b: Bench, workers: int | None = None) -> list[dict[str, Any]]:
    names = [x.link_id for x in b.plan.links]
    with ProcessPoolExecutor(workers or os.cpu_count() or 1, mp_context=get_context("spawn"), initializer=_start, initargs=(b,)) as ex:
        coef: Coef = {k: v for got in ex.map(_fit, names) for k, v in got.items()}
        rows = [r for got in ex.map(_judge_case, [(c, coef) for c in case_ids(b)]) for r in got]
    return rows


__all__ = ["Bench", "Scene", "case_ids", "judge", "run", "run_all", "scene", "summarize", "width"]
