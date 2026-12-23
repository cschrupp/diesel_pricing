"""The S09 experiment: the same extra money as a hedge, as dollars, as bolivianos in the fund, or with the importer.

Every programme meets the same S08 paths under the same pricing rule, so differences are paired. A share
is conditional on its model and, for a crisis, on the crisis. None is a probability for Bolivia.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from decimal import Decimal
from multiprocessing import get_context
from typing import Any

import numpy as np

from bdpl.geo import physical
from bdpl.geo import shocks
from bdpl.geo.contracts import Channel
from bdpl.geo.experiment import Geo, overlay_paths, physical_channels
from bdpl.hedge import exact as hx
from bdpl.hedge import quotes as hq
from bdpl.hedge.account import attribution
from bdpl.hedge.contracts import Crisis, HedgePlan, Instrument, Place, Programme
from bdpl.hedge.kernel import Months, simulate
from bdpl.policies.calendar import days
from bdpl.policies.stabilize.contracts import Arm, Funding, SupplyTerms
from bdpl.risk import exact as rx
from bdpl.risk import metrics
from bdpl.risk.experiment import Context, path_of
from bdpl.risk.kernel import Frame
from bdpl.scenarios.contracts import StressTape
from bdpl.scenarios.sampler import Paths, sample, stress_paths

TAIL = 0.95
MEASURES = ("fund_arrears", "arrears_tail_bob", "unserved_share", "unserved_tail")
KEPT = ("premium", "fees", "payouts", "margin_result", "seller_loss", "sold_for_claims", "sold_for_imports", "usd_days", "calls_unmet", "unpaid_usd",
        "covered_l", "sold_l_covered_months", "overhedged_l", "peak_collateral", "end_usd", "collected", "paid", "to_fund_bob", "refused_months",
        "end_position", "end_rate", "end_fund_cash", "end_importer_bob")


@dataclass(frozen=True)
class Lab:
    """Everything a worker needs."""

    plan: HedgePlan
    risk: Context
    geo: Geo
    basis: hq.Basis
    quotes: hq.Quotes

    @property
    def arms(self) -> list[Arm]:
        by = {a.arm_id: a for a in self.risk.plan.arms}
        return [by[i] for i in self.plan.arms]

    def programme(self, pid: str) -> Programme:
        return next(p for p in self.plan.programmes if p.programme_id == pid)

    @property
    def capital_bob(self) -> Decimal:
        return Decimal(str(self.plan.terms.capital_usd)) * Decimal(str(self.risk.plan.start.fx_bob_per_usd))


def placed(lab: Lab, arm: Arm, supply: SupplyTerms, g: Programme) -> tuple[Arm, SupplyTerms, float]:
    """(arm, import terms, USD in the account) once the extra money is where the programme puts it."""
    if g.place is Place.FUND_BOB:
        extra = Funding(on=lab.risk.plan.start.start, amount_bob=lab.capital_bob, authorization="S09: the same money, in the fund")
        if arm.fund.funding:
            one = arm.fund.funding[0]
            extra = one.model_copy(update={"amount_bob": one.amount_bob + lab.capital_bob})
        return arm.model_copy(update={"fund": arm.fund.model_copy(update={"funding": (extra,)})}), supply, 0.0
    if g.place is Place.IMPORTER_BOB:
        return arm, supply.model_copy(update={"opening_cash_bob": supply.opening_cash_bob + lab.capital_bob}), 0.0
    return arm, supply, lab.plan.terms.capital_usd if g.place is Place.USD else 0.0


def judge(lab: Lab, p: Paths, bench: np.ndarray, frame: Frame, months: Months, arm: Arm, g: Programme) -> dict[str, np.ndarray]:
    a2, sup, usd = placed(lab, arm, frame.supply, g)
    m, _, _ = simulate(p, bench, replace(frame, supply=sup), months, a2, g.mandate, lab.plan.terms, lab.quotes, usd)
    return {"fund_arrears": m["arrears_days"] > 0, "stockout": m["stockout_days"] > 0, "unserved_share": m["unserved_l"] / m["requested_l"],
            "max_arrears_bob": m["max_arrears"], "largest_rise": m["max_rise"]} | {k: m[k] for k in KEPT}


# --------------------------------------------------------------------------- batches


def run_condition(lab: Lab, cid: str, batch: int) -> dict[str, Any]:
    ctx, n = lab.risk, lab.plan.months + 1
    c, size = ctx.plan.condition(cid), ctx.plan.monte_carlo.batch
    p = sample(c, ctx.plan.start, ctx.history, ctx.book, ctx.plan.namespace, batch, size).take(np.arange(size), n)
    bench = p.diesel * hq.ratio_paths(lab.basis, c, ctx.book, ctx.plan.namespace, batch, size, ctx.plan.start.months)[:, :n]
    w = rx.world(ctx.plan, n, c.annual_demand_growth)
    fr = rx.frame(w)
    mo = Months.of(days(w.months[0], w.end), fr.litres)
    use = [g for g in lab.plan.programmes if g.from_reserves and (g.core or cid == lab.plan.base_condition)]
    return {"digest": p.digest(), "runs": {(a.arm_id, g.programme_id): judge(lab, p, bench, fr, mo, a, g) for a in lab.arms for g in use}}


def crisis_benchmark(lab: Lab, k: Crisis, first: list[int], all_days: list) -> np.ndarray:
    """Factor on the hedge benchmark, month by month, when only part of the diesel rise reaches it."""
    o = next(x for x in lab.geo.plan.overlays if x.overlay_id == k.overlay)
    t = shocks.compose(shocks.Case(o.overlay_id, shocks.DriverMode.DIRECT, o.events, 0, 0), lab.geo.plan.exposure, all_days)
    rise = t.get(Channel.DIESEL)[first]
    return (1 + rise * k.benchmark_share) / (1 + rise)


def run_crisis(lab: Lab, k: Crisis, batch: int) -> dict[str, Any]:
    """The S08-GEO overlay. Dollars put aside at the start are dollars the central bank no longer has."""
    ctx, n = lab.risk, lab.plan.months + 1
    c, size = ctx.plan.condition(lab.geo.plan.overlay_condition), ctx.plan.monte_carlo.batch
    p = sample(c, ctx.plan.start, ctx.history, ctx.book, ctx.plan.namespace, batch, size).take(np.arange(size), n)
    ratio = hq.ratio_paths(lab.basis, c, ctx.book, ctx.plan.namespace, batch, size, ctx.plan.start.months)[:, :n]
    w = lab.geo.world(n)
    fr, all_days = rx.frame(w), days(w.months[0], w.end)
    mo = Months.of(all_days, fr.litres)
    o = next(x for x in lab.geo.plan.overlays if x.overlay_id == k.overlay)
    full = o.opening_musd or lab.geo.plan.reserves.opening_musd
    q = {taken: overlay_paths(lab.geo, o.model_copy(update={"opening_musd": full - taken * lab.plan.terms.capital_usd / 1e6}), p, n)[0]
         for taken in (False, True)}
    f = crisis_benchmark(lab, k, list(mo.first), all_days)
    out = {}
    for g in (g for g in lab.plan.programmes if g.core):
        x = q[g.place is Place.USD and g.from_reserves]
        for a in lab.arms:
            out[(a.arm_id, g.programme_id)] = judge(lab, x, x.diesel * ratio * f, fr, mo, a, g)
    return {"digest": p.digest(), "runs": out}


# --------------------------------------------------------------------------- summaries


def tail_scores(x: np.ndarray, alpha: float = TAIL) -> np.ndarray:
    """Per-path scores whose mean is the CVaR, so a paired difference of tails has a plain standard error."""
    var, _ = metrics.tail(np.sort(x), alpha)
    return var + np.maximum(x - var, 0) / (1 - alpha)


def scores(r: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    return {"fund_arrears": r["fund_arrears"].astype(float), "arrears_tail_bob": tail_scores(r["max_arrears_bob"]), "unserved_share": r["unserved_share"],
            "unserved_tail": tail_scores(r["unserved_share"])}


def difference(a: np.ndarray, b: np.ndarray, limit: float) -> dict[str, Any]:
    """This minus other on the same paths. Lower is better for every measure."""
    d = a - b
    mean, se = float(d.mean()), float(d.std(ddof=1) / np.sqrt(len(d)))
    return {"difference": mean, "standard_error": se, "verdict": "BETTER" if mean < -limit * se else "WORSE" if mean > limit * se else "NO_DIFFERENCE"}


def summarize(lab: Lab, parts: Sequence[dict[str, Any]]) -> dict[str, Any]:
    conf, limit, T = lab.risk.plan.monte_carlo.confidence, lab.plan.retention.standard_errors, lab.plan.terms
    keys = list(parts[0]["runs"])
    runs = {k: {f: np.concatenate([x["runs"][k][f] for x in parts]) for f in parts[0]["runs"][k]} for k in keys}
    sc = {k: scores(r) for k, r in runs.items()}
    out: dict[str, Any] = {"path_digests": [x["digest"] for x in parts], "arms": {}}
    first = lab.plan.programmes[0].programme_id
    for (arm, pid), r in runs.items():
        g = lab.programme(pid)
        s = sc[(arm, pid)]
        mean = lambda f: float(r[f].mean())
        row: dict[str, Any] = {"fund_arrears": metrics.share(r["fund_arrears"], conf), "stockout": metrics.share(r["stockout"], conf),
                               "unserved_share": mean("unserved_share"), "unserved_tail": float(s["unserved_tail"].mean()),
                               "arrears_tail_bob": float(s["arrears_tail_bob"].mean()), "mean_largest_rise_bob_per_l": mean("largest_rise")}
        worth = r["end_position"] + r["end_usd"] * r["end_rate"] + r["end_importer_bob"]
        base = runs[(arm, first)]
        row["money_left_bob_vs_none"] = float((worth - base["end_position"] - base["end_importer_bob"]).mean())
        if g.place is Place.USD:
            net = r["premium"] + r["fees"] - r["payouts"] - r["margin_result"]
            row["account"] = {k: mean(k) for k in ("premium", "fees", "payouts", "margin_result", "seller_loss", "sold_for_claims", "sold_for_imports",
                                                   "end_usd", "unpaid_usd", "peak_collateral")} | {
                "net_cost_usd": float(net.mean()), "net_cost_p95_usd": float(np.quantile(net, 0.95)), "net_cost_p5_usd": float(np.quantile(net, 0.05)),
                "share_with_unmet_margin_call": float((r["calls_unmet"] > 0).mean()), "peak_collateral_p95_usd": float(np.quantile(r["peak_collateral"], 0.95)),
                "share_of_covered_litres_overhedged": float(r["overhedged_l"].sum() / max(r["covered_l"].sum(), 1.0)),
                "share_of_paths_overhedged": float((r["overhedged_l"] > 0).mean()),
                "share_of_paths_with_fewer_contracts_than_wanted": float((r["refused_months"] > 0).mean())}
        if g.mandate:
            row["against"] = {o: {m: difference(s[m], sc[(arm, o)][m], limit) for m in MEASURES} for o in lab.plan.retention.against}
        row["bridge_bob"] = bridge(lab, arm, g, r)
        if pid == "USD_RESERVE":
            used = r["usd_days"]
            days_ = 30.4375 * (lab.plan.months + 1)
            drawn = r["sold_for_claims"] + r["sold_for_imports"]
            row["as_credit"] = {"drawn_usd": float(drawn.mean()), "interest_usd": float(T.credit_rate * used.mean() / 360),
                                "commitment_fee_usd": float(T.commitment_rate * (T.capital_usd * days_ - used.mean()) / 360),
                                "debt_at_end_usd": float((drawn + T.credit_rate * used / 360 + T.commitment_rate * (T.capital_usd * days_ - used) / 360).mean()),
                                "share_of_paths_using_it": float((drawn > 0).mean()), "share_using_all": float((drawn > 0.999 * T.capital_usd).mean())}
        out["arms"].setdefault(arm, {})[pid] = row
    return out


def bridge(lab: Lab, arm: str, g: Programme, r: dict[str, np.ndarray]) -> dict[str, float]:
    """CHV-07: whose money kept the fund going. Mean over paths; the lines add up to the closing cash."""
    seed = float(sum(f.amount_bob for a in lab.arms if a.arm_id == arm for f in a.fund.funding))
    fx0 = lab.risk.plan.start.fx_bob_per_usd
    extra = float(lab.capital_bob) if g.place is Place.FUND_BOB else 0.0
    sold = float((r["sold_for_claims"] + r["sold_for_imports"]).mean()) * fx0
    got = float(r["to_fund_bob"].mean())
    out = {"treasury_seed": seed, "extra_treasury_bob": extra, "collected_from_consumers": float(r["collected"].mean()), "usd_account_at_starting_rate": sold,
           "exchange_rate_gain_on_usd": got - sold, "claims_paid": -float(r["paid"].mean()), "closing_cash": float(r["end_fund_cash"].mean())}
    out["unexplained"] = sum(v for k, v in out.items() if k != "closing_cash") - out["closing_cash"]
    return out


def retention(lab: Lab, base: dict[str, Any], others: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Apply the rule fixed beforehand. REJECT is a result about these hypothetical quotes, not about every hedge."""
    rows = []
    for arm, ps in base["arms"].items():
        for pid, row in ps.items():
            if "against" not in row:
                continue
            why = []
            for o, ms in row["against"].items():
                v = [x["verdict"] for x in ms.values()]
                if "BETTER" not in v:
                    why.append(f"no measure better than {o}")
                why += [f"{m} worse than {o}" for m, x in ms.items() if x["verdict"] == "WORSE"]
            for cid, s in others.items():
                got = s["arms"][arm].get(pid)
                if got is None:
                    continue
                why += [f"{m} worse than {o} in {cid}" for o, ms in got["against"].items() for m, x in ms.items() if x["verdict"] == "WORSE"]
            tested = [c for c, s in others.items() if pid in s["arms"][arm]]
            rows.append({"arm_id": arm, "programme_id": pid, "decision": "REJECT" if why else "KEEP" if tested else "NOT_DECIDED",
                         "reasons": why, "other_conditions_tested": tested})
    return rows


