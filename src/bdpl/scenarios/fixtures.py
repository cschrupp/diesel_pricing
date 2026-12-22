"""E45: do the samplers reproduce distributions and dependence that are known exactly?

Each test compares the average of independent per-path statistics with its exact value, in standard
errors of that average. Sample size and tolerance come from the plan and were fixed beforehand.
Exact values come from closed forms or one-dimensional integrals, never from another simulation.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from statistics import NormalDist
from typing import Any

import numpy as np

from bdpl.scenarios.contracts import Condition, DieselKind, DieselModel, FixtureTest, FxKind, FxModel, LogisticsModel, Namespace, RiskPlan
from bdpl.scenarios.sampler import DieselHistory, diesel_paths, fx_paths, logistics_paths
from bdpl.scenarios.seeds import Channel, SeedBook

RHO = 0.6  # strong enough that a lost or reversed correlation cannot pass
N01 = NormalDist()


def t4_cdf(t: float) -> float:
    x = t / math.sqrt(4 + t * t)
    return 0.5 + 0.75 * (x - x**3 / 3)


def t5_cdf(t: float) -> float:
    a = math.atan(t / math.sqrt(5))
    return 0.5 + (a + math.sin(a) * (math.cos(a) + 2 / 3 * math.cos(a) ** 3)) / math.pi


def quantile(cdf: Callable[[float], float], q: float) -> float:
    lo, hi = 0.0, 1e3
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if cdf(mid) < q else (lo, mid)
    return hi


def upper_tail_integral(f: Callable[[float], float], a: float, n: int = 4000) -> float:
    """Simpson's rule on [a, infinity) after x = a + s / (1 - s)."""
    g = lambda s: f(a + s / (1 - s)) / (1 - s) ** 2 if s < 1 else 0.0
    h = 1 / n
    return h / 3 * math.fsum((1 if i in (0, n) else 4 if i % 2 else 2) * g(i * h) for i in range(n + 1))


def joint_tail(q: float, rho: float, *, heavy: bool) -> float:
    """P(X and Y both above their q-quantile): bivariate t(4) sharing one scale, or bivariate normal."""
    if heavy:
        a = quantile(t4_cdf, q)
        pdf = lambda x: 3 / 8 * (1 + x * x / 4) ** -2.5
        above = lambda x: 1 - t5_cdf((a - rho * x) / math.sqrt((1 - rho * rho) * (4 + x * x) / 5))
    else:
        a, pdf = N01.inv_cdf(q), N01.pdf
        above = lambda x: N01.cdf((rho * x - a) / math.sqrt(1 - rho * rho))
    return upper_tail_integral(lambda x: pdf(x) * above(x), a)


