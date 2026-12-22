"""S06 identity checks, fund and supply consequences, closure report and paired comparison.

Checks are recomputed from the recorded decisions, daily rows and the two accepted books:

* ``INFORMATION_BEFORE_CUTOFF``: signals were available at the cutoff; the fund was read the day before.
* ``PRICE_CHAIN``: decisions chain; the daily price is the latest announced one already in effect.
* ``CAP_RESPECTED`` (E34): the total tariff moves within the widest ordinary band of the controller, and
  within the band recorded for that decision, unless the emergency band was used.
* ``EMERGENCY_BOUNDED`` (E35): emergency moves stay within the published band, run and window limits.
* ``INFEASIBLE_DECLARED`` (E35): any plan that ends below the fund floor says so, with both amounts.
* ``LEVY_BOUNDED`` (E36): levy only below target and ≤ its maximum; refund only above target.
* ``PLANNER_EQUALS_S03``: fund cash and arrears agree every day with the independent S03 settlement.
* ``S03_IDENTITIES`` / ``S04_IDENTITIES``: every identity check of the accepted engines passes.
* ``SETTLED_ONCE`` (CHV-03): one claim per litre, equal to price − VAT − cost; the corridor is a split of
  that claim, never a second payment.
* ``ONLY_DECLARED_FUNDING`` (E35): external money into the fund equals the authorized transfers.
* ``SALES_MATCH_SUPPLY``: litres settled equal litres S04 served; without supply terms, planned litres.
* ``IMPORTER_CASH_MATCHES``: cash S04 gives the importer equals sales net of VAT and local costs plus claims
  the fund paid, less claims it collected; what is not handed over is reported.
* ``CLOSURE_HONEST`` (E37): a closed fund has nothing outstanding; a blocked closure lists what is.
"""

from __future__ import annotations

import decimal
from collections import Counter
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from bdpl.ledger import reports as s03_reports
from bdpl.ledger.contracts import CashFlow, Entity
from bdpl.ledger.supply import reports as s04_reports
from bdpl.policies.stabilize.contracts import CapBand, ControlTape
from bdpl.policies.stabilize.controllers import ReserveMode, Status, limits
from bdpl.policies.stabilize.engine import ArmRun, Environment
from bdpl.pricing.contracts import Currency
from bdpl.pricing.engine import CONTEXT

ZERO = Decimal(0)
CENT = Decimal("0.01")
BOB = Currency.BOB

ALL_CHECKS = ("INFORMATION_BEFORE_CUTOFF", "PRICE_CHAIN", "CAP_RESPECTED", "EMERGENCY_BOUNDED", "INFEASIBLE_DECLARED",
              "LEVY_BOUNDED", "PLANNER_EQUALS_S03", "S03_IDENTITIES", "S04_IDENTITIES", "SETTLED_ONCE",
              "ONLY_DECLARED_FUNDING", "SALES_MATCH_SUPPLY", "IMPORTER_CASH_MATCHES",
              "CLOSURE_HONEST")


def _bob(v: Decimal) -> str:
    """BOB for display, to the centavo."""
    return str(v.quantize(CENT, rounding=decimal.ROUND_HALF_EVEN))


def _ratio(a: Decimal, b: Decimal) -> str | None:
    return None if b == 0 else str((a / b).quantize(Decimal("0.0001")))


def _all_caps(run: ArmRun) -> list[CapBand]:
    c = run.arm.controller
    return [c.cap] if c.cap else [b.cap for b in (*c.bands, *c.phases)]


def _named_cap(run: ArmRun, name: str | None) -> CapBand | None:
    c = run.arm.controller
    named = {b.band_id: b.cap for b in c.bands} | {p.phase_id: p.cap for p in c.phases}
    return named.get(name, c.cap)


