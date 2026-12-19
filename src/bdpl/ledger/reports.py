"""S03 outputs and identity checks: cash ladder, NAV, outstanding claims, fiscal bridge and audit.

Every check is recomputed from the journal and the obligation register, not from the engine's
running balances, so a bookkeeping bug shows up as a failed identity rather than a silent number.
"""

from __future__ import annotations

import decimal
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from bdpl.ledger.contracts import Account, CashFlow, Entity, Nature
from bdpl.ledger.engine import _DEBTOR_ACCOUNT, BOB, USD, ZERO, Book, ObligationKind, claim_label
from bdpl.pricing.contracts import Currency
from bdpl.pricing.engine import CONTEXT

def _s(v: Decimal) -> str:
    return str(v)


def _journal_balances(book: Book, upto: date | None = None) -> defaultdict[tuple[Entity, Account, Currency], Decimal]:
    out: defaultdict[tuple[Entity, Account, Currency], Decimal] = defaultdict(Decimal)
    for je in book.journal:
        if upto is None or je.on <= upto:
            for p in je.postings:
                out[(p.entity, p.account, p.currency)] += p.amount
    return out


# --------------------------------------------------------------------------- checks


def checks(book: Book) -> list[dict[str, Any]]:
    """Identity checks of R2 §4.2 and E15–E21. Each returns id, passed and detail."""
    res: list[dict[str, Any]] = []

    def add(cid: str, ok: bool, detail: str) -> None:
        res.append({"id": cid, "passed": bool(ok), "detail": detail})

    # 1. Every entry balances per entity and currency.
    bad = []
    for je in book.journal:
        sums: defaultdict[tuple[Entity, Currency], Decimal] = defaultdict(Decimal)
        for p in je.postings:
            sums[(p.entity, p.currency)] += p.amount
        if any(sums.values()):
            bad.append(je.entry_id)
    add("JOURNAL_BALANCED", not bad, f"{len(book.journal)} entries; unbalanced {bad or 'none'}")

    jb = _journal_balances(book)
    add("RUNNING_EQUALS_JOURNAL", all(jb[k] == v for k, v in book.balances.items()) and
        all(book.balances[k] == v for k, v in jb.items()), "running balances equal journal sums")

    # 2. Cash identity per day: close = open + Σ flows, and close equals the journal's CASH balance.
    prev: dict[tuple[Entity, Currency], Decimal] = defaultdict(Decimal)
    ident_bad, neg = [], []
    for snap in book.snapshots:
        day_bal = _journal_balances(book, snap.on)
        for k, close in snap.cash.items():
            flows = sum(snap.flows[k].values(), ZERO)
            if prev[k] + flows != close or day_bal[(k[0], Account.CASH, k[1])] != close:
                ident_bad.append(f"{snap.on} {k[0]} {k[1]}")
            if close < 0:
                neg.append(f"{snap.on} {k[0]} {k[1]} {close}")
            prev[k] = close
    add("CASH_IDENTITY", not ident_bad, "Cash_close = Cash_open + receipts − payments ± conversions + external funding "
        f"± collateral, every day; failures {ident_bad[:5] or 'none'}")
    add("NO_NEGATIVE_CASH", not neg, f"unrestricted cash ≥ 0 every day (shortfalls stay unpaid); {neg[:5] or 'none'}")
    drawn_ok = all(f.drawn <= f.spec.limit for f in book.facilities.values())
    add("CREDIT_WITHIN_LIMIT", drawn_ok, "; ".join(f"{f.spec.facility_id} drawn {f.drawn} ≤ {f.spec.limit}"
                                                    for f in book.facilities.values()) or "no facility")

    # 3. Obligations reconcile to the liability (and receivable) accounts; nothing disappears.
    recon_bad = []
    for kind, acct in _DEBTOR_ACCOUNT.items():
        if acct is None:
            continue
        for e in Entity:
            for c in Currency:
                reg = sum((o.outstanding for o in book.obligations.values()
                           if o.kind is kind and o.debtor is e and o.currency is c), ZERO)
                if -jb[(e, acct, c)] != reg:
                    recon_bad.append(f"{kind} {e} {c}: register {reg} vs {acct} {-jb[(e, acct, c)]}")
    for e in Entity:
        owed_to = sum((o.outstanding for o in book.obligations.values()
                       if o.kind is ObligationKind.CLAIM and o.creditor is e), ZERO)
        if jb[(e, Account.CLAIM_RECEIVABLE, BOB)] != owed_to:
            recon_bad.append(f"claims owed to {e}: register {owed_to} vs receivable {jb[(e, Account.CLAIM_RECEIVABLE, BOB)]}")
    inter = jb[(Entity.FUND, Account.CLAIM_RECEIVABLE, BOB)] + jb[(Entity.IMPORTER, Account.CLAIM_PAYABLE, BOB)]
    inter2 = jb[(Entity.IMPORTER, Account.CLAIM_RECEIVABLE, BOB)] + jb[(Entity.FUND, Account.CLAIM_PAYABLE, BOB)]
    if inter or inter2:
        recon_bad.append(f"inter-entity claims do not mirror ({inter}, {inter2})")
    tax = jb[(Entity.TREASURY, Account.TAX_RECEIVABLE, BOB)] + sum(
        (jb[(Entity.IMPORTER, a, BOB)] for a in (Account.VAT_OUTPUT_PAYABLE, Account.VAT_INPUT_CREDIT, Account.VAT_DUE)),
        ZERO)
    if tax:
        recon_bad.append(f"treasury tax receivable does not mirror importer VAT accounts ({tax})")
    conserved = [o.obligation_id for o in book.obligations.values()
                 if o.amount != o.paid + o.written_off + o.outstanding or o.paid != sum((a for _, a in o.payments), ZERO)]
    add("CLAIMS_RECONCILE", not recon_bad and not conserved,
        f"register = payables/receivables, inter-entity mirror, amount = paid + written off + outstanding; "
        f"{recon_bad[:5] or 'ok'}{'; not conserved ' + str(conserved) if conserved else ''}")
    silent = [o.obligation_id for o in book.obligations.values() if o.written_off and not any(
        a.type == "WRITE_OFF" and a.detail.get("obligation") == o.obligation_id for a in book.audit)]
    add("NO_SILENT_WRITEOFF", not silent, f"every write-off has an authorized WRITE_OFF event; {silent or 'ok'}")

    # 4. Collateral: register = account; only releases credit it; payments never draw on it.
    coll_reg: defaultdict[tuple[Entity, Currency], Decimal] = defaultdict(Decimal)
    for (e, c, _), v in book.collateral.items():
        coll_reg[(e, c)] += v
    coll_bad = [f"{e} {c}" for e in Entity for c in Currency if coll_reg[(e, c)] != jb[(e, Account.COLLATERAL_POSTED, c)]]
    misuse = [je.entry_id for je in book.journal for p in je.postings
              if p.account is Account.COLLATERAL_POSTED and p.amount < 0 and je.kind not in ("COLLATERAL_RELEASE",)]
    add("COLLATERAL_NOT_SPENT", not coll_bad and not misuse,
        f"encumbered cash only leaves through a release; mismatches {coll_bad or 'none'}, misuse {misuse or 'none'}")

    # 5. FX: linked legs at the stated rate; fee separate; valuation never touches cash.
    fx_bad = []
    for je in book.journal:
        if je.kind != "FX_TRADE":
            continue
        usd_leg = sum((p.amount for p in je.postings if p.account is Account.FX_POSITION and p.currency is USD), ZERO)
        bob_leg = sum((p.amount for p in je.postings if p.account is Account.FX_POSITION and p.currency is BOB), ZERO)
        usd, rate = je.trade
        with decimal.localcontext(CONTEXT):
            if abs(usd_leg) != usd or abs(bob_leg) != usd * rate or (usd_leg > 0) == (bob_leg > 0):
                fx_bad.append(je.entry_id)
    add("FX_LEGS_LINKED", not fx_bad, f"{sum(je.kind == 'FX_TRADE' for je in book.journal)} trades; bad {fx_bad or 'none'}")
    add("VALUATION_NOT_CASH", all(a.entries == () for a in book.audit if a.type == "FX_MARK"),
        f"{len(book.valuations)} valuation memos; no FX_MARK produced a journal entry")

    # 6. Levy counted once: fund settlement income − expense equals Σ J from sales.
    with decimal.localcontext(CONTEXT):
        sum_j = sum((s.claim_j for s in book.sales), ZERO)
        fund_net = -(jb[(Entity.FUND, Account.SETTLEMENT_INCOME, BOB)] + jb[(Entity.FUND, Account.SETTLEMENT_EXPENSE, BOB)])
    add("LEVY_COUNTED_ONCE", fund_net == sum_j,
        f"fund net settlement {fund_net} = Σ J {sum_j}; levy inside J {sum((s.levy_part for s in book.sales), ZERO)}, "
        "no separate levy receipt exists")

    # 7. VAT credits are offsets, never cash: no CASH posting in a VAT declaration.
    vat_cash = [je.entry_id for je in book.journal if je.kind == "VAT_DECLARATION"
                and any(p.account is Account.CASH for p in je.postings)]
    add("VAT_CREDIT_NOT_CASH", not vat_cash, f"VAT declarations move no cash; {vat_cash or 'ok'}")

    # 8. Day-level shortfalls are recorded (month-end cannot hide them).
    unrecorded = [o.obligation_id for o in book.obligations.values()
                  if any(p_on > o.due_on for p_on, _ in o.payments) and o.first_shortfall_on is None]
    add("SHORTFALL_RECORDED", not unrecorded, f"late payments without a shortfall record: {unrecorded or 'none'}")
    return res


