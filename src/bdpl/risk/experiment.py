"""The paired experiment: every arm on the same paths, per condition, then stress tapes and exact replays.

Work is split by (condition, batch) over up to four processes. The result does not depend on how many.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from multiprocessing import get_context
from typing import Any

import numpy as np

from bdpl.policies.stabilize.contracts import Arm
from bdpl.risk import exact, metrics
from bdpl.risk.kernel import TRACE, Frame, simulate
from bdpl.scenarios.contracts import Condition, Namespace, RiskPlan, StressTape
from bdpl.scenarios.sampler import DieselHistory, Paths, diagnostics, levels, sample, stress_paths
from bdpl.scenarios.seeds import Channel, SeedBook

FAILURES = {
    "fund_arrears": lambda m: m["arrears_days"] > 0,  # above the plan's material amount
    "fund_arrears_any": lambda m: m["max_arrears"] > 0,  # any amount, even a rounding difference on an empty fund
    "fund_unpaid_at_end": lambda m: m["owes_at_end"] > 0,
    "stockout": lambda m: m["stockout_days"] > 0,
    "usd_blocked": lambda m: m["usd_blocked_days"] > 0,
    "infeasible_decision": lambda m: m["infeasible"] > 0,
}
LOSSES = {
    "max_arrears_bob": lambda m: m["max_arrears"],
    "prefunding_needed_bob": lambda m: m["prefunding"],
    "unserved_share": lambda m: m["unserved_l"] / m["requested_l"],
    "largest_rise_bob_per_l": lambda m: m["max_rise"],
    "largest_gap_below_cost_bob_per_l": lambda m: m["max_below_cost"],
    "mean_monthly_change_bob_per_l": lambda m: m["abs_change"] / np.maximum(m["changes"], 1),
}
BOOTSTRAPPED = ("max_arrears_bob", "unserved_share")
PAIRED = ("fund_arrears", "stockout")


@dataclass(frozen=True)
class Context:
    """What a worker needs. Frames are built once per demand plan, in the parent."""

    plan: RiskPlan
    history: DieselHistory
    book: SeedBook

    def frame(self, months: int, growth: float = 0.0) -> Frame:
        return exact.frame(exact.world(self.plan, months, growth))


def run_batch(ctx: Context, condition: Condition, frame: Frame, batch: int) -> dict[str, Any]:
    mc, hz = ctx.plan.monte_carlo, list(ctx.plan.monte_carlo.horizons_months)
    p = sample(condition, ctx.plan.start, ctx.history, ctx.book, ctx.plan.namespace, batch, mc.batch)
    return {"digest": p.digest(), "diesel_digest": _diesel_digest(p), "levels": levels(p, ctx.history, len(condition.fx.regimes), hz),
            "arms": {a.arm_id: simulate(p, frame, a, hz)[0] for a in ctx.plan.arms}}


def _diesel_digest(p: Paths) -> str:
    z = np.zeros_like(p.diesel)
    return Paths(p.diesel, z, z, z, z).digest()


def _join(parts: Sequence[dict[str, np.ndarray]]) -> dict[str, np.ndarray]:
    return {k: np.concatenate([x[k] for x in parts]) for k in parts[0]}


def summarize(ctx: Context, m: dict[str, np.ndarray], other: dict[str, np.ndarray] | None, draws: np.ndarray, months: int) -> dict[str, Any]:
    mc = ctx.plan.monte_carlo
    hit = m["arrears_days"] > 0
    cleared = hit & (m["owes_at_end"] == 0)
    span = (m["last_arrears"] - m["first_arrears"] + 1)[cleared]
    med = lambda x: float(np.median(x)) if len(x) else None
    out = {
        "failures": {k: metrics.share(f(m), mc.confidence) for k, f in FAILURES.items()},
        "losses": {k: metrics.losses(f(m), mc.tail_levels, mc.confidence, draws if k in BOOTSTRAPPED else None) for k, f in LOSSES.items()},
        "recovery": {"paths_with_arrears": int(hit.sum()), "cleared_by_end": int(cleared.sum()),
                     "share_cleared": float(cleared.sum() / hit.sum()) if hit.any() else None,
                     "median_month_of_first_arrears": med(m["first_arrears"][hit] / 30.4375),
                     "median_months_first_to_last_when_cleared": med(span / 30.4375)},
        "emergencies_per_path": float(m["emergencies"].mean()), "infeasible_share_of_decisions": float(m["infeasible"].mean() / months),
        "median_end_price": float(np.median(m["end_price"])),
    }
    if other is not None:
        out["paired"] = {k: metrics.paired(FAILURES[k](m), FAILURES[k](other)) for k in PAIRED}
    return out


def finish_condition(ctx: Context, condition: Condition, got: Sequence[dict[str, Any]]) -> tuple[dict[str, Any], dict[str, dict[int, dict]]]:
    plan, mc = ctx.plan, ctx.plan.monte_carlo
    arms = {a.arm_id: {h: _join([g["arms"][a.arm_id][h] for g in got]) for h in mc.horizons_months} for a in plan.arms}
    draws = ctx.book.stream(plan.namespace, Channel.BOOTSTRAP, 0).random((mc.bootstrap, mc.paths))
    draws = np.sort(np.floor(draws * mc.paths).astype(np.int32), axis=1)
    out: dict[str, Any] = {
        "condition_id": condition.condition_id, "title": condition.title, "paths": sum(len(g["arms"][plan.paired_with][mc.horizons_months[0]]["end_price"]) for g in got),
        "scenario_digests": [g["digest"] for g in got], "diesel_digests": [g["diesel_digest"] for g in got],
        "levels": diagnostics({h: _join([g["levels"][h] for g in got]) for h in mc.horizons_months}, condition), "horizons": {}}
    for h in mc.horizons_months:
        dry = np.array([FAILURES["stockout"](arms[a.arm_id][h]) for a in plan.arms])
        out["horizons"][str(h)] = {
            "stockout_in_every_arm": metrics.share(dry.all(axis=0), mc.confidence), "stockout_in_no_arm": metrics.share(~dry.any(axis=0), mc.confidence),
            "arms": {a.arm_id: summarize(ctx, arms[a.arm_id][h], None if a.arm_id == plan.paired_with else arms[plan.paired_with][h], draws, h)
                     for a in plan.arms}}
    return out, arms


def run_condition(ctx: Context, condition: Condition, frame: Frame, batches: int) -> tuple[dict[str, Any], dict[str, list[int]]]:
    """One condition, and its worst path per arm at the first horizon (largest unpaid claims, then least served)."""
    rep, arms = finish_condition(ctx, condition, [run_batch(ctx, condition, frame, b) for b in range(batches)])
    h = ctx.plan.monte_carlo.horizons_months[0]
    k = ctx.plan.exact.worst_per_arm
    worst = {a: [int(i) for i in np.lexsort((-m[h]["unserved_l"], -m[h]["max_arrears"]))[:k]] for a, m in arms.items()}
    return rep, worst


def path_of(ctx: Context, condition: Condition, index: int, months: int | None = None) -> Paths:
    """Regenerate one path from its number alone."""
    size = ctx.plan.monte_carlo.batch
    p = sample(condition, ctx.plan.start, ctx.history, ctx.book, ctx.plan.namespace, index // size, size)
    return p.take(np.array([index % size]), months)


def monthly(p: Paths, w: exact.World, trace: dict[str, np.ndarray], frame: Frame) -> list[dict[str, Any]]:
    """Month-by-month drilldown of a single path: what happened outside, and what one arm did."""
    out = []
    for k, m in enumerate(w.months):
        days = np.flatnonzero(frame.month == k)
        last = int(days[-1])
        out.append({"month": m.isoformat(), "diesel_usd_per_l": float(p.diesel[0, k]), "fx_bob_per_usd": float(p.fx[0, k]),
                    "logistics_usd_per_l": float(p.logistics[0, k]), "daily_usd_quota": None if np.isnan(p.quota[0, k]) else float(p.quota[0, k]),
                    "price_bob_per_l": round(float(trace["price"][0, last]), 2),
                    "cost_gross_bob_per_l": round(float(((p.diesel[0, k] + p.logistics[0, k]) * p.fx[0, k] + w.plan.start.local_bob_per_l) / (1 - frame.vat)), 4),
                    "fund_cash_bob": round(float(trace["cash"][0, last]), 0), "fund_arrears_bob": round(float(trace["arrears"][0, last]), 0),
                    "unserved_l": round(float((frame.litres[days] - trace["sold"][0, days]).sum()), 0),
                    "stock_l": round(float(trace["stock"][0, last]), 0)})
    return out


def replay(ctx: Context, source: str, name: str, condition: Condition | None, index: int | None, stress: StressTape | None, arm: Arm,
           engines: bool) -> dict[str, Any]:
    """One path and arm through the kernel and, if asked, through the accepted engines."""
    months = ctx.plan.exact.months if engines else stress.months if stress else ctx.plan.start.months
    if stress is not None:
        months = min(months, stress.months)
        p = stress_paths(stress, ctx.plan.start, ctx.history).take(np.array([0]), months)
    else:
        p = path_of(ctx, condition, index, months)
    w = exact.world(ctx.plan, months, condition.annual_demand_growth if condition else 0.0)
    fr = exact.frame(w)
    out, tr = simulate(p, fr, arm, [months - 1], trace=True)
    row: dict[str, Any] = {"source": source, "name": name, "arm_id": arm.arm_id, "months": months, "path_digest": p.digest(),
                           "metrics": {k: float(v[0]) for k, v in out[months - 1].items()}, "monthly": monthly(p, w, tr, fr)}
    if engines:
        got = exact.compare(w, exact.tape(w, p, 0, [arm], name, name), arm, p.quota[0], tr, 0)
        rep = got.pop("report")
        row |= {"exact": got | {"engine_status": rep["status"]}}
    return row


def run_all(ctx: Context) -> dict[str, Any]:
    plan, mc = ctx.plan, ctx.plan.monte_carlo
    frames = {g: ctx.frame(plan.start.months, g) for g in {c.annual_demand_growth for c in plan.conditions}}
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1), mp_context=get_context("spawn")) as pool:
        jobs = [pool.submit(run_condition, ctx, c, frames[c.annual_demand_growth], mc.paths // mc.batch) for c in plan.conditions]
        tape_jobs = [(t, engines, pool.submit(replay, ctx, "STRESS", t.tape_id, None, None, t, a, engines))
                     for t in plan.stress for engines in (True, *((False,) if t.months > plan.exact.months else ())) for a in plan.arms]
        done = {c.condition_id: j.result() for c, j in zip(plan.conditions, jobs)}
        picks = []
        for cid in plan.exact.conditions:
            for a in plan.arms:
                for i in dict.fromkeys([*plan.exact.random_paths, *done[cid][1][a.arm_id]]):
                    why = "RANDOM" if i in plan.exact.random_paths else "WORST"
                    picks.append(pool.submit(replay, ctx, why, f"{cid}_{i}", plan.condition(cid), i, None, a, True))
        tapes = [(t, e, j.result()) for t, e, j in tape_jobs]
        paths = [j.result() for j in picks]
    return {"conditions": [done[c.condition_id][0] for c in plan.conditions],
            "stress_full": [r for t, e, r in tapes if not e or t.months <= plan.exact.months],
            "exact": [r for _, e, r in tapes if e] + paths}


def order_check(ctx: Context) -> dict[str, Any]:
    """E44: the same first paths whatever the arm order, the number of paths or what ran before."""
    plan = ctx.plan
    c = plan.condition(plan.base_condition)
    fr = ctx.frame(plan.monte_carlo.horizons_months[0] + 1, c.annual_demand_growth)
    h = [plan.monte_carlo.horizons_months[0]]
    draw = lambda: sample(c, plan.start, ctx.history, ctx.book, plan.namespace, 0, plan.monte_carlo.batch)
    first = draw()
    a = {x.arm_id: simulate(first, fr, x, h)[0][h[0]] for x in plan.arms}
    sample(plan.conditions[-1], plan.start, ctx.history, ctx.book, plan.namespace, 1, plan.monte_carlo.batch)
    again = draw()
    b = {x.arm_id: simulate(again, fr, x, h)[0][h[0]] for x in reversed(plan.arms)}
    same = all(np.array_equal(a[i][k], b[i][k]) for i in a for k in a[i])
    return {"digest": first.digest(), "repeat_digest": again.digest(), "arms_reversed_identical": same,
            "passed": same and first.digest() == again.digest()}


__all__ = ["Context", "FAILURES", "LOSSES", "Namespace", "TRACE", "finish_condition", "order_check", "path_of", "replay", "run_all",
           "run_batch", "run_condition"]