# --------------------------------------------------------------------------- single paths


def one_path(lab: Lab, name: str, p: Paths, bench: np.ndarray, w: rx.World, arm: Arm, g: Programme, engines: bool, *, frame: Frame | None = None,
             months: Months | None = None, quota: np.ndarray | None = None, tape: Any = None) -> dict[str, Any]:
    """One path month by month, and settled again by the exact engines if asked."""
    fr = frame or rx.frame(w)
    dates = days(w.months[0], w.end)
    mo = months or Months.of(dates, fr.litres)
    a2, sup, usd = placed(lab, arm, fr.supply, g)
    fr = replace(fr, supply=sup)
    m, tr, td = simulate(p, bench, fr, mo, a2, g.mandate, lab.plan.terms, lab.quotes, usd, trace=True)
    row: dict[str, Any] = {"name": name, "arm_id": arm.arm_id, "programme_id": g.programme_id, "path_digest": p.digest(),
                           "outcome": {"fund_missed_payment": bool(m["arrears_days"][0] > 0), "max_arrears_bob": float(m["max_arrears"][0]),
                                       "unserved_share": float(m["unserved_l"][0] / m["requested_l"][0]), "end_usd": float(m["end_usd"][0]),
                                       **{k: float(m[k][0]) for k in ("premium", "payouts", "margin_result", "sold_for_claims", "sold_for_imports", "calls_unmet",
                                                                      "unpaid_usd", "overhedged_l", "peak_collateral")}},
                           "monthly": monthly(p, bench, fr, mo, tr, td, w)}
    if engines and usd:
        ht = hx.hedge_tape(f"{name}.{arm.arm_id}.{g.programme_id}"[:64], dates, p, bench, fr.month, mo, g.mandate, lab.plan.terms, lab.quotes, usd, td, tr,
                           source="S09: explicit one-off treasury transfer (scenario)")
        account = hx.run_tape(ht)
        ct = tape or rx.tape(w, p, 0, [a2], name, name)
        env = rx.scenario_environment(w, ct)
        row["exact"] = hx.settle(ct, env, a2, account, p.quota[0][fr.month] if quota is None else quota, tr)
    return row


