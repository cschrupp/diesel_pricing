"""S04 reports: identity checks recomputed from the journal, layers, lots and day records, and the supply report.

Checks never trust the engine's running totals: each recomputes its identity from the primary
records (journal postings, FIFO layers, lot register, per-day draws). Unit tests tamper with a
book and show each check fail.
"""

from __future__ import annotations

import decimal
from collections import Counter
from decimal import Decimal
from typing import Any

from bdpl.ledger.supply.contracts import Origin, PaymentTerm
from bdpl.ledger.supply.engine import (
    ASSETS,
    CONTEXT,
    LIABILITIES,
    Account,
    LotState,
    ObligationKind,
    SupplyBook,
)
from bdpl.pricing.contracts import Currency
from bdpl.pricing.engine import _EVIDENCE_CLAIM, weakest

ZERO = Decimal(0)
BOB, USD = Currency.BOB, Currency.USD


def _n(v: object) -> str:
    """Exact decimal as plain text without trailing zeros (``800000.00`` → ``800000``); other values as ``str``."""
    if isinstance(v, Decimal):
        return "0" if v == 0 else format(v.normalize(), "f")
    return str(v)


def _s(v: Decimal | None) -> str | None:
    return None if v is None else _n(v)


def _ratio(num: Decimal, den: Decimal) -> str | None:
    """A share for display (4 places); ``None`` when the denominator is zero (E25: no division by zero)."""
    if den == 0:
        return None
    with decimal.localcontext(CONTEXT):
        return str((num / den).quantize(Decimal("0.0001")))


def _check(cid: str, ok: bool, detail: str) -> dict[str, Any]:
    return {"id": cid, "passed": bool(ok), "detail": detail}


# --------------------------------------------------------------------------- identity checks


