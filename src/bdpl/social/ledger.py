"""E58: a voucher programme settled claim by claim. The appropriation is the most it can ever owe.

A claim is paid, cut or refused, and the reason is kept. Money that a valid claim did not get is
*unmet*, never a debt of the programme or of the fuel fund. Amounts are cents of BOB, rounded down.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from decimal import ROUND_DOWN, Decimal
from enum import StrEnum
from typing import Any

from bdpl.social.contracts import Entitlement, Oversubscription, ProgrammeCase

ZERO, CENT = Decimal(0), Decimal("0.01")


class Outcome(StrEnum):
    PAID = "PAID"
    PART_PAID = "PART_PAID"  # valid, but the money ran short
    UNMET = "UNMET"  # valid, and no money was left
    NOT_ISSUED = "NOT_ISSUED"  # no such entitlement, or it was refused or put on the waiting list
    DUPLICATE = "DUPLICATE"  # the same sale claimed twice
    WRONG_MONTH = "WRONG_MONTH"
    LIMIT_USED = "LIMIT_USED"


def cents(x: Decimal) -> Decimal:
    return x.quantize(CENT, rounding=ROUND_DOWN)


def issue(case: ProgrammeCase) -> tuple[dict[str, Entitlement], list[dict[str, Any]], Decimal]:
    """Applications in order. With full reservation the last ones wait rather than hold an unfunded promise."""
    p = case.programme
    budget, promised = p.appropriation_bob - p.administration_bob, ZERO
    issued, rows = {}, []
    for e in case.entitlements:
        face = cents(e.max_litres * p.benefit_bob_per_l)
        if e.category not in p.eligible_categories:
            status = "NOT_ELIGIBLE"
        elif p.fully_reserved and promised + face > budget:
            status = "WAITING_LIST"
        else:
            status, promised = "ISSUED", promised + face
            issued[e.voucher_id] = e
        rows.append({"voucher_id": e.voucher_id, "holder": e.holder, "category": e.category, "month": e.month.isoformat(), "face_bob": face, "status": status})
    return issued, rows, promised


def settle(case: ProgrammeCase) -> dict[str, Any]:
    p = case.programme
    issued, applications, promised = issue(case)
    budget = p.appropriation_bob - p.administration_bob
    left, used, seen = budget, defaultdict(lambda: ZERO), set()
    month_left: dict[date, Decimal] = {}
    owed: dict[date, Decimal] = defaultdict(lambda: ZERO)  # provider payable by due date
    accrued: dict[date, Decimal] = defaultdict(lambda: ZERO)
    rows: list[dict[str, Any]] = []
    waiting: dict[date, list[dict[str, Any]]] = defaultdict(list)

    def room(month: date) -> Decimal:
        cap = month_left.setdefault(month, left if p.monthly_ceiling_bob is None else p.monthly_ceiling_bob)
        return left if p.monthly_ceiling_bob is None else min(cap, left)

    def pay(row: dict[str, Any], amount: Decimal, month: date, on: date) -> None:
        nonlocal left
        left -= amount
        month_left[month] -= amount
        row |= {"paid_bob": amount, "unmet_bob": row["valid_bob"] - amount, "accrued_on": on.isoformat(),
                "outcome": Outcome.PAID if amount == row["valid_bob"] else Outcome.PART_PAID if amount else Outcome.UNMET}
        accrued[on] += amount
        owed[on + timedelta(days=p.reimbursement_lag_days)] += amount

    for c in case.claims:
        e = issued.get(c.voucher_id)
        month, sale = c.on.replace(day=1), (c.provider, c.receipt)
        row = {"claim_id": c.claim_id, "voucher_id": c.voucher_id, "on": c.on.isoformat(), "provider": c.provider, "receipt": c.receipt, "litres": c.litres, "valid_litres": ZERO,
               "valid_bob": ZERO, "paid_bob": ZERO, "unmet_bob": ZERO, "audited_ineligible": c.audited_ineligible, "accrued_on": None}
        rows.append(row)
        spare = ZERO if e is None else e.max_litres - used[c.voucher_id]
        why = (Outcome.DUPLICATE if sale in seen else Outcome.NOT_ISSUED if e is None else Outcome.WRONG_MONTH if month != e.month
               else Outcome.LIMIT_USED if spare <= 0 else None)
        if why is not None:
            row["outcome"] = why
            continue
        seen.add(sale)
        litres = min(c.litres, spare)
        used[c.voucher_id] += litres
        row |= {"valid_litres": litres, "valid_bob": cents(litres * p.benefit_bob_per_l)}
        if p.rule is Oversubscription.PRO_RATA:
            waiting[month].append(row)
        else:
            pay(row, min(row["valid_bob"], room(month)), month, c.on)
    for month in sorted(waiting):  # settled together on the last day of the month
        end = min((month + timedelta(days=32)).replace(day=1) - timedelta(days=1), case.closes_on)
        asked, have = sum(r["valid_bob"] for r in waiting[month]), room(month)
        for r in waiting[month]:
            pay(r, r["valid_bob"] if asked <= have else cents(r["valid_bob"] * have / asked), month, end)

    ladder, payable, cash = [], ZERO, p.appropriation_bob - p.administration_bob
    for d in sorted(set(accrued) | set(owed)):
        payable += accrued[d] - owed[d]
        cash -= owed[d]
        ladder.append({"on": d.isoformat(), "accrued_bob": accrued[d], "paid_out_bob": owed[d], "payable_bob": payable, "cash_bob": cash, "uncommitted_bob": cash - payable})
    total = lambda k, keep=lambda r: True: sum((r[k] for r in rows if keep(r)), ZERO)
    paid = total("paid_bob")
    good = [r for r in rows if r["valid_litres"] > 0]
    refused = {o.value: sum(r["outcome"] is o for r in rows) for o in Outcome}
    return {"case_id": case.case_id, "title": case.title, "applications": applications, "claims": rows, "cash_ladder": ladder, "claims_by_outcome": refused,
            "appropriation_bob": p.appropriation_bob, "administration_bob": p.administration_bob, "benefits_paid_bob": paid, "unspent_bob": left,
            "unmet_bob": total("unmet_bob"), "leakage_bob": total("paid_bob", lambda r: r["audited_ineligible"]),
            "litres_over_limit": sum((r["litres"] - r["valid_litres"] for r in rows if r["valid_litres"]), ZERO),
            "waiting_list": sum(a["status"] == "WAITING_LIST" for a in applications), "promised_bob": promised,
            "promised_beyond_budget_bob": max(promised - budget, ZERO), "owed_beyond_appropriation_bob": max(paid + p.administration_bob - p.appropriation_bob, ZERO),
            "checks": {"MONEY_ADDS_UP": p.administration_bob + paid + left == p.appropriation_bob, "NEVER_ABOVE_APPROPRIATION": left >= 0,
                       "CASH_NEVER_NEGATIVE": all(x["cash_bob"] >= 0 and x["uncommitted_bob"] >= 0 for x in ladder), "PROVIDERS_PAID_IN_FULL": payable == 0,
                       "EVERY_VALID_CLAIM_EXPLAINED": all(r["paid_bob"] + r["unmet_bob"] == r["valid_bob"] for r in rows),
                       "NO_SALE_PAID_TWICE": len({(r["provider"], r["receipt"]) for r in good}) == len(good)}}


__all__ = ["Outcome", "cents", "issue", "settle"]
