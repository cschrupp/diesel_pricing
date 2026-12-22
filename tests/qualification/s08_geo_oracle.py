"""Independent arithmetic for S08-GEO. Imports nothing from ``bdpl``."""

from fractions import Fraction as F


def gs11_fixture():
    """GEO-02 by hand: (net, gross, monthly gaps, total gap) in exact fractions."""
    net = (F("11.67") * F("1.30") + F("1.96") * F("1.25") + F("1.62") * F("1.50") + F("0.36")) * F("1.20") + F("0.80")
    gaps = [net - F("0.87") * (F("18.86") + F("0.60") * k) for k in (1, 2, 3)]
    return net, net / F("0.87"), gaps, sum(gaps) * 210_000_000


def reserves(opening, months, comfort, floor, full, share):
    """``months``: (days, litres, normal cost, cost, outflow, other cap). Returns (starts, limits)."""
    level, starts, limits = opening, [], []
    for days, litres, normal, cost, outflow, cap in months:
        starts.append(level)
        limit = None if level >= comfort else round(full * max(level - floor, 0) / (comfort - floor))
        limits.append(limit)
        sold = min([litres * cost] + ([limit * days] if limit is not None else []) + ([cap] if cap is not None else []))
        level = max(level + share * (litres * normal - sold) / 1e6 - outflow, 0)
    return starts, limits


def capped_fund(costs, litres, price, cap, keep, seed):
    """Lowest balance of a fund that pays the gap at once, with a monthly price cap; no feedback from supply.

    ``costs`` per month; the price of a month follows the cost of the month before.
    """
    balance, low = seed, seed
    for k, c in enumerate(costs):
        if k:
            target = round(costs[k - 1] / keep, 2)
            price = min(max(target, price - cap), price + cap)
        balance += litres[k] * (price * keep - c)
        low = min(low, balance)
    return low
