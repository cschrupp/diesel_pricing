"""GEO-01 (what past crises looked like) and GEO-10 (do outside indicators help the forecast?).

Observed: Gulf Coast diesel (the S01 proxy) and Brent crude. Both are latest-vintage monthly
averages, so nothing here is out of sample. Freight, premium, volumes and the route actually used
were not found for any window and are reported as missing, never filled.
"""

from __future__ import annotations

import csv
from collections.abc import Sequence
from datetime import date
from math import exp, log
from pathlib import Path
from typing import Any

from bdpl.baseline.custody import sha256_file
from bdpl.data.normalize import LITRES_PER_US_GALLON
from bdpl.forecasts.scoring import crps, exceedance, hac_t, mean, quantile
from bdpl.geo.contracts import GeoPlan, IndicatorRule, Window

LITRES_PER_BARREL = 42 * float(LITRES_PER_US_GALLON)
MISSING = ("freight", "supplier premium", "import volumes", "route used", "unserved demand")


class IndicatorError(ValueError):
    pass


def crude(plan: GeoPlan) -> dict[date, float]:
    """Brent in USD/L by month, from the tracked file; its digest is part of the plan."""
    path = Path(plan.crude_file)
    try:
        got = sha256_file(path)
    except OSError as exc:
        raise IndicatorError(f"crude file: {exc}") from exc
    if got != plan.crude_sha256:
        raise IndicatorError(f"{path}: content differs from the plan's digest")
    with path.open(newline="") as fh:
        return {date.fromisoformat(r["month"]): float(r["usd_per_bbl"]) / LITRES_PER_BARREL for r in csv.DictReader(fh)}


# --------------------------------------------------------------------------- GEO-01


def replay_window(w: Window, diesel: dict[date, float], brent: dict[date, float]) -> dict[str, Any]:
    ms = [m for m in sorted(diesel) if w.first <= m <= w.last]
    if not ms or any(m not in brent for m in ms):
        raise IndicatorError(f"{w.window_id}: months missing from the observed series")
    d, c = [diesel[m] for m in ms], [brent[m] for m in ms]
    crack = [a - b for a, b in zip(d, c)]
    top, low = max(range(len(d)), key=d.__getitem__), min(range(len(d)), key=d.__getitem__)
    turn = top if d[top] / d[0] > d[0] / d[low] else low
    back = next((i for i in range(turn + 1, len(d)) if (d[i] <= d[0]) == (turn == top)), None)
    return {"window_id": w.window_id, "title": w.title, "first": ms[0].isoformat(), "last": ms[-1].isoformat(), "months": len(ms),
            "diesel_start_usd_per_l": d[0], "diesel_extreme_usd_per_l": d[turn], "diesel_change": d[turn] / d[0] - 1,
            "crude_change_same_month": c[turn] / c[0] - 1, "crack_change_same_month_usd_per_l": crack[turn] - crack[0],
            "largest_crack_change_usd_per_l": max(crack) - crack[0], "month_of_extreme": ms[turn].isoformat(), "months_to_extreme": turn,
            "months_from_extreme_back_to_start": None if back is None else back - turn,
            "largest_monthly_rise": max(b / a for a, b in zip(d, d[1:])) - 1, "largest_monthly_fall": min(b / a for a, b in zip(d, d[1:])) - 1,
            "exchange_rate": w.fx_note, "confounders": w.confounders, "missing": list(MISSING),
            "claim": "what prices did in these months; not the effect of any one event, and not a blind test"}


# --------------------------------------------------------------------------- GEO-10


def predictors(diesel: Sequence[float], brent: Sequence[float]) -> dict[str, list[float | None]]:
    """Known at the same release as the diesel average of the origin month. ``None``: not enough past."""
    d, c = [log(v) for v in diesel], [log(v) for v in brent]
    back = lambda x, k: [None if i < k else x[i] - x[i - k] for i in range(len(x))]
    return {"BRENT_CHANGE_1M": back(c, 1), "BRENT_CHANGE_3M": back(c, 3), "DIESEL_CRUDE_RATIO": [a - b for a, b in zip(d, c)]}


def _fit(x: list[float], y: list[float]) -> tuple[float, float]:
    mx, my = mean(x), mean(y)
    var = sum((v - mx) ** 2 for v in x)
    b = sum((p - mx) * (q - my) for p, q in zip(x, y)) / var if var > 1e-18 else 0.0
    return my - b * mx, b


def issue(diesel: Sequence[float], x: Sequence[float | None] | None, t: int, h: int) -> tuple[float, list[float]]:
    """(centre, sorted ensemble) for month ``t + h`` using months up to ``t`` only. ``x`` None: no change."""
    past = [i for i in range(t - h + 1) if x is None or x[i] is not None]
    y = [log(diesel[i + h] / diesel[i]) for i in past]
    a, b = (0.0, 0.0) if x is None else _fit([x[i] for i in past], y)  # type: ignore[misc]
    shift = 0.0 if x is None else a + b * x[t]  # type: ignore[operator]
    fitted = [0.0 if x is None else a + b * x[i] for i in past]  # type: ignore[operator]
    centre = diesel[t] * exp(shift)
    return centre, sorted(centre * exp(v - f) for v, f in zip(y, fitted))


def ablation(diesel: Sequence[float], brent: Sequence[float], r: IndicatorRule) -> list[dict[str, Any]]:
    xs: dict[str, Any] = {"NO_CHANGE": None} | predictors(diesel, brent)
    scores: dict[tuple[str, int], list[tuple[float, float, bool]]] = {}
    for h in r.horizons:
        for t in range(r.min_train - 1, len(diesel) - h):
            y, level = diesel[t + h], diesel[t] * (1 + r.rise)
            for name, x in xs.items():
                _, e = issue(diesel, x, t, h)
                scores.setdefault((name, h), []).append((crps(e, y), (exceedance(e, level) - (y > level)) ** 2,
                                                         quantile(e, 0.1) <= y <= quantile(e, 0.9)))
    out = []
    for name in xs:
        rows = {}
        for h in r.horizons:
            s, base = scores[(name, h)], scores[("NO_CHANGE", h)]
            diff = [a[0] - b[0] for a, b in zip(s, base)]
            rows[str(h)] = {"origins": len(s), "crps": mean([v[0] for v in s]), "brier_rise": mean([v[1] for v in s]),
                            "coverage_80": mean([float(v[2]) for v in s]), "crps_change": mean(diff) / mean([v[0] for v in base]),
                            "hac_t": None if name == "NO_CHANGE" else hac_t(diff, h - 1)}
        row: dict[str, Any] = {"indicator": name, "horizons": rows}
        if name != "NO_CHANGE":
            t = rows[str(r.decision_horizon)]["hac_t"]
            row["checks"] = {"LOWER_CRPS_AT_EVERY_HORIZON": all(v["crps_change"] < 0 for v in rows.values()),
                             "SIGNIFICANT_AT_DECISION_HORIZON": t is not None and t <= r.max_t_statistic,
                             "COVERAGE_IN_RANGE": all(r.coverage_80_low <= v["coverage_80"] <= r.coverage_80_high for v in rows.values())}
            row["verdict"] = "KEPT" if all(row["checks"].values()) else "NOT_KEPT"
        out.append(row)
    return out


__all__ = ["IndicatorError", "ablation", "crude", "issue", "predictors", "replay_window"]
