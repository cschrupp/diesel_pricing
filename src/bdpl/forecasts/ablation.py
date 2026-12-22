"""E43 / H04: the same S06 controller with and without an anchor, on the same tapes.

S06 is used unmodified. Its decision rule takes the net cost of each known day for the funding test
and, separately, a per-litre transfer that shifts only the published reference (written for the
corridor). :class:`AnchoredCostDay` uses that hook: the target price follows the anchored
reference, while the funding test, the settlement and the claims keep the known and realized cost.
So an anchor can never hide a loss, and an arm without an anchor *is* the S06 arm. In S06's reason
texts the shift appears as "corridor absorbs/collects".

Information: a decision sees months released by its cutoff. With a cutoff about a week before the
effective month, the newest known monthly average is two months older than the month being priced.
"""

from __future__ import annotations

import decimal
import os
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from decimal import ROUND_HALF_UP, Decimal
from multiprocessing import get_context
from typing import Any

from bdpl.data.contracts import EvidenceClass, Observation, Series
from bdpl.forecasts.anchors import AnchorStep, anchor_step, dec
from bdpl.forecasts.contracts import AblationPlan, AblationTape, AnchorArm, Chassis, ForwardCurve, ReleaseRule
from bdpl.forecasts.vintage import History, history, next_month, released
from bdpl.policies.calendar import BusinessCalendar, days, epochs
from bdpl.policies.stabilize.contracts import Arm, ControlTape, Corridor, CostPoint, DeclaredPath, Funding, FundTerms
from bdpl.policies.stabilize.controllers import CostDay
from bdpl.policies.stabilize.engine import ArmRun, Environment, planned_litres, run_arm
from bdpl.policies.stabilize.reports import arm_report
from bdpl.pricing.engine import CONTEXT

ZERO = Decimal(0)


class AblationError(ValueError):
    pass


@dataclass(frozen=True)
class AnchoredCostDay(CostDay):
    """A known cost whose published reference is ``priced`` instead of ``reference_usd_per_l``. ``net`` is untouched."""

    priced: Decimal = ZERO

    def corridor_transfer(self, c: Corridor | None) -> Decimal:
        with decimal.localcontext(CONTEXT):
            shift = (self.reference_usd_per_l - self.priced) * self.fx_bob_per_usd
            return shift + CostDay(self.on, self.priced, self.fx_bob_per_usd, ZERO).corridor_transfer(c)


@dataclass(frozen=True)
class Market:
    """The monthly reference of one tape: realized months, and what was known at each cutoff."""

    actual: dict[date, Decimal]
    known: tuple[History, ...]  # per epoch
    base: Environment


def _known(tape: AblationTape, rule: ReleaseRule, observations: Sequence[Observation], series: Series, cutoff) -> History:
    if not tape.values:
        return history(observations, series, cutoff)
    rows = [v for v in tape.values if released(v.month, rule) <= cutoff]
    if not rows:
        raise AblationError(f"{tape.tape_id}: nothing known at {cutoff.isoformat()}")
    return History(tuple(v.month for v in rows), tuple(float(v.usd_per_l) for v in rows), released(rows[-1].month, rule))


def market(tape: AblationTape, plan: AblationPlan, rule: ReleaseRule, observations: Sequence[Observation],
           series: Series) -> Market:
    if tape.values:
        actual = {v.month: v.usd_per_l for v in tape.values}
    else:
        h = history(observations, series, max(o.available_at for o in observations))
        actual = {m: dec(v) for m, v in zip(h.months, h.values)}
    dates = days(tape.start, tape.end)
    lacking = sorted({d.replace(day=1) for d in dates} - set(actual))
    if lacking:
        raise AblationError(f"{tape.tape_id}: no price for {lacking[0]:%Y-%m}")
    fx, other = plan.fx_bob_per_usd, plan.other_net_bob_per_l
    eps = tuple(epochs(plan.schedule, BusinessCalendar(plan.calendar), tape.start, tape.end))
    known, signals = [], []
    for ep in eps:
        h = _known(tape, rule, observations, series, ep.cutoff_at)
        if next_month(h.months[-1], 2) != ep.effective_from:
            raise AblationError(f"{tape.tape_id}: newest month at {ep.cutoff_date} is {h.months[-1]}, expected two back")
        known.append(h)
        signals.append((tuple(CostDay(d, dec(h.values[-1]), fx, other) for d in days(ep.cutoff_date, tape.end)),
                        h.latest_available_at, f"monthly average of {h.months[-1]:%Y-%m}", ()))
    path = tuple(CostDay(d, actual[d.replace(day=1)], fx, other) for d in dates)
    with decimal.localcontext(CONTEXT):
        first = (path[0].net / (1 - plan.tax_rule.vat_rate)).quantize(plan.tax_rule.rounding.final_quantum,
                                                                      rounding=ROUND_HALF_UP)
    env = Environment(tape.start, tape.end, first, plan.tax_rule, eps, path, (), tuple(signals), EvidenceClass.SYNTHETIC)
    return Market(actual, tuple(known), env)


