"""The S08-GEO experiment: atlas, continuations, overlays on ordinary paths, reverse stress and checks.

Two kinds of result are kept apart. The atlas, continuations and grids are *unweighted*: they have
maxima and breaches, never a probability, a mean or a CVaR (:func:`likelihood` refuses). The overlays
are shares of ordinary S08 paths **given** that the event happens, inside an assumed model.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal
from multiprocessing import get_context
from typing import Any

import numpy as np

from bdpl.geo import physical
from bdpl.geo.contracts import ALL, Channel, DriverMode, GeoEventSpec, GeoPlan, Overlay, ReserveMap, ReverseGrid, Variant
from bdpl.geo.shocks import LABELS, Case, Lines, attribution, compose, expand, lines, reserve_path
from bdpl.policies.calendar import days
from bdpl.policies.stabilize.reports import arm_report
from bdpl.risk import exact, metrics
from bdpl.risk.experiment import Context, FAILURES, LOSSES
from bdpl.risk.kernel import Frame, simulate
from bdpl.scenarios.sampler import FX_DECIMALS, NO_REGIME, USD_DECIMALS, Paths, sample

SHOWN = ("fund_arrears", "stockout", "usd_blocked", "infeasible_decision")
SHOWN_LOSSES = ("max_arrears_bob", "unserved_share", "largest_rise_bob_per_l")
HEDGED_SHARE, CONTRACT_L = 0.5, 158_987.294928  # GEO-08 interface example: 42,000 US gallons a contract
PAYOUT_LAG = 30


class LikelihoodError(ValueError):
    pass


@dataclass(frozen=True)
class Geo:
    """Everything a worker needs."""

    plan: GeoPlan
    risk: Context

    @property
    def base_map(self) -> ReserveMap:
        return self.plan.reserves.maps[0]

    def world(self, months: int) -> exact.World:
        return exact.world(self.risk.plan, months)

    def lines(self, case: Case, w: exact.World, m: ReserveMap | None = None) -> Lines:
        start = self.risk.plan.start
        t = compose(case, self.plan.exposure, days(start.start, w.end))
        return lines(t, self.plan.baseline, self.plan.exposure, start.fx_bob_per_usd, np.array(w.litres, dtype=float), m or self.base_map,
                     self.plan.reserves.opening_musd)


def likelihood(weights: Sequence[float | None], losses: Sequence[float]) -> float:
    """A weighted mean, only when every weight was stated. Unweighted stress sets have no average (GEO-11)."""
    if not weights or any(w is None for w in weights):
        raise LikelihoodError("unweighted stress set: no probability, mean or CVaR exists; report the worst case and the breaches")
    if abs(sum(weights) - 1) > 1e-9:  # type: ignore[arg-type]
        raise LikelihoodError("stated weights must sum to one; they are never rescaled")
    return float(sum(w * x for w, x in zip(weights, losses, strict=True)))  # type: ignore[operator]


# --------------------------------------------------------------------------- atlas


def run_case(g: Geo, case: Case, arm_id: str, traced: bool) -> dict[str, Any]:
    """One tape and one rule through the accepted engines."""
    plan, start = g.risk.plan, g.risk.plan.start
    w = g.world(g.plan.months)
    ln = g.lines(case, w)
    arm = next(a for a in plan.arms if a.arm_id == arm_id)
    t, env, run, prog = physical.settle(w, ln, arm, g.plan.exposure, books=traced)
    first = min((on for on, _ in ln.tape.onsets), default=start.start)
    row: dict[str, Any] = {"case_id": case.case_id, "arm_id": arm_id, "tape_digest": ln.tape.digest(), "passes": run.passes,
                           "outcome": physical.outcome(run, prog, plan.monte_carlo.material_arrears_bob, first, 1 - float(plan.tax_rule.vat_rate)),
                           "decisions": [[d.cutoff_date, d.price_after] for d in run.decisions]}
    if not traced:
        return row
    rep = arm_report(t, env, run)
    row["failed_checks"] = [c["id"] for c in rep["checks"] if not c["passed"]]
    row["monthly"] = _monthly(ln, run)
    if not physical_channels(case):
        p = ln.paths()
        fr = physical.segment_frame(exact.frame(w), ln)
        _, tr = simulate(p, fr, arm, [len(ln.starts) - 1], trace=True)
        gap = lambda k, v: float(np.abs(tr[k][0] - np.array(v, dtype=float)).max())
        row["simulator"] = {"price_gap": gap("price", [r.price for r in run.rows]), "litres_gap": gap("sold", [r.sold for r in run.rows]),
                            "cash_gap_bob": gap("cash", [r.cash for r in run.rows]), "arrears_gap_bob": gap("arrears", [r.arrears for r in run.rows])}
    return row


def physical_channels(case: Case) -> bool:
    from bdpl.geo.contracts import PHYSICAL

    return any(x.channel in PHYSICAL or x.scope != ALL for e in case.events for x in e.effects)


def _monthly(ln: Lines, run: Any) -> list[dict[str, Any]]:
    out, dates = [], ln.tape.dates
    last = [i for i, d in enumerate(dates) if (d + timedelta(days=1)).day == 1]
    first = 0
    for k, i in enumerate(last):
        ds = run.supply.days[first:i + 1]
        out.append({"month": dates[i].replace(day=1).isoformat(), "state": LABELS[int(ln.tape.regime[i])], "diesel_usd_per_l": round(float(ln.costs.diesel[i]), 6),
                    "logistics_usd_per_l": round(float(ln.costs.logistics[i]), 6), "fx_bob_per_usd": round(float(ln.costs.fx[i]), 4),
                    "reserves_start_musd": round(float(ln.reserves[k]), 1), "daily_usd_limit": None if np.isnan(ln.quota[i]) else float(ln.quota[i]),
                    "price_bob_per_l": float(run.rows[i].price), "cost_net_bob_per_l": round(float(run.rows[i].cost), 4),
                    "fund_cash_bob": round(float(run.rows[i].cash)), "fund_arrears_bob": round(float(run.rows[i].arrears)),
                    "stock_l": float(ds[-1].close_l), "unserved_l": float(sum((d.requested_l - d.sold_l for d in ds), Decimal(0))),
                    "usd_gap": round(float(ds[-1].usd_gap), 2)})
        first = i + 1
    return out


def describe(g: Geo, case: Case) -> dict[str, Any]:
    """The tape on its own: what every rule faces."""
    w = g.world(g.plan.months)
    ln = g.lines(case, w)
    start = g.risk.plan.start
    c, limited = ln.costs, ~np.isnan(ln.quota)
    return {"case_id": case.case_id, "digest": ln.tape.digest(), "attribution": attribution(ln.tape, c, g.plan.baseline, g.plan.exposure,
                                                                                         start.fx_bob_per_usd, start.local_bob_per_l),
            "lowest_reserves_musd": float(np.nanmin(ln.reserves)), "days_with_usd_limit": int(limited.sum()), "days_without_usd": int((ln.quota == 0).sum()),
            "probability": None}


def channel_tape(g: Geo, case: Case) -> list[dict[str, Any]]:
    """What S09, S10 and S11 read: one row per segment, with the price a hedge would settle on."""
    ln = g.lines(case, g.world(g.plan.months))
    rows = []
    for i in ln.starts:
        c = ln.costs
        rows.append({"case_id": case.case_id, "from": ln.tape.dates[i].isoformat(), "diesel_usd_per_l": round(float(c.diesel[i]), 6),
                     "hedge_benchmark_usd_per_l": round(float(c.hedge_benchmark[i]), 6), "premium_usd_per_l": round(float(c.premium[i]), 6),
                     "logistics_usd_per_l": round(float(c.logistics[i]), 6), "fx_bob_per_usd": round(float(c.fx[i]), 4),
                     "daily_usd_limit": "" if np.isnan(ln.quota[i]) else int(ln.quota[i]),
                     "demand_change": float(ln.tape.get(Channel.DEMAND)[i])}
                    | {f"closed_{r.name}": float(ln.tape.get(Channel.ROUTE_CAPACITY, r.name)[i]) for r in g.plan.exposure.routes}
                    | {f"delay_days_{r.name}": int(ln.tape.get(Channel.LEAD_TIME, r.name)[i]) for r in g.plan.exposure.routes}
                    | {f"ineligible_{s.name}": float(ln.tape.get(Channel.SUPPLIER_CAPACITY, s.name)[i]) for s in g.plan.exposure.suppliers})
    return rows


def hedge_residual(g: Geo, case: Case) -> dict[str, Any]:
    """GEO-08 interface: a call at today's price pays on the hedge benchmark, late, on whole contracts.

    Arithmetic only. No premium, quote, margin or counterparty: those belong to S09.
    """
    ln = g.lines(case, g.world(g.plan.months))
    c, litres = ln.costs, g.risk.plan.start.litres_per_day * 30
    i = int(np.argmax(c.diesel))
    contracts = int(HEDGED_SHARE * litres // CONTRACT_L)
    covered = contracts * CONTRACT_L
    strike = float(c.hedge_benchmark[0])
    extra = float(c.diesel[i] - c.diesel[0]) * litres
    payout = max(float(c.hedge_benchmark[i]) - strike, 0) * covered
    on = ln.tape.dates[i]
    return {"case_id": case.case_id, "on": on.isoformat(), "extra_cost_usd": extra, "contracts": contracts, "covered_l": covered, "payout_usd": payout,
            "paid_on": (on + timedelta(days=PAYOUT_LAG)).isoformat(), "basis_loss_usd": float(c.diesel[i] - c.hedge_benchmark[i]) * covered,
            "uncovered_volume_usd": float(c.diesel[i] - c.diesel[0]) * (litres - covered), "unfunded_until_payout_usd": extra,
            "residual_usd": extra - payout}


# --------------------------------------------------------------------------- continuations (GEO-06)


def variant_case(v: Variant) -> Case:
    return Case(v.variant_id, DriverMode.DIRECT, (v.event,), 0, 0)


def continuations(plan: GeoPlan, cases: dict[str, Case], tapes: dict[str, Lines], rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Until two continuations differ, every rule must have decided the same."""
    by = {(r["case_id"], r["arm_id"]): r for r in rows}
    ids, arms = list(cases), sorted({r["arm_id"] for r in rows})
    pairs = []
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            x, y = tapes[a], tapes[b]
            same = np.isclose(x.costs.landed, y.costs.landed, atol=1e-12) & (np.nan_to_num(x.quota, nan=-1) == np.nan_to_num(y.quota, nan=-1))
            split = int(np.flatnonzero(~same)[0]) if not same.all() else len(same)
            on = x.tape.dates[split].isoformat() if split < len(same) else None
            early = lambda r: [d for d in r["decisions"] if on is None or d[0] < on]
            leaks = [arm for arm in arms if early(by[(a, arm)]) != early(by[(b, arm)])]
            pairs.append({"pair": [a, b], "differ_from": on, "shared_decisions": len(early(by[(a, arms[0])])), "leaks": leaks})
    return {"pairs": pairs, "passed": all(not p["leaks"] for p in pairs)}