def monthly(p: Paths, bench: np.ndarray, fr: Frame, mo: Months, tr: dict[str, np.ndarray], td: Any, w: rx.World) -> list[dict[str, Any]]:
    out, last = [], [*[x - 1 for x in mo.first[1:]], fr.days - 1]
    bought: dict[int, float] = {}
    for x in td.rows:
        bought[int(mo.of_day[x[0]])] = bought.get(int(mo.of_day[x[0]]), 0) + x[2]
    for k, (i, j) in enumerate(zip(mo.first, last)):
        c, span = fr.month[i], slice(i, j + 1)
        s = lambda f: float(tr[f][0, span].sum())
        out.append({"month": w.months[k].isoformat(), "diesel_usd_per_l": float(p.diesel[0, c]), "hedge_benchmark_usd_per_l": round(float(bench[0, c]), 6),
                    "fx_bob_per_usd": float(p.fx[0, c]), "daily_usd_limit": "" if np.isnan(p.quota[0, c]) else float(p.quota[0, c]),
                    "price_bob_per_l": round(float(tr["price"][0, j]), 2), "fund_cash_bob": round(float(tr["cash"][0, j])),
                    "fund_arrears_bob": round(float(tr["arrears"][0, j])), "unserved_l": round(float((fr.litres[span] - tr["sold"][0, span]).sum())),
                    "contracts_bought": bought.get(k, 0.0), "usd_cash": round(float(tr["usd_cash"][0, j]), 2), "usd_collateral": round(float(tr["collateral"][0, j]), 2),
                    "usd_payouts_due": round(float(tr["receivable"][0, j]), 2), "usd_sold_for_claims": round(s("for_claims"), 2),
                    "usd_sold_for_imports": round(s("for_imports"), 2), "usd_unpaid": round(float(tr["unpaid"][0, j]), 2)})
    return out


