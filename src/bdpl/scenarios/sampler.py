"""Scenario paths: monthly diesel, exchange rate, USD quota and logistics cost, sampled jointly.

Values are rounded as they are made (USD to six decimals, BOB/USD to four), so a stored path is an
exact decimal input for the accepted engines. Random normals are rounded to six decimals first, which
keeps a path independent of the last bits of a platform's maths library.

Nothing is truncated or redrawn. Unusual levels are counted by :func:`diagnostics`.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from statistics import NormalDist

import numpy as np

from bdpl.scenarios.contracts import Condition, DieselKind, DieselModel, FxKind, FxModel, LogisticsModel, Namespace, Start, StressTape
from bdpl.scenarios.seeds import Channel, SeedBook

USD_DECIMALS, FX_DECIMALS = 6, 4
WORSENING_Z = 1.281552  # diesel innovation in its top tenth
NO_REGIME = -1


class ScenarioError(ValueError):
    pass


@dataclass(frozen=True)
class Paths:
    """Arrays of shape (paths, months). ``quota`` is NaN where no quota applies."""

    diesel: np.ndarray
    fx: np.ndarray
    quota: np.ndarray
    logistics: np.ndarray
    regime: np.ndarray

    def __len__(self) -> int:
        return len(self.diesel)

    def take(self, rows, months: int | None = None) -> Paths:
        return Paths(*(a[rows][:, :months] for a in (self.diesel, self.fx, self.quota, self.logistics, self.regime)))

    def digest(self) -> str:
        """Identity of the exogenous paths, from integers in units of the last kept decimal."""
        h = hashlib.sha256()
        for a, k in ((self.diesel, USD_DECIMALS), (self.fx, FX_DECIMALS), (np.nan_to_num(self.quota, nan=-1), 0),
                     (self.logistics, USD_DECIMALS), (self.regime, 0)):
            h.update(np.rint(a * 10.0**k).astype("<i8").tobytes())
        return h.hexdigest()


@dataclass(frozen=True)
class DieselHistory:
    """The observed proxy and what the models take from it. Plain floats, rounded to 12 decimals."""

    months: tuple[date, ...]
    values: tuple[float, ...]
    returns: np.ndarray
    mean: float
    sd: float
    ar_mean: float
    ar_slope: float
    ar_residuals: np.ndarray

    @classmethod
    def fit(cls, months: Sequence[date], values: Sequence[float]) -> DieselHistory:
        x = [math.log(v) for v in values]
        r = [round(b - a, 12) for a, b in zip(x, x[1:])]
        mean = math.fsum(r) / len(r)
        sd = math.sqrt(math.fsum((v - mean) ** 2 for v in r) / (len(r) - 1))
        a, b = x[:-1], x[1:]
        ma, mb = math.fsum(a) / len(a), math.fsum(b) / len(b)
        slope = math.fsum((p - ma) * (q - mb) for p, q in zip(a, b)) / math.fsum((p - ma) ** 2 for p in a)
        level = (mb - slope * ma) / (1 - slope)
        res = [round(q - level - slope * (p - level), 12) for p, q in zip(a, b)]
        return cls(tuple(months), tuple(values), np.array(r), round(mean, 12), round(sd, 12), round(level, 12),
                   round(slope, 12), np.array(res))


def normal(u: np.ndarray, v: np.ndarray) -> np.ndarray:
    return np.round(np.sqrt(-2 * np.log1p(-u)) * np.cos(2 * np.pi * v), 6)


def normal_scores(x: np.ndarray) -> np.ndarray:
    """Rank-based normal scores: how unusual each historical value was, on a common scale."""
    inv = NormalDist().inv_cdf
    rank = np.argsort(np.argsort(x, kind="stable"), kind="stable")
    return np.array([round(inv((int(k) + 0.5) / len(x)), 6) for k in rank])


def _block_index(u_start: np.ndarray, block: int, n: int) -> np.ndarray:
    """Moving blocks: a new uniformly placed block of ``block`` consecutive months every ``block`` months."""
    m = u_start.shape[1]
    first = np.floor(u_start[:, ::block] * (n - block + 1)).astype(np.int64)
    return np.repeat(first, block, axis=1)[:, :m] + np.arange(m) % block


def _stationary_index(u_start: np.ndarray, u_new: np.ndarray, mean_block: int, n: int) -> np.ndarray:
    idx = np.floor(u_start * n).astype(np.int64)
    new = u_new < 1 / mean_block
    for t in range(1, idx.shape[1]):
        idx[:, t] = np.where(new[:, t], idx[:, t], (idx[:, t - 1] + 1) % n)
    return idx


def diesel_paths(model: DieselModel, h: DieselHistory, start: float, u: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(levels for months 1.., normal score of each innovation, t(4) scale). ``u`` has nine uniforms per month."""
    z, scale = normal(u[..., 2], u[..., 3]), np.ones(u.shape[:2])
    k = model.kind
    if k in (DieselKind.BLOCK, DieselKind.STATIONARY, DieselKind.LOG_AR1):
        pool = h.ar_residuals if k is DieselKind.LOG_AR1 else h.returns - (0 if model.keep_trend else h.mean)
        i = _stationary_index(u[..., 0], u[..., 1], model.block_months, len(pool)) if k is DieselKind.STATIONARY \
            else _block_index(u[..., 0], model.block_months, len(pool))
        inc, z = pool[i], normal_scores(pool)[i]
    else:
        sd = model.monthly_sd or h.sd
        if k is DieselKind.STUDENT_T:
            w = -2 * (np.log1p(-u[..., 4]) + np.log1p(-u[..., 5]))  # chi-square, 4 degrees of freedom
            scale = np.round(1 / np.sqrt(w / 4) / math.sqrt(2), 6)  # t(4) has variance 2: rescaled to 1
        inc = sd * z * scale + (h.mean if model.keep_trend else 0)
        inc = inc + np.where(u[..., 6] < model.jump_probability, model.jump_sd * normal(u[..., 7], u[..., 8]), 0)
    if k is DieselKind.LOG_AR1:
        x, level = np.empty_like(inc), np.full(len(inc), math.log(start))
        for t in range(inc.shape[1]):
            level = h.ar_mean + h.ar_slope * (level - h.ar_mean) + inc[:, t]
            x[:, t] = level
        return np.exp(x), z, scale
    return start * np.exp(np.cumsum(inc, axis=1)), z, scale