def _checks(tape: ControlTape, env: Environment, run: ArmRun) -> list[dict[str, Any]]:
    bad: dict[str, list[str]] = {c: [] for c in ALL_CHECKS}
    spec, fund, quantum = run.arm.controller, run.arm.fund, env.tax_rule.rounding.final_quantum
    prev, announced, emergencies = env.initial_price, {}, []
    for d in run.decisions:
        tag = f"decision {d.epoch}"
        before, after = Decimal(d.price_before), Decimal(d.price_after)
        if d.latest_available_at and datetime.fromisoformat(d.latest_available_at) > datetime.fromisoformat(d.cutoff_at):
            bad["INFORMATION_BEFORE_CUTOFF"].append(f"{tag}: used information released {d.latest_available_at}")
        if date.fromisoformat(d.fund_as_of) >= date.fromisoformat(d.cutoff_date):
            bad["INFORMATION_BEFORE_CUTOFF"].append(f"{tag}: fund read on {d.fund_as_of}")
        if before != prev or d.status == Status.HELD.value and after != before:
            bad["PRICE_CHAIN"].append(tag)
        prev = after
        announced[date.fromisoformat(d.effective_from)] = after
        cap = _named_cap(run, d.band)
        if cap is not None and d.status != Status.HELD.value:
            low, high = limits(before, cap, quantum)
            widest = [limits(before, c, quantum) for c in _all_caps(run)]
            top = Decimal(d.emergency_high) if d.emergency_used else high
            if not low <= after <= top or (not d.emergency_used and not min(w[0] for w in widest) <= after
                                           <= max(w[1] for w in widest)):
                bad["CAP_RESPECTED"].append(f"{tag}: {before} → {after}, band {low}..{top}")
        if d.emergency_used:
            emergencies.append(d.epoch)
            e = spec.emergency
            allowed = min(x for x in (e.up_abs, None if e.up_rel is None else before * e.up_rel) if x is not None)
            recent = [k for k in emergencies if k > d.epoch - e.window_decisions]
            streak = all(d.epoch - j in emergencies for j in range(e.max_consecutive + 1))
            if after - before > allowed or len(recent) > e.max_uses or streak:
                bad["EMERGENCY_BOUNDED"].append(tag)
        if d.projected_position is not None:
            gap = fund.floor_bob - Decimal(d.projected_position)
            infeasible = d.status == Status.INFEASIBLE.value
            if (gap > 0) != infeasible or infeasible and (Decimal(d.appropriation_needed_bob) != gap
                                                         or Decimal(d.extra_tariff_needed) <= 0):
                bad["INFEASIBLE_DECLARED"].append(tag)
        levy, refund = Decimal(d.levy), Decimal(d.refund)
        r = spec.reserve
        if (levy or refund) and r is None or levy and refund:
            bad["LEVY_BOUNDED"].append(tag)
        elif r is not None and (levy > r.levy_max or refund > r.refund_max
                                or levy and d.reserve_mode != ReserveMode.COLLECT.value
                                or refund and d.reserve_mode != ReserveMode.REFUND.value):
            bad["LEVY_BOUNDED"].append(tag)

    price, keep = env.initial_price, env.keep
    snaps = {s.on: s for s in run.book.snapshots}
    for i, r in enumerate(run.rows):
        price = announced.get(r.on, price)
        if r.price != price:
            bad["PRICE_CHAIN"].append(f"{r.on}: {r.price} in force, announced {price}")
        s = snaps[r.on]
        if s.cash[(Entity.FUND, BOB)] != r.cash or s.arrears.get((Entity.FUND, BOB), ZERO) != r.arrears:
            bad["PLANNER_EQUALS_S03"].append(str(r.on))
        if r.cost != env.actual[i].net or r.claim != r.sold * (r.price * keep - r.cost):
            bad["SETTLED_ONCE"].append(str(r.on))
        served = Decimal(r.requested) if run.supply is None else run.supply.days[i].sold_l
        if served != r.sold:
            bad["SALES_MATCH_SUPPLY"].append(str(r.on))
    claims = sum((r.claim for r in run.rows), ZERO)
    booked = sum((s.claim_j for s in run.book.sales), ZERO)
    if claims != booked or len(run.book.sales) != sum(1 for r in run.rows if r.sold):
        bad["SETTLED_ONCE"].append(f"S03 books {booked}, rows {claims}")
    external = sum((s.flows[(Entity.FUND, BOB)].get(CashFlow.EXTERNAL_FUNDING, ZERO) for s in run.book.snapshots), ZERO)
    returned = Decimal(run.book.closure.get("returned_BOB", "0")) if run.book.closure else ZERO
    declared = sum((f.amount_bob for f in fund.funding), ZERO)
    if external + returned != declared or run.book.facilities:
        bad["ONLY_DECLARED_FUNDING"].append(f"external {external + returned}, authorized {declared}")
    for c in s03_reports.checks(run.book):
        if not c["passed"]:
            bad["S03_IDENTITIES"].append(f"{c['id']}: {c['detail']}")
    if run.supply is not None:
        local = tape.supply.local_cost_bob_per_l
        due = sum((r.sold * (r.price * keep - local) + r.paid - r.collected for r in run.rows), ZERO)
        given = sum((d.receipts_bob for d in run.supply.days), ZERO)
        if given + run.importer_carry != due:
            bad["IMPORTER_CASH_MATCHES"].append(f"S04 received {given}, carried {run.importer_carry}, due {due}")
        for c in s04_reports.checks(run.supply):
            if not c["passed"]:
                bad["S04_IDENTITIES"].append(f"{c['id']}: {c['detail']}")
    owed = _outstanding(run)
    if fund.close_at_end:
        audit = next(a for a in run.book.audit if a.type == "RESERVE_CLOSURE")
        if (run.book.closure is not None) != (audit.status == "POSTED") or (run.book.closure is not None) == bool(owed) \
                or owed and not audit.reasons:
            bad["CLOSURE_HONEST"].append(f"closure {audit.status} with {len(owed)} obligations outstanding")
    return [{"id": c, "passed": not bad[c], "detail": "ok" if not bad[c] else "; ".join(bad[c][:5])} for c in ALL_CHECKS]


