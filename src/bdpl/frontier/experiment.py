"""Every policy and contribution on the same paths; then limits, frontier, breaks and reverse stress.

Shares are conditional on a model and, for a crisis, on the crisis happening. They are never probabilities for Bolivia.
"""

from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from multiprocessing import get_context
from typing import Any

import numpy as np

from bdpl.frontier import kernel, select
from bdpl.frontier.contracts import FrontierPlan, Policy, World
from bdpl.frontier.worlds import Lab, crisis, flat, world_paths
from bdpl.risk import metrics
from bdpl.scenarios.sampler import Paths

DAYS_A_MONTH = 30.4375
MAIN = "MAIN"  # the setting of the plan, as opposed to a variant
_lab: Lab | None = None


def _start(lab: Lab) -> None:
    global _lab
    _lab = lab


@lru_cache(maxsize=2)
def _paths(world_id: str, batch: int) -> tuple[Paths, np.ndarray, np.ndarray]:
    return world_paths(_lab, next(w for w in _lab.plan.worlds if w.world_id == world_id), batch)


def run(lab: Lab, p: Paths, drain: np.ndarray, policy: Policy, contribution: float, variant: str | None, *, bottomless: bool = False, trace: bool = False):
    fund = kernel.Fund(contribution, max(contribution, lab.plan.base_target_bob), bottomless=bottomless)
    return kernel.simulate(p, lab.frame, policy, fund, lab.plan.setting_of(variant), lab.dollars(drain), lab.plan.months, big_rise=lab.plan.big_rise_bob, trace=trace)


def _med(x: np.ndarray, q: float = 0.5) -> float | None:
    return float(np.quantile(x, q)) if len(x) else None


def summarize(plan: FrontierPlan, r: dict[str, np.ndarray], contribution: float) -> dict[str, Any]:
    hit = r["first_break"] >= 0
    years = plan.months / 12
    share = metrics.share(hit, plan.confidence)
    unserved = r["unserved_l"] / r["requested_l"]
    return {"broken": share, "unserved_share": float(unserved.mean()), "unserved_share_se": float(unserved.std(ddof=1) / len(hit) ** 0.5),
            "dry_paths": float((r["dry_days"] > 0).mean()), "big_rises": float(r["big_rises"].mean() / years), "no_big_rise": float((r["big_rises"] == 0).mean()),
            "largest_rise": float(r["largest_rise"].mean()), "largest_rise_p50": _med(r["largest_rise"]), "largest_rise_p95": _med(r["largest_rise"], 0.95),
            "valve_never": float((r["valve"] + r["midmonth"] == 0).mean()), "mean_change": float((r["abs_change"] / plan.months).mean()), "average_price": float((r["paid_bob"] / (r["requested_l"] - r["unserved_l"])).mean()),
            "usd_bought_musd": float(r["usd_bought"].mean() / 1e6), "imported_ml": float(r["imported_l"].mean() / 1e6), "end_position_p50": _med(r["end_position"]),
            "end_position_p5": _med(r["end_position"], 0.05), "end_below_contribution": float((r["end_position"] < contribution).mean()),
            "end_position_usd_p50": _med(r["end_position_usd"]), "valve_months": float((r["valve"] + r["midmonth"]).mean() / years),
            "below_cost_max_p95": _med(r["below_cost_max"], 0.95), "max_arrears_mean_when_broken": float(r["max_arrears"][hit].mean()) if hit.any() else None}


