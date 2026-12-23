"""E60, first half: the cheapest feasible supplier and route mix, by exhaustive search in tenths.

Offers are invented. The search shows what a concentration limit or a lost supplier does to cost, and
says so when the volume cannot be bought at all.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from bdpl.measures.contracts import TENTHS, Offer, PurchasingSpec, SourcingStress


@dataclass(frozen=True)
class Mix:
    tenths: dict[str, int]
    usd_per_l: Decimal

    @property
    def hhi(self) -> int:
        """Concentration, 0 to 10,000, of these invented shares."""
        return sum((10 * t) ** 2 for t in self.tenths.values())


def _fill(caps: list[int], total: int) -> Iterator[tuple[int, ...]]:
    if not caps:
        if total == 0:
            yield ()
        return
    for t in range(min(caps[0], total), -1, -1):
        for rest in _fill(caps[1:], total - t):
            yield (t, *rest)


def cheapest(offers: tuple[Offer, ...], limit: int, left: dict[str, int] | None = None) -> Mix | None:
    """None: no mix delivers the whole volume. Ties go to the less concentrated mix, then to the listed order."""
    caps = [min(o.max_tenths, limit, (left or {}).get(o.name, TENTHS)) for o in offers]
    best = None
    for t in _fill(caps, TENTHS):
        m = Mix({o.name: k for o, k in zip(offers, t)}, sum((o.usd_per_l * k for o, k in zip(offers, t)), Decimal(0)) / TENTHS)
        if best is None or (m.usd_per_l, m.hhi) < (best.usd_per_l, best.hhi):
            best = m
    return best


def most_deliverable(offers: tuple[Offer, ...], limit: int, left: dict[str, int]) -> int:
    return min(TENTHS, sum(min(o.max_tenths, limit, left.get(o.name, TENTHS)) for o in offers))


def table(spec: PurchasingSpec, fx: Decimal, today: Decimal) -> list[dict[str, Any]]:
    """Every stress under every concentration limit. ``today``: premium plus freight now, USD/L."""
    out = []
    for s in spec.stresses:
        for limit in spec.limits_tenths:
            sup, rou = cheapest(spec.suppliers, limit, s.supplier_tenths), cheapest(spec.routes, limit, s.route_tenths)
            row: dict[str, Any] = {"stress_id": s.stress_id, "title": s.title, "limit_percent": 10 * limit, "feasible": sup is not None and rou is not None,
                                   "deliverable_percent": 10 * min(most_deliverable(spec.suppliers, limit, s.supplier_tenths),
                                                                   most_deliverable(spec.routes, limit, s.route_tenths))}
            if sup is not None and rou is not None:
                usd = sup.usd_per_l + rou.usd_per_l
                row |= {"suppliers": sup.tenths, "routes": rou.tenths, "supplier_hhi": sup.hhi, "route_hhi": rou.hhi, "usd_per_l": usd,
                        "net_change_bob_per_l": (usd - today) * fx, "saving_status": "INVENTED_OFFERS"}
            out.append(row)
    return out


__all__ = ["Mix", "cheapest", "most_deliverable", "table"]