def _outstanding(run: ArmRun) -> list[dict[str, str]]:
    end = run.book.tape.end
    return [{"obligation_id": o.obligation_id, "debtor": o.debtor.value, "outstanding_bob": str(o.outstanding),
             "days_past_due": str(o.days_outstanding(end))}
            for o in run.book.obligations.values() if o.outstanding and Entity.FUND in (o.debtor, o.creditor)]


def _consequences(env: Environment, run: ArmRun) -> dict[str, Any]:
    rows, keep = run.rows, env.keep
    moves = [(Decimal(d.price_after) - Decimal(d.price_before), d) for d in run.decisions]
    ups, downs = [m for m, _ in moves if m > 0], [m for m, _ in moves if m < 0]
    running = trough = peak = ZERO
    trough_on = None
    for r in rows:
        running += r.claim
        if running < trough:
            trough, trough_on = running, r.on
        peak = max(peak, running)
    tolerance = env.tax_rule.rounding.final_quantum
    off = [r.on for r in rows if abs(r.price - r.cost / keep) > tolerance]
    converged = None if off and off[-1] == rows[-1].on else (off[-1] + timedelta(days=1) if off else rows[0].on)
    arrears = [r for r in rows if r.arrears > 0]
    infeasible = [d for d in run.decisions if d.status == Status.INFEASIBLE.value]
    foreseen = [(date.fromisoformat(d.effective_from), date.fromisoformat(d.covers_to)) for d in infeasible]
    surprise = [r for r in arrears if not any(a <= r.on <= b for a, b in foreseen)]
    gaps = [r.price - r.cost / keep for r in rows]
    litres = sum((r.sold for r in rows), ZERO)
    paid_by_consumers = sum((r.sold * r.price for r in rows), ZERO)
    out: dict[str, Any] = {
        "price": {
            "start": str(env.initial_price), "end": str(rows[-1].price), "changes": len(ups) + len(downs),
            "largest_rise": str(max(ups, default=ZERO)), "largest_fall": str(min(downs, default=ZERO)),
            "average_paid": None if not litres else str((paid_by_consumers / litres).quantize(Decimal("0.0001"))),
            "mean_gap_to_cost": str((sum(gaps, ZERO) / len(gaps)).quantize(Decimal("0.0001"))),
            "days_below_cost": sum(1 for g in gaps if g < -tolerance),
            "at_cost_since": converged and converged.isoformat(),
        },
        "decisions": {
            "by_status": dict(sorted(Counter(d.status for d in run.decisions).items())),
            "emergencies_used": sum(d.emergency_used for d in run.decisions),
            "band_switches": sum(1 for a, b in zip(run.decisions, run.decisions[1:]) if a.band != b.band and b.band),
            "largest_appropriation_needed_bob": _bob(max((Decimal(d.appropriation_needed_bob) for d in infeasible),
                                                         default=ZERO)),
        },
        "fund": {
            "external_funding_bob": _bob(sum((r.funding for r in rows), ZERO)),
            "net_settlement_bob": _bob(running), "prefunding_needed_bob": _bob(-trough),
            "worst_day": trough_on and trough_on.isoformat(),
            "corridor_part_bob": _bob(sum((r.corridor_part for r in rows), ZERO)),
            "peak_position_bob": _bob(max(r.position for r in rows)), "closing_cash_bob": _bob(rows[-1].cash),
            "closing_position_bob": _bob(rows[-1].position), "max_arrears_bob": _bob(max(r.arrears for r in rows)),
            "days_in_arrears": len(arrears), "days_in_arrears_not_foreseen": len(surprise),
            "first_arrears": arrears[0].on.isoformat() if arrears else None,
            "closing_arrears_bob": _bob(rows[-1].arrears),
        },
        "supply": None,
    }
    if run.supply is not None:
        s = s04_reports._summary(run.supply)
        out["supply"] = {"service_ratio": s["service"]["service_ratio"], "unserved_l": s["service"]["unserved_l"],
                         "stockout_days": s["service"]["stockout_days"], "first_stockout": s["service"]["first_stockout"],
                         "lot_wait_days_by_cause": s["causes"]["lot_wait_days_by_cause"],
                         "importer_lowest_cash_bob": _bob(min(d.cash[BOB] for d in run.supply.days)),
                         "importer_cash_not_carried_bob": _bob(run.importer_carry),
                         "settlement_passes": run.passes}
    if run.arm.fund.close_at_end:
        audit = next(a for a in run.book.audit if a.type == "RESERVE_CLOSURE")
        owed = _outstanding(run)
        by_fund = sum((Decimal(o["outstanding_bob"]) for o in owed if o["debtor"] == "FUND"), ZERO)
        funded = sum((r.funding for r in rows), ZERO)
        back = Decimal(run.book.closure["returned_BOB"]) if run.book.closure and "returned_BOB" in run.book.closure else ZERO
        out["closure"] = {
            "on": run.book.tape.end.isoformat(), "status": "CLOSED" if run.book.closure else "BLOCKED",
            "unmet_liabilities_bob": _bob(by_fund), "obligations_outstanding": len(owed),
            "oldest_days_past_due": max((int(o["days_past_due"]) for o in owed), default=0),
            "returned_to_treasury_bob": _bob(back), "net_fiscal_cost_bob": _bob(funded - back),
            "price_at_cost": converged is not None, "written_off_bob": "0.00",
            "reasons": len(audit.reasons),
        }
    return out