def checks(book: SupplyBook) -> list[dict[str, Any]]:
    tape, out = book.tape, []

    # Journal: every entry balances per currency; running balances equal the journal.
    unbalanced = []
    sums: Counter = Counter()
    running: Counter = Counter()
    negative = []
    for je in book.journal:
        per: Counter = Counter()
        for p in je.postings:
            per[p.currency] += p.amount
            sums[(p.account, p.currency)] += p.amount
            if p.account is Account.CASH:
                running[p.currency] += p.amount
                if running[p.currency] < 0:
                    negative.append(f"{je.entry_id} {p.currency}")
        if any(per.values()):
            unbalanced.append(je.entry_id)
    out.append(_check("JOURNAL_BALANCED", not unbalanced, f"{len(book.journal)} entries; unbalanced {unbalanced[:5]}"))
    diff = [k for k in set(sums) | set(book.balances) if sums.get(k, ZERO) != book.balances.get(k, ZERO)]
    out.append(_check("RUNNING_EQUALS_JOURNAL", not diff, f"differences {sorted(map(str, diff))[:5]}"))
    out.append(_check("NO_NEGATIVE_CASH", not negative, f"negative after {negative[:5]}"))

    # Mass balance, day by day and in total (E22).
    opening = sum((s.litres for s in tape.opening_stock), ZERO)
    bad, prev = [], opening
    for d in book.days:
        if d.open_l != prev or d.close_l != d.open_l + d.discharged_l + d.domestic_l - d.sold_l - d.lost_l:
            bad.append(d.on.isoformat())
        prev = d.close_l
    layers_left = sum((ly.litres_in - ly.sold - ly.lost for ly in book.layers), ZERO)
    tot = {k: sum((getattr(d, k) for d in book.days), ZERO) for k in ("discharged_l", "domestic_l", "sold_l", "lost_l")}
    total_ok = prev == opening + tot["discharged_l"] + tot["domestic_l"] - tot["sold_l"] - tot["lost_l"] == layers_left
    out.append(_check("MASS_BALANCE", not bad and total_ok,
                      f"close {_n(prev)} = open {_n(opening)} + discharged {_n(tot['discharged_l'])} + domestic "
                      f"{_n(tot['domestic_l'])} − sold {_n(tot['sold_l'])} − losses {_n(tot['lost_l'])}; layers "
                      f"{_n(layers_left)}; bad days {bad[:5]}"))
    cap = tape.storage_capacity_l
    bounds = [d.on.isoformat() for d in book.days if not ZERO <= d.close_l <= cap]
    bounds += [ly.layer_id for ly in book.layers if ly.litres_in - ly.sold - ly.lost < 0]
    out.append(_check("STOCK_WITHIN_BOUNDS", not bounds, f"0 ≤ stock ≤ {_n(cap)} L; violations {bounds[:5]}"))

    # Every sold litre drawn once from one layer; no sale beyond stock or demand.
    drawn: Counter = Counter()
    dbl = []
    for d in book.days:
        for dr in d.draws:
            drawn[dr.layer_id] += dr.litres
        if sum((dr.litres for dr in d.draws), ZERO) != d.sold_l or d.sold_l > d.requested_l \
                or d.sold_l > d.open_l + d.discharged_l + d.domestic_l - d.lost_l:
            dbl.append(d.on.isoformat())
    dbl += [ly.layer_id for ly in book.layers if drawn[ly.layer_id] != ly.sold or ly.sold + ly.lost > ly.litres_in]
    out.append(_check("NO_DOUBLE_SALES", not dbl, f"Σ draws = sold, sold ≤ requested and stock; problems {dbl[:5]}"))
    svc = [d.on.isoformat() for d in book.days
           if not (ZERO <= d.eligible_sold_l <= d.sold_l and d.eligible_sold_l <= d.eligible_requested_l
                   <= d.requested_l and sum((dr.eligible for dr in d.draws), ZERO) == d.eligible_sold_l)]
    out.append(_check("SERVICE_IDENTITY", not svc,
                      f"requested = served + unserved; eligible within served and requested; bad {svc[:5]}"))

    # Lots: every ordered litre is discharged, waiting, failed or still on its way (E22, E26).
    lot_bad, by_lot = [], Counter()
    for ly in book.layers:
        if ly.origin is Origin.IMPORTED and ly.source in book.lots:
            by_lot[ly.source] += ly.litres_in
    for lot in book.lots.values():
        lid, q = lot.spec.lot_id, lot.spec.litres
        st = lot.state
        ok = by_lot[lid] == lot.discharged
        if st is LotState.DISCHARGED:
            ok &= lot.discharged == q
        elif st is LotState.AWAITING_DISCHARGE:
            ok &= ZERO <= lot.discharged < q
        else:
            ok &= lot.discharged == 0
        if not ok:
            lot_bad.append(lid)
    accepted = sum((x.spec.litres for x in book.lots.values() if x.arrived_on and x.state not in
                    (LotState.REJECTED, LotState.DEFAULTED)), ZERO)
    if sum((d.arrived_l for d in book.days), ZERO) != accepted:
        lot_bad.append("arrivals")
    if sum(by_lot.values(), ZERO) != tot["discharged_l"]:
        lot_bad.append("discharges")
    out.append(_check("LOT_CONSERVATION", not lot_bad, f"{len(book.lots)} lots; problems {lot_bad[:5]}"))
    failed = [x.spec.lot_id for x in book.lots.values() if x.state in (LotState.REJECTED, LotState.DEFAULTED)
              and (by_lot[x.spec.lot_id] or x.discharged)]
    out.append(_check("FAILED_LOTS_ADD_NO_STOCK", not failed, f"rejected or defaulted lots with stock {failed}"))

    # Values on the books match the physical records.
    inv: Counter = Counter()
    for ly in book.layers:
        inv[ly.currency] += (ly.litres_in - ly.sold - ly.lost) * ly.cost_per_l
    awaiting = sum((x.awaiting * x.spec.usd_per_l for x in book.lots.values()), ZERO)
    val_ok = all(sums.get((Account.INVENTORY, c), ZERO) == inv[c] for c in Currency) \
        and sums.get((Account.CARGO_AWAITING, USD), ZERO) == awaiting
    out.append(_check("INVENTORY_VALUE_MATCHES", val_ok,
                      f"INVENTORY {[_n(sums.get((Account.INVENTORY, c), ZERO)) for c in Currency]} vs layers "
                      f"{[_n(inv[c]) for c in Currency]}; cargo awaiting {_n(awaiting)}"))
    adv = sum((book.obligations[x.obligation_id].paid for x in book.lots.values()
               if x.spec.term is PaymentTerm.PREPAY and x.obligation_id
               and x.state in (LotState.ORDERED, LotState.IN_TRANSIT)), ZERO)
    rec = sum((x.receivable_open for x in book.lots.values()), ZERO)
    out.append(_check("ADVANCES_AND_CLAIMS_RECONCILE",
                      sums.get((Account.SUPPLIER_ADVANCE, USD), ZERO) == adv
                      and sums.get((Account.SUPPLIER_RECEIVABLE, USD), ZERO) == rec,
                      f"advances {_n(adv)} USD for cargo not arrived; open claims on suppliers {_n(rec)} USD"))
    pay = {k: sum((o.outstanding for o in book.obligations.values() if o.kind is k), ZERO)
           for k in (ObligationKind.INVOICE, ObligationKind.DOMESTIC)}
    out.append(_check("PAYABLES_RECONCILE",
                      -sums.get((Account.TRADE_PAYABLE, USD), ZERO) == pay[ObligationKind.INVOICE]
                      and -sums.get((Account.DOMESTIC_PAYABLE, BOB), ZERO) == pay[ObligationKind.DOMESTIC],
                      f"import invoices {_n(pay[ObligationKind.INVOICE])} USD, domestic {_n(pay[ObligationKind.DOMESTIC])} BOB"))

    # Prepaid cargo leaves only when paid in full (E26).
    early = []
    for x in book.lots.values():
        if x.spec.term is PaymentTerm.PREPAY and x.departed_on and x.obligation_id:
            ob = book.obligations[x.obligation_id]
            if sum((a for on, a in ob.payments if on <= x.departed_on), ZERO) != ob.amount:
                early.append(x.spec.lot_id)
    out.append(_check("PREPAID_CARGO_PAID_BEFORE_DEPARTURE", not early, f"departed unpaid {early}"))

    # Shortfalls: each failed due payment is recorded every day with a cause; the USD gap is their sum.
    sf_days = sum((len(d.shortfalls) for d in book.days), 0)
    gap_bad = [d.on.isoformat() for d in book.days
               if d.usd_gap != sum((s.outstanding for s in d.shortfalls if s.currency is USD), ZERO)]
    recorded = sum((o.shortfall_days for o in book.obligations.values()), 0) == sf_days
    causes = sum((sum(o.causes.values()) for o in book.obligations.values()), 0) == sf_days
    out.append(_check("SHORTFALL_EXPLAINED", recorded and causes and not gap_bad,
                      f"{sf_days} obligation-days short, each with a cause; USD gap mismatches {gap_bad[:5]}"))

    # Conversions: linked legs at the stated rate; fee separate (E23).
    fx_bad = []
    for je in book.journal:
        if je.kind != "FX_PURCHASE":
            continue
        assert je.fx is not None
        usd, rate, fee = je.fx
        legs = Counter()
        for p in je.postings:
            legs[(p.account, p.currency)] += p.amount
        if not (legs[(Account.CASH, USD)] == usd and legs[(Account.FX_POSITION, BOB)] == usd * rate
                and legs[(Account.FX_FEE, BOB)] == fee and legs[(Account.CASH, BOB)] == -(usd * rate + fee)):
            fx_bad.append(je.entry_id)
    out.append(_check("FX_LEGS_LINKED", not fx_bad, f"conversions with broken legs {fx_bad[:5]}"))
    quota_bad = []
    for d in book.days:
        if (d.fx_frozen and d.usd_bought) or (d.fx_quota is not None and d.usd_bought > d.fx_quota):
            quota_bad.append(d.on.isoformat())
    out.append(_check("FX_QUOTA_RESPECTED", not quota_bad, f"USD bought beyond quota or while frozen {quota_bad[:5]}"))

    # Volume split: origin attribution adds up (E25).
    by_origin: Counter = Counter()
    el_origin: Counter = Counter()
    for d in book.days:
        for dr in d.draws:
            by_origin[dr.origin] += dr.litres
            el_origin[dr.origin] += dr.eligible
    vs_ok = sum(by_origin.values(), ZERO) == tot["sold_l"] and sum(el_origin.values(), ZERO) == sum(
        (d.eligible_sold_l for d in book.days), ZERO)
    out.append(_check("VOLUME_SPLIT", vs_ok, f"sold by origin { {_n(k): _n(v) for k, v in by_origin.items()} }"))
    return out


