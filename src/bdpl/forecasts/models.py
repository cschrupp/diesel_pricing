"""Forecast models: a centre and an ensemble of past errors, refitted at every origin.

``forecast(y, h, model, lam)`` sees only ``y`` (USD/L, oldest first). The ensemble is
``centre × exp(e)`` over the model's own h-step log errors inside ``y``: errors whose outcome is
already known. Parameters of the fitted models come from the same ``y``, so those past errors are
in-sample; the backtest's scores are not. ``MEAN_12`` and ``LOG_AR1`` at one month reproduce v0.1.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import accumulate
from math import exp, log, sqrt

from bdpl.forecasts.contracts import ModelId

AR_MAX = 0.999  # v0.1 bounds
DIFF_MAX = 0.95
VOL_WARMUP = 12


@dataclass(frozen=True)
class Forecast:
    centre: float
    ensemble: tuple[float, ...]  # sorted
    parameters: tuple[tuple[str, float], ...] = ()


def ar1(x: Sequence[float]) -> tuple[float, float]:
    """Least squares x[t+1] = a + b x[t], b bounded to [0, 0.999] with the intercept refitted."""
    past, nxt = x[:-1], x[1:]
    mp, mn = sum(past) / len(past), sum(nxt) / len(nxt)
    var = sum((p - mp) ** 2 for p in past)
    b = sum((p - mp) * (n - mn) for p, n in zip(past, nxt)) / var if var > 1e-18 else 0.0
    b = min(max(b, 0.0), AR_MAX)
    return mn - b * mp, b


def diff_ar1(d: Sequence[float]) -> float:
    """Least squares d[t+1] = φ d[t], no drift."""
    var = sum(v * v for v in d[:-1])
    phi = sum(a * b for a, b in zip(d, d[1:])) / var if var > 1e-18 else 0.0
    return min(max(phi, -DIFF_MAX), DIFF_MAX)


def ew_vol(d: Sequence[float], lam: float) -> list[float]:
    """σ after each change, from index ``VOL_WARMUP − 1`` on; starts at the mean square of the warm-up."""
    first = sum(v * v for v in d[:VOL_WARMUP]) / VOL_WARMUP
    return [sqrt(v) for v in accumulate(d[VOL_WARMUP:], lambda s, v: lam * s + (1 - lam) * v * v, initial=first)]


def forecast(y: Sequence[float], h: int, model: ModelId, lam: float) -> Forecast:
    n = len(y)
    if n < h + 14:
        raise ValueError(f"{n} months are too few for a {h}-month forecast")
    x = [log(v) for v in y]
    t = n - 1
    params: tuple[tuple[str, float], ...] = ()
    scale = None
    if model is ModelId.NO_CHANGE:
        first, centre = 0, lambda s: x[s]
    elif model is ModelId.MEAN_12:
        first, centre = 11, lambda s: log(sum(y[s - 11:s + 1]) / 12)
    elif model is ModelId.SEASONAL_NAIVE:
        back = 12 * ((h + 11) // 12) - h  # same calendar month, latest known year
        first, centre = back, lambda s: x[s - back]
    elif model is ModelId.LOG_AR1:
        a, b = ar1(x)
        grow, power = sum(b**k for k in range(h)), b**h
        first, centre = 0, lambda s: a * grow + power * x[s]
        params = (("a", a), ("b", b))
    elif model is ModelId.DIFF_AR1:
        d = [q - p for p, q in zip(x, x[1:])]
        phi = diff_ar1(d)
        carry = sum(phi**k for k in range(1, h + 1))
        first, centre = 1, lambda s: x[s] + carry * d[s - 1]
        params = (("phi", phi),)
    else:
        d = [q - p for p, q in zip(x, x[1:])]
        sigma = ew_vol(d, lam)  # sigma[i] is known at month i + VOL_WARMUP
        first, centre = VOL_WARMUP, lambda s: x[s]
        scale = lambda s: max(sigma[s - VOL_WARMUP], 1e-12)
        params = (("sigma", sigma[-1]),)
    here = centre(t)
    errors = [x[s + h] - centre(s) for s in range(first, t - h + 1)]
    if scale is not None:
        errors = [e / scale(s) * sigma[-1] for s, e in enumerate(errors, start=first)]
    # The v0.1 centres are reproduced without a log/exp round trip where one is not needed.
    value = y[t] if model in (ModelId.NO_CHANGE, ModelId.EW_VOL) else exp(here)
    return Forecast(value, tuple(sorted(exp(here + e) for e in errors)), params)