def break_study(plan: FrontierPlan, p: Paths, onset: np.ndarray, r: dict[str, np.ndarray], whole: dict[str, np.ndarray]) -> dict[str, Any]:
    """When the fund first misses a payment, why, and what follows. ``whole``: the same rule if every claim were paid on time."""
    hit = r["first_break"] >= 0
    out: dict[str, Any] = {"paths": len(hit), "broken": int(hit.sum())}
    if not hit.any():
        return out
    day = r["first_break"][hit]
    m = np.minimum((day / DAYS_A_MONTH).astype(int), plan.months)
    rows = np.flatnonzero(hit)
    usd0, usd1 = (p.diesel + p.logistics)[rows, 0], (p.diesel + p.logistics)[rows, m]
    fx0, fx1 = p.fx[rows, 0], p.fx[rows, m]
    d_usd, d_fx = np.log(usd1 / usd0), np.log(fx1 / fx0)
    need_day = r["requested_l"] / (plan.months * DAYS_A_MONTH)
    extra = (r["unserved_l"] - whole["unserved_l"])[hit] / need_day[hit]
    hurt = extra > 0.5
    end = plan.months * DAYS_A_MONTH
    cleared = r["end_arrears"][hit] <= plan.material_bob
    dry = r["first_dry_after_break"][hit]
    out |= {"month_p10": _med(day, 0.1) / DAYS_A_MONTH, "month_p50": _med(day) / DAYS_A_MONTH, "month_p90": _med(day, 0.9) / DAYS_A_MONTH,
            "in_first_year": float((day < 365).mean()), "price_p50": _med(r["break_price"][hit]), "price_below_cost_p50": _med(r["break_gap"][hit]),
            "fuel_cost_change_p50": float(np.exp(_med(d_usd)) - 1), "fx_change_p50": float(np.exp(_med(d_fx)) - 1), "mostly_fuel": float((d_usd > d_fx).mean()),
            "warning_days_p50": _med((day - r["first_low"][hit])[r["first_low"][hit] >= 0]), "peak_arrears_p50": _med(r["max_arrears"][hit]),
            "months_owing_p50": _med(r["broken_days"][hit]) / DAYS_A_MONTH, "cleared_by_end": float(cleared.mean()),
            "days_to_shortage_p50": _med((dry - day)[(dry >= 0) & hurt]), "with_extra_shortage": float(hurt.mean()), "extra_days_without_fuel_mean": float(extra.mean()),
            "extra_days_without_fuel_p50_when_hurt": _med(extra[hurt]), "study_length_days": end}
    if (onset >= 0).any():
        out["months_after_crisis_starts_p50"] = _med((day / DAYS_A_MONTH - onset[hit])[day / DAYS_A_MONTH >= onset[hit]])
        out["before_the_crisis"] = float((day / DAYS_A_MONTH < onset[hit]).mean())
    return out


def _job(variant: str, world_id: str, policy_id: str) -> list[dict[str, Any]]:
    """One policy in one world: all contributions and batches."""
    lab, plan = _lab, _lab.plan
    policy, main = plan.policy(policy_id), variant == MAIN and world_id == plan.worlds[0].world_id
    batches = (plan.paths if main else plan.paths_side) // plan.batch
    amounts = plan.contributions_bob if main else plan.contributions_side_bob
    v = None if variant == MAIN else variant
    out = []
    for c in amounts:
        got = []
        for b in range(batches):
            p, drain, onset = _paths(world_id, b)
            r, _ = run(lab, p, drain, policy, c, v)
            got.append((p, onset, r))
        r = {k: np.concatenate([g[2][k] for g in got]) for k in got[0][2]}
        row = {"variant": variant, "world": world_id, "policy": policy_id, "contribution": c, **summarize(plan, r, c)}
        if variant == MAIN and c in plan.contributions_break_bob:
            whole = [run(lab, *_paths(world_id, b)[:2], policy, c, v, bottomless=True)[0] for b in range(batches)]
            w = {k: np.concatenate([x[k] for x in whole]) for k in r}
            p = Paths(*(np.vstack([getattr(g[0], f) for g in got]) for f in ("diesel", "fx", "quota", "logistics", "regime")))
            row["break_study"] = break_study(plan, p, np.concatenate([g[1] for g in got]), r, w)
            row["unserved_if_always_paid"] = float((w["unserved_l"] / w["requested_l"]).mean())
        out.append(row)
    return out


def _digests(world_id: str, batches: int) -> dict[str, Any]:
    got = [_paths(world_id, b) for b in range(batches)]
    net = np.vstack([((p.diesel + p.logistics) * p.fx + 0.8) / 0.87 for p, _, _ in got])
    jump = np.diff(net[:, :_lab.plan.months + 1], axis=1).max(axis=1)
    return {"world": world_id, "digests": [p.digest() for p, _, _ in got], "largest_monthly_cost_rise": {f"p{q}": float(np.quantile(jump, q / 100)) for q in (5, 25, 50, 75, 95)},
            "highest_cost_p50": float(np.median(net.max(axis=1)))}


# --------------------------------------------------------------------------- reverse stress and stories