# --------------------------------------------------------------------------- report


def _claim(book: SupplyBook) -> str:
    t = book.tape
    classes = [t.evidence_class, t.fx.evidence_class, t.demand.evidence_class, t.domestic.evidence_class]
    classes += [s.evidence_class for s in t.opening_stock]
    classes += [e.evidence_class for e in t.events if hasattr(e, "evidence_class")]
    return weakest(_EVIDENCE_CLAIM[c] for c in classes).value


def _runs(flags: list[bool]) -> int:
    best = cur = 0
    for f in flags:
        cur = cur + 1 if f else 0
        best = max(best, cur)
    return best


def _day_row(d) -> dict[str, Any]:
    cover = None
    if d.requested_l:
        with decimal.localcontext(CONTEXT):
            cover = str((d.close_l / d.requested_l).quantize(Decimal("0.01")))
    return {
        "on": d.on.isoformat(), "open_l": _n(d.open_l), "arrived_l": _n(d.arrived_l),
        "discharged_l": _n(d.discharged_l), "domestic_l": _n(d.domestic_l),
        "domestic_curtailed_l": _n(d.domestic_curtailed_l), "lost_l": _n(d.lost_l), "sold_l": _n(d.sold_l),
        "close_l": _n(d.close_l), "awaiting_discharge_l": _n(d.awaiting_l), "requested_l": _n(d.requested_l),
        "unserved_l": _n(d.unserved_l), "eligible_requested_l": _n(d.eligible_requested_l),
        "eligible_sold_l": _n(d.eligible_sold_l), "eligible_unserved_l": _n(d.eligible_unserved_l),
        "service_ratio": _ratio(d.sold_l, d.requested_l), "days_of_cover": cover,
        "imported_sold_l": _n(sum((x.litres for x in d.draws if x.origin is Origin.IMPORTED), ZERO)),
        "domestic_sold_l": _n(sum((x.litres for x in d.draws if x.origin is Origin.DOMESTIC), ZERO)),
        "receipts_bob": _n(d.receipts_bob), "cash_bob": _n(d.cash[BOB]), "cash_usd": _n(d.cash[USD]),
        "fx_rate": _n(d.fx_rate), "fx_quota_usd": _s(d.fx_quota), "fx_frozen": d.fx_frozen,
        "usd_due": _n(d.usd_due), "usd_bought": _n(d.usd_bought), "usd_gap": _n(d.usd_gap),
        "bob_covers_usd_gap": d.bob_covers_usd_gap,
        "shortfalls": [{"obligation_id": s.obligation_id, "kind": s.kind.value, "currency": s.currency.value,
                        "outstanding": _n(s.outstanding), "cause": s.cause.value} for s in d.shortfalls],
        "late_lots": [{"lot_id": a, "state": b, "missing_l": _n(c), "causes": list(e)} for a, b, c, e in d.late_lots],
        "routes_closed": list(d.routes_closed),
    }


