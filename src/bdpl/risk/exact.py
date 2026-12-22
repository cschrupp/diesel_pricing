"""Selected paths settled by the accepted S03, S04 and S06 engines, exactly and with every identity check.

The environment is an ordinary S06 declared path whose monthly points become known the day they take
effect. Two things S06 tapes cannot carry are added here: litres that follow the declared demand plan
and a USD quota that changes by month. Neither engine is modified.

Litres sold are the fixed point of S06's loop between settlement and supply, and that fixed point is
unique because the sales of a day depend only on earlier days. The loop starts from the kernel's
litres, so agreement shows as one pass.
"""

from __future__ import annotations

import decimal
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import numpy as np

from bdpl.ledger import engine as s03
from bdpl.ledger.supply import engine as s04
from bdpl.ledger.supply.contracts import FxRegime, SupplyTape
from bdpl.pricing.engine import CONTEXT
from bdpl.pricing.contracts import Currency
from bdpl.policies.calendar import days
from bdpl.policies.stabilize.contracts import Arm, ControlTape, CostPoint, DeclaredPath, DemandPlan
from bdpl.policies.stabilize.engine import MAX_PASSES, ArmRun, ControlError, Environment, _walk, environment, ledger_tape, supply_tape
from bdpl.policies.stabilize.reports import arm_report
from bdpl.risk.kernel import Frame
from bdpl.scenarios.contracts import RiskPlan
from bdpl.scenarios.sampler import FX_DECIMALS, USD_DECIMALS, Paths


@dataclass(frozen=True)
class World:
    """Calendar, demand and the exact S06 frame for the first ``months`` months of a plan."""

    plan: RiskPlan
    months: tuple[date, ...]
    end: date
    initial_price: Decimal
    litres: tuple[int, ...]