def _reverse(policy_id: str) -> list[dict[str, Any]]:
    lab, r = _lab, _lab.plan.reverse
    cells = [(d, f, k) for k in r.months for d in r.levels for f in r.fx_levels]
    p, drain = flat(lab, np.array([c[0] for c in cells]), np.array([c[1] for c in cells]), np.array([c[2] for c in cells]), r.onset_month)
    out = []
    for c in lab.plan.contributions_break_bob:
        a, _ = run(lab, p, drain, lab.plan.policy(policy_id), c, None)
        hit = (a["first_break"] >= 0).reshape(len(r.months), len(r.levels), len(r.fx_levels))
        first = a["first_break"].reshape(hit.shape)
        rise = a["largest_rise"].reshape(hit.shape)
        for i, k in enumerate(r.months):
            low = lambda x, lv: float(lv[np.flatnonzero(x)[0]]) if x.any() else None
            out.append({"policy": policy_id, "contribution": c, "months": k, "fuel_rise_that_breaks": low(hit[i, :, 0], r.levels),
                        "fx_rise_that_breaks": low(hit[i, 0, :], r.fx_levels), "both_together": low(np.array([hit[i, j, j] for j in range(min(hit.shape[1:]))]), r.levels),
                        "day_of_break": [[None if x < 0 else int(x) for x in line] for line in first[i]], "largest_rise": [[round(float(x), 2) for x in line] for line in rise[i]]})
    return out


def story(lab: Lab, policy_id: str, onset: int = 3) -> dict[str, Any]:
    """The war with a dollar shortage on an otherwise flat path, month by month."""
    p, _ = flat(lab, np.zeros(1), np.zeros(1), np.ones(1), onset)
    w = next(x for x in lab.plan.worlds if x.overlay == "LINKED")
    q, drain = crisis(lab, lab.overlay(w.overlay), p, onset)
    a, tr = run(lab, q, drain[None, :], lab.plan.policy(policy_id), lab.plan.story_bob, None, trace=True)
    rows = []
    for m in range(lab.plan.months + 1):
        d = np.flatnonzero(lab.frame.month == m)
        z = d[-1]
        rows.append({"policy": policy_id, "month": m, "price": round(float(tr["price"][0, z]), 2),
                     "cost": round(float(((q.diesel + q.logistics)[0, m] * q.fx[0, m] + 0.8) / 0.87), 4), "fund_bob": round(float(tr["position"][0, z])),
                     "unpaid_bob": round(float(tr["arrears"][0, z])), "unserved_share": round(float((tr["ask"][0, d] - tr["sold"][0, d]).sum() / tr["ask"][0, d].sum()), 4),
                     "supplier_debt_usd": round(float(tr["debt"][0, z])), "daily_usd_limit": None if np.isinf(tr["limit"][0, z]) else float(tr["limit"][0, z])})
    return {"policy": policy_id, "contribution": lab.plan.story_bob, "first_break_day": int(a["first_break"][0]), "largest_rise": float(a["largest_rise"][0]), "monthly": rows}


# --------------------------------------------------------------------------- judgement


def judge(plan: FrontierPlan, rows: list[dict[str, Any]]) -> None:
    """Adds the pass or fail of each limit to every row, in place."""
    best: dict[tuple[str, str], float] = {}
    for r in rows:
        k = (r["variant"], r["world"])
        best[k] = min(best.get(k, 1.0), r["unserved_share"])
    for r in rows:
        r["extra_unserved"] = r["unserved_share"] - best[r["variant"], r["world"]]
        r["pays"] = r["broken"]["high"] < plan.limits.broken_share_max
        r["supplies"] = r["extra_unserved"] <= plan.limits.extra_unserved_max
        r["served_target"] = r["unserved_share"] <= 1 - plan.limits.served_min
        r["feasible"] = r["pays"] and r["supplies"]
        r["strictly_feasible"] = r["pays"] and r["served_target"]


def candidate(r: dict[str, Any], valid: bool | None = None) -> select.Candidate:
    return select.Candidate(f"{r['policy']}@{r['contribution'] / 1e9:g}", tuple(round(r[d], 9) for d in select.DIMENSIONS), r["feasible"] if valid is None else valid)


