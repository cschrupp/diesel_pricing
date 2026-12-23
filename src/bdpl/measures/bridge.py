"""E55: two stated cost build-ups on one benchmark, one exchange rate and one tax rule.

The benchmark is a world price. A lower benchmark in someone's table is a different date, grade or
exchange rate, never a saving. What is left is split line by line: a cost line is a claimed saving
in real resources, a margin is a transfer from sellers, and tax follows from the rest.
"""

from __future__ import annotations

import decimal
from decimal import Decimal
from typing import Any

from bdpl.measures.contracts import BridgeSpec
from bdpl.pricing.contracts import CostCategory, CostSheet, Currency
from bdpl.pricing.engine import CONTEXT, PricingError, calculate_reference

B, M = CostCategory.BENCHMARK, CostCategory.MARGIN
IMPORTED = (CostCategory.PREMIUM, CostCategory.FREIGHT)  # USD lines that move with the exchange rate
KIND = {M: "TRANSFER_FROM_SELLERS"}  # every other line: a claimed change in real cost


class BridgeError(ValueError):
    pass


def check_comparable(a: CostSheet, b: CostSheet) -> None:
    """Same grade, delivery point, tax rule and set of cost lines; currency content readable in BOB."""
    problems = []
    if a.grade != b.grade:
        problems.append(f"different grade: {a.grade!r} and {b.grade!r}")
    if a.delivery_point != b.delivery_point:
        problems.append("different delivery point")
    if a.tax_rule != b.tax_rule:
        problems.append("different tax rule: a tax change is a separate measure")
    lines = lambda s: sorted(c.category for c in s.components)
    if lines(a) != lines(b):
        problems.append(f"different cost lines: {lines(a)} and {lines(b)}; a missing line is not a zero cost")
    if len(set(lines(a))) != len(lines(a)):
        problems.append("a cost line appears twice")
    cover = lambda s: {c.category: set(c.includes) for c in s.components}
    if cover(a) != cover(b):
        problems.append("the lines do not cover the same costs")
    if any(c.unit.currency is not Currency.BOB for s in (a, b) for c in s.components):
        problems.append("both build-ups must be stated in BOB")
    if problems:
        raise BridgeError("; ".join(problems))


def bridge(base: CostSheet, other: CostSheet, spec: BridgeSpec) -> dict[str, Any]:
    check_comparable(base, other)
    try:
        p, q = calculate_reference(base), calculate_reference(other)  # refuses double counting
    except PricingError as exc:
        raise BridgeError(str(exc)) from exc
    a, b, vat = p.by_category(), q.by_category(), base.tax_rule.vat_rate
    with decimal.localcontext(CONTEXT):
        tau = vat / (1 - vat)
        lines = {c.value: {"base": a[c], "other": b[c], "change": b[c] - a[c], "kind": "NOT_A_SAVING" if c is B else KIND.get(c, "CLAIMED_COST_CHANGE")} for c in a}
        net = sum((b[c] - a[c] for c in a if c is not B), Decimal(0))
        cost = sum((b[c] - a[c] for c in a if c not in (B, M)), Decimal(0))
        normal_net = p.net_bob_per_l + net
        # The other reading: the same USD benchmark at a lower exchange rate. Its USD lines are then too low as well.
        implied = b[B] / a[B]
        restated = sum((b[c] / implied - b[c] for c in IMPORTED), Decimal(0))
        out = {
            "base": p.sheet_id, "other": q.sheet_id, "title": q.title, "lines": lines, "reported_net_gap": q.net_bob_per_l - p.net_bob_per_l,
            "reported_gross_gap": q.gross_unrounded - p.gross_unrounded, "benchmark_part": b[B] - a[B], "normalized_net_change": net,
            "of_which_cost_lines": cost, "of_which_margin": b[M] - a[M], "normalized_net": normal_net, "normalized_gross": normal_net * (1 + tau),
            "base_net": p.net_bob_per_l, "base_gross": p.gross_unrounded,
            "vat_on_the_change": net * tau, "vat_left_to_remove": normal_net * tau, "gross_without_vat": normal_net,
            "share_of_reported_gap_that_is_benchmark": (b[B] - a[B]) / (q.net_bob_per_l - p.net_bob_per_l) if q.net_bob_per_l != p.net_bob_per_l else None,
            "if_the_benchmark_gap_is_exchange_rate": {"implied_bob_per_usd": spec.fx_bob_per_usd * implied, "added_to_premium_and_freight": restated,
                                                      "normalized_net_change": net + restated},
            "without_the_import_line": net - (b[CostCategory.IMPORT_COSTS] - a[CostCategory.IMPORT_COSTS]),
            "claim": q.claim.value, "saving_status": "REPORTED_NOT_VERIFIED"}
        parts = out["benchmark_part"] + cost + out["of_which_margin"]
        out["checks"] = {"LINES_ADD_UP": parts == out["reported_net_gap"],
                         "PRICE_CHANGE_FULLY_SPLIT": out["gross_without_vat"] - p.gross_unrounded == cost + out["of_which_margin"] - (p.gross_unrounded - p.net_bob_per_l)}
    return out


__all__ = ["BridgeError", "bridge", "check_comparable"]