def fx_paths(model: FxModel, start: float, u: np.ndarray, z_diesel: np.ndarray, scale: np.ndarray
             ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(rates, quota, regime) for months 1... ``u`` has five uniforms per month."""
    n, m = z_diesel.shape
    quota, regime = np.full((n, m), np.nan), np.full((n, m), NO_REGIME, dtype=np.int64)
    if model.kind is FxKind.FIXED:
        return np.full((n, m), start), quota, regime
    rho = model.diesel_correlation
    eps = rho * z_diesel + math.sqrt(1 - rho * rho) * normal(u[..., 0], u[..., 1])
    if model.shared_tail:
        eps = eps * scale
    if model.kind is FxKind.LOGNORMAL:
        inc = model.annual_drift / 12 + model.annual_vol / math.sqrt(12) * eps
        return start * np.exp(np.cumsum(inc, axis=1)), quota, regime
    R = model.regimes
    col = lambda name: np.array([float(getattr(r, name)) for r in R])
    limits = np.array([np.nan if r.daily_usd_quota is None else r.daily_usd_quota for r in R])
    drift, vol, jump_mean, jump_sd = col("monthly_drift"), col("monthly_vol"), col("entry_jump_mean"), col("entry_jump_sd")
    calm = np.cumsum(np.array(model.transition), axis=1)
    tense = np.cumsum(np.array(_tense(model)), axis=1)
    jumps = normal(u[..., 3], u[..., 4])
    state, inc = np.zeros(n, dtype=np.int64), np.empty((n, m))
    for t in range(m):
        cum = np.where((z_diesel[:, t] > WORSENING_Z)[:, None], tense[state], calm[state])
        new = np.minimum((u[:, t, 2][:, None] >= np.round(cum, 12)).sum(axis=1), len(R) - 1)
        entered = new > state
        inc[:, t] = drift[new] + vol[new] * eps[:, t] + np.where(entered, jump_mean[new] + jump_sd[new] * jumps[:, t], 0)
        state = new
        regime[:, t], quota[:, t] = new, limits[new]
    return start * np.exp(np.cumsum(inc, axis=1)), quota, regime


def _tense(model: FxModel) -> list[list[float]]:
    """Transition rows after a large diesel rise: moves to a worse regime multiplied, the rest scaled down."""
    out = []
    for i, row in enumerate(model.transition):
        worse = sum(row[i + 1:]) * model.worsening_multiplier
        rest = sum(row[:i + 1])
        out.append([p * (1 - worse) / rest if j <= i else p * model.worsening_multiplier for j, p in enumerate(row)] if rest
                   else list(row))
    return out


def logistics_paths(model: LogisticsModel, start: float, u: np.ndarray, z_diesel: np.ndarray) -> np.ndarray:
    """Premium, freight and import costs for months 1... ``u`` has two uniforms per month."""
    rho = model.diesel_correlation
    e = model.monthly_vol * (rho * z_diesel + math.sqrt(1 - rho * rho) * normal(u[..., 0], u[..., 1]))
    x, level = np.empty_like(e), np.zeros(len(e))
    for t in range(e.shape[1]):
        level = model.persistence * level + e[:, t]
        x[:, t] = level
    return start * np.exp(x)


def sample(condition: Condition, start: Start, h: DieselHistory, book: SeedBook, namespace: Namespace, batch: int,
           size: int) -> Paths:
    """One batch. Month 0 is the starting state; every later month is drawn."""
    m = start.months - 1
    draw = lambda ch, k: book.stream(namespace, ch, batch).random((size, m, k))
    d, z, scale = diesel_paths(condition.diesel, h, start.diesel_usd_per_l, draw(Channel.DIESEL, 9))
    f, quota, regime = fx_paths(condition.fx, start.fx_bob_per_usd, draw(Channel.FX, 5), z, scale)
    lg = logistics_paths(condition.logistics, start.logistics_usd_per_l, draw(Channel.LOGISTICS, 2), z)
    if condition.ignore_quota:
        quota = np.full_like(quota, np.nan)
    first = lambda v: np.full((size, 1), v)
    return _checked(Paths(
        np.round(np.hstack([first(start.diesel_usd_per_l), d]), USD_DECIMALS),
        np.round(np.hstack([first(start.fx_bob_per_usd), f]), FX_DECIMALS),
        np.hstack([first(np.nan), quota]),
        np.round(np.hstack([first(start.logistics_usd_per_l), lg]), USD_DECIMALS),
        np.hstack([np.full((size, 1), 0 if condition.fx.regimes else NO_REGIME), regime])), condition.condition_id)


def _checked(p: Paths, name: str) -> Paths:
    """Positive, finite prices; a rate the contracts accept. A bad path is an error, never a redraw."""
    for what, a, low in (("diesel", p.diesel, 0), ("logistics", p.logistics, 0), ("exchange rate", p.fx, 1 - 1e-12)):
        if not np.isfinite(a).all() or not (a > low).all():
            raise ScenarioError(f"{name}: a {what} value is not valid (lowest {np.nanmin(a)})")
    return p


def stress_paths(tape: StressTape, start: Start, h: DieselHistory) -> Paths:
    """The deterministic path of one stress tape."""
    m = np.arange(tape.months)
    d = start.diesel_usd_per_l * np.exp(tape.diesel_annual_drift / 12 * m)
    f = start.fx_bob_per_usd * np.exp(tape.fx_annual_drift / 12 * m)
    lg, quota = np.full(tape.months, start.logistics_usd_per_l), np.full(tape.months, np.nan)
    if tape.history_from:
        if tape.history_from not in h.months:
            raise ScenarioError(f"{tape.tape_id}: {tape.history_from} is not an observed month")
        i = h.months.index(tape.history_from)
        seen = np.array(h.values[i:i + tape.months])
        if len(seen) < tape.months:
            raise ScenarioError(f"{tape.tape_id}: only {len(seen)} observed months from {tape.history_from}")
        d = d * seen / seen[0]
    for s in tape.steps:
        on = (m >= s.from_month) & (m <= (tape.months if s.to_month is None else s.to_month))
        d, f, lg = (np.where(on, a * k, a) for a, k in ((d, s.diesel), (f, s.fx), (lg, s.logistics)))
        if s.daily_usd_quota is not None:
            quota = np.where(on, s.daily_usd_quota, quota)
    row = lambda a, k: np.round(a, k)[None, :]
    return _checked(Paths(row(d, USD_DECIMALS), row(f, FX_DECIMALS), quota[None, :], row(lg, USD_DECIMALS),
                          np.full((1, tape.months), NO_REGIME)), tape.tape_id)


def levels(p: Paths, h: DieselHistory, regimes: int, horizons: Sequence[int]) -> dict[int, dict[str, np.ndarray]]:
    """Per-path facts that say where a batch sits against history; cheap to collect across batches."""
    top, low, out = max(h.values), min(h.values), {}
    for hz in horizons:
        d, r = p.diesel[:, 1:hz + 1], p.regime[:, 1:hz + 1]
        out[hz] = {"diesel_end": d[:, -1], "fx_end": p.fx[:, hz], "logistics_end": p.logistics[:, hz],
                   "above_history_max": d.max(axis=1) > top, "above_twice_history_max": d.max(axis=1) > 2 * top,
                   "below_history_min": d.min(axis=1) < low} | {f"regime_{i}": (r == i).any(axis=1) for i in range(regimes)}
    return out


def diagnostics(got: dict[int, dict[str, np.ndarray]], condition: Condition) -> dict[str, object]:
    """Quantiles of the sampled levels and the share of unusual paths. Extremes are reported, not removed."""
    q = lambda a: {f"p{k}": float(np.quantile(a, k / 100)) for k in (1, 5, 50, 95, 99)} | {"max": float(a.max())}
    return {str(hz): {k: q(v) for k, v in g.items() if k.endswith("_end")}
            | {f"share_{k}": float(v.mean()) for k, v in g.items() if "history" in k}
            | {"regime_reached": {r.name: float(g[f"regime_{i}"].mean()) for i, r in enumerate(condition.fx.regimes)}}
            for hz, g in got.items()}


__all__ = ["DieselHistory", "Paths", "ScenarioError", "diagnostics", "diesel_paths", "fx_paths", "levels", "logistics_paths",
           "normal", "normal_scores", "sample", "stress_paths"]