# --------------------------------------------------------------------------- reports


def _ob_json(o, on: date) -> dict[str, Any]:
    return {
        "obligation_id": o.obligation_id, "kind": o.kind.value, "debtor": o.debtor.value,
        "creditor": o.creditor.value if isinstance(o.creditor, Entity) else o.creditor, "currency": o.currency.value,
        "amount": _s(o.amount), "paid": _s(o.paid), "written_off": _s(o.written_off), "outstanding": _s(o.outstanding),
        "accrued_on": str(o.accrued_on), "due_on": str(o.due_on), "state": o.state(on).value,
        "days_outstanding": o.days_outstanding(on),
        "payments": [{"on": str(d), "amount": _s(a)} for d, a in o.payments],
        "first_shortfall_on": None if o.first_shortfall_on is None else str(o.first_shortfall_on),
        "shortfall_days": o.shortfall_days, "max_shortfall": _s(o.max_shortfall), "detail": dict(o.detail),
    }


def cash_ladder(book: Book) -> list[dict[str, Any]]:
    """Daily rows per entity and currency with movement, arrears, or at a month end; ``open`` is the prior close."""
    rows = []
    prev: dict[tuple[Entity, Currency], Decimal] = defaultdict(Decimal)
    for s in book.snapshots:
        for (e, c), close in s.cash.items():
            fl = s.flows[(e, c)]
            arrears = s.arrears.get((e, c), ZERO)
            month_end = (s.on + timedelta(days=1)).month != s.on.month or s.on == book.tape.end
            # Days without movement or arrears add nothing to the identity; month ends are always shown.
            if not any(fl.values()) and not arrears and not (month_end and (close or prev[(e, c)])):
                continue
            rows.append({
                "on": str(s.on), "entity": e.value, "currency": c.value, "open": _s(prev[(e, c)]),
                **{f.value.lower(): _s(fl.get(f, ZERO)) for f in CashFlow}, "close": _s(close),
                "collateral": _s(s.collateral[(e, c)]), "arrears": _s(arrears),
                "credit_drawn": _s(s.credit_drawn.get((e, c), ZERO)),
            })
            prev[(e, c)] = close
    return rows