def arm_report(tape: ControlTape, env: Environment, run: ArmRun) -> dict[str, Any]:
    with decimal.localcontext(CONTEXT):
        cks = _checks(tape, env, run)
        return {
            "arm_id": run.arm.arm_id, "title": run.arm.title, "family": run.arm.controller.family.value,
            "status": "PASS" if all(c["passed"] for c in cks) else "FAIL",
            "controller": run.arm.controller.model_dump(mode="json", exclude_none=True),
            "fund_terms": run.arm.fund.model_dump(mode="json"),
            "checks": cks, "summary": _consequences(env, run),
            "decisions": [d.to_dict() for d in run.decisions],
            "daily": [{
                "on": r.on.isoformat(), "price": str(r.price), "cost_net": str(r.cost), "requested_l": str(r.requested),
                "sold_l": format(r.sold, "f"), "claim_bob": format(r.claim, "f"),
                "corridor_part_bob": format(r.corridor_part, "f"), "funding_bob": format(r.funding, "f"),
                "collected_bob": format(r.collected, "f"), "paid_bob": format(r.paid, "f"),
                "fund_cash_bob": format(r.cash, "f"), "fund_position_bob": format(r.position, "f"),
                "fund_arrears_bob": format(r.arrears, "f"),
                "stock_l": "" if run.supply is None else format(run.supply.days[i].close_l, "f"),
            } for i, r in enumerate(run.rows)],
        }


def tape_report(tape: ControlTape, env: Environment, runs: list[ArmRun]) -> dict[str, Any]:
    arms = [arm_report(tape, env, r) for r in runs]
    return {
        "tape_id": tape.tape_id, "title": tape.title, "source_note": tape.source_note,
        "start": env.start.isoformat(), "end": env.end.isoformat(), "evidence_class": env.evidence_class.value,
        "initial_price": str(env.initial_price), "vat_rate": str(env.tax_rule.vat_rate),
        "supply_modelled": tape.supply is not None,
        "status": "PASS" if all(a["status"] == "PASS" for a in arms) else "FAIL", "arms": arms,
    }


__all__ = ["ALL_CHECKS", "arm_report", "tape_report"]
