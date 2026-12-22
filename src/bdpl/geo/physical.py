"""One shock tape and one pricing rule through the accepted S03, S04 and S06 engines.

No engine is changed. The S06 supply tape is rewritten before S04 reads it: every cargo gets a
supplier, a route and a lane from the exposure map, and the events act on those cargoes only.

* A closed lane stops its cargoes from leaving or arriving; the other lanes of the route go on.
* An ineligible supplier's cargo is not ordered. It is replaced only by a declared substitute.
* A cargo pays the freight and insurance of its own route. The fund compensates the national average,
  so over the whole pattern of cargoes the two agree.
* Demand differs from the published plan without the pricing rule knowing: decisions keep using the
  plan, sales use what people ask. New orders scale with the demand seen on the order day.
"""

from __future__ import annotations

import decimal
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

import numpy as np

from bdpl.geo.contracts import ALL, LANES, Channel, ExposureMap
from bdpl.geo.shocks import GeoShockTape, Lines
from bdpl.ledger import engine as s03
from bdpl.ledger.supply import engine as s04
from bdpl.ledger.supply.contracts import CargoDelay, DemandRate, FxRegime, Order, RouteStatus, SupplierDefault, SupplyTape
from bdpl.policies.stabilize.contracts import Arm, ControlTape, CostPoint, DeclaredPath, DemandPlan
from bdpl.policies.stabilize.engine import MAX_PASSES, ArmRun, ControlError, Environment, _walk, ledger_tape, supply_tape
from bdpl.pricing.engine import CONTEXT
from bdpl.risk.exact import World, dec, scenario_environment
from bdpl.risk.kernel import Frame
from bdpl.scenarios.sampler import FX_DECIMALS, USD_DECIMALS

SPREAD = 7  # coprime with LANES: consecutive cargoes use distant lanes


@dataclass(frozen=True)
class Programme:
    """What happened to the import programme before any payment problem."""

    supply: SupplyTape
    lots: tuple[dict[str, Any], ...]  # one per planned cargo


def pattern(shares: list[tuple[str, float]], phase: int) -> list[str]:
    """Ten slots that match the shares, spread out rather than in blocks."""
    names = [n for n, s in shares for _ in range(round(s * LANES))]
    return [names[(i * SPREAD + phase) % LANES] for i in range(LANES)]


def segment_frame(f: Frame, ln: Lines) -> Frame:
    """The S08 fast simulator reads costs by column: here a column is a segment instead of a month."""
    return replace(f, month=ln.segment)


def control_tape(w: World, ln: Lines, arm: Arm) -> ControlTape:
    pl, p, local = w.plan, ln.paths(), Decimal(str(w.plan.start.local_bob_per_l))
    points = []
    with decimal.localcontext(CONTEXT):
        for k, i in enumerate(ln.starts):
            d = ln.tape.dates[i]
            fx, lg = dec(p.fx[0, k], FX_DECIMALS), dec(p.logistics[0, k], USD_DECIMALS)
            points.append(CostPoint(effective_on=d, reference_usd_per_l=dec(p.diesel[0, k], USD_DECIMALS), fx_bob_per_usd=fx,
                                    other_net_bob_per_l=lg * fx + local, available_at=datetime(d.year, d.month, d.day, 4, tzinfo=UTC)))
    path = DeclaredPath(start=w.months[0], end=w.end, calendar=pl.calendar, schedule=pl.schedule, tax_rule=pl.tax_rule,
                        initial_price_bob_per_l=w.initial_price, points=tuple(points), evidence_class=pl.start.evidence_class,
                        source_ref="S08-GEO shock tape; each cost is known the day it takes effect")
    demand = DemandPlan(litres_per_day=pl.start.litres_per_day, evidence_class=pl.start.evidence_class, source_ref=pl.start.source_ref)
    return ControlTape(tape_id=ln.tape.case.case_id, title=ln.tape.case.case_id, path=path, demand=demand, supply=pl.supply, arms=(arm,))


def _closures(t: GeoShockTape, exposure: ExposureMap) -> list[RouteStatus]:
    out = []
    for r in exposure.routes:
        closed = np.ceil(t.get(Channel.ROUTE_CAPACITY, r.name) * LANES - 1e-9).astype(int)
        for lane in range(LANES):
            shut = closed > lane
            for i in np.flatnonzero(np.r_[shut[0], shut[1:] != shut[:-1]]):
                out.append(RouteStatus(event_id=f"{r.name}.{lane}.{t.dates[i]:%Y%m%d}", on=t.dates[i], route=f"{r.name}.{lane}",
                                       open=not shut[i], reason="external event: route capacity"))
    return out


