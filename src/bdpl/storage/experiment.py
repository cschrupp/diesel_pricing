"""Every refill rule and tank size on the same paths, crises and dollars.

Shares are conditional on the S08 model and on the event happening. They are never probabilities for Bolivia.
"""

from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from datetime import date, timedelta
from multiprocessing import get_context
from typing import Any

import numpy as np

from bdpl.geo.contracts import ALL, Channel, DriverMode, Overlay
from bdpl.geo.experiment import Geo, overlay_paths
from bdpl.geo.shocks import Case, compose, reserve_path
from bdpl.policies.calendar import days
from bdpl.risk import exact, metrics
from bdpl.risk import kernel as s08
from bdpl.scenarios.sampler import Paths, sample
from bdpl.storage import kernel, planner
from bdpl.storage.contracts import Rule, Scenario, StoragePlan, Variant

GRID_DAYS = 2.5
L_PER_M3 = 1000
HABIT_DAYS = (10, 30)  # the two sizes S08-GEO and S10 compared
KEEP = ("unserved_share", "unserved_l", "stockout", "missed_payment", "largest_rise", "trade_usd", "extra_usd_years", "lowest_reserves_musd", "limited_months",
        "most_extra_usd")


@dataclass(frozen=True)
class Study:
    plan: StoragePlan
    geo: Geo

    @property
    def day_l(self) -> float:
        return float(self.geo.risk.plan.start.litres_per_day)

    @property
    def base_landed(self) -> float:
        b = self.geo.plan.baseline
        return b.crude + b.crack + b.premium + b.freight + b.import_costs


@dataclass(frozen=True)
class Job:
    variant: str  # BASE or a variant of the plan
    scenario: str
    size: int
    rule: Rule


BASE = Variant(variant_id="BASE", title="As planned", scenarios=("ORDINARY",))


def jobs(p: StoragePlan) -> list[Job]:
    """At the smallest size there is nothing to time: only STEADY runs there."""
    timed = lambda k: p.rules if k > max(p.terms.floor_days, p.opening_days) else (Rule.STEADY,)
    out = [Job("BASE", s.scenario_id, k, r) for s in p.scenarios for k in p.sizes for r in timed(k)]
    for v in p.variants:
        for s in v.scenarios:
            out += [Job(v.variant_id, s, k, Rule.STEADY) for k in p.variant_sizes]
            out += [Job(v.variant_id, s, p.adoption.at_days, r) for r in timed(p.adoption.at_days) if r is not Rule.STEADY]
    return out