def _lot_row(book: SupplyBook, lot) -> dict[str, Any]:
    ob = book.obligations.get(lot.obligation_id) if lot.obligation_id else None
    delay = None
    if lot.arrived_on:
        delay = (lot.arrived_on - lot.planned_eta).days
    return {
        "lot_id": lot.spec.lot_id, "supplier": lot.spec.supplier, "route": lot.spec.route,
        "term": lot.spec.term.value, "litres": _n(lot.spec.litres), "usd_per_l": _n(lot.spec.usd_per_l),
        "value_usd": _n(lot.value_usd), "ordered_on": lot.spec.on.isoformat(),
        "planned_departure": lot.planned_departure.isoformat(), "planned_arrival": lot.planned_eta.isoformat(),
        "departed_on": _s(lot.departed_on and lot.departed_on.isoformat()),
        "arrived_on": _s(lot.arrived_on and lot.arrived_on.isoformat()),
        "arrival_delay_days": delay, "discharged_l": _n(lot.discharged),
        "discharged_on": _s(lot.discharged_on and lot.discharged_on.isoformat()), "state": lot.state.value,
        "paid_usd": _n(ob.paid if ob else ZERO), "payment_due": _s(ob and ob.due_on.isoformat()),
        "claim_on_supplier_usd": _n(lot.receivable), "refunded_usd": _n(lot.refunded),
        "written_off_usd": _n(lot.written_off), "claim_open_usd": _n(lot.receivable_open),
        "wait_days": {_n(k): v for k, v in sorted(lot.wait_days.items()) if v},
        "delays": [{"on": a.isoformat(), "days": b, "cause": c} for a, b, c in lot.delays],
        "reject_reason": lot.reject_reason,
    }


