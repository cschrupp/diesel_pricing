"""CHV-04 (R2-A1): corridor bands estimated only from months known at each origin.

Each band is compared with the price of the decision month. Flows are per litre of eligible
volume sold evenly each month: the fund pays ``max(x − U, 0)`` and collects ``max(L − x, 0)``. The
full-sample tail-mean band is printed for reference and marked ``DESCRIPTIVE_ONLY``: it knows the
future. No band is a recommendation.
"""

from __future__ import annotations

from collections.abc import Sequence
from math import exp, log, sqrt
from statistics import median
from typing import Any

from bdpl.data.contracts import Observation, Series
from bdpl.forecasts.contracts import BandMethod, BandSpec, ForecastSpec
from bdpl.forecasts.models import ew_vol
from bdpl.forecasts.scoring import mean, quantile
from bdpl.forecasts.vintage import history, released


def tail_means(v: Sequence[float], share: float) -> tuple[float, float]:
    s = sorted(v)
    n = max(1, round(share * len(s)))
    return mean(s[:n]), mean(s[-n:])


def weighted_quantile(v: Sequence[float], w: Sequence[float], p: float) -> float:
    """Smallest value whose cumulative weight share reaches ``p``."""
    total, run = sum(w), 0.0
    for x, k in sorted(zip(v, w)):
        run += k
        if run >= p * total - 1e-12:
            return x
    return max(v)


def band(y: Sequence[float], b: BandSpec, lam: float) -> tuple[float, float] | None:
    v = y if b.window_months is None else y[-b.window_months:]
    if b.method is BandMethod.TAIL_MEAN:
        return tail_means(v, b.tail)
    if b.method is BandMethod.QUANTILE:
        s = sorted(v)
        return quantile(s, b.tail), quantile(s, 1 - b.tail)
    if b.method is BandMethod.EW_QUANTILE:
        w = [0.5 ** ((len(v) - 1 - i) / b.half_life_months) for i in range(len(v))]
        return weighted_quantile(v, w, b.tail), weighted_quantile(v, w, 1 - b.tail)
    if b.method is BandMethod.VOL_ADJUSTED:
        sigma = ew_vol([log(q / p) for p, q in zip(y, y[1:])], lam)[-1]
        centre, k = median(y[-12:]), exp(b.z * sigma * sqrt(12))
        return centre / k, centre * k
    return None  # FORWARD_ANCHORED: no measured curve


def outcome(rows: Sequence[tuple[float, float, float]], coverage: float) -> dict[str, float]:
    """``rows`` = (lower, upper, realized). Flows in USD per litre of monthly eligible volume."""
    pay = [coverage * max(x - u, 0.0) for _, u, x in rows]
    get = [coverage * max(lo - x, 0.0) for lo, _, x in rows]
    run = low = 0.0
    for p, g in zip(pay, get):
        run += g - p
        low = min(low, run)
    return {"payment": sum(pay), "collection": sum(get), "net_cost": sum(pay) - sum(get), "peak_outlay": -low}


def report(observations: Sequence[Observation], series: Series, spec: ForecastSpec, bands: Sequence[BandSpec],
           late: int) -> dict[str, Any]:
    final = history(observations, series, max(o.available_at for o in observations))
    y, h = final.values, spec.retention.decision_horizon
    origins = range(spec.min_train - 1, len(y) - h)
    seen = {i: history(observations, series, released(final.months[i], spec.release)).values for i in origins}
    out, rows = [], []

    def describe(got: list[tuple[float, float, float]]) -> dict[str, Any]:
        moves = lambda k: mean([abs(b[k] - a[k]) for a, b in zip(got, got[1:])])
        return {"n": len(got), "above": mean([float(x > u) for _, u, x in got]),
                "below": mean([float(x < lo) for lo, _, x in got]), "mean_width": mean([u - lo for lo, u, _ in got]),
                "mean_monthly_move_of_upper": moves(1),
                "coverage_100": outcome(got, 1.0), "coverage_50": outcome(got, 0.5)}

    for b in bands:
        if b.method is BandMethod.FORWARD_ANCHORED:
            out.append({"band_id": b.band_id, "method": b.method.value, "status": "BLOCKED",
                        "reason": "no measured forward curve is held"})
            continue
        got = []
        for i in origins:
            lo, up = band(seen[i], b, spec.ew_lambda)
            got.append((lo, up, y[i + h]))
            rows.append({"band_id": b.band_id, "origin": final.months[i].isoformat(),
                         "target": final.months[i + h].isoformat(), "lower": lo, "upper": up, "realized": y[i + h]})
        out.append({"band_id": b.band_id, "method": b.method.value, "status": "AS_OF", "all_origins": describe(got),
                    "late_origins": describe(got[-late:])})
    lo, up = tail_means(y, 6 / 22)
    fitted = {"band_id": "FULL_SAMPLE_TAIL_MEAN", "method": BandMethod.TAIL_MEAN.value, "status": "DESCRIPTIVE_ONLY",
              "lower": lo, "upper": up, "all_origins": describe([(lo, up, y[i + h]) for i in origins])}
    return {"horizon": h, "origins": len(origins), "late_origins": late, "bands": out, "full_sample": fitted, "rows": rows}