def usd_ladder(book: Book, on: date, entity: Entity = Entity.FUND) -> dict[str, Any]:
    """Unrestricted USD against USD obligations due in the next 30 and 90 days (and already past due)."""
    snap = next(s for s in book.snapshots if s.on == on)
    cash = snap.cash[(entity, USD)]
    fac = book.facility_for(entity, USD)
    headroom = fac.headroom if fac else ZERO
    out = {"on": str(on), "entity": entity.value, "unrestricted_usd": _s(cash),
           "encumbered_usd": _s(snap.collateral[(entity, USD)]), "credit_headroom_usd": _s(headroom)}
    for label, days in (("past_due", 0), ("next_30d", 30), ("next_90d", 90)):
        horizon = on + timedelta(days=days)
        due = sum((o.outstanding for o in book.obligations.values() if o.debtor is entity and o.currency is USD
                   and o.outstanding and (o.due_on <= on if days == 0 else o.due_on <= horizon)), ZERO)
        out[label] = {"due_usd": _s(due), "gap_usd": _s(cash + headroom - due)}
    return out


def nav_series(book: Book) -> list[dict[str, Any]]:
    out = []
    for s in book.snapshots:
        out.append({"on": str(s.on), "mark": _s(s.mark), **{e.value: _s(v) for e, v in s.nav_bob.items()}})
        out[-1]["fund_unrestricted_bob"] = _s(s.cash[(Entity.FUND, BOB)])
        out[-1]["fund_unrestricted_usd"] = _s(s.cash[(Entity.FUND, USD)])
        out[-1]["fund_arrears_bob"] = _s(s.arrears.get((Entity.FUND, BOB), ZERO))
        out[-1]["fund_arrears_usd"] = _s(s.arrears.get((Entity.FUND, USD), ZERO))
    return out