def _summary(book: SupplyBook) -> dict[str, Any]:
    days, t = book.days, book.tape
    tot = lambda k: sum((getattr(d, k) for d in days), ZERO)
    requested, sold = tot("requested_l"), tot("sold_l")
    el_req, el_sold = tot("eligible_requested_l"), tot("eligible_sold_l")
    stockout = [d.unserved_l > 0 for d in days]
    first = next((d.on.isoformat() for d in days if d.unserved_l > 0), None)
    origin: Counter = Counter()
    el_origin: Counter = Counter()
    for d in days:
        for dr in d.draws:
            origin[dr.origin] += dr.litres
            el_origin[dr.origin] += dr.eligible
    opening_by_origin: Counter = Counter()
    for s in t.opening_stock:
        opening_by_origin[s.origin] += s.litres
    lots = list(book.lots.values())
    q = lambda states: sum((x.spec.litres for x in lots if x.state in states), ZERO)
    ob_causes: Counter = Counter()
    for o in book.obligations.values():
        ob_causes.update(o.causes)
    lot_wait: Counter = Counter()
    for x in lots:
        lot_wait.update(x.wait_days)
    so_cause_days: Counter = Counter()
    so_cause_l: Counter = Counter()
    for d in days:
        if d.unserved_l > 0:
            for c in {c for ll in d.late_lots for c in ll[3]}:
                so_cause_days[c] += 1
                so_cause_l[c] += d.unserved_l
    gaps = [d.usd_gap for d in days]
    rec_open = sum((x.receivable_open for x in lots), ZERO)
    return {
        "service": {
            "requested_l": _n(requested), "sold_l": _n(sold), "unserved_l": _n(requested - sold),
            "service_ratio": _ratio(sold, requested), "eligible_requested_l": _n(el_req),
            "eligible_sold_l": _n(el_sold), "eligible_unserved_l": _n(el_req - el_sold),
            "eligible_service_ratio": _ratio(el_sold, el_req), "stockout_days": sum(stockout),
            "first_stockout": first, "longest_stockout_run_days": _runs(stockout),
            "zero_demand_days": sum(1 for d in days if d.requested_l == 0),
        },
        "volumes": {
            "opening_stock_l": _n(sum(opening_by_origin.values(), ZERO)),
            "opening_stock_by_origin_l": {_n(k): _n(v) for k, v in sorted(opening_by_origin.items())},
            "imports_ordered_l": _n(sum((x.spec.litres for x in lots), ZERO)),
            "imports_arrived_accepted_l": _n(tot("arrived_l")),
            "imports_discharged_l": _n(tot("discharged_l")),
            "imports_awaiting_discharge_l": _n(sum((x.awaiting for x in lots), ZERO)),
            "imports_rejected_l": _n(q({LotState.REJECTED})), "imports_defaulted_l": _n(q({LotState.DEFAULTED})),
            "imports_not_arrived_l": _n(q({LotState.ORDERED, LotState.IN_TRANSIT})),
            "domestic_output_l": _n(tot("domestic_l")), "domestic_curtailed_l": _n(tot("domestic_curtailed_l")),
            "losses_l": _n(tot("lost_l")), "closing_stock_l": _n(days[-1].close_l if days else ZERO),
            "sold_by_origin_l": {o.value: _n(origin[o]) for o in Origin},
            "eligible_sold_by_origin_l": {o.value: _n(el_origin[o]) for o in Origin},
            "hedgeable_exposure_note": "Only imported litres carry USD benchmark exposure: eligible_sold_by_origin "
                                       "IMPORTED (and imports ordered) bound any S09 hedge, never national demand.",
        },
        "fx": {
            "days_frozen": sum(1 for d in days if d.fx_frozen),
            "usd_bought": _n(tot("usd_bought")), "days_with_usd_gap": sum(1 for g in gaps if g > 0),
            "max_usd_gap": _n(max(gaps, default=ZERO)),
            "days_usd_gap_with_bob_to_cover": sum(1 for d in days if d.bob_covers_usd_gap),
            "max_bob_on_a_gap_day": _n(max((d.cash[BOB] for d in days if d.usd_gap > 0), default=ZERO)),
        },
        "causes": {
            "obligation_days_short_by_cause": {_n(k): v for k, v in sorted(ob_causes.items())},
            "lot_wait_days_by_cause": {_n(k): v for k, v in sorted(lot_wait.items()) if v},
            "stockout_days_with_late_lot_by_cause": {_n(k): v for k, v in sorted(so_cause_days.items())},
            "unserved_l_on_days_with_late_lot_by_cause": {_n(k): _n(v) for k, v in sorted(so_cause_l.items())},
            "note": "A stockout day counts under every cause of every lot that was due by then and had not arrived; "
                    "causes overlap and are not an additive attribution.",
        },
        "cash": {
            "cash_bob": _n(book.cash(BOB)), "cash_usd": _n(book.cash(USD)),
            "supplier_claims_open_usd": _n(rec_open),
            "import_invoices_outstanding_usd": _n(sum((o.outstanding for o in book.obligations.values()
                                                        if o.kind is ObligationKind.INVOICE), ZERO)),
            "domestic_payable_outstanding_bob": _n(sum((o.outstanding for o in book.obligations.values()
                                                         if o.kind is ObligationKind.DOMESTIC), ZERO)),
            "prepayments_unpaid_usd": _n(sum((o.outstanding for o in book.obligations.values()
                                               if o.kind is ObligationKind.PREPAYMENT), ZERO)),
        },
    }