def stress_tape(lab: Lab, t: StressTape, arm: Arm, g: Programme) -> dict[str, Any]:
    """A deterministic S08 tape. Tapes that replay history use that month's own New York price."""
    ctx, n = lab.risk, min(lab.plan.months + 1, t.months)
    p = stress_paths(t, ctx.plan.start, ctx.history).take(np.array([0]), n)
    ratio = np.full((1, n), lab.basis.now)
    if t.history_from:
        i = lab.basis.months.index(t.history_from)
        ratio = lab.basis.ratio[i:i + n][None, :]
    return one_path(lab, t.tape_id, p, p.diesel * ratio, rx.world(ctx.plan, n), arm, g, True)


def random_path(lab: Lab, i: int, arm: Arm, g: Programme) -> dict[str, Any]:
    ctx, n = lab.risk, lab.plan.months + 1
    c, size = ctx.plan.condition(lab.plan.base_condition), ctx.plan.monte_carlo.batch
    p = path_of(ctx, c, i, n)
    r = hq.ratio_paths(lab.basis, c, ctx.book, ctx.plan.namespace, i // size, size, ctx.plan.start.months)[[i % size], :n]
    return one_path(lab, f"{c.condition_id}_{i}", p, p.diesel * r, rx.world(ctx.plan, n, c.annual_demand_growth), arm, g, True)


# --------------------------------------------------------------------------- GEO-08 and GEO-09


def payoff_per_l(kind: Instrument, benchmark: float, forward: float, call_strike: float, put_strike: float) -> float:
    """What a trade held to its month returned per litre, premium apart. Negative when we paid."""
    if kind is Instrument.FUTURES:
        return benchmark - forward
    return max(benchmark - call_strike, 0) - (max(put_strike - benchmark, 0) if kind is Instrument.COLLAR else 0)


def geo_case(lab: Lab, case_id: str, arm_id: str, pid: str) -> dict[str, Any]:
    """One atlas case, hedged: what the hedge returned, what it missed, and the fuel it could not replace.

    Cases that change prices, dollars and the hedge benchmark only are integrated: payouts reach the fund
    and everything is settled again by the exact engines. Cases that lose cargoes or demand are audited:
    the hedge is bought against the published plan, and set against the litres the unhedged engines served.
    """
    g, prog = lab.geo, lab.programme(pid)
    case = next(c for f in g.plan.families for c in shocks.expand(f) if c.case_id == case_id)
    arm = next(a for a in lab.arms if a.arm_id == arm_id)
    w, start = g.world(g.plan.months), g.risk.plan.start
    taken = lab.plan.terms.capital_usd / 1e6 if prog.from_reserves and prog.place is Place.USD else 0.0
    t = shocks.compose(case, g.plan.exposure, days(start.start, w.end))
    ln = shocks.lines(t, g.plan.baseline, g.plan.exposure, start.fx_bob_per_usd, np.array(w.litres, dtype=float), g.base_map,
                      g.plan.reserves.opening_musd - taken)
    fr = physical.segment_frame(rx.frame(w), ln)
    mo = Months.of(list(t.dates), fr.litres)
    p = ln.paths()
    c = ln.costs
    # GEO tapes give the hedge benchmark apart from the local price; New York's usual ratio applies to it.
    bench = (c.hedge_benchmark[list(ln.starts)] * lab.basis.now)[None, :]
    loses_cargo = physical_channels(case)
    run = one_path(lab, case_id, p, bench, w, arm, prog, not loses_cargo, frame=fr, months=mo, quota=ln.quota, tape=physical.control_tape(w, ln, arm))
    a2, sup, usd = placed(lab, arm, fr.supply, prog)
    _, _, td = simulate(p, bench, replace(fr, supply=sup), mo, a2, prog.mandate, lab.plan.terms, lab.quotes, usd, trace=True)
    lots = {x[1]: x for x in td.rows}
    first = list(mo.first)
    served = None
    if loses_cargo:
        _, _, book, _ = physical.settle(w, ln, arm, g.plan.exposure, books=False)
        served = np.add.reduceat(np.array([float(d.sold_l) for d in book.supply.days]), first)
        asked = np.add.reduceat(np.array([float(d.requested_l) for d in book.supply.days]), first)
    k = int(np.argmax([c.landed[i] * c.fx[i] for i in first]))
    i, D = first[k], lambda x: Decimal(repr(float(x)))
    x = lots.get(k)
    litres = float(mo.litres[k] if served is None else served[k])
    covered = td.held.get(k, 0.0)
    pay = covered * payoff_per_l(prog.mandate.instrument, float(bench[0, ln.segment[i]]), *x[3:6]) if x else 0.0
    ny = lambda j: float(c.hedge_benchmark[j] * lab.basis.now)
    side = lambda j: {"benchmark": D(ny(j)), "basis": D(c.diesel[j] - ny(j)), "logistics": D(c.logistics[j]), "fx": D(c.fx[j])}
    att = attribution(D(litres), D(covered), side(0), side(i), D(pay))
    over = [max(td.held.get(e, 0.0) - (served if served is not None else mo.litres)[e], 0) for e in lots]
    return {"case_id": case_id, "arm_id": arm_id, "programme_id": pid, "integrated": not loses_cargo, "outcome": run["outcome"], "exact": run.get("exact"),
            "dearest_month": w.months[k].isoformat(), "covered_l": covered, "imported_l": litres, "parts_bob": {n: float(v) for n, v in att.items()},
            "months_covered": len(lots), "months_overhedged": int(sum(v > 0 for v in over)), "overhedged_l": float(sum(over)),
            "unserved_l": float((asked - served).sum()) if loses_cargo else run["outcome"]["unserved_share"] * float(mo.litres.sum()),
            "monthly": run["monthly"]}


# --------------------------------------------------------------------------- all together


def run_all(lab: Lab) -> dict[str, Any]:
    plan, size = lab.plan, lab.risk.plan.monte_carlo.batch
    if plan.paths % size:
        raise ValueError(f"paths must be a multiple of the S08 batch, {size}")
    batches = range(plan.paths // size)
    tapes = [t for t in lab.risk.plan.stress if t.tape_id in plan.stress] + list(plan.extra_stress)
    core = [g for g in plan.programmes if g.core and g.from_reserves]
    hedged = [g for g in core if g.place is Place.USD]
    ids = [plan.base_condition, *plan.conditions]
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1), mp_context=get_context("spawn")) as pool:
        cj = {c: [pool.submit(run_condition, lab, c, b) for b in batches] for c in ids}
        kj = {k.crisis_id: [pool.submit(run_crisis, lab, k, b) for b in batches] for k in plan.crises}
        sj = [pool.submit(stress_tape, lab, t, a, g) for t in tapes for a in lab.arms[:2] for g in core]
        pj = [pool.submit(random_path, lab, i, a, g) for i in plan.exact_paths for a in lab.arms for g in hedged]
        gj = [pool.submit(geo_case, lab, x.case_id, x.arm_id, g.programme_id) for x in plan.geo_checks for g in hedged if g.mandate]
        conditions = {c: summarize(lab, [j.result() for j in js]) for c, js in cj.items()}
        crises = {c: summarize(lab, [j.result() for j in js]) for c, js in kj.items()}
        stress, paths, geo = [j.result() for j in sj], [j.result() for j in pj], [j.result() for j in gj]
    base = conditions[plan.base_condition]
    return {"conditions": conditions, "crises": crises, "stress": stress, "paths": paths, "geo_checks": geo,
            "retention": retention(lab, base, {c: conditions[c] for c in plan.conditions})}


__all__ = ["Lab", "MEASURES", "difference", "geo_case", "one_path", "placed", "random_path", "retention", "run_all", "run_condition", "run_crisis",
           "stress_tape", "summarize", "tail_scores"]
