"""Independent oracle for S08. Imports nothing from ``bdpl``: only the standard library and NumPy.

Exact binomial tails with fractions, CVaR from its minimization formula, seed derivation from the
documented recipe, and a plain day-by-day fixed-cap fund for paths where every litre is served.
"""

import hashlib
import math
from datetime import date, timedelta
from fractions import Fraction

import numpy as np


def binomial_tail_at_least(k, n, p):
    p = Fraction(p)
    return float(sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k, n + 1)))


def binomial_tail_at_most(k, n, p):
    p = Fraction(p)
    return float(sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k + 1)))


def var(xs, alpha):
    """Smallest value whose empirical distribution function reaches alpha."""
    xs = sorted(xs)
    return next(x for i, x in enumerate(xs, 1) if Fraction(i, len(xs)) >= Fraction(str(alpha)))


def cvar(xs, alpha):
    """min over eta of eta + E[max(L - eta, 0)] / (1 - alpha); the minimum sits on a data point."""
    xs = np.asarray(xs, dtype=float)
    return min(float(e + np.maximum(xs - e, 0).mean() / (1 - alpha)) for e in np.unique(xs))


def entropy(root, namespace):
    return int.from_bytes(hashlib.sha256(f"bdpl-s08|{namespace}|{root}".encode()).digest()[:16], "big")


def uniforms(root, namespace, channel, batch, shape):
    ss = np.random.SeedSequence(entropy(root, namespace), spawn_key=(channel, batch))
    return np.random.Generator(np.random.PCG64(ss)).random(shape)


def fixed_cap_fund(diesel, fx, logistics, *, local, litres, seed, lag, cap, start, cutoffs):
    """Monthly price that moves at most ``cap`` toward last known cost; the fund pays the difference ``lag`` days later.

    ``cutoffs``: decision day for each month after the first. Returns (month prices, largest unpaid claim, days unpaid).
    """
    cost = [round((d + g) * x + local, 6) for d, g, x in zip(diesel, logistics, fx)]
    first = lambda k: date(start.year + (start.month - 1 + k) // 12, (start.month - 1 + k) % 12 + 1, 1)
    index = lambda d: (d.year - start.year) * 12 + d.month - start.month
    prices = [math.floor(cost[0] / 0.87 * 100 + 0.5 + 1e-7) / 100]
    for k in range(1, len(cost)):
        target = math.floor(cost[index(cutoffs[k - 1])] / 0.87 * 100 + 0.5 + 1e-7) / 100
        prices.append(round(min(max(target, prices[-1] - cap), prices[-1] + cap), 2))
    cash, unpaid, worst, days, queue = seed, 0.0, 0.0, 0, {}
    day = start
    while day < first(len(cost)):
        k = index(day)
        queue[day + timedelta(days=lag)] = litres * (prices[k] * 0.87 - cost[k])
        due = queue.pop(day, 0.0)
        cash += max(due, 0)
        unpaid += max(-due, 0)
        pay = min(cash, unpaid)
        cash, unpaid = cash - pay, unpaid - pay
        if unpaid > 0.005:
            worst, days = max(worst, unpaid), days + 1
        day += timedelta(days=1)
    return prices, worst, days
