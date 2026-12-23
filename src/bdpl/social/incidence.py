"""E59: where the same budget goes under each instrument, for synthetic groups.

Every BOB of a budget ends in exactly one place: administration, unspent, kept by sellers, vulnerable
people or others. Group shares are invented, so results are ranges and break-even points, not
estimates. Nothing here measures welfare.
"""

from __future__ import annotations

from decimal import Decimal
from itertools import product
from typing import Any

from bdpl.social.contracts import Group, IncidenceSpec, Instrument, InstrumentKind

ONE, ZERO = Decimal(1), Decimal(0)
LEVELS = ("LOW", "MID", "HIGH")


def reach(g: Group, level: str = "MID", passed: Decimal | None = None) -> Decimal:
    """Part of a price change on this group's litres that ends with vulnerable people."""
    t = g.passed_on.at(level) if passed is None or not g.passed_on.high else passed  # households have nobody to pass it to
    return (ONE - t) * g.vulnerable_users.at(level) + t * g.vulnerable_customers.at(level)


def vulnerable_share(spec: IncidenceSpec, level: str = "MID", passed: Decimal | None = None, only: tuple[str, ...] = ()) -> Decimal:
    """The same over all diesel, or over some groups weighted by their litres."""
    gs = [g for g in spec.groups if not only or g.group_id in only]
    return sum((g.litres_share * reach(g, level, passed) for g in gs), ZERO) / sum((g.litres_share for g in gs), ZERO)


def extremes(spec: IncidenceSpec, only: tuple[str, ...] = ()) -> tuple[Decimal, Decimal]:
    """Lowest and highest vulnerable share over every low/high corner. Each group's part is monotone in each input."""
    gs = [g for g in spec.groups if not only or g.group_id in only]
    lo = hi = ZERO
    for g in gs:
        c = [(ONE - t) * u + t * v for t, u, v in product((g.passed_on.low, g.passed_on.high), (g.vulnerable_users.low, g.vulnerable_users.high),
                                                          (g.vulnerable_customers.low, g.vulnerable_customers.high))]
        lo, hi = lo + g.litres_share * min(c), hi + g.litres_share * max(c)
    w = sum((g.litres_share for g in gs), ZERO)
    return lo / w, hi / w


def split(spec: IncidenceSpec, i: Instrument, admin: Decimal, uptake: Decimal, leak: Decimal, price: Decimal, target: Decimal) -> dict[str, Decimal]:
    """One BOB of budget. ``target``: vulnerable part among those the money is meant for."""
    offered = ONE - admin
    spent = offered * uptake
    if i.kind is InstrumentKind.CASH:  # the target is the vulnerable group; leakage goes to others
        kept, good = ZERO, spent * (ONE - leak)
    else:
        kept = spent * (ONE - leak) * (ONE - price) if i.kind is not InstrumentKind.VOUCHER else ZERO
        good = (spent * (ONE - leak) - kept) * target
    return {"administration": admin, "unspent": offered - spent, "kept_by_sellers": kept, "vulnerable": good, "others": spent - kept - good}


def _target(spec: IncidenceSpec, i: Instrument) -> tuple[Decimal, Decimal, Decimal]:
    if i.kind is InstrumentKind.CASH:
        return ONE, ONE, ONE
    if i.kind is InstrumentKind.TRANSIT:  # paid for cheaper fares: what reaches the fare reaches riders
        gs = [g for g in spec.groups if g.group_id in i.groups]
        w = sum(g.litres_share for g in gs)
        return tuple(sum(g.litres_share * g.vulnerable_customers.at(x) for g in gs) / w for x in LEVELS)
    lo, hi = extremes(spec, i.groups)
    return lo, vulnerable_share(spec, only=i.groups), hi


def instrument_row(spec: IncidenceSpec, i: Instrument) -> dict[str, Any]:
    lo, mid, hi = _target(spec, i)
    m = split(spec, i, i.administration.mid, i.uptake.mid, i.leakage.mid, i.reaches_price.mid, mid)
    return {"instrument": i.kind.value, "title": i.title, "capped": i.capped, "split": m,
            "vulnerable_low": split(spec, i, i.administration.high, i.uptake.low, i.leakage.high, i.reaches_price.low, lo)["vulnerable"],
            "vulnerable_high": split(spec, i, i.administration.low, i.uptake.high, i.leakage.low, i.reaches_price.high, hi)["vulnerable"]}