def monthly(book: Book) -> list[dict[str, Any]]:
    """Month-end versus intramonth: a positive month-end NAV must not hide a day of unpaid obligations (E21)."""
    by_month: defaultdict[tuple[int, int], list] = defaultdict(list)
    for s in book.snapshots:
        by_month[(s.on.year, s.on.month)].append(s)
    out = []
    for (y, m), snaps in sorted(by_month.items()):
        last = snaps[-1]
        rows = {}
        for e in Entity:
            short_days = [s.on for s in snaps if any(v > 0 for (en, _), v in s.arrears.items() if en is e)]
            rows[e.value] = {
                "month_end_nav_bob": _s(last.nav_bob[e]),
                "month_end_cash_bob": _s(last.cash[(e, BOB)]), "month_end_cash_usd": _s(last.cash[(e, USD)]),
                "min_cash_bob": _s(min(s.cash[(e, BOB)] for s in snaps)),
                "min_cash_usd": _s(min(s.cash[(e, USD)] for s in snaps)),
                "days_with_arrears": len(short_days),
                "first_arrears_day": str(short_days[0]) if short_days else None,
                "max_arrears_bob": _s(max(s.arrears.get((e, BOB), ZERO) for s in snaps)),
                "max_arrears_usd": _s(max(s.arrears.get((e, USD), ZERO) for s in snaps)),
                "month_end_arrears_bob": _s(last.arrears.get((e, BOB), ZERO)),
                "month_end_arrears_usd": _s(last.arrears.get((e, USD), ZERO)),
                "hidden_by_month_end": bool(short_days) and last.nav_bob[e] > 0
                and not any(last.arrears.get((e, c), ZERO) for c in Currency),
            }
        out.append({"month": f"{y:04d}-{m:02d}", "end": str(last.on), "entities": rows})
    return out


