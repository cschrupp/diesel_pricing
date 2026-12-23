"""E56, E57: a temporary VAT exemption, what it costs, who keeps it and what happens when it ends.

Exact arithmetic per litre first, then the same holiday on the S08 paths with the fund behind it.
The tax rule is ASSUMED (13% inside the price); IEHD is unknown and left out of every figure.
"""

from __future__ import annotations

import decimal
from decimal import Decimal
from typing import Any

import numpy as np

from bdpl.measures.contracts import CreditCase, CreditRule, ScopeCase, TaxPlanSpec, TaxSpec
from bdpl.pricing.engine import CONTEXT
from bdpl.risk.kernel import ceil2, floor2, half_up
from bdpl.risk.metrics import share as path_share

ONE = Decimal(1)
RULES = ("PASS_THROUGH", "CAP_TOTAL", "CAP_NET_OF_TAX")


def per_litre(net: Decimal, vat: Decimal, c: CreditCase) -> dict[str, Decimal]:
    """Price with VAT, lowest price without it, and the tax still inside the exempt price."""
    with decimal.localcontext(CONTEXT):
        tau = vat / (ONE - vat)
        stuck = net * c.taxed_input_share * tau if c.rule is CreditRule.LOST else Decimal(0)
        before, exempt = net * (1 + tau), net + stuck
        return {"price_with_vat": before, "lowest_exempt_price": exempt, "largest_cut": before - exempt, "vat_still_paid": stuck,
                "treasury_loses": before - net - stuck, "rise_when_it_ends": before / exempt - 1}


def capture_row(net: Decimal, vat: Decimal, c: CreditCase, share: Decimal, s: ScopeCase, annual_litres: Decimal, months: int) -> dict[str, Any]:
    """Treasury loss = lower prices + seller margin, on the litres that are exempt."""
    with decimal.localcontext(CONTEXT):
        t = per_litre(net, vat, c)
        cut = t["largest_cut"] * share
        exempt = s.share_after if cut > 0 else s.share  # nobody switches seller for the same price
        litres = annual_litres * months / 12 * exempt
        price = t["price_with_vat"] - cut
        row = {"credit": c.case_id, "scope": s.scope_id, "captured_by_price": share, "exempt_share": exempt, "exempt_price": price,
               "price_gap_between_sellers": cut if s.share_after < 1 or s.share < 1 else Decimal(0),
               "price_cut_bob_per_l": cut, "seller_margin_bob_per_l": t["largest_cut"] - cut, "rise_when_it_ends": t["price_with_vat"] / price - 1,
               "treasury_loses_bob": t["treasury_loses"] * litres, "buyers_gain_bob": cut * litres, "sellers_gain_bob": (t["largest_cut"] - cut) * litres}
        row["adds_up"] = abs(row["treasury_loses_bob"] - row["buyers_gain_bob"] - row["sellers_gain_bob"]) < Decimal("1e-20")
        return row


def cliff_through_a_cap(net: Decimal, vat: Decimal, cap: Decimal, litres_per_month: Decimal) -> dict[str, Any]:
    """VAT comes back at once, cost unchanged, and the price may rise only ``cap`` a month: the fund pays the tax meanwhile."""
    with decimal.localcontext(CONTEXT):
        price, target, k, gaps = net, net / (ONE - vat), 0, []
        while price < target:
            k += 1
            price = min(price + cap, target)
            gaps.append(net - price * (ONE - vat))
        paid = sum(gaps, Decimal(0))
        return {"months_to_catch_up": k, "largest_net_gap_bob_per_l": max(gaps), "sum_of_net_gaps": paid, "fund_pays_bob": paid * litres_per_month}


# --------------------------------------------------------------------------- on the S08 paths


def rates(p: TaxPlanSpec, vat: float, months: int) -> np.ndarray:
    """VAT rate by month. The return is in equal steps of the rate, the first one the month after the holiday."""
    out = np.full(months, vat)
    if p.zero_from is not None:
        end = p.zero_from + p.zero_months
        out[p.zero_from:end] = 0
        for k in range(p.return_months):
            out[end + k] = vat * (k + 1) / p.return_months
    return out


