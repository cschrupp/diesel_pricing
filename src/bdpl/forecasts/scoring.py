"""E40: proper scores for ensembles and points, plus a serial-correlation-robust paired test."""

from __future__ import annotations

from collections.abc import Sequence
from math import floor, sqrt


def quantile(sorted_x: Sequence[float], p: float) -> float:
    """Linear interpolation between order statistics (Hyndman–Fan type 7)."""
    k = (len(sorted_x) - 1) * p
    i = floor(k)
    return sorted_x[i] if i + 1 >= len(sorted_x) else sorted_x[i] + (k - i) * (sorted_x[i + 1] - sorted_x[i])


def crps(sorted_x: Sequence[float], y: float) -> float:
    """CRPS of the empirical distribution: E|X − y| − ½ E|X − X'|."""
    n = len(sorted_x)
    spread = sum((2 * i - n + 1) * v for i, v in enumerate(sorted_x)) / (n * n)
    return sum(abs(v - y) for v in sorted_x) / n - spread


def pinball(q: float, y: float, p: float) -> float:
    return (y - q) * p if y >= q else (q - y) * (1 - p)


def pit(sorted_x: Sequence[float], y: float) -> float:
    return sum(v <= y for v in sorted_x) / len(sorted_x)


def exceedance(sorted_x: Sequence[float], level: float) -> float:
    return sum(v > level for v in sorted_x) / len(sorted_x)


def mean(v: Sequence[float]) -> float:
    return sum(v) / len(v)


def hac_t(d: Sequence[float], lags: int) -> float | None:
    """t of the mean of ``d`` with Bartlett (Newey–West) weights. ``None`` when undefined."""
    n = len(d)
    m = mean(d)
    e = [v - m for v in d]
    s = sum(v * v for v in e) / n
    for k in range(1, min(lags, n - 1) + 1):
        s += 2 * (1 - k / (lags + 1)) * sum(a * b for a, b in zip(e[k:], e)) / n
    return m / sqrt(s / n) if s > 1e-24 else None
