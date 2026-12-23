"""Hypothetical quotes, and the price a hedge settles on.

No forward curve, option chain or dealer quote is held, so none is imitated. A quote here is the average
payoff over separate pricing paths of the base condition, plus the seller's loading. The point is
fairness of the experiment: before loading, a hedge neither gains nor loses money on average in the base
condition. In any other condition the same quotes stay, so the seller may be wrong there.

The hedge settles on New York Harbor diesel; Bolivia's reference is US Gulf diesel. The ratio of the two is
observed month by month. A simulated month that repeats a past month uses that month's own ratio.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from statistics import NormalDist

import numpy as np

from bdpl.data.normalize import LITRES_PER_US_GALLON
from bdpl.scenarios.contracts import Condition, DieselKind, Namespace, Start
from bdpl.scenarios.sampler import DieselHistory, _block_index, sample
from bdpl.scenarios.seeds import Channel, SeedBook

BASIS_BLOCK = 6  # months, for models that do not repeat past months
BASIS_CHANNEL = 90  # a stream no S08 channel uses


class QuoteError(ValueError):
    pass


@dataclass(frozen=True)
class Basis:
    """Hedge benchmark over local diesel, for every month of the S08 history. Rounded to nine decimals."""

    months: tuple[date, ...]
    ratio: np.ndarray

    @property
    def now(self) -> float:
        return float(self.ratio[-1])


def basis(file: Path, h: DieselHistory) -> Basis:
    with file.open() as f:
        ny = {date.fromisoformat(r["month"]): float(r["usd_per_gallon"]) / float(LITRES_PER_US_GALLON) for r in csv.DictReader(f)}
    missing = [m for m in h.months if m not in ny]
    if missing:
        raise QuoteError(f"{file}: no hedge benchmark for {missing[:3]}")
    return Basis(h.months, np.round([ny[m] / v for m, v in zip(h.months, h.values)], 9))


def effectiveness(b: Basis, h: DieselHistory, spans: tuple[int, ...] = (1, 3, 6, 12)) -> list[dict[str, float]]:
    """How much of the local price change a one-to-one hedge on New York would have removed. Observed, monthly averages."""
    gulf = np.array(h.values)
    ny = gulf * b.ratio
    out = []
    for k in spans:
        g, n = gulf[k:] - gulf[:-k], ny[k:] - ny[:-k]
        out.append({"months": k, "windows": len(g), "correlation": float(np.corrcoef(g, n)[0, 1]), "variance_removed": float(1 - np.var(n - g) / np.var(g)),
                    "worst_shortfall_usd_per_l": float(np.max(g - n)), "largest_excess_usd_per_l": float(np.max(n - g))})
    return out


def ratio_paths(b: Basis, c: Condition, book: SeedBook, namespace: Namespace, batch: int, size: int, months: int) -> np.ndarray:
    """(size, months) ratio, month 0 being the latest observed. The S08 diesel draw is read again, not changed."""
    k, m = c.diesel, months - 1
    if k.kind in (DieselKind.BLOCK, DieselKind.LOG_AR1):
        u = book.stream(namespace, Channel.DIESEL, batch).random((size, m, 9))
        i = _block_index(u[..., 0], k.block_months, len(b.ratio) - 1) + 1  # return i runs from month i to month i + 1
    elif k.kind is DieselKind.STATIONARY:
        raise QuoteError("random-length blocks have no basis model")
    else:
        rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(book.entropy(namespace), spawn_key=(BASIS_CHANNEL, batch))))
        i = _block_index(rng.random((size, m)), BASIS_BLOCK, len(b.ratio))
    return np.hstack([np.full((size, 1), b.now), b.ratio[i]])




# --------------------------------------------------------------------------- quotes


@dataclass(frozen=True)
class Quotes:
    """Hedge benchmark h months ahead over today's local price, on the pricing paths: forward and fair option values.

    Quoting from the local price keeps today's passing gap between the two markets out of the forward.
    """

    sorted: dict[int, np.ndarray]
    tail: dict[int, np.ndarray]  # sum of the values from each rank up
    forward: np.ndarray  # index h; forward[0] is not used

    @classmethod
    def build(cls, growth: dict[int, np.ndarray]) -> Quotes:
        s = {h: np.sort(v) for h, v in growth.items()}
        t = {h: np.append(np.cumsum(v[::-1])[::-1], 0.0) for h, v in s.items()}
        return cls(s, t, np.round([1.0, *(float(np.mean(s[h])) for h in sorted(s))], 9))

    def call(self, h: int, strike: np.ndarray) -> np.ndarray:
        """Mean of max(R − strike, 0) for a local price of one today. ``strike`` is in the same unit."""
        s = self.sorted[h]
        i = np.searchsorted(s, strike, side="right")
        return np.maximum((self.tail[h][i] - strike * (len(s) - i)) / len(s), 0)

    def put(self, h: int, strike: np.ndarray) -> np.ndarray:
        """From the call by parity: put = call − forward + strike."""
        return np.maximum(self.call(h, strike) - float(np.mean(self.sorted[h])) + strike, 0)


def build(c: Condition, start: Start, h: DieselHistory, b: Basis, book: SeedBook, paths: int, windows: int, longest: int) -> Quotes:
    """Pricing paths come from the TUNING family, never from the paths being judged."""
    need = windows + longest + 1
    p = sample(c, start, h, book, Namespace.TUNING, 0, paths).diesel[:, :need]
    x = p * ratio_paths(b, c, book, Namespace.TUNING, 0, paths, start.months)[:, :need]
    return Quotes.build({k: np.concatenate([x[:, t + k] / p[:, t] for t in range(1, windows + 1)]) for k in range(1, longest + 1)})


def implied_volatility(price: float, forward: float, strike: float, years: float) -> float:
    """Annual volatility at which the Black (1976) formula gives this price, undiscounted. For reading a quote only."""
    n = NormalDist().cdf

    def black(v: float) -> float:
        s = v * math.sqrt(years)
        d = math.log(forward / strike) / s + s / 2
        return forward * n(d) - strike * n(d - s)

    lo, hi = 1e-4, 5.0
    if not black(lo) < price < black(hi):
        return float("nan")
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if black(mid) < price else (lo, mid)
    return (lo + hi) / 2


def table(q: Quotes, spot: float, loading: float, above: float) -> list[dict[str, float]]:
    """Bought calls by maturity, at the forward and above it, with the volatility each price stands for."""
    out = []
    for h in sorted(q.sorted):
        for a in dict.fromkeys((0.0, above)):
            f = float(q.forward[h])
            k = f * (1 + a)
            fair = float(q.call(h, np.array(k)))
            out.append({"months": h, "strike_above_forward": a, "forward_over_spot": f, "fair_share_of_spot": fair, "price_usd_per_l": fair * (1 + loading) * spot,
                        "implied_volatility_fair": implied_volatility(fair, f, k, h / 12),
                        "implied_volatility_with_loading": implied_volatility(fair * (1 + loading), f, k, h / 12)})
    return out


__all__ = ["Basis", "QuoteError", "Quotes", "basis", "build", "effectiveness", "implied_volatility", "ratio_paths", "table"]