def run(spec: IncidenceSpec, annual_litres: Decimal, net: Decimal, vat: Decimal, crisis_net_rise: Decimal, crisis_litres: Decimal) -> dict[str, Any]:
    """Equal budgets, then what it would take to cover vulnerable people in the crisis."""
    rows = [instrument_row(spec, i) for i in spec.instruments]
    by = {i.kind: i for i in spec.instruments}
    lo, hi = extremes(spec)
    mid = vulnerable_share(spec)
    budgets = []
    for b in spec.annual_budgets_bob:
        normal = net * vat / (ONE - vat)
        cut = b / annual_litres
        affordable = cut <= normal
        rate = (normal - cut) / (net + normal - cut) if affordable else None
        for r in rows:
            i = by[InstrumentKind(r["instrument"])]
            total = b if i.capped else b * (ONE + spec.demand_overrun)
            budgets.append({"budget_bob": b, "instrument": r["instrument"], **{f"{k}_bob": v * b for k, v in r["split"].items()},
                            "vulnerable_low_bob": r["vulnerable_low"] * b, "vulnerable_high_bob": r["vulnerable_high"] * b,
                            "spent_if_demand_runs_over_bob": total,
                            "vat_rate_it_buys": rate if i.kind is InstrumentKind.VAT_CUT else None,
                            "price_cut_bob_per_l": (cut * i.reaches_price.mid if affordable else None) if i.kind is InstrumentKind.VAT_CUT else None})
    vat_cut = next(r for r in rows if r["instrument"] == "VAT_CUT")
    cash = by[InstrumentKind.CASH]
    best_vat = hi * by[InstrumentKind.VAT_CUT].reaches_price.high * (ONE - by[InstrumentKind.VAT_CUT].administration.low)
    even = lambda reached: {"vulnerable_share_of_vat_cut": reached,
                            "smallest_uptake_for_cash_to_match": reached / ((ONE - cash.administration.mid) * (ONE - cash.leakage.mid)),
                            "largest_leakage_for_cash_to_match": ONE - reached / ((ONE - cash.administration.mid) * cash.uptake.mid)}
    gross = crisis_net_rise / (ONE - vat)
    everyone, rise_for_all = crisis_net_rise * crisis_litres, gross * crisis_litres
    need = {k: v * rise_for_all for k, v in (("low", lo), ("mid", mid), ("high", hi))}
    c = next(r for r in rows if r["instrument"] == "CASH")  # vouchers and transit support do not reach every vulnerable person
    cover = {"low": need["low"] / c["vulnerable_high"], "mid": need["mid"] / c["split"]["vulnerable"], "high": need["high"] / c["vulnerable_low"]}
    return {"instruments": rows, "vulnerable_share_of_fuel_cost": {"low": lo, "mid": mid, "high": hi},
            "groups": [{"group_id": g.group_id, "title": g.title, "litres_share": g.litres_share, "reach_mid": reach(g),
                        **{f"reach_passing_{int(t * 100)}": reach(g, passed=t) for t in (ZERO, Decimal("0.5"), ONE)}} for g in spec.groups],
            "vulnerable_share_by_pass_on": {str(int(t * 100)): vulnerable_share(spec, passed=t) for t in (ZERO, Decimal("0.5"), ONE)},
            "equal_budget": budgets, "break_even": {"mid": even(vat_cut["split"]["vulnerable"]), "best_case_for_vat_cut": even(best_vat)},
            "crisis": {"net_rise_bob_per_l": crisis_net_rise, "gross_rise_bob_per_l": gross, "litres": crisis_litres, "hold_price_for_everyone_bob": everyone,
                       "extra_paid_by_vulnerable_bob": need, "cash_budget_to_cover_it_bob": cover}}


__all__ = ["extremes", "instrument_row", "reach", "run", "split", "vulnerable_share"]
