"""E47: path-level failure counts, exact binomial intervals, quantiles, VaR, CVaR and paired differences.

The unit is one path: a path fails once, however many days it is in trouble. Every figure is
conditional on the model that made the paths, and every interval measures sampling precision only.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np


def _log_pmf(n: int) -> np.ndarray:
    logs = np.concatenate([[0.0], np.cumsum(np.log(np.arange(1, n + 1)))])
    return logs[n] - logs - logs[::-1]


def binomial_interval(k: int, n: int, confidence: float = 0.95) -> tuple[float, float]:
    """Clopper-Pearson: exact, never narrower than its nominal level. With k = 0 the lower end is 0."""
    if not 0 <= k <= n or n < 1:
        raise ValueError(f"invalid count {k} of {n}")
    choose, i, half = _log_pmf(n), np.arange(n + 1), (1 - confidence) / 2

    def at_least(p: float) -> float:  # P(X >= k)
        return float(np.exp(choose[k:] + i[k:] * math.log(p) + (n - i[k:]) * math.log1p(-p)).sum())

    def at_most(p: float) -> float:
        return float(np.exp(choose[:k + 1] + i[:k + 1] * math.log(p) + (n - i[:k + 1]) * math.log1p(-p)).sum())

    def solve(fn, rising: bool) -> float:
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if (fn(mid) < half) == rising:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    return (0.0 if k == 0 else solve(at_least, True)), (1.0 if k == n else solve(at_most, False))


def share(failed: np.ndarray, confidence: float = 0.95) -> dict[str, Any]:
    k, n = int(np.count_nonzero(failed)), len(failed)
    lo, hi = binomial_interval(k, n, confidence)
    out = {"paths": n, "failed": k, "share": k / n, "low": lo, "high": hi}
    if k == 0:
        out["note"] = f"no failures in {n} paths is not zero risk: one-sided {confidence:.0%} upper limit {1 - (1 - confidence) ** (1 / n):.2g}"
    return out


def tail(sorted_losses: np.ndarray, alpha: float) -> tuple[Any, Any]:
    """(VaR, CVaR) on the last axis of ascending losses: lower alpha-quantile and mean of the worst 1 - alpha.

    The quantile's own atom enters with the fractional mass that completes 1 - alpha, which equals
    ``min over eta of eta + E[max(L - eta, 0)] / (1 - alpha)``.
    """
    n = sorted_losses.shape[-1]
    i = max(math.ceil(alpha * n - 1e-9) - 1, 0)
    var = sorted_losses[..., i]
    return var, (sorted_losses[..., i + 1:].sum(axis=-1) / n + ((i + 1) / n - alpha) * var) / (1 - alpha)


def losses(x: np.ndarray, levels: tuple[float, ...], confidence: float, draws: np.ndarray | None = None) -> dict[str, Any]:
    """Mean, quantiles and tail of one loss. ``draws``: bootstrap rows of path ranks, ascending, for the CVaR interval."""
    s = np.sort(x)
    out: dict[str, Any] = {"mean": float(x.mean()), "p50": float(tail(s, 0.5)[0]), "max": float(s[-1])}
    order = None if draws is None else s[draws]  # whole paths resampled; ascending because the ranks are
    for a in levels:
        v, c = tail(s, a)
        key = f"{a * 100:g}"
        out[f"var_{key}"], out[f"cvar_{key}"] = float(v), float(c)
        out[f"tail_paths_{key}"] = int(np.count_nonzero(x > v))
        if order is not None:
            lo, hi = np.quantile(tail(order, a)[1], [(1 - confidence) / 2, (1 + confidence) / 2])
            out[f"cvar_{key}_low"], out[f"cvar_{key}_high"] = float(lo), float(hi)
    return out


def paired(a: np.ndarray, b: np.ndarray) -> dict[str, Any]:
    """Difference in failure share between two arms on the *same* paths, with its paired standard error."""
    n = len(a)
    only_a, only_b = int(np.count_nonzero(a & ~b)), int(np.count_nonzero(b & ~a))
    d = (only_a - only_b) / n
    return {"only_this": only_a, "only_other": only_b, "difference": d,
            "standard_error": math.sqrt(max((only_a + only_b) / n - d * d, 0) / n)}


__all__ = ["binomial_interval", "losses", "paired", "share", "tail"]