def run(plan: RiskPlan, h: DieselHistory, book: SeedBook) -> dict[str, Any]:
    spec: FixtureTest = plan.fixture
    n, m, q = spec.paths, spec.months, spec.tail_quantile
    draw = lambda ch, k: book.stream(Namespace.FIXTURE, ch, 0).random((n, m, k))
    ud, uf, ul = draw(Channel.DIESEL, 9), draw(Channel.FX, 5), draw(Channel.LOGISTICS, 2)
    rows: list[dict[str, Any]] = []

    def test(name: str, per_path: np.ndarray, expected: float) -> None:
        got, se = float(per_path.mean()), float(per_path.std(ddof=1)) / math.sqrt(len(per_path))
        err = abs(got - expected) / se if se else math.inf
        rows.append({"test": name, "expected": expected, "sampled": got, "standard_error": se, "errors_away": err,
                     "passed": err <= spec.max_standard_errors})

    log_returns = lambda x: np.diff(np.log(np.hstack([np.ones((n, 1)), x])), axis=1)
    sd = h.sd
    x, z, scale = diesel_paths(DieselModel(kind=DieselKind.NORMAL), h, 1.0, ud)
    r = log_returns(x)
    test("normal returns: mean", r.mean(axis=1), 0.0)
    test("normal returns: variance", (r**2).mean(axis=1), sd * sd)
    test("normal returns: no serial dependence", (r[:, 1:] * r[:, :-1]).mean(axis=1), 0.0)
    fx = FxModel(kind=FxKind.LOGNORMAL, annual_drift=0.05, annual_vol=0.15, diesel_correlation=RHO)
    e = log_returns(fx_paths(fx, 1.0, uf, z, scale)[0])
    s = 0.15 / math.sqrt(12)
    test("exchange rate: drift", e.mean(axis=1), 0.05 / 12)
    test("exchange rate: variance", ((e - 0.05 / 12) ** 2).mean(axis=1), s * s)
    test("normal pair: correlation", (r / sd * (e - 0.05 / 12) / s).mean(axis=1), RHO)
    a = N01.inv_cdf(q)
    test("normal pair: joint extremes", ((r / sd > a) & ((e - 0.05 / 12) / s > a)).mean(axis=1), joint_tail(q, RHO, heavy=False))

    x, z, scale = diesel_paths(DieselModel(kind=DieselKind.STUDENT_T), h, 1.0, ud)
    r = log_returns(x) / sd * math.sqrt(2)
    e = (log_returns(fx_paths(fx.model_copy(update={"shared_tail": True}), 1.0, uf, z, scale)[0]) - 0.05 / 12) / s * math.sqrt(2)
    a = quantile(t4_cdf, q)
    test("t(4) returns: upper tail", (r > a).mean(axis=1), 1 - q)
    test("t(4) returns: lower tail", (r < -a).mean(axis=1), 1 - q)
    test("t(4) pair: joint extremes", ((r > a) & (e > a)).mean(axis=1), joint_tail(q, RHO, heavy=True))

    pool = h.returns - h.mean
    k, size = 6, len(pool)
    at = lambda j: pool[j:size - k + 1 + j]  # values position j of a block can take
    r = log_returns(diesel_paths(DieselModel(kind=DieselKind.BLOCK, block_months=k), h, 1.0, ud)[0])
    test("blocks: mean", r.mean(axis=1), float(np.mean([at(t % k).mean() for t in range(m)])))
    test("blocks: variance", (r**2).mean(axis=1), float(np.mean([(at(t % k) ** 2).mean() for t in range(m)])))
    pair = [at(k - 1).mean() * at(0).mean() if t % k == 0 else (at(t % k - 1) * at(t % k)).mean() for t in range(1, m)]
    test("blocks: serial dependence kept", (r[:, 1:] * r[:, :-1]).mean(axis=1), float(np.mean(pair)))
    r = log_returns(diesel_paths(DieselModel(kind=DieselKind.STATIONARY, block_months=k), h, 1.0, ud)[0])
    test("random blocks: mean", r.mean(axis=1), float(pool.mean()))
    test("random blocks: serial dependence kept", (r[:, 1:] * r[:, :-1]).mean(axis=1),
         float((1 - 1 / k) * (pool * np.roll(pool, -1)).mean() + pool.mean() ** 2 / k))
    x = np.log(diesel_paths(DieselModel(kind=DieselKind.LOG_AR1, block_months=k), h, 1.0, ud)[0])
    want, res = 0.0, h.ar_residuals
    for t in range(m):
        j = t % k
        want = h.ar_mean + h.ar_slope * (want - h.ar_mean) + float(res[j:len(res) - k + 1 + j].mean())
    test("mean reversion: level after the last month", x[:, -1], want)

    base: Condition = plan.condition(plan.base_condition)
    P = np.array(base.fx.transition)
    _, quota, regime = fx_paths(base.fx, 1.0, uf, z, np.ones_like(z))
    share = np.linalg.matrix_power(P, m)[0]
    for i, g in enumerate(base.fx.regimes):
        test(f"regimes: share in {g.name} in the last month", (regime[:, -1] == i).astype(float), float(share[i]))
    worse = fx_paths(base.fx.model_copy(update={"worsening_multiplier": 5.0}), 1.0, uf, z, np.ones_like(z))[2]
    test("regimes: moves to a worse one after a diesel jump", (worse[:, 0] > 0).astype(float), float((1 - P[0, 0]) * (0.9 + 0.1 * 5)))
    lg = LogisticsModel(persistence=0.9, monthly_vol=0.04, diesel_correlation=RHO)
    v = np.log(logistics_paths(lg, 1.0, ul, z))
    test("logistics: variance in the last month", v[:, -1] ** 2, 0.04**2 * (1 - 0.9 ** (2 * m)) / (1 - 0.81))
    limits = np.array([np.nan if g.daily_usd_quota is None else g.daily_usd_quota for g in base.fx.regimes])
    return {"paths": n, "months": m, "max_standard_errors": spec.max_standard_errors, "tests": rows,
            "quota_follows_regime": bool(np.array_equal(quota, limits[regime], equal_nan=True)),
            "passed": all(x["passed"] for x in rows) and bool(np.array_equal(quota, limits[regime], equal_nan=True))}


__all__ = ["joint_tail", "quantile", "run", "t4_cdf", "t5_cdf"]