def walk(cost: np.ndarray, litres: np.ndarray, rate: np.ndarray, first_price: float, rule: str, cap: float) -> dict[str, np.ndarray]:
    """Monthly price, fund balance and VAT on each path, with every litre served.

    As in S06, a month's price is set from the cost of the month before. The tax rate of the month is
    known: it was announced. ``CAP_TOTAL`` limits the whole price; ``CAP_NET_OF_TAX`` lets the tax change
    through at once and limits the rest.
    """
    n, months = cost.shape
    price = np.empty((n, months))
    price[:, 0] = first_price
    for m in range(1, months):
        target = np.maximum(half_up(cost[:, m - 1] / (1 - rate[m]), 2), 0.01)
        if rule == "PASS_THROUGH":
            price[:, m] = target
            continue
        before = price[:, m - 1]
        if rule == "CAP_NET_OF_TAX":  # yesterday's price, restated at today's tax
            before = before * (1 - rate[m - 1]) / (1 - rate[m])
        price[:, m] = np.clip(target, np.maximum(ceil2(before - cap), 0.01), floor2(before + cap))
    claim = (price * (1 - rate) - cost) * litres
    return {"price": price, "balance": np.cumsum(claim, axis=1), "vat": price * rate * litres}


def on_paths(cost: np.ndarray, litres: np.ndarray, spec: TaxSpec, vat: float, first_price: float, horizon: int) -> list[dict[str, Any]]:
    """Every tax plan under every rule on the same costs. Shares are conditional on the S08 model."""
    cost, litres = cost[:, :horizon + 1], litres[:horizon + 1]
    rows, base = [], {}
    for p in spec.plans:
        r = rates(p, vat, horizon + 1)
        for rule in RULES:
            got = walk(cost, litres, r, first_price, rule, spec.cap_bob_per_l)
            need = np.maximum(-got["balance"].min(axis=1), 0)
            rise = np.maximum(np.diff(got["price"], axis=1).max(axis=1), 0)
            vat_total = got["vat"].sum(axis=1)
            row = {"plan": p.plan_id, "title": p.title, "rule": rule, "mean_largest_monthly_rise": float(rise.mean()), "median_largest_monthly_rise": float(np.median(rise)),
                   "fund_needs_more_than_seed": path_share(need > spec.fund_seed_bob), "mean_fund_need_bob": float(need.mean()), "mean_vat_collected_bob": float(vat_total.mean()),
                   "mean_paid_at_pump_bob": float((got["price"] * litres).sum(axis=1).mean()), "mean_fund_change_bob": float(got["balance"][:, -1].mean())}
            if p.zero_from is not None:
                end = p.zero_from + p.zero_months
                row |= {"mean_rise_in_first_month_after": float((got["price"][:, end] - got["price"][:, end - 1]).mean()),
                        "mean_price_during_minus_no_holiday": float((got["price"][:, p.zero_from:end] - base[rule]["price"][:, p.zero_from:end]).mean()),
                        "mean_vat_lost_bob": float((base[rule]["vat"].sum(axis=1) - vat_total).mean()),
                        "mean_paid_at_pump_less_bob": float(((base[rule]["price"] - got["price"]) * litres).sum(axis=1).mean()),
                        "mean_fund_worse_off_bob": float((base[rule]["balance"][:, -1] - got["balance"][:, -1]).mean()),
                        "paths_whose_fund_fails_only_with_holiday": int(((need > spec.fund_seed_bob) & ~(base[rule]["need"] > spec.fund_seed_bob)).sum())}
            else:
                base[rule] = got | {"need": need}
            rows.append(row)
    return rows


__all__ = ["RULES", "capture_row", "cliff_through_a_cap", "on_paths", "per_litre", "rates", "walk"]