def programme(base: SupplyTape, t: GeoShockTape, ln: Lines, exposure: ExposureMap) -> Programme:
    """Rewrite the import programme under the shock tape."""
    day = {d: i for i, d in enumerate(t.dates)}
    c = ln.costs
    demand = 1 + t.get(Channel.DEMAND)
    sup_slots = pattern([(s.name, s.share) for s in exposure.suppliers], 0)
    route_slots = pattern([(r.name, r.share) for r in exposure.routes], 3)
    spread = {r.name: (c.freight[r.name] + c.insurance[r.name]) - sum(x.share * (c.freight[x.name] + c.insurance[x.name]) for x in exposure.routes)
              for r in exposure.routes}
    seen: dict[str, int] = defaultdict(int)
    lost: dict[str, int] = defaultdict(int)
    onsets = [(on, e) for on, e in t.onsets if on in day]
    closures = _closures(t, exposure)
    events: list[Any] = []
    orders, lots = [], []
    for n, o in enumerate(e for e in base.events if isinstance(e, Order)):
        i = day[o.on]
        supplier, route = sup_slots[n % LANES], route_slots[(n + n // LANES) % LANES]
        s_lane, r_lane = seen[supplier] * SPREAD % LANES, seen[route] * SPREAD % LANES
        seen[supplier] += 1
        seen[route] += 1
        litres = Decimal(round(float(o.litres) * demand[i]))
        price = o.usd_per_l + dec(spread[route][i], USD_DECIMALS)
        lead = o.lead_time_days + int(t.get(Channel.LEAD_TIME, route)[i])
        row = {"lot": o.lot_id, "on": o.on, "supplier": supplier, "route": route, "lane": r_lane, "litres": litres, "status": "ORDERED"}
        if t.get(Channel.SUPPLIER_CAPACITY, supplier)[i] * LANES > s_lane + 1e-9:
            sub = next((x for x in t.case.substitutes if x.replaces in (supplier, ALL)), None)
            lost[supplier] += 1
            k = lost[supplier]
            if sub is None or int(sub.max_share * k + 1e-9) == int(sub.max_share * (k - 1) + 1e-9):
                lots.append(row | {"status": "NOT_ELIGIBLE"})
                continue
            supplier, lead = sub.supplier, lead + sub.extra_days
            price = (price * (1 + Decimal(str(sub.premium)))).quantize(Decimal("0.000001"))
            row |= {"status": "SUBSTITUTED", "supplier": supplier}
        orders.append(o.model_copy(update={"supplier": supplier, "route": f"{route}.{r_lane}", "litres": litres, "usd_per_l": price,
                                           "lead_time_days": lead}))
        for on, e in onsets:  # cargoes already at sea when the event starts
            age = (on - o.on).days
            if not 0 < age < lead:
                continue
            if e.default_in_transit and row["status"] == "ORDERED" and t.get(Channel.SUPPLIER_CAPACITY, supplier)[day[on]] * LANES > s_lane + 1e-9:
                events.append(SupplierDefault(event_id=f"DEFAULT.{o.lot_id}", on=on, lot_id=o.lot_id, reason=f"external event {e.event_id}"))
                row["status"] = "DEFAULTED"
                break
            late = int(t.get(Channel.LEAD_TIME, route)[day[on]])
            if late:
                events.append(CargoDelay(event_id=f"DELAY.{o.lot_id}.{on:%Y%m%d}", on=on, lot_id=o.lot_id, days=late, cause=f"external event {e.event_id}"))
        lots.append(row)
    fx0 = base.fx
    fxs = []
    for i in ln.starts:
        q = ln.quota[i]
        lim = None if np.isnan(q) else Decimal(int(q))
        fxs.append(fx0.model_copy(update={"on": t.dates[i], "event_id": f"FX_{t.dates[i]:%Y%m%d}", "bob_per_usd": dec(c.fx[i], FX_DECIMALS),
                                          "daily_quota_usd": lim, "frozen": lim == 0}))
    asked = _demand(base, demand, t.dates)
    rest = [*fxs[1:], *closures, *asked[1:], *orders, *events]
    names = tuple(f"{r.name}.{k}" for r in exposure.routes for k in range(LANES))
    return Programme(base.model_copy(update={"fx": fxs[0], "demand": asked[0], "routes": names, "events": tuple(sorted(rest, key=lambda e: e.on))}),
                     tuple(lots))


def _demand(base: SupplyTape, factor: np.ndarray, dates: tuple[date, ...]) -> list[DemandRate]:
    if (factor == 1).all():
        return [base.demand, *(e for e in base.events if isinstance(e, DemandRate))]
    at = {e.on: e for e in (base.demand, *(e for e in base.events if isinstance(e, DemandRate)))}
    out, now = [], None
    for i, d in enumerate(dates):
        now = at.get(d, now)
        if d in at or factor[i] != factor[i - 1]:
            out.append(now.model_copy(update={"on": d, "event_id": f"DEMAND_{d:%Y%m%d}",
                                              "litres_per_day": Decimal(round(float(now.litres_per_day) * factor[i]))}))
    return out


def settle(w: World, ln: Lines, arm: Arm, exposure: ExposureMap, *, books: bool) -> tuple[ControlTape, Environment, ArmRun, Programme]:
    """Iterate fund and supply until sales agree, as S06 does. ``books``: also settle with the S03 ledger."""
    t = control_tape(w, ln, arm)
    env = scenario_environment(w, t)
    with decimal.localcontext(CONTEXT):
        sold = tuple(Decimal(q) for q in w.litres)
        for n in range(1, MAX_PASSES + 1):
            decisions, rows = _walk(env, arm, sold)
            st, carry = supply_tape(env, t.tape_id, arm, t.supply, rows)
            prog = programme(st, ln.tape, ln, exposure)
            supply = s04.simulate(prog.supply)
            served = tuple(d.sold_l for d in supply.days)
            if served == sold:
                book = s03.settle(ledger_tape(env, t.tape_id, arm, rows)) if books else None
                return t, env, ArmRun(arm, tuple(decisions), tuple(rows), book, supply, n, carry), prog
            sold = served
    raise ControlError(f"{t.tape_id}/{arm.arm_id}: sales and settlement did not agree in {MAX_PASSES} passes")


def outcome(run: ArmRun, prog: Programme, material: float, horizon_from: date, keep: float) -> dict[str, Any]:
    """What one rule went through. Days are counted from the onset of the first event."""
    f = float
    rows, days = run.rows, run.supply.days
    owed = np.array([f(r.arrears) for r in rows])
    miss = np.array([f(d.requested_l - d.sold_l) for d in days])
    price, cost = np.array([f(r.price) for r in rows]), np.array([f(r.cost) for r in rows])
    first = next((i for i, r in enumerate(rows) if r.on >= horizon_from), 0)
    bad, dry = owed > max(material, 0.005), miss > 0
    since = lambda flag: int(np.flatnonzero(flag)[0]) - first if flag.any() else None

    def recovered(flag: np.ndarray) -> int | None:
        """Days from onset to the last bad day; None when it never failed or was still failing at the end."""
        return None if not flag.any() or flag[-1] else int(np.flatnonzero(flag)[-1]) - first + 1

    claims = sum((lot.receivable_open for lot in run.supply.lots.values()), Decimal(0))
    return {
        "fund_missed_payment": bool(bad.any()), "max_arrears_bob": f(owed.max()), "first_missed_day": since(bad), "arrears_cleared_day": recovered(bad),
        "arrears_at_end": bool(bad[-1]), "lowest_fund_cash_bob": min(f(r.cash) for r in rows),
        "stabilization_transfer_bob": -f(sum((r.claim for r in rows), Decimal(0))),
        "fuel_short": bool(dry.any()), "unserved_l": f(miss.sum()), "unserved_share": f(miss.sum() / sum(f(d.requested_l) for d in days)),
        "short_days": int(dry.sum()), "first_short_day": since(dry), "supply_restored_day": recovered(dry), "short_at_end": bool(dry[-1]),
        "largest_rise_bob_per_l": f(max(np.diff(price).max(), 0)), "highest_price_bob_per_l": f(price.max()), "end_price_bob_per_l": f(price[-1]),
        "largest_net_gap_bob_per_l": f((cost - price * keep).max()),
        "infeasible_decisions": sum(d.status == "INFEASIBLE" for d in run.decisions), "decisions": len(run.decisions),
        "usd_blocked_days": sum(any(s.cause.value in ("FX_FROZEN", "FX_QUOTA_EXHAUSTED") for s in d.shortfalls) for d in days),
        "bob_ready_but_no_usd_days": sum(d.usd_gap > 0 and d.bob_covers_usd_gap for d in days),
        "bob_short_days": sum(any(s.cause.value == "BOB_INSUFFICIENT" for s in d.shortfalls) for d in days),
        "largest_unpaid_cargo_bill_usd": max(f(d.usd_gap) for d in days), "supplier_claims_open_usd": f(claims),
        "litres_not_eligible": f(sum((x["litres"] for x in prog.lots if x["status"] == "NOT_ELIGIBLE"), Decimal(0))),
        "litres_substituted": f(sum((x["litres"] for x in prog.lots if x["status"] == "SUBSTITUTED"), Decimal(0))),
        "litres_defaulted": f(sum((x["litres"] for x in prog.lots if x["status"] == "DEFAULTED"), Decimal(0))),
    }


__all__ = ["Programme", "control_tape", "outcome", "pattern", "programme", "segment_frame", "settle"]