def moved(o: Overlay, onset: date, months: int) -> Overlay:
    """The overlay's events from ``onset`` for whole months. Size and residual are as accepted."""
    k = onset.month - 1 + months
    end = date(onset.year + k // 12, k % 12 + 1, 1)
    return o.model_copy(update={"events": tuple(e.model_copy(update={"onset": onset, "durations_days": ((end - onset).days,)}) for e in o.events), "link": False})


def scenario_paths(st: Study, sc: Scenario, p: Paths, months: int) -> tuple[Paths, np.ndarray, np.ndarray]:
    """(paths with events, outflow of liquid dollars per path and month in USD million, onset month of each path)."""
    g, start = st.geo, st.geo.risk.plan.start.start
    w = g.world(months)
    ov = next(o for o in g.plan.overlays if o.overlay_id == sc.overlay_id)
    turn = np.arange(len(p)) % len(st.plan.onset_months)
    out = {k: np.empty_like(p.diesel) for k in ("diesel", "fx", "quota", "logistics", "regime")}
    drain = np.zeros(p.diesel.shape)
    dates = days(start, w.end)
    first = [i for i, d in enumerate(dates) if d.day == 1]
    for j, onset in enumerate(st.plan.onset_months):
        on = turn == j
        o = moved(ov, w.months[onset], st.plan.crisis_months)
        q, _ = overlay_paths(g, o, p.take(on), months)
        for k in out:
            out[k][on] = getattr(q, k)
        t = compose(Case(o.overlay_id, DriverMode.DIRECT, o.events, 0, 0), g.plan.exposure, dates)
        drain[on] = t.get(Channel.USD_OUTFLOW, ALL)[first]
    return Paths(**out), drain, np.array(st.plan.onset_months)[turn]


def history(st: Study) -> np.ndarray:
    return np.array(st.geo.risk.history.values)


def no_stock_limit(st: Study, q: Paths, drain: np.ndarray, frame: s08.Frame, m) -> np.ndarray:
    """Dollars a day in each month if nobody bought extra stock: what PLANNER is told."""
    count = np.bincount(frame.month)
    litres = np.bincount(frame.month, weights=frame.litres)
    out = np.empty_like(q.quota)
    for row in np.unique(drain, axis=0):
        on = (drain == row).all(axis=1)
        _, limit = reserve_path((q.diesel + q.logistics)[on], litres, st.base_landed, count, row, q.quota[on] * count, m, st.geo.plan.reserves.opening_musd)
        out[on] = np.fmin(limit, q.quota[on])
    return out


def stock_rule(st: Study, j: Job, v: Variant, q: Paths, drain: np.ndarray, frame: s08.Frame, m) -> kernel.Stock:
    p = st.plan
    terms = p.terms if v.flexible_share is None else p.terms.model_copy(update={"flexible_share": v.flexible_share})
    targets = average = None
    if j.rule in (Rule.CHEAP, Rule.CHEAP_OR_WARNING):
        average = kernel.recent_average(q.diesel, history(st), terms.average_months)
    if j.rule is Rule.PLANNER:
        landed, count = q.diesel + q.logistics, np.bincount(frame.month)
        litres = np.bincount(frame.month, weights=frame.litres)
        limit = no_stock_limit(st, q, drain, frame, m)
        buyable = np.where(np.isnan(limit), np.inf, limit * count / landed)
        grid = np.arange(0, j.size + GRID_DAYS / 2, GRID_DAYS)
        targets, _ = planner.plan(landed, buyable, litres, st.day_l, grid, int(p.opening_days / GRID_DAYS), min(terms.floor_days, j.size),
                                  move_days(terms.flexible_share), p.costs.finance_rate, p.planner_lost_litre_usd)
        targets = np.where(buyable < litres, float(j.size), targets)  # in a scarce month: whatever the dollars allow
    return kernel.Stock(j.rule, j.size, p.opening_days, terms, targets=targets, average=average)


def move_days(share: float) -> float:
    """Largest change of reserve in a month, in steps of the grid: six cargoes, each off by ``share`` of five days."""
    return float(np.floor(30 * share / GRID_DAYS) * GRID_DAYS)


def batch_paths(st: Study, condition: str, batch: int, months: int) -> Paths:
    c = st.geo.risk
    p = sample(c.plan.condition(condition), c.plan.start, c.history, c.book, c.plan.namespace, batch, c.plan.monte_carlo.batch)
    return p.take(np.arange(len(p)), months)


def run_group(st: Study, vid: str, sid: str, batch: int) -> dict[str, Any]:
    """Every size and rule of one variant and scenario on one batch of paths."""
    p, g = st.plan, st.geo
    v = BASE if vid == "BASE" else next(x for x in p.variants if x.variant_id == vid)
    months = p.months + 1
    base = batch_paths(st, v.condition or p.condition, batch, months)
    q, drain, onset = scenario_paths(st, next(s for s in p.scenarios if s.scenario_id == sid), base, months)
    frame = exact.frame(g.world(months))
    m = g.base_map if v.reserve_map is None else next(x for x in g.plan.reserves.maps if x.map_id == v.reserve_map)
    arm = next(a for a in g.risk.plan.arms if a.arm_id == (v.pricing_rule or p.pricing_rule))
    d = kernel.Dollars(m, g.plan.reserves.opening_musd, drain, st.base_landed)
    out = {}
    for j in jobs(p):
        if (j.variant, j.scenario) != (vid, sid):
            continue
        a, _ = kernel.simulate(q, frame, arm, p.months, stock_rule(st, j, v, q, drain, frame, m), d)
        out[j] = {"unserved_share": a["unserved_l"] / a["requested_l"], "unserved_l": a["unserved_l"], "stockout": a["stockout_days"] > 0,
                  "missed_payment": a["arrears_days"] > 0, "largest_rise": a["max_rise"], "trade_usd": a["trade_usd"], "extra_usd_years": a["extra_usd_years"],
                  "lowest_reserves_musd": a["lowest_reserves_musd"], "limited_months": a["limited_months"], "most_extra_usd": a["extra_l_max"] * st.base_landed}
    return {"digest": q.digest(), "onset": onset, "jobs": out}


# --------------------------------------------------------------------------- summaries


def mean_ci(x: np.ndarray, confidence: float) -> dict[str, float]:
    from statistics import NormalDist

    half = NormalDist().inv_cdf((1 + confidence) / 2) * float(x.std(ddof=1)) / len(x) ** 0.5
    return {"mean": float(x.mean()), "low": float(x.mean()) - half, "high": float(x.mean()) + half}


def yearly_cost(st: Study, a: dict[str, np.ndarray]) -> np.ndarray:
    """USD a year for the extra fuel: finance less trading result. Tanks are separate: they depend on size only."""
    return (st.plan.costs.finance_rate * a["extra_usd_years"] - a["trade_usd"]) / (st.plan.months / 12)


def summarize(st: Study, got: dict[Job, dict[str, np.ndarray]], onset: dict[tuple[str, str], np.ndarray]) -> list[dict[str, Any]]:
    conf, rows = st.geo.risk.plan.monte_carlo.confidence, []
    for j, a in got.items():
        ref = got[Job(j.variant, j.scenario, j.size, Rule.STEADY)]
        cost = yearly_cost(st, a)
        row = {"variant": j.variant, "scenario": j.scenario, "size_days": j.size, "rule": j.rule.value,
               "unserved_share": mean_ci(a["unserved_share"], conf), "unserved_l": float(a["unserved_l"].mean()),
               "stockout": metrics.share(a["stockout"], conf)["share"], "missed_payment": metrics.share(a["missed_payment"], conf)["share"],
               "largest_rise_bob_per_l": float(a["largest_rise"].mean()), "yearly_cost_usd": mean_ci(cost, conf),
               "yearly_trade_usd": float(a["trade_usd"].mean()) / (st.plan.months / 12), "average_extra_stock_usd": float(a["extra_usd_years"].mean()) / (st.plan.months / 12),
               "median_lowest_reserves_musd": float(np.median(a["lowest_reserves_musd"])), "months_with_usd_limit": float(a["limited_months"].mean()),
               "by_onset": {str(k): float(a["unserved_share"][onset[j.variant, j.scenario] == k].mean()) for k in st.plan.onset_months} if j.scenario != "ORDINARY" else None}
        if j.rule is not Rule.STEADY:
            row["against_steady"] = {"unserved_share": mean_ci(a["unserved_share"] - ref["unserved_share"], conf), "yearly_cost_usd": mean_ci(cost - yearly_cost(st, ref), conf)}
        rows.append(row)
    return rows


def find(rows: list[dict[str, Any]], variant: str, scenario: str, size: int, rule: str = "STEADY") -> dict[str, Any]:
    return next(r for r in rows if (r["variant"], r["scenario"], r["size_days"], r["rule"]) == (variant, scenario, size, rule))


def adoption(st: Study, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The rule in the plan, applied as written. PLANNER cannot exist and is never a candidate."""
    p, k, out = st.plan, st.plan.adoption.at_days, []
    by_condition = {p.condition: "BASE"} | {v.condition: v.variant_id for v in p.variants if v.condition}
    for r in p.rules:
        if r in (Rule.STEADY, Rule.PLANNER):
            continue
        cost = {c: find(rows, by_condition[c], "ORDINARY", k, r)["against_steady"]["yearly_cost_usd"] for c in p.adoption.cheaper_conditions}
        worse = {s.scenario_id: find(rows, "BASE", s.scenario_id, k, r)["against_steady"]["unserved_share"]["mean"] for s in p.scenarios}
        cheaper, safe = all(c["high"] < 0 for c in cost.values()), max(worse.values()) <= p.adoption.max_extra_unserved
        out.append({"rule": r.value, "size_days": k, "cost_difference_usd_per_year": cost, "extra_unserved_share": worse, "cheaper": cheaper, "as_safe": safe,
                    "adopted": cheaper and safe})
    return out


def annuity(rate: float, years: int) -> float:
    return 1 / years if rate == 0 else rate / (1 - (1 + rate) ** -years)


def tank_cost(st: Study, size: int, level: int = 1, existing: int = 1) -> dict[str, float]:
    c, cycle = st.plan.costs, st.geo.risk.plan.supply.cargo_every_days
    m3 = (size + cycle) * st.day_l / L_PER_M3
    new = max(m3 - c.existing_m3[existing], 0)
    build = new * c.build_usd_per_m3[level]
    extra = (size - st.plan.opening_days) * st.day_l / L_PER_M3
    return {"needed_m3": m3, "new_m3": new, "build_usd": build, "yearly_usd": build * annuity(c.finance_rate, c.life_years) + extra * c.operate_usd_per_m3_year}


def size_table(st: Study, rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Yearly cost of each size with full tanks, and the size with the lowest cost plus harm.

    Gains and losses from price moves are shown and left out of the choice: they follow the assumed price model, not the tanks.
    """
    p, c = st.plan, st.plan.size_case
    years = p.months / 12
    lines = []
    for k in p.sizes:
        calm, crisis = find(rows, "BASE", "ORDINARY", k), find(rows, "BASE", "LINKED", k)
        fuel_l = (k - p.opening_days) * st.day_l
        t = {name: tank_cost(st, k, i) for i, name in enumerate(("low", "middle", "high"))}
        lines.append({"size_days": k, "fuel_l": fuel_l, "fuel_usd": fuel_l * st.base_landed, "tanks": t, "fuel_yearly_usd": calm["yearly_cost_usd"]["mean"],
                      "finance_yearly_usd": calm["average_extra_stock_usd"] * p.costs.finance_rate,
                      "yearly_usd": calm["average_extra_stock_usd"] * p.costs.finance_rate + t["middle"]["yearly_usd"],
                      "lost_l_per_ordinary_year": calm["unserved_l"] / years, "lost_l_per_crisis": crisis["unserved_l"] - calm["unserved_l"]})
    best = []
    for counted in (True, False):  # False: ordinary years are assumed to have no shortage at all
        for y in c.years_between_crises:
            for v in c.lost_litre_usd:
                total = [x["yearly_usd"] + v * (counted * x["lost_l_per_ordinary_year"] + x["lost_l_per_crisis"] / y) for x in lines]
                i = int(np.argmin(total))
                near = [x["size_days"] for x, z in zip(lines, total) if total[0] - z >= 0.95 * (total[0] - total[i])]
                best.append({"ordinary_shortages_counted": counted, "years_between_crises": y, "lost_litre_usd": v, "best_days": lines[i]["size_days"],
                             "nearly_as_good": near, "totals_usd": total})
    steps = []
    for a, b in zip(lines, lines[1:]):
        saved = lambda y: (a["lost_l_per_ordinary_year"] - b["lost_l_per_ordinary_year"]) + (a["lost_l_per_crisis"] - b["lost_l_per_crisis"]) / y
        steps.append({"from_days": a["size_days"], "to_days": b["size_days"], "extra_yearly_usd": b["yearly_usd"] - a["yearly_usd"],
                      "lost_l_avoided_per_crisis": a["lost_l_per_crisis"] - b["lost_l_per_crisis"],
                      "usd_per_litre_kept": (b["yearly_usd"] - a["yearly_usd"]) / saved(c.central_years) if saved(c.central_years) > 0 else None})
    return {"sizes": lines, "best": best, "steps": steps}


# --------------------------------------------------------------------------- trading on its own


def trading(st: Study) -> list[dict[str, Any]]:
    """What timing is worth when dollars are never short: perfect foresight, the price rule and full tanks. Tanks not charged."""
    p, t = st.plan, st.plan.terms
    months, low, move = p.months, float(t.floor_days), move_days(t.flexible_share)
    b = st.geo.plan.baseline
    lg = b.premium + b.freight + b.import_costs
    h = history(st)
    sets = {}
    for c in p.adoption.cheaper_conditions:
        q = batch_paths(st, c, 0, months + 1)
        sets[c] = (q.diesel, q.diesel + q.logistics, kernel.recent_average(q.diesel, h, t.average_months))
    seen = h[None, t.average_months:]
    sets["OBSERVED_2007_2026"] = (seen, seen + lg, kernel.recent_average(seen, h[:t.average_months], t.average_months))
    rows = []
    for name, (diesel, landed, average) in sets.items():
        n = landed.shape[1]
        for k in p.sizes:
            if k <= t.floor_days:
                continue
            grid = np.arange(0, k + GRID_DAYS / 2, GRID_DAYS)
            free = np.full(landed.shape, np.inf)
            best, _ = planner.plan(landed, free, np.full(n, 30 * st.day_l), st.day_l, grid, int(low / GRID_DAYS), low, move, p.costs.finance_rate, 1.0)
            want, now = np.empty_like(landed), np.full(len(landed), low)
            for m in range(n):
                r = diesel[:, m] / average[:, m]
                now = np.where(r < t.cheap_below, float(k), np.where(r > t.dear_above, low, now))
                want[:, m] = now
            for rule, target in (("PERFECT", best), ("CHEAP", want), ("STEADY", np.full(landed.shape, float(k))), ("FLOOR", np.full(landed.shape, low))):
                f = planner.follow(target, landed, st.day_l, low, move, p.costs.finance_rate)
                net = (f["trade"] - f["finance"]) / (n / 12)
                rows.append({"prices": name, "size_days": k, "rule": rule, "months": n, "paths": len(landed), "yearly_result_usd": float(net.mean()),
                             "share_of_paths_better_than_floor": None, "_net": net})
            floor = rows[-1]["_net"]
            for r in rows[-4:]:
                gain = r.pop("_net") - floor
                r["yearly_gain_over_floor_usd"] = float(gain.mean())
                r["gain_bob_per_litre_sold"] = float(gain.mean()) * st.geo.risk.plan.start.fx_bob_per_usd / (365 * st.day_l)
                r["share_of_paths_better_than_floor"] = float((gain > 0).mean())
    return rows


# --------------------------------------------------------------------------- agreement with the accepted simulator


def agreement(st: Study) -> list[dict[str, Any]]:
    """PLAN against the accepted simulator, day by day, with ten days of stock and S08's tank size; then STEADY where nothing runs short."""
    p, g = st.plan, st.geo
    months = p.months + 1
    q0 = batch_paths(st, p.condition, 0, months).take(np.arange(400))
    frame = exact.frame(g.world(months))
    old = g.risk.plan.supply.buffer_days
    out = []
    for o in (x for x in g.plan.overlays if x.overlay_id in ("ORDINARY", "LINKED")):
        q, _ = overlay_paths(g, o, q0, months)
        raw, _ = overlay_paths(g, o.model_copy(update={"link": False}), q0, months)
        dates = days(g.risk.plan.start.start, g.world(months).end)
        t = compose(Case(o.overlay_id, DriverMode.DIRECT, o.events, 0, 0), g.plan.exposure, dates)
        drain = np.tile(t.get(Channel.USD_OUTFLOW)[[i for i, d in enumerate(dates) if d.day == 1]], (len(q0), 1))
        d = kernel.Dollars(g.base_map, g.plan.reserves.opening_musd, drain, st.base_landed)
        for a in g.risk.plan.arms:
            m, tr = s08.simulate(q, frame, a, [p.months], trace=True)
            for rule in (Rule.PLAN, Rule.STEADY):
                mine, mt = kernel.simulate(raw, frame, a, p.months, kernel.Stock(rule, old, old, p.terms, tank_l=float(frame.supply.storage_capacity_l)), d, trace=True)
                same = np.ones(len(q0), dtype=bool) if rule is Rule.PLAN else (m[p.months]["usd_blocked_days"] + m[p.months]["bob_short_days"]) == 0
                stop = tr["sold"].shape[1] - (0 if rule is Rule.PLAN else frame.supply.lead_time_days + frame.supply.cargo_every_days)  # S08's last cargo is cut short
                gap = lambda k: float(np.abs(tr[k][same, :stop] - mt[k][same, :stop]).max()) if same.any() else 0.0
                out.append({"overlay_id": o.overlay_id, "arm_id": a.arm_id, "rule": rule.value, "paths": int(same.sum()), "price_gap": gap("price"),
                            "litres_gap": gap("sold"), "money_gap_bob": max(gap(k) for k in ("cash", "arrears", "importer_cash"))})
    return out


def order_habit(st: Study, batch: int) -> dict[tuple[str, str, int], np.ndarray]:
    """S08 orders a fixed volume and never cancels. Here the same crisis with orders that only replace what was sold. Stock is there from the first day, as in S10."""
    p, g = st.plan, st.geo
    months = p.months + 1
    one = replace(st, plan=p.model_copy(update={"onset_months": p.onset_months[:1]}))
    q, drain, _ = scenario_paths(one, next(s for s in p.scenarios if s.scenario_id == "LINKED"), batch_paths(st, p.condition, batch, months), months)
    frame = exact.frame(g.world(months))
    d = kernel.Dollars(g.base_map, g.plan.reserves.opening_musd, drain, st.base_landed)
    arms = [a for a in g.risk.plan.arms if a.arm_id in {p.pricing_rule, *(v.pricing_rule for v in p.variants)}]
    out = {}
    for a in arms:
        for rule in (Rule.PLAN, Rule.STEADY):
            for k in HABIT_DAYS:
                m, _ = kernel.simulate(q, frame, a, p.months, kernel.Stock(rule, k, k, p.terms, tank_l=float(frame.supply.storage_capacity_l)), d)
                out[a.arm_id, rule.value, k] = m["unserved_l"] / m["requested_l"]
    return out


def credit_runs(st: Study, sid: str, batch: int) -> dict[tuple, dict[str, np.ndarray]]:
    """Both order habits, paid before shipping (S08) and on a supplier credit line. Stock is there from the first day; crises start at the first onset."""
    p, g, c = st.plan, st.geo, st.plan.credit
    months = p.months + 1
    one = replace(st, plan=p.model_copy(update={"onset_months": p.onset_months[:1]}))
    q, drain, _ = scenario_paths(one, next(s for s in p.scenarios if s.scenario_id == sid), batch_paths(st, p.condition, batch, months), months)
    frame = exact.frame(g.world(months))
    d = kernel.Dollars(g.base_map, g.plan.reserves.opening_musd, drain, st.base_landed)
    arm = next(a for a in g.risk.plan.arms if a.arm_id == p.pricing_rule)
    lines = [None] + [kernel.Credit(m * 1e6, m * 1e6 * u, c.term_days, h) for m in c.limits_musd for u in c.used_shares for h in (True, False)]
    out = {}
    for rule in (Rule.PLAN, Rule.STEADY):
        for k in c.size_days:
            for x in lines:
                a, _ = kernel.simulate(q, frame, arm, p.months, kernel.Stock(rule, k, k, p.terms, tank_l=float(frame.supply.storage_capacity_l)), d, credit=x)
                key = (sid, rule.value, k, None if x is None else x.limit_usd / 1e6, None if x is None else x.usual_usd / x.limit_usd, None if x is None else x.halt_when_overdue)
                out[key] = {"unserved_share": a["unserved_l"] / a["requested_l"]}
                if x is not None:
                    out[key] |= {j: a[j] for j in ("average_debt_usd", "most_debt_usd", "cut_orders")} | {"ever_overdue": a["overdue_days"] > 0}
    return out


def run_all(st: Study) -> dict[str, Any]:
    p = st.plan
    size = st.geo.risk.plan.monte_carlo.batch
    groups = list(dict.fromkeys((j.variant, j.scenario) for j in jobs(p)))
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1), mp_context=get_context("spawn")) as pool:
        todo = {k: [pool.submit(run_group, st, *k, b) for b in range(p.paths // size)] for k in groups}
        same, trade = pool.submit(agreement, st), pool.submit(trading, st)
        habit = [pool.submit(order_habit, st, b) for b in range(p.paths // size)]
        lines = {s: [pool.submit(credit_runs, st, s, b) for b in range(p.paths // size)] for s in p.credit.scenarios}
        done = {k: [f.result() for f in v] for k, v in todo.items()}
        out = {"agreement": same.result(), "trading": trade.result()}
        parts = [f.result() for f in habit]
        out["order_habit"] = [{"pricing_rule": a, "orders": r, "size_days": k, "unserved_share": float(np.concatenate([x[a, r, k] for x in parts]).mean())}
                              for a, r, k in parts[0]]
        out["credit"] = []
        for v in lines.values():
            bs = [f.result() for f in v]
            for key in bs[0]:
                mean = {k: float(np.concatenate([b[key][k] for b in bs]).mean()) for k in bs[0][key]}
                out["credit"].append(dict(zip(("scenario", "orders", "size_days", "limit_musd", "used_share", "halt_when_overdue"), key)) | mean)
    got = {j: {k: np.concatenate([b["jobs"][j][k] for b in done[j.variant, j.scenario]]) for k in KEEP} for j in jobs(p)}
    rows = summarize(st, got, {k: np.concatenate([b["onset"] for b in v]) for k, v in done.items()})
    return out | {"path_digests": {"/".join(k): [b["digest"] for b in v] for k, v in done.items()}, "rows": rows, "adoption": adoption(st, rows), "size": size_table(st, rows)}


__all__ = ["Job", "Study", "adoption", "agreement", "annuity", "credit_runs", "jobs", "moved", "order_habit", "run_all", "run_group", "size_table", "tank_cost", "trading"]