def fiscal_bridge(book: Book) -> dict[str, Any]:
    """Gross VAT (model) → credits → net accrued → declared → cash collected; seed capital and fund result (E20)."""
    jb = _journal_balances(book)
    with decimal.localcontext(CONTEXT):
        gross = sum((r[1] for r in book.vat_out), ZERO)
        credits = sum((r[1] for r in book.vat_in), ZERO)
        collected = sum((a for o in book.obligations.values() if o.kind is ObligationKind.VAT for _, a in o.payments),
                        ZERO)
        lags = [{"obligation": o.obligation_id, "period_end": o.detail.get("period_end"), "due_on": str(o.due_on),
                 "paid_on": [str(d) for d, _ in o.payments],
                 "lag_days_from_period_end": [(d - date.fromisoformat(o.detail["period_end"])).days for d, _ in o.payments]}
                for o in book.obligations.values() if o.kind is ObligationKind.VAT]
        sum_j = sum((s.claim_j for s in book.sales), ZERO)
        levy = sum((s.levy_part for s in book.sales), ZERO)
        owed_to_fund = sum((s.claim_j for s in book.sales if s.claim_j > 0), ZERO)
        owed_by_fund = -sum((s.claim_j for s in book.sales if s.claim_j < 0), ZERO)
        interest = sum((f.interest_paid + f.interest_payable for f in book.facilities.values()), ZERO)
        out = {
            "vat": {
                "gross_output_vat_model": _s(gross),
                "input_credits_accrued": _s(credits),
                "net_vat_accrued_treasury": _s(-jb[(Entity.TREASURY, Account.TAX_REVENUE, BOB)]),
                "net_vat_declared": _s(sum((Decimal(d["net_due"]) for d in book.vat_declarations), ZERO)),
                "credit_carried_forward": _s(book.vat_carry),
                "undeclared_output_vat": _s(-jb[(Entity.IMPORTER, Account.VAT_OUTPUT_PAYABLE, BOB)]),
                "cash_collected_by_treasury": _s(collected),
                "receivable_outstanding": _s(jb[(Entity.TREASURY, Account.TAX_RECEIVABLE, BOB)]),
                "lags": lags,
                "note": "Gross VAT is the model's q × T; credits reduce what is owed but are never cash; the treasury's "
                        "cash arrives only when a declaration is paid. IEHD excluded (S02 residual).",
            },
            "fund": {
                "seed_capital": {c.value: _s(jb[(Entity.TREASURY, Account.INVESTMENT_IN_FUND, c)]
                                             + (Decimal(book.closure.get(f"seed_{c.value}", "0")) if book.closure else ZERO))
                                 for c in Currency},
                "net_settlement_sum_j": _s(sum_j),
                "claims_owed_to_fund": _s(owed_to_fund), "claims_owed_by_fund": _s(owed_by_fund),
                "levy_inside_j": _s(levy), "smoothing_part_of_j": _s(sum_j - levy),
                "interest_cost": _s(interest),
                "fx_fees_bob": _s(jb[(Entity.FUND, Account.FX_FEE, BOB)]),
                "closure": book.closure,
            },
            "treasury_cash": {c.value: _s(book.cash(Entity.TREASURY, c)) for c in Currency},
            "treasury_fund_result": {c.value: _s(-jb[(Entity.TREASURY, Account.FUND_RESULT, c)]) for c in Currency},
        }
    return out


def balance_sheet(book: Book) -> dict[str, Any]:
    jb = _journal_balances(book)
    out: dict[str, Any] = {}
    mark = book.mark
    for e in Entity:
        accts = {f"{a.value}/{c.value}": _s(v) for (en, a, c), v in sorted(jb.items(), key=lambda kv: (kv[0][1], kv[0][2]))
                 if en is e and v}
        out[e.value] = {"accounts_debit_positive": accts, "nav_bob_at_mark": _s(book.nav(e, mark))}
    with decimal.localcontext(CONTEXT):
        cons = sum((book.nav(e, mark) for e in Entity), ZERO) - sum(
            (jb[(Entity.TREASURY, Account.INVESTMENT_IN_FUND, c)] * (mark if c is USD else 1) for c in Currency), ZERO)
    out["CONSOLIDATED_NAV_BOB"] = _s(cons)
    out["mark"] = _s(mark)
    out["note"] = ("NAV = assets − liabilities at the marking rate; collateral counts as an asset but not as "
                   "unrestricted cash. Consolidated NAV replaces the treasury's seed capital at cost by the fund's own "
                   "net assets. Real NAV needs a price index (not acquired).")
    return out