def _frame(tape: AblationTape, plan: AblationPlan, mkt: Market, arms: Sequence[Arm]) -> ControlTape:
    """The S06 tape that carries identity, demand and arms. Its path restates the realized monthly cost;
    decisions take their signals from ``Market``, never from these points."""
    pts = tuple(CostPoint(effective_on=m, reference_usd_per_l=mkt.actual[m], fx_bob_per_usd=plan.fx_bob_per_usd,
                          other_net_bob_per_l=plan.other_net_bob_per_l, available_at=datetime(m.year, m.month, 1, 4, tzinfo=UTC))
                for m in sorted(mkt.actual) if tape.start <= m <= tape.end)
    path = DeclaredPath(start=tape.start, end=tape.end, calendar=plan.calendar, schedule=plan.schedule,
                        tax_rule=plan.tax_rule, initial_price_bob_per_l=mkt.base.initial_price, points=pts,
                        evidence_class=EvidenceClass.SYNTHETIC, source_ref="S07 monthly reference path")
    return ControlTape(tape_id=tape.tape_id, title=tape.title, path=path, demand=plan.demand, arms=tuple(arms))


def anchored(env: Environment, steps: Sequence[AnchorStep]) -> Environment:
    signals = []
    for (known, latest, source, problems), s in zip(env.signals, steps, strict=True):
        stamp = max(latest, s.forward.latest_available_at) if s.forward and s.forward.latest_available_at else latest
        signals.append((tuple(AnchoredCostDay(c.on, c.reference_usd_per_l, c.fx_bob_per_usd, c.other_net_bob_per_l,
                                              s.priced) for c in known), stamp, f"{source}; anchor {s.status}", problems))
    return replace(env, signals=tuple(signals))


def steps_for(arm: AnchorArm, mkt: Market, plan: AblationPlan, curve: ForwardCurve | None, lam: float) -> list[AnchorStep]:
    if arm.anchor is None:
        return []
    return [anchor_step(arm.anchor, h.values, lam=lam, curve=curve, basis=plan.basis, cutoff=ep.cutoff_at,
                        effective_from=ep.effective_from) for ep, h in zip(mkt.base.epochs, mkt.known, strict=True)]


def run_pair(tape: AblationTape, plan: AblationPlan, mkt: Market, chassis: Chassis, arm: AnchorArm,
             steps: Sequence[AnchorStep]) -> tuple[ControlTape, Environment, ArmRun]:
    seed = (Funding(on=tape.start, amount_bob=chassis.seed_bob, authorization="Scenario: one-off treasury seed (D10)"),)
    s06 = Arm(arm_id=f"{chassis.chassis_id}.{arm.arm_id}", title=f"{chassis.title}: {arm.title}",
              controller=chassis.controller, fund=FundTerms(funding=seed if chassis.seed_bob else ()))
    frame = _frame(tape, plan, mkt, [s06])
    env = replace(mkt.base, demand=planned_litres(frame, tape.start, tape.end))
    if arm.anchor is not None:
        env = anchored(env, steps)
    return frame, env, run_arm(frame, env, s06)


def _metrics(rep: dict[str, Any], keep: Decimal) -> dict[str, str]:
    p, f, d = rep["summary"]["price"], rep["summary"]["fund"], rep["decisions"]
    moves = [abs(Decimal(x["price_after"]) - Decimal(x["price_before"])) for x in d]
    q = Decimal("0.0001")
    gap = sum((abs(Decimal(r["price"]) - Decimal(r["cost_net"]) / keep) for r in rep["daily"]), ZERO)
    return {"mean_abs_change": str((sum(moves, ZERO) / len(moves)).quantize(q)), "largest_rise": p["largest_rise"],
            "largest_fall": p["largest_fall"], "mean_abs_gap": str((gap / len(rep["daily"])).quantize(q)),
            "prefunding_needed_bob": f["prefunding_needed_bob"], "net_settlement_bob": f["net_settlement_bob"],
            "max_arrears_bob": f["max_arrears_bob"], "days_in_arrears": str(f["days_in_arrears"]),
            "end_price": p["end"], "infeasible": str(rep["summary"]["decisions"]["by_status"].get("INFEASIBLE", 0))}