def _balance_sheet(book: SupplyBook) -> dict[str, Any]:
    rate = book.fx.bob_per_usd if book.fx else None
    rows = {f"{a.value}/{c.value}": _n(book.bal(a, c)) for a in Account for c in Currency if book.bal(a, c)}
    nav = {c.value: _n(sum((book.bal(a, c) for a in ASSETS | LIABILITIES), ZERO)) for c in Currency}
    with decimal.localcontext(CONTEXT):
        nav_bob = Decimal(nav["BOB"]) + Decimal(nav["USD"]) * (rate or 0)
    return {"balances": rows, "net_assets": nav, "executable_rate": _s(rate), "net_assets_bob_memo": _n(nav_bob)}


def report(book: SupplyBook) -> dict[str, Any]:
    t = book.tape
    cks = checks(book)
    return {
        "tape_id": t.tape_id, "title": t.title, "evidence_class": t.evidence_class.value, "claim": _claim(book),
        "start": t.start.isoformat(), "end": t.end.isoformat(), "storage_capacity_l": _n(t.storage_capacity_l),
        "rationing": t.rationing.value, "routes": list(t.routes),
        "status": "PASS" if all(c["passed"] for c in cks) else "FAIL",
        "checks": cks,
        "summary": _summary(book),
        "lots": [_lot_row(book, x) for x in sorted(book.lots.values(), key=lambda x: x.seq)],
        "obligations": [{
            "obligation_id": o.obligation_id, "kind": o.kind.value, "currency": o.currency.value,
            "amount": _n(o.amount), "paid": _n(o.paid), "cancelled": _n(o.cancelled),
            "outstanding": _n(o.outstanding), "due_on": o.due_on.isoformat(), "counterparty": o.counterparty,
            "lot_id": o.lot_id, "shortfall_days": o.shortfall_days,
            "first_shortfall_on": _s(o.first_shortfall_on and o.first_shortfall_on.isoformat()),
            "max_shortfall": _n(o.max_shortfall), "causes": {_n(k): v for k, v in sorted(o.causes.items())},
            "payments": [{"on": a.isoformat(), "amount": _n(b)} for a, b in o.payments],
        } for o in sorted(book.obligations.values(), key=lambda o: o.seq)],
        "layers": [{"layer_id": ly.layer_id, "origin": ly.origin.value, "currency": ly.currency.value,
                    "cost_per_l": _n(ly.cost_per_l), "received_on": ly.received_on.isoformat(),
                    "litres_in": _n(ly.litres_in), "sold": _n(ly.sold), "eligible_sold": _n(ly.eligible_sold),
                    "lost": _n(ly.lost), "remaining": _n(ly.remaining)} for ly in book.layers
                   if ly.origin is Origin.IMPORTED or ly.remaining or ly.lost],
        "days": [_day_row(d) for d in book.days],
        "audit": [{"event_id": a.event_id, "on": a.on.isoformat(), "type": a.type, "status": a.status,
                   "entries": list(a.entries), "reasons": list(a.reasons)} for a in book.audit],
        "journal": [{"entry_id": j.entry_id, "on": j.on.isoformat(), "source": j.source, "kind": j.kind,
                     "memo": j.memo, "postings": [{"account": p.account.value, "currency": p.currency.value,
                                                   "amount": _n(p.amount)} for p in j.postings]}
                    for j in book.journal],
        "balance_sheet": _balance_sheet(book),
    }


__all__ = ["checks", "report"]