def month_starts(first: date, n: int) -> list[date]:
    return [date(first.year + (first.month - 1 + k) // 12, (first.month - 1 + k) % 12 + 1, 1) for k in range(n)]


def dec(x: float, places: int) -> Decimal:
    return Decimal(f"{x:.{places}f}")


def world(plan: RiskPlan, months: int, growth: float = 0.0) -> World:
    """Demand is a published plan: whole litres per day, growing at a constant annual rate."""
    s = plan.start
    starts = month_starts(s.start, months + 1)
    end = date.fromordinal(starts[-1].toordinal() - 1)
    per_month = [round(s.litres_per_day * (1 + growth) ** (k / 12)) for k in range(months)]
    litres = tuple(per_month[(d.year - s.start.year) * 12 + d.month - s.start.month] for d in days(s.start, end))
    with decimal.localcontext(CONTEXT):
        net = (dec(s.diesel_usd_per_l, 6) + dec(s.logistics_usd_per_l, 6)) * dec(s.fx_bob_per_usd, 4) + Decimal(str(s.local_bob_per_l))
        price = (net / (1 - plan.tax_rule.vat_rate)).quantize(plan.tax_rule.rounding.final_quantum, rounding=ROUND_HALF_UP)
    return World(plan, tuple(starts[:-1]), end, price, litres)


def tape(w: World, p: Paths, row: int, arms: Sequence[Arm], tape_id: str, title: str) -> ControlTape:
    """One path as a valid S06 control tape. Demand growth and quotas are not part of that contract."""
    pl, local = w.plan, Decimal(str(w.plan.start.local_bob_per_l))
    points = []
    with decimal.localcontext(CONTEXT):
        for k, m in enumerate(w.months):
            fx, lg = dec(p.fx[row, k], FX_DECIMALS), dec(p.logistics[row, k], USD_DECIMALS)
            points.append(CostPoint(effective_on=m, reference_usd_per_l=dec(p.diesel[row, k], USD_DECIMALS), fx_bob_per_usd=fx,
                                    other_net_bob_per_l=lg * fx + local, available_at=datetime(m.year, m.month, 1, 4, tzinfo=UTC)))
    path = DeclaredPath(start=w.months[0], end=w.end, calendar=pl.calendar, schedule=pl.schedule, tax_rule=pl.tax_rule,
                        initial_price_bob_per_l=w.initial_price, points=tuple(points), evidence_class=pl.start.evidence_class,
                        source_ref="S08 scenario path; each month's cost is known the day it takes effect")
    demand = DemandPlan(litres_per_day=pl.start.litres_per_day, evidence_class=pl.start.evidence_class, source_ref=pl.start.source_ref)
    return ControlTape(tape_id=tape_id, title=title, path=path, demand=demand, supply=pl.supply, arms=tuple(arms))


def scenario_environment(w: World, t: ControlTape) -> Environment:
    return replace(environment(t), demand=w.litres)


def frame(w: World) -> Frame:
    """The kernel's calendar, taken from the same S06 environment the exact engines use."""
    n = len(w.months)
    s = w.plan.start
    flat = Paths(*(np.full((1, n), v) for v in (s.diesel_usd_per_l, s.fx_bob_per_usd, np.nan, s.logistics_usd_per_l, -1)))
    env = scenario_environment(w, tape(w, flat, 0, w.plan.arms[:1], "FRAME", "calendar frame"))
    index = {d: i for i, d in enumerate(env.dates)}
    late = [e.effective_from.isoformat() for e in env.epochs if not e.notice_ok]
    if late:
        raise ControlError(f"decisions without enough notice: {late[:3]}")
    decide = {}
    for i, e in enumerate(env.epochs):
        stop = index[env.epochs[i + 1].effective_from] if i + 1 < len(env.epochs) else len(env.dates)
        decide[index[e.cutoff_date]] = (i + 1, index[e.effective_from], stop)
    litres = np.array(w.litres, dtype=float)
    lead, step = w.plan.supply.lead_time_days, w.plan.supply.cargo_every_days
    orders = {i: float(litres[i + lead:i + lead + step].sum()) for i in range(0, len(litres) - lead, step)}
    month = np.array([(d.year - s.start.year) * 12 + d.month - s.start.month for d in env.dates])
    return Frame(month, decide, litres, orders, float(env.tax_rule.vat_rate), float(w.initial_price), w.plan.supply,
                 w.plan.monte_carlo.material_arrears_bob)


def _with_quota(st: SupplyTape, w: World, quota: np.ndarray) -> SupplyTape:
    """The same supply tape with the month's quota on every exchange-rate event."""
    rates = {st.start: st.fx} | {e.on: e for e in st.events if isinstance(e, FxRegime)}
    fx, last = [], None
    for m, q in zip(w.months, quota):
        last = rates.get(m, last)
        lim = None if np.isnan(q) else Decimal(str(q))
        fx.append(last.model_copy(update={"on": m, "event_id": f"FX_{m:%Y%m%d}", "daily_quota_usd": lim, "frozen": lim == 0}))
    rest = [e for e in st.events if not isinstance(e, FxRegime)]
    return st.model_copy(update={"fx": fx[0], "events": tuple(sorted([*fx[1:], *rest], key=lambda e: e.on))})


def settle(w: World, t: ControlTape, arm: Arm, quota: np.ndarray, first_guess: np.ndarray | None = None) -> tuple[Environment, ArmRun]:
    env = scenario_environment(w, t)
    with decimal.localcontext(CONTEXT):
        sold = tuple(Decimal(int(q)) for q in (w.litres if first_guess is None else first_guess))
        for n in range(1, MAX_PASSES + 1):
            decisions, rows = _walk(env, arm, sold)
            st, carry = supply_tape(env, t.tape_id, arm, t.supply, rows)
            supply = s04.simulate(_with_quota(st, w, quota))
            served = tuple(d.sold_l for d in supply.days)
            if served == sold:
                book = s03.settle(ledger_tape(env, t.tape_id, arm, rows))
                return env, ArmRun(arm, tuple(decisions), tuple(rows), book, supply, n, carry)
            sold = served
    raise ControlError(f"{t.tape_id}/{arm.arm_id}: sales and settlement did not agree in {MAX_PASSES} passes")


def compare(w: World, t: ControlTape, arm: Arm, quota: np.ndarray, trace: dict[str, np.ndarray], row: int) -> dict[str, Any]:
    """Settle one path exactly and measure the largest difference from the kernel, day by day."""
    n = len(w.litres)
    env, run = settle(w, t, arm, quota, np.rint(trace["sold"][row, :n]))
    rep = arm_report(t, env, run)
    col = lambda get: np.array([float(get(r)) for r in run.rows])
    gap = lambda name, exact: float(np.abs(trace[name][row, :n] - exact).max())
    money = max(gap("cash", col(lambda r: r.cash)), gap("arrears", col(lambda r: r.arrears)), gap("position", col(lambda r: r.position)),
                gap("importer_cash", np.array([float(d.cash[Currency.BOB]) for d in run.supply.days])))
    return {"path": t.tape_id, "arm_id": arm.arm_id, "days": n, "passes": run.passes,
            "price_gap": gap("price", col(lambda r: r.price)), "litres_gap": gap("sold", col(lambda r: r.sold)),
            "stock_gap": gap("stock", np.array([float(d.close_l) for d in run.supply.days])), "money_gap_bob": money,
            "failed_checks": [c["id"] for c in rep["checks"] if not c["passed"]], "report": rep}


__all__ = ["World", "compare", "frame", "month_starts", "scenario_environment", "settle", "tape", "world"]
