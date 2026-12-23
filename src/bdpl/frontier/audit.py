"""Checks made inside every run: money and litres add up on whole paths, and the accepted S08 simulator agrees."""

from __future__ import annotations

from typing import Any

import numpy as np

from bdpl.frontier import kernel
from bdpl.frontier.contracts import Setting
from bdpl.frontier.experiment import run
from bdpl.frontier.worlds import Lab, world_paths
from bdpl.risk.kernel import simulate as s08
from bdpl.scenarios.sampler import Paths

ROWS = 200


def identities(lab: Lab, world: int, policy_id: str, contribution: float, variant: str | None) -> dict[str, Any]:
    p, drain, _ = world_paths(lab, lab.plan.worlds[world], 0)
    p, drain = p.take(np.arange(ROWS), None), drain[:ROWS]
    a, tr = run(lab, p, drain, lab.plan.policy(policy_id), contribution, variant, trace=True)
    s, terms = lab.plan.setting_of(variant), lab.frame.supply
    rate = p.fx[:, lab.frame.month[:tr["price"].shape[1]]]
    lag = 7
    claims = np.cumsum(tr["claim"], axis=1)
    due = np.hstack([np.zeros((ROWS, lag)), claims[:, :-lag]])
    unpaid = np.cumsum(tr["collected"], axis=1) - np.cumsum(tr["paid_out"], axis=1) - due  # what fell due and was not paid
    base = s.need_l_per_day - s.home_l_per_day
    opening = base * (s.stock_days + terms.lead_time_days)
    litres = opening + np.cumsum(tr["order"], axis=1) - np.cumsum(tr["sold"], axis=1) - tr["stock"] - tr["sea"]
    gaps = {"unpaid_claims_bob": float(np.abs(unpaid - tr["arrears"]).max()), "litres": float(np.abs(litres).max()),
            "stock_below_zero_l": float(max(-tr["stock"].min(), 0)), "fund_cash_below_zero_bob": float(max(-tr["cash"].min(), 0)),
            "fund_usd_below_zero": float(max(-tr["fund_usd"].min(), 0)), "sold_above_asked_l": float(max((tr["sold"] - tr["ask"]).max(), 0))}
    if not s.fund_usd_share:  # one currency: what is left is the contribution plus what came in less what went out
        gaps["fund_cash_bob"] = float(np.abs(contribution + np.cumsum(tr["collected"] - tr["paid_out"], axis=1) - tr["cash"]).max())
    quota = tr["bought"] - tr["limit"]
    if not s.fund_usd_share:
        gaps["usd_above_daily_limit"] = float(max(quota.max(), 0))
    gaps["debt_above_line_usd"] = float(max((tr["debt"] - s.credit_limit_usd).max(), 0))
    return {"world": lab.plan.worlds[world].world_id, "policy": policy_id, "contribution": contribution, "variant": variant or "MAIN", "paths": ROWS,
            "largest_rate": float(rate.max()), "gaps": gaps}


def against_s08(lab: Lab, policy_id: str) -> dict[str, Any]:
    """With S08's demand, no price response, no dollar limit and wide credit, price and fund must match S08 wherever every litre is served."""
    plan, g = lab.plan, lab.geo
    p, drain, _ = world_paths(lab, plan.worlds[0], 0)
    p = p.take(np.arange(ROWS), None)
    p = Paths(p.diesel, p.fx, np.full(p.quota.shape, np.nan), p.logistics, p.regime)
    policy, seed = plan.policy(policy_id), plan.base_target_bob
    s = Setting(need_l_per_day=float(g.risk.plan.start.litres_per_day), home_l_per_day=0, elasticity=0, credit_limit_usd=1e12, credit_used=0,
                stock_days=lab.frame.supply.buffer_days)
    dollars = kernel.Dollars(g.plan.reserves.maps[0], 1e12, drain[:ROWS], lab.base_landed)
    a, tr = kernel.simulate(p, lab.frame, policy, kernel.Fund(seed, seed), s, dollars, plan.months, trace=True)
    arm = next(x for x in g.risk.plan.arms if x.arm_id == "PASS_THROUGH")
    arm = arm.model_copy(update={"arm_id": policy_id, "controller": policy.controller})
    b, old = s08(p, lab.frame, arm, [plan.months], trace=True)
    n = tr["price"].shape[1]
    served = (a["dry_days"] == 0) & (b[plan.months]["stockout_days"] == 0)
    gap = lambda k, o: float(np.abs(tr[k][served] - old[o][served][:, :n]).max())
    return {"policy": policy_id, "paths": ROWS, "compared": int(served.sum()), "price_gap": gap("price", "price"), "fund_cash_gap_bob": gap("cash", "cash"),
            "unpaid_gap_bob": gap("arrears", "arrears"), "position_gap_bob": gap("position", "position")}


def audit(lab: Lab) -> dict[str, Any]:
    plan = lab.plan
    last = len(plan.worlds) - 1
    picks = [(0, p.policy_id, plan.base_target_bob, None) for p in plan.policies] + [(last, p.policy_id, 0.0, None) for p in plan.policies]
    picks += [(last, plan.policies[-1].policy_id, plan.base_target_bob, v.variant_id) for v in plan.variants]
    plain = [p.policy_id for p in plan.policies if p.valve is None and p.average_months == 1 and p.coverage == 1]
    return {"identities": [identities(lab, *x) for x in picks], "against_s08": [against_s08(lab, p) for p in plain]}


__all__ = ["against_s08", "audit", "identities"]