# --------------------------------------------------------------------------- overlays


def overlay_paths(g: Geo, o: Overlay, p: Paths, months: int) -> tuple[Paths, np.ndarray]:
    """Ordinary paths with the events on top. (paths, liquid reserves at each month start)."""
    b, start = g.plan.baseline, g.risk.plan.start
    w = g.world(months)
    first = [i for i, d in enumerate(days(start.start, w.end)) if d.day == 1]
    all_days = days(start.start, w.end)
    t = compose(Case(o.overlay_id, DriverMode.DIRECT, o.events, 0, 0), g.plan.exposure, all_days)
    at = lambda c, s=ALL: t.get(c, s)[first]
    freight = sum(r.share * at(Channel.FREIGHT, r.name) for r in g.plan.exposure.routes)
    insurance = sum(r.share * at(Channel.INSURANCE, r.name) for r in g.plan.exposure.routes)
    base_lg = b.premium + b.freight + b.import_costs
    diesel = np.round(p.diesel * (1 + at(Channel.DIESEL)), USD_DECIMALS)
    lg = np.round(p.logistics * (1 + (b.premium * at(Channel.PREMIUM) + b.freight * freight + insurance) / base_lg), USD_DECIMALS)
    rate = np.round(p.fx * (1 + at(Channel.FX)), FX_DECIMALS)
    reserves, quota = np.full(p.diesel.shape, np.nan), p.quota
    if o.link:
        m = next(x for x in g.plan.reserves.maps if x.map_id == (o.reserve_map or g.base_map.map_id))
        n = np.diff([*first, len(all_days)])
        litres = np.add.reduceat(np.array(w.litres, dtype=float), first)
        reserves, limit = reserve_path(diesel + lg, litres, b.crude + b.crack + base_lg, n, at(Channel.USD_OUTFLOW), p.quota * n, m,
                                       o.opening_musd or g.plan.reserves.opening_musd)
        quota = np.fmin(p.quota, limit)
    return Paths(diesel, rate, quota, lg, p.regime), reserves


