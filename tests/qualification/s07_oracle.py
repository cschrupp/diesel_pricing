"""Independent S07 oracle: NumPy on the raw CSV and JSON files. Imports nothing from ``bdpl``.

Models are refitted with ``numpy.linalg.lstsq``, CRPS is the brute-force pairwise formula, quantiles
are ``numpy.quantile``. Prices of the 0.60-cap arms are replayed from the monthly references alone.
"""

import csv
import json
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import numpy as np

D = Decimal
GAL = 3.785411784
Q10 = D("0.0000000001")


def add(m: date, k: int) -> date:
    n = m.year * 12 + m.month - 1 + k
    return date(n // 12, n % 12 + 1, 1)


def series() -> tuple[list[date], np.ndarray]:
    rows = list(csv.DictReader(Path("data/fixtures/v01_diesel_monthly_proxy.csv").open(newline="")))
    return [date.fromisoformat(r["date"]) for r in rows], np.array([float(r["usd_per_gallon"]) for r in rows]) / GAL


def model(y: np.ndarray, h: int, name: str, lam: float = 0.97) -> tuple[float, np.ndarray]:
    """Centre and past-error ensemble at the end of ``y``."""
    x, n = np.log(y), len(y)
    centres = np.full(n, np.nan)
    if name in ("NO_CHANGE", "EW_VOL"):
        centres = x.copy()
    elif name == "MEAN_12":
        centres[11:] = np.log(np.convolve(y, np.ones(12) / 12, "valid"))
    elif name == "SEASONAL_NAIVE":
        back = next(k for k in range(0, 48) if (k + h) % 12 == 0)
        centres[back:] = x[: n - back]
    elif name == "LOG_AR1":
        a, b = np.linalg.lstsq(np.column_stack((np.ones(n - 1), x[:-1])), x[1:], rcond=None)[0]
        b = np.clip(b, 0, 0.999)
        a = x[1:].mean() - b * x[:-1].mean()
        centres = x.copy()
        for _ in range(h):
            centres = a + b * centres
    elif name == "DIFF_AR1":
        d = np.diff(x)
        phi = np.clip(np.linalg.lstsq(d[:-1, None], d[1:], rcond=None)[0][0], -0.95, 0.95)
        step, level = d.copy(), x[1:].copy()
        for _ in range(h):
            step = phi * step
            level = level + step
        centres[1:] = level
    err = x[h:] - centres[: n - h]
    if name == "EW_VOL":
        d, s = np.diff(x), np.full(n, np.nan)
        v = np.mean(d[:12] ** 2)
        s[12] = v
        for i in range(12, n - 1):
            v = lam * v + (1 - lam) * d[i] ** 2
            s[i + 1] = v
        err = err / np.sqrt(s[: n - h]) * np.sqrt(s[-1])
    err = err[~np.isnan(err)]
    return float(np.exp(centres[-1])), np.exp(centres[-1] + err)


def crps(e: np.ndarray, y: float) -> float:
    return float(np.abs(e - y).mean() - 0.5 * np.abs(e[:, None] - e[None, :]).mean())


def references(tape: dict) -> dict[date, float]:
    if tape.get("values"):
        return {date.fromisoformat(v["month"]): float(v["usd_per_l"]) for v in tape["values"]}
    return dict(zip(*series()))


def anchored_reference(arm: dict, hist: np.ndarray, effective: date, plan: dict, curve: dict | None) -> D:
    known, a = D(repr(float(hist[-1]))).quantize(Q10), arm.get("anchor")
    if a is None:
        return known
    total = D(0)
    if D(a.get("w_history", "0")):
        total += D(a["w_history"]) * D(repr(float(np.median(hist[-a["history_months"]:])))).quantize(Q10)
    if D(a.get("w_model", "0")):
        total += D(a["w_model"]) * D(repr(model(hist, a["model"]["horizon"], a["model"]["model"])[0])).quantize(Q10)
    if D(a.get("w_forward", "0")):
        settled = add(effective, -1).replace(day=15).isoformat()
        board = {q["contract_month"]: D(q["usd_per_gal"]) for q in curve["quotes"] if q["settled_on"] == settled}
        legs = [board[add(effective, k).isoformat()] for k in a["forward"]["tenor_months"]]
        total += D(a["w_forward"]) * (sum(legs) / len(legs) + D(plan["basis"]["usd_per_gal"])) / D("3.785411784")
    b = D(a["blend"])
    return ((1 - b) * known + b * total).quantize(Q10)


def replay_cap(tape: dict, arm: dict, plan: dict, curve: dict | None) -> tuple[list[D], D]:
    """Monthly prices under the ±0.60 cap, and the money the fund would have needed up front."""
    ref = references(tape)
    fx, other, keep = D(plan["fx_bob_per_usd"]), D(plan["other_net_bob_per_l"]), 1 - D(plan["tax_rule"]["vat_rate"])
    start, end = date.fromisoformat(tape["start"]), date.fromisoformat(tape["end"])
    cent = lambda v: v.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    net = lambda r: (r * fx + other).quantize(D("0.000001"), rounding=ROUND_HALF_UP)
    exact = lambda m: D(repr(float(ref[m]))).quantize(Q10)
    price, prices, m = cent(net(exact(start)) / keep), {}, start
    prices[start] = price
    while (m := add(m, 1)) <= end:
        hist = np.array([ref[k] for k in sorted(ref) if k <= add(m, -2)])
        goal = cent((anchored_reference(arm, hist, m, plan, curve) * fx + other) / keep)
        price = min(max(goal, price - D("0.60")), price + D("0.60"))
        prices[m] = price
    run = low = D(0)
    day = start
    while day <= end:
        k = day.replace(day=1)
        run += plan["demand"]["litres_per_day"] * (prices[k] * keep - net(exact(k)))
        low = min(low, run)
        day += timedelta(days=1)
    return list(prices.values())[1:], -low


def load(path: Path) -> dict:
    return json.loads(path.read_text())
