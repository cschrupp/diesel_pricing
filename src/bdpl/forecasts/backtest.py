"""E38, E39, E42: expanding-window rolling origins, scores by horizon and regime, and the retention verdict."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from math import log, sqrt
from statistics import median, pstdev
from typing import Any

from bdpl.data.contracts import Observation, Series
from bdpl.forecasts.contracts import ForecastSpec, ModelId
from bdpl.forecasts.models import forecast
from bdpl.forecasts.scoring import crps, exceedance, hac_t, mean, pinball, pit, quantile
from bdpl.forecasts.vintage import History, history, next_month, released

LEVELS = (0.05, 0.1, 0.5, 0.9, 0.95)
REGIMES = ("CALM", "VOLATILE")


@dataclass(frozen=True)
class Issued:
    """One forecast as issued at its origin. Contains nothing about the outcome."""

    model: ModelId
    origin: date  # last month known
    cutoff_at: datetime
    latest_available_at: datetime
    horizon: int
    target: date
    regime: str
    last: float
    scale: float  # MASE denominator: mean absolute monthly change so far
    centre: float
    ensemble: tuple[float, ...]
    parameters: tuple[tuple[str, float], ...]


def regime(y: Sequence[float]) -> str:
    """VOLATILE when the last 12 log changes vary more than the median 12-month window so far."""
    d = [log(b / a) for a, b in zip(y, y[1:])]
    windows = [pstdev(d[i - 12:i]) for i in range(12, len(d) + 1)]
    return "VOLATILE" if windows[-1] > median(windows) else "CALM"


def issue(hist: History, spec: ForecastSpec, cutoff: datetime, horizons: Sequence[int]) -> list[Issued]:
    y = hist.values
    reg = regime(y)
    scale = mean([abs(b - a) for a, b in zip(y, y[1:])])
    out = []
    for m in (*spec.baselines, *spec.challengers):
        for h in horizons:
            f = forecast(y, h, m, spec.ew_lambda)
            out.append(Issued(m, hist.months[-1], cutoff, hist.latest_available_at, h, next_month(hist.months[-1], h),
                              reg, y[-1], scale, f.centre, f.ensemble, f.parameters))
    return out


def rolling(observations: Sequence[Observation], series: Series, spec: ForecastSpec) -> tuple[list[Issued], History]:
    """Issue every forecast that can be scored. Each origin reads the series only through its own cutoff."""
    final = history(observations, series, max(o.available_at for o in observations))
    issued = []
    for i in range(spec.min_train - 1, len(final.months) - 1):
        cutoff = released(final.months[i], spec.release)
        seen = history(observations, series, cutoff)
        scorable = [h for h in spec.horizons if i + h < len(final.months)]
        issued += issue(seen, spec, cutoff, scorable)
    return issued, final


def score(f: Issued, y: float, rise: float) -> dict[str, Any]:
    q = [quantile(f.ensemble, p) for p in LEVELS]
    event = f.last * (1 + rise)
    return {
        "model": f.model.value, "origin": f.origin.isoformat(), "cutoff_at": f.cutoff_at.isoformat(),
        "horizon": f.horizon, "target": f.target.isoformat(), "regime": f.regime, "last": f.last, "centre": f.centre,
        "q05": q[0], "q10": q[1], "q50": q[2], "q90": q[3], "q95": q[4], "members": len(f.ensemble), "actual": y,
        "error": f.centre - y, "scaled_error": abs(f.centre - y) / f.scale, "crps": crps(f.ensemble, y),
        "pinball": mean([pinball(v, y, p) for v, p in zip(q, LEVELS)]), "pit": pit(f.ensemble, y),
        "brier": (exceedance(f.ensemble, event) - (y > event)) ** 2,
    }


def summarize(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    e = [r["error"] for r in rows]
    bins = [0] * 10
    for r in rows:
        bins[min(int(r["pit"] * 10), 9)] += 1
    return {
        "n": len(rows), "mae": mean([abs(v) for v in e]), "rmse": sqrt(mean([v * v for v in e])), "bias": mean(e),
        "mase": mean([r["scaled_error"] for r in rows]), "crps": mean([r["crps"] for r in rows]),
        "pinball": mean([r["pinball"] for r in rows]), "brier_rise": mean([r["brier"] for r in rows]),
        "coverage_80": mean([float(r["q10"] <= r["actual"] <= r["q90"]) for r in rows]),
        "coverage_90": mean([float(r["q05"] <= r["actual"] <= r["q95"]) for r in rows]),
        "width_80": mean([r["q90"] - r["q10"] for r in rows]), "pit_deciles": bins,
    }


def retention(rows: Sequence[dict[str, Any]], spec: ForecastSpec) -> list[dict[str, Any]]:
    """Apply the prespecified rule. A failed challenger is a result, not an error.

    The rule decides on challengers only. The other baselines go through the same conditions for
    information (``decides`` false); this was added after the first run and changes no verdict.
    """
    rule = spec.retention
    by: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for r in rows:
        by.setdefault((r["model"], r["horizon"]), []).append(r)

    def diff(m: str, h: int, reg: str | None = None) -> list[float]:
        pairs = zip(by[(m, h)], by[(rule.baseline.value, h)], strict=True)
        return [a["crps"] - b["crps"] for a, b in pairs if reg is None or a["regime"] == reg]

    out = []
    for x in (*spec.challengers, *(b for b in spec.baselines if b is not rule.baseline)):
        m, decides = x.value, x in spec.challengers
        gain = {h: mean(diff(m, h)) / mean([r["crps"] for r in by[(rule.baseline.value, h)]]) for h in spec.horizons}
        t = {h: hac_t(diff(m, h), h - 1) for h in spec.horizons}
        regs = {g: mean(v) if (v := diff(m, rule.decision_horizon, g)) else None for g in REGIMES}
        cov = {h: summarize(by[(m, h)])["coverage_80"] for h in rule.coverage_horizons}
        td = t[rule.decision_horizon]
        checks = {
            "LOWER_CRPS_AT_EVERY_HORIZON": all(v < 0 for v in gain.values()),
            "LOWER_CRPS_IN_EVERY_REGIME": all(v is not None and v < 0 for v in regs.values()),
            "SIGNIFICANT_AT_DECISION_HORIZON": td is not None and td <= rule.max_t_statistic,
            "COVERAGE_IN_RANGE": all(rule.coverage_80_low <= v <= rule.coverage_80_high for v in cov.values()),
        }
        out.append({"model": m, "baseline": rule.baseline.value, "decision_horizon": rule.decision_horizon,
                    "crps_change": {str(h): v for h, v in gain.items()}, "hac_t": {str(h): v for h, v in t.items()},
                    "crps_difference_by_regime": regs, "coverage_80": {str(h): v for h, v in cov.items()},
                    "checks": checks, "decides": decides, "verdict": ("RETAINED" if all(checks.values()) else "NOT_RETAINED")
                    if decides else ("WOULD_PASS" if all(checks.values()) else "WOULD_NOT_PASS")})
    return out


def report(observations: Sequence[Observation], series: Series, spec: ForecastSpec) -> dict[str, Any]:
    issued, final = rolling(observations, series, spec)
    actual = dict(zip(final.months, final.values))
    rows = [score(f, actual[f.target], spec.tail_event_rise) for f in issued]
    models = [m.value for m in (*spec.baselines, *spec.challengers)]
    pick = lambda m, h, g=None: [r for r in rows if r["model"] == m and r["horizon"] == h and g in (None, r["regime"])]
    verdicts = retention(rows, spec)
    kept = [v["model"] for v in verdicts if v["verdict"] == "RETAINED"]
    leaks = sum(f.latest_available_at > f.cutoff_at or f.target <= f.origin for f in issued)
    return {
        "series_id": series.series_id, "evidence_class": series.evidence_class.value,
        "vintage_mode": series.vintage_mode.value, "out_of_sample_claim": series.vintage_mode.value == "POINT_IN_TIME",
        "months": len(final.months), "first_month": final.months[0].isoformat(), "last_month": final.months[-1].isoformat(),
        "origins": len({f.origin for f in issued}), "first_origin": issued[0].origin.isoformat(),
        "last_origin": issued[-1].origin.isoformat(), "forecasts": len(rows), "leaks": leaks,
        "scores": {m: {str(h): summarize(pick(m, h)) for h in spec.horizons} for m in models},
        "by_regime": {g: {m: {str(h): summarize(pick(m, h, g)) for h in spec.horizons if pick(m, h, g)} for m in models}
                      for g in REGIMES},
        "retention": verdicts, "champion": min(kept, key=lambda m: summarize(pick(m, spec.retention.decision_horizon))["crps"]) if kept
        else spec.retention.baseline.value,
        "rows": rows,
    }