def report(book: Book) -> dict[str, Any]:
    with decimal.localcontext(CONTEXT):
        return _report(book)


def _report(book: Book) -> dict[str, Any]:
    end = book.tape.end
    month_ends = sorted({s.on for s in book.snapshots
                         if (s.on + timedelta(days=1)).month != s.on.month or s.on == end})
    chk = checks(book)
    return {
        "tape_id": book.tape.tape_id, "title": book.tape.title, "claim": claim_label(book).value,
        "evidence_class": book.tape.evidence_class.value, "start": str(book.tape.start), "end": str(end),
        "status": "PASS" if all(c["passed"] for c in chk) else "FAIL",
        "checks": chk,
        "audit": [{"event_id": a.event_id, "on": str(a.on), "type": a.type, "status": a.status,
                   "entries": list(a.entries), "reasons": list(a.reasons), "detail": dict(a.detail)} for a in book.audit],
        "journal": [{"entry_id": je.entry_id, "on": str(je.on), "event_id": je.event_id, "kind": je.kind, "memo": je.memo,
                     "postings": [{"entity": p.entity.value, "account": p.account.value, "currency": p.currency.value,
                                   "amount": _s(p.amount), "flow": p.flow.value if p.flow else None}
                                  for p in je.postings]} for je in book.journal],
        "sales": [{"event_id": s.event_id, "on": str(s.on), "litres": _s(s.litres), "pump_price": _s(s.pump_price),
                   "vat_per_l": _s(s.vat_per_l), "compensated_cost": _s(s.compensated_cost), "levy_per_l": _s(s.levy_per_l),
                   "levy_in_vat_base": s.levy_in_vat_base, "claim_j": _s(s.claim_j), "levy_part": _s(s.levy_part),
                   "cost_source": s.cost_source, "claim": s.claim.value, "obligation": s.obligation_id}
                  for s in book.sales],
        "obligations": [_ob_json(o, end) for o in book.obligations.values()],
        "outstanding": [_ob_json(o, end) for o in book.obligations.values() if o.outstanding],
        "facilities": [{"facility_id": f.spec.facility_id, "entity": f.spec.entity.value, "currency": f.spec.currency.value,
                        "limit": _s(f.spec.limit), "drawn": _s(f.drawn), "headroom": _s(f.headroom),
                        "interest_payable": _s(f.interest_payable), "interest_paid": _s(f.interest_paid),
                        "provider": f.spec.provider, "authorization": f.spec.authorization,
                        "draws": [{"on": str(d), "amount": _s(a)} for d, a in f.draws]} for f in book.facilities.values()],
        "valuations": [{"on": str(v.on), "event_id": v.event_id, "entity": v.entity.value,
                        "usd_net_position": _s(v.usd_net_position), "old_rate": _s(v.old_rate),
                        "new_rate": _s(v.new_rate), "unrealized_gain_bob": _s(v.gain_bob), "cash": "0"}
                       for v in book.valuations],
        "cash_ladder": cash_ladder(book),
        "usd_ladder": [usd_ladder(book, d) for d in month_ends],
        "nav": nav_series(book),
        "monthly": monthly(book),
        "fiscal_bridge": fiscal_bridge(book),
        "balance_sheet": balance_sheet(book),
    }


__all__ = ["checks", "report", "cash_ladder", "usd_ladder", "monthly", "fiscal_bridge", "balance_sheet", "Nature"]
