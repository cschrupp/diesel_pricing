"""Independent arithmetic for S10. Imports nothing from ``bdpl``."""

from fractions import Fraction as F
from itertools import product

GOV = {"BENCHMARK": F("11.67"), "PREMIUM": F("1.96"), "FREIGHT": F("1.62"), "IMPORT": F("0.36"), "MARGIN": F("0.80")}
GOVERNOR = {"BENCHMARK": F("11.32"), "PREMIUM": F("1.67"), "FREIGHT": F("1.83"), "IMPORT": F("0.08")}
VAT = F(13, 100)


def normalized(margin):
    """(net, gross) of the governor's costs with the government's benchmark."""
    net = GOV["BENCHMARK"] + sum(v for k, v in GOVERNOR.items() if k != "BENCHMARK") + F(margin)
    return net, net / (1 - VAT)


def exit_rise(taxed_share, captured=F(1), net=F("16.41")):
    """Rise when VAT returns, if ``captured`` of the possible cut had reached the price."""
    full = net / (1 - VAT)
    low = net + net * F(taxed_share) * VAT / (1 - VAT)
    return full / (full - captured * (full - low)) - 1


def cliff(net, cap):
    """Months and total net gap while the price climbs back by ``cap`` a month. R2 §4.3 bound, in fractions."""
    step, k, total = net * VAT / (1 - VAT), 0, F(0)
    while step - k * cap > 0:
        k += 1
        total += max(step - k * cap, 0) * (1 - VAT)
    return k, total


def cheapest(prices, caps):
    """Brute force over every split in tenths."""
    ok = [t for t in product(range(11), repeat=len(prices)) if sum(t) == 10 and all(a <= b for a, b in zip(t, caps))]
    return min((sum(F(p) * k for p, k in zip(prices, t)) / 10 for t in ok), default=None)


def monthly_fund(cost, litres, vat, price, cap):
    """One path in plain Python: prices and fund balance, the price of a month following last month's cost."""
    prices, balance, low = [price], litres[0] * (price * (1 - vat[0]) - cost[0]), 0.0
    low = min(low, balance)
    for m in range(1, len(cost)):
        want = round(cost[m - 1] / (1 - vat[m]) + 1e-9, 2)
        last = prices[-1]
        prices.append(want if cap is None else round(min(max(want, last - cap), last + cap), 2))
        balance += litres[m] * (prices[-1] * (1 - vat[m]) - cost[m])
        low = min(low, balance)
    return prices, balance, low


def group_reach(passed, users, customers):
    return (1 - F(passed)) * F(users) + F(passed) * F(customers)