def overlay_frame(g: Geo, o: Overlay, f: Frame) -> Frame:
    return f if o.buffer_days is None else replace(f, supply=f.supply.model_copy(update={"buffer_days": o.buffer_days}))


def run_overlay_batch(g: Geo, o: Overlay, batch: int) -> dict[str, Any]:
    ctx, h = g.risk, g.plan.overlay_months
    cond = ctx.plan.condition(g.plan.overlay_condition)
    p = sample(cond, ctx.plan.start, ctx.history, ctx.book, ctx.plan.namespace, batch, ctx.plan.monte_carlo.batch)
    p = p.take(np.arange(len(p)), h + 1)
    digest = p.digest()
    q, reserves = overlay_paths(g, o, p, h + 1)
    fr = overlay_frame(g, o, exact.frame(g.world(h + 1)))
    keep = {}
    for a in ctx.plan.arms:
        m = simulate(q, fr, a, [h])[0][h]
        keep[a.arm_id] = {k: FAILURES[k](m) for k in SHOWN} | {k: LOSSES[k](m) for k in SHOWN_LOSSES}
    return {"digest": digest, "arms": keep, "limited": (~np.isnan(q.quota)).any(axis=1), "no_usd": (q.quota == 0).any(axis=1),
            "lowest": reserves.min(axis=1)}