def _step(ep, s: AnchorStep) -> dict[str, Any]:
    show = lambda v: None if v is None else str(v)
    return {"cutoff": ep.cutoff_date.isoformat(), "effective_from": ep.effective_from.isoformat(), "status": s.status,
            "known": str(s.known), "history": show(s.history), "model": show(s.model),
            "forward": show(s.forward and s.forward.usd_per_l and s.forward.usd_per_l.quantize(Decimal("0.0000000001"))),
            "forward_status": s.forward.status if s.forward else None, "anchor": show(s.anchor), "priced": str(s.priced),
            "reasons": list(s.reasons)}


def run_one(tape: AblationTape, plan: AblationPlan, arm: AnchorArm, rule: ReleaseRule, observations: Sequence[Observation],
            series: Series, curve: ForwardCurve | None, lam: float) -> list[dict[str, Any]]:
    """One anchor variant on every chassis of one tape. Depends on nothing else, so runs may be parallel."""
    if arm.synthetic_only and not tape.values:
        return [{"chassis_id": c.chassis_id, "arm_id": arm.arm_id, "status": "BLOCKED",
                 "reason": "no measured forward curve is held for observed prices"} for c in plan.chassis]
    mkt = market(tape, plan, rule, observations, series)
    steps = steps_for(arm, mkt, plan, curve, lam)
    out = []
    for c in plan.chassis:
        frame, env, run = run_pair(tape, plan, mkt, c, arm, steps)
        rep = arm_report(frame, env, run)
        out.append({"chassis_id": c.chassis_id, "arm_id": arm.arm_id, "status": rep["status"],
                    "failed_checks": [k["id"] for k in rep["checks"] if not k["passed"]],
                    "metrics": _metrics(rep, env.keep),
                    "anchor_status": {k: sum(s.status == k for s in steps) for k in sorted({s.status for s in steps})},
                    "anchor": [_step(ep, s) for ep, s in zip(mkt.base.epochs, steps)],
                    "prices": [[d["effective_from"], d["price_after"], d["status"]] for d in rep["decisions"]],
                    "daily": rep["daily"]})
    return out


def run_books(tapes: Sequence[AblationTape], plan: AblationPlan, rule: ReleaseRule, observations: Sequence[Observation],
              series: Series, curves: Mapping[str, ForwardCurve], lam: float) -> list[dict[str, Any]]:
    """Every tape and arm, on up to four processes. The result does not depend on how many."""
    jobs = [(t, plan, a, rule, observations, series, curves[t.curve] if t.curve else None, lam) for t in tapes for a in plan.arms]
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1), mp_context=get_context("spawn")) as pool:
        done = iter(list(pool.map(run_one, *zip(*jobs))))
    out = []
    for t in tapes:
        arms = [row for _ in plan.arms for row in next(done)]
        first = market(t, plan, rule, observations, series).base.initial_price
        out.append({"tape_id": t.tape_id, "title": t.title, "note": t.note,
                    "reference": "SYNTHETIC" if t.values else "OBSERVED_PROXY", "start": t.start.isoformat(),
                    "end": t.end.isoformat(), "initial_price": str(first), "arms": arms})
    return out


def verdicts(plan: AblationPlan, books: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Apply the prespecified rule per chassis and anchor. Windows are the observed-price tapes."""
    r = plan.rule
    get = {(b["tape_id"], a["chassis_id"], a["arm_id"]): a.get("metrics") for b in books for a in b["arms"]}
    windows = [b["tape_id"] for b in books if b["reference"] == "OBSERVED_PROXY"]
    out = []
    for c in plan.chassis:
        for arm in plan.arms[1:]:
            pair = lambda t: (get[(t, c.chassis_id, arm.arm_id)], get[(t, c.chassis_id, plan.arms[0].arm_id)])
            cost = lambda t: tuple(Decimal(m["prefunding_needed_bob"]) for m in pair(t))
            dear = lambda t: cost(t)[0] <= cost(t)[1] * r.max_prefunding_ratio
            item: dict[str, Any] = {"chassis_id": c.chassis_id, "arm_id": arm.arm_id}
            persistent = dear(r.persistent_tape)
            if arm.synthetic_only:
                out.append(item | {"verdict": "BLOCKED", "persistent_not_costlier": persistent,
                                   "reason": "synthetic curve only: no claim about a real forward anchor"})
                continue
            steadier = sum(Decimal(a["mean_abs_change"]) < Decimal(b["mean_abs_change"]) for a, b in map(pair, windows))
            cheap = sum(map(dear, windows))
            ok = steadier >= r.min_windows_steadier and cheap >= r.min_windows_not_costlier and persistent
            out.append(item | {"windows": len(windows), "steadier_windows": steadier, "not_costlier_windows": cheap,
                               "persistent_not_costlier": persistent, "verdict": "RETAINED" if ok else "REJECTED"})
    return out


__all__ = ["AblationError", "AnchoredCostDay", "anchored", "market", "run_books", "run_one", "run_pair", "steps_for", "verdicts"]