def required(plan: FrontierPlan, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Smallest contribution that keeps each rule paying: on ordinary paths, in every model, in every crisis."""
    out = []
    roles = {w.world_id: w.role for w in plan.worlds}
    for p in plan.policies:
        mine = [r for r in rows if r["policy"] == p.policy_id]
        row: dict[str, Any] = {"policy": p.policy_id}

        def need(sel, limit: float) -> float | None:
            xs = sorted((r["contribution"], r["broken"]["high"] < limit) for r in sel)
            return select.smallest_passing([x for x, _ in xs], [ok for _, ok in xs])

        base = [r for r in mine if r["variant"] == MAIN and r["world"] == plan.worlds[0].world_id]
        row["ordinary"] = need(base, plan.limits.broken_share_max)
        row["looser"] = {f"{x:g}": need(base, x) for x in plan.limits.looser}
        row["worlds"] = {w: need([r for r in mine if r["variant"] == MAIN and r["world"] == w], plan.limits.broken_share_max) for w in roles}
        row["variants"] = {v.variant_id: need([r for r in mine if r["variant"] == v.variant_id], plan.limits.broken_share_max) for v in plan.variants}
        worst = lambda xs: None if any(x is None for x in xs) else max(xs)
        row["every_model"] = worst([row["ordinary"], *(x for w, x in row["worlds"].items() if roles[w] == "MODEL")])
        row["every_crisis"] = worst([x for w, x in row["worlds"].items() if roles[w] == "CRISIS"])
        row["everywhere"] = worst([row["every_model"], row["every_crisis"], *row["variants"].values()])
        out.append(row)
    return out


def frontiers(plan: FrontierPlan, rows: list[dict[str, Any]]) -> dict[str, Any]:
    e = plan.epsilon
    eps = (e.unserved_share, e.big_rises, e.largest_rise, e.average_price, e.contribution)
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for r in rows:
        groups.setdefault((r["variant"], r["world"]), []).append(r)
    out = []
    orders = {"SHORTAGES_THEN_JUMPS": (0, 1, 3), "JUMPS_THEN_SHORTAGES": (1, 0, 3), "AVERAGE_PRICE_FIRST": (3, 0, 1)}
    for (v, w), rs in groups.items():
        f = select.frontier([candidate(r) for r in rs], eps)
        per = {}
        for c in sorted({r["contribution"] for r in rs}):
            ok = [candidate(r) for r in rs if r["contribution"] == c and r["feasible"]]
            per[f"{c / 1e9:g}"] = {"feasible": [x.name for x in ok], "first_by_order": {k: select.order_by(ok, o, eps) if ok else [] for k, o in orders.items()}}
        out.append({"variant": v, "world": w, **f, "feasible": sum(r["feasible"] for r in rs), "strictly_feasible": sum(r["strictly_feasible"] for r in rs), "by_contribution": per})
    return {"groups": out, "orders": {k: [select.DIMENSIONS[i] for i in o] for k, o in orders.items()}}


def robust(plan: FrontierPlan, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Does a rule with a contribution pass everywhere, and how far is it from the best passing rule with the same money?"""
    groups: dict[tuple[str, float], list[dict[str, Any]]] = {}
    for r in rows:
        if r["contribution"] in plan.contributions_side_bob:
            groups.setdefault((r["policy"], r["contribution"]), []).append(r)
    best: dict[tuple[str, str, float], dict[str, float]] = {}
    for r in rows:
        if r["feasible"]:
            b = best.setdefault((r["variant"], r["world"], r["contribution"]), {})
            for d in ("unserved_share", "big_rises", "average_price"):
                b[d] = min(b.get(d, np.inf), r[d])
    out = []
    for (p, c), rs in groups.items():
        gap = lambda d: max(r[d] - best[r["variant"], r["world"], c][d] for r in rs if r["feasible"]) if any(r["feasible"] for r in rs) else None
        out.append({"policy": p, "contribution": c, "cases": len(rs), "pays_in": sum(r["pays"] for r in rs), "supplies_in": sum(r["supplies"] for r in rs),
                    "passes_in": sum(r["feasible"] for r in rs), "fails": [f"{r['variant']}/{r['world']}" for r in rs if not r["feasible"]],
                    "worst_broken": max(r["broken"]["share"] for r in rs), "worst_gap": {d: gap(d) for d in ("unserved_share", "big_rises", "average_price")}})
    return out


def run_all(lab: Lab) -> dict[str, Any]:
    plan = lab.plan
    base = plan.worlds[0].world_id
    jobs = [(MAIN, w.world_id, p.policy_id) for w in plan.worlds for p in plan.policies] + [(v.variant_id, base, p.policy_id) for v in plan.variants for p in plan.policies]
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1), mp_context=get_context("spawn"), initializer=_start, initargs=(lab,)) as pool:
        futures = [pool.submit(_job, *j) for j in jobs]
        worlds = [pool.submit(_digests, w.world_id, (plan.paths if w.world_id == base else plan.paths_side) // plan.batch) for w in plan.worlds]
        reverse = [pool.submit(_reverse, p.policy_id) for p in plan.policies]
        rows = [r for f in futures for r in f.result()]
        out: dict[str, Any] = {"worlds": [f.result() for f in worlds], "reverse": [r for f in reverse for r in f.result()]}
    judge(plan, rows)
    return out | {"rows": rows, "required": required(plan, rows), "frontiers": frontiers(plan, rows), "robust": robust(plan, rows),
                  "stories": [story(lab, p) for p in plan.story_policies]}


__all__ = ["MAIN", "break_study", "candidate", "frontiers", "judge", "required", "robust", "run", "run_all", "story", "summarize"]