def summarize_overlays(g: Geo, got: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    conf = g.risk.plan.monte_carlo.confidence
    join = lambda oid, arm, k: np.concatenate([b["arms"][arm][k] for b in got[oid]])
    out = []
    for o in g.plan.overlays:
        bs = got[o.overlay_id]
        row: dict[str, Any] = {"overlay_id": o.overlay_id, "title": o.title, "path_digests": [b["digest"] for b in bs],
                               "conditional_on": [e.event_id for e in o.events], "probability_of_event": None,
                               "share_of_paths_with_usd_limit": float(np.concatenate([b["limited"] for b in bs]).mean()),
                               "share_of_paths_with_no_usd": float(np.concatenate([b["no_usd"] for b in bs]).mean()),
                               "median_lowest_reserves_musd": float(np.median(np.concatenate([b["lowest"] for b in bs]))) if o.link else None, "arms": {}}
        for a in g.risk.plan.arms:
            r: dict[str, Any] = {k: metrics.share(join(o.overlay_id, a.arm_id, k), conf) for k in SHOWN}
            r |= {k: metrics.losses(join(o.overlay_id, a.arm_id, k), g.risk.plan.monte_carlo.tail_levels, conf) for k in SHOWN_LOSSES}
            r["paired_with_ordinary"] = {k: metrics.paired(join(o.overlay_id, a.arm_id, k), join("ORDINARY", a.arm_id, k)) for k in SHOWN[:2]}
            row["arms"][a.arm_id] = r
        out.append(row)
    return out


def linkage(g: Geo, ov: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Does it matter that war and dollar shortage come together? Shares against ordinary paths."""
    by = {o["overlay_id"]: o["arms"] for o in ov}
    rows = []
    for a in g.risk.plan.arms:
        for k in (*SHOWN[:2], "unserved_share"):  # two shares of paths and the mean share of litres not served
            s = {o: by[o][a.arm_id][k]["mean" if k == "unserved_share" else "share"] for o in ("ORDINARY", "WAR_UNLINKED", "WAR_ONLY", "SHORTAGE_ONLY", "LINKED")}
            war, short = s["WAR_ONLY"] - s["ORDINARY"], s["SHORTAGE_ONLY"] - s["ORDINARY"]
            rows.append({"arm_id": a.arm_id, "measure": k, **s, "sum_of_separate_effects": war + short, "effect_together": s["LINKED"] - s["ORDINARY"]})
    return rows


def weight_table(g: Geo, ov: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """GEO-11: stated, hypothetical weights of the linked crisis. No weight is preferred."""
    by = {o["overlay_id"]: o["arms"] for o in ov}
    return [{"arm_id": a.arm_id, "measure": k, "hypothetical_weight": w,
             "share": likelihood([1 - w, w], [by["ORDINARY"][a.arm_id][k]["share"], by["LINKED"][a.arm_id][k]["share"]])}
            for a in g.risk.plan.arms for k in SHOWN[:2] for w in g.plan.hypothetical_weights]


# --------------------------------------------------------------------------- reverse stress (GEO-11)

ONSET_MONTH = 3


def run_reverse(g: Geo, r: ReverseGrid) -> dict[str, Any]:
    """Every level and duration on the flat starting path. Monotonicity is checked, never assumed."""
    b, start, months = g.plan.baseline, g.risk.plan.start, g.plan.months
    w = g.world(months)
    fr = exact.frame(w)
    n = np.bincount(fr.month)
    cells = [(lv, k) for k in r.months for lv in r.levels]
    m = np.arange(months)
    on = np.array([(m >= ONSET_MONTH) & (m < ONSET_MONTH + k) for _, k in cells])
    level = np.array([lv for lv, _ in cells])[:, None]
    base_lg = b.premium + b.freight + b.import_costs
    diesel = np.round((b.crude + b.crack) * (1 + np.where(on, level, 0) * (r.vary == "DIESEL")), USD_DECIMALS)
    lg = np.full(diesel.shape, round(base_lg, USD_DECIMALS))
    out = np.where(on, level, 0) if r.vary == "USD_OUTFLOW" else np.where(on, r.fixed_outflow_musd, 0)
    quota = np.empty(diesel.shape)
    litres = np.bincount(fr.month, weights=fr.litres)
    for i in range(len(cells)):
        quota[i] = reserve_path(diesel[i:i + 1] + lg[i:i + 1], litres, b.crude + b.crack + base_lg, n, out[i], np.full((1, months), np.nan),
                                g.base_map, g.plan.reserves.opening_musd)[1][0]
    p = Paths(diesel, np.full(diesel.shape, start.fx_bob_per_usd), quota, lg, np.full(diesel.shape, NO_REGIME))
    rows = []
    for a in g.risk.plan.arms:
        got = simulate(p, fr, a, [months - 1])[0][months - 1]
        for k in SHOWN[:2]:
            hit = FAILURES[k](got).reshape(len(r.months), len(r.levels))
            for j, span in enumerate(r.months):
                idx = np.flatnonzero(hit[j])
                rows.append({"grid_id": r.grid_id, "arm_id": a.arm_id, "constraint": k, "months": span,
                             "smallest_tested_breach": float(r.levels[idx[0]]) if len(idx) else None,
                             "passes_above_it": [float(r.levels[i]) for i in range(idx[0], len(r.levels)) if not hit[j, i]] if len(idx) else []})
    return {"grid_id": r.grid_id, "title": r.title, "vary": r.vary, "largest_tested": r.levels[-1], "rows": rows}


# --------------------------------------------------------------------------- all together


def run_all(g: Geo) -> dict[str, Any]:
    arms = [a.arm_id for a in g.risk.plan.arms]
    s, d = g.plan.traced
    cases = [c for f in g.plan.families for c in expand(f)]
    variants = {v.variant_id: variant_case(v) for v in g.plan.variants}
    batch = g.risk.plan.monte_carlo.batch
    if g.plan.overlay_paths % batch:
        raise ValueError(f"overlay_paths must be a multiple of the S08 batch, {batch}")
    calm = Case("NO_EVENT", DriverMode.DIRECT, (), 0, 0)
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1), mp_context=get_context("spawn")) as pool:
        overlays = {o.overlay_id: [pool.submit(run_overlay_batch, g, o, b) for b in range(g.plan.overlay_paths // batch)] for o in g.plan.overlays}
        atlas = [pool.submit(run_case, g, c, a, (c.severity, c.duration) == (s, d)) for c in cases for a in arms]
        first = [pool.submit(run_case, g, calm, a, True) for a in arms]
        cont = [pool.submit(run_case, g, c, a, False) for c in variants.values() for a in arms]
        reverse = [pool.submit(run_reverse, g, r) for r in g.plan.reverse]
        tapes = [pool.submit(describe, g, c) for c in cases]
        ov = summarize_overlays(g, {k: [j.result() for j in v] for k, v in overlays.items()})
        rows, calm_rows, cont_rows = ([j.result() for j in x] for x in (atlas, first, cont))
        out = {"tapes": [j.result() for j in tapes], "reverse": [j.result() for j in reverse]}
    w = g.world(g.plan.months)
    lns = {k: g.lines(c, w) for k, c in variants.items()}
    mid = [c for c in cases if (c.severity, c.duration) == (s, d)]
    return out | {"no_event": calm_rows, "atlas": rows, "continuations": continuations(g.plan, variants, lns, cont_rows) | {"runs": cont_rows},
                  "overlays": ov, "linkage": linkage(g, ov), "weights": weight_table(g, ov),
                  "channel_tapes": [r for c in mid for r in channel_tape(g, c)],
                  "hedge_interface": [hedge_residual(g, c) for c in cases if c.case_id.startswith("GS05")]}


__all__ = ["Geo", "GeoEventSpec", "LikelihoodError", "likelihood", "run_all", "run_case", "run_reverse"]
