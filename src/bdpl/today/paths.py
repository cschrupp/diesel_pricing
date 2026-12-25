"""Daily prices with the monthly means of the accepted monthly paths, and the cost the regulator would publish each day.

The accepted samplers give one price a month. Today's rule looks at every quotation, so each sampled month gets the
within-month movement of a real month of Gulf Coast diesel: the one whose monthly change is nearest to the sampled one
(in ``BASE`` that is the very month the block came from). Exchange rate, freight and premium stay monthly, as accepted.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from bdpl.frontier.kernel import shifted_cost
from bdpl.risk.kernel import half_up
from bdpl.scenarios.sampler import Paths

GALLON = 3.785411784
SLOTS = 23  # business days in the longest month


@dataclass(frozen=True)
class DailyHistory:
    dates: tuple[date, ...]
    usd_per_l: np.ndarray
    change: np.ndarray  # log change of the monthly mean, one per usable month
    shape: np.ndarray  # (months, SLOTS): log price minus the line through the monthly means

    @classmethod
    def read(cls, path: Path) -> DailyHistory:
        with path.open(newline="", encoding="utf-8") as f:
            rows = [(date.fromisoformat(r["date"]), float(r["usd_per_gallon"]) / GALLON) for r in csv.DictReader(f)]
        by: dict[tuple[int, int], list[tuple[date, float]]] = {}
        for d, v in rows:
            by.setdefault((d.year, d.month), []).append((d, v))
        keys = sorted(by)[1:-1]  # the first and last months are incomplete
        means = np.array([np.log(np.mean([v for _, v in by[k]])) for k in keys])
        change, shape = [], []
        for i in range(1, len(keys) - 1):
            v = np.log([x for _, x in by[keys[i]]])
            at = (np.arange(len(v)) + 0.5) / len(v)
            dev = v - line(means[None, i - 1:i + 2], np.ones(len(v), dtype=int), at)[0]
            shape.append(np.interp((np.arange(SLOTS) + 0.5) / SLOTS, at, dev))
            change.append(means[i] - means[i - 1])
        return cls(tuple(d for d, _ in rows), np.array([v for _, v in rows]), np.array(change), np.array(shape))


def line(log_means: np.ndarray, month: np.ndarray, at: np.ndarray) -> np.ndarray:
    """Straight lines between monthly means placed at mid-month. ``at``: position in the month, 0 to 1."""
    last = log_means.shape[1] - 1
    before, after = np.maximum(month - 1, 0), np.minimum(month + 1, last)
    here = log_means[:, month]
    return np.where(at < 0.5, here + (log_means[:, before] - here) * (0.5 - at), here + (log_means[:, after] - here) * (at - 0.5))


@dataclass(frozen=True)
class Clock:
    """Calendar days of the study, and which of them bring a quotation."""

    month: np.ndarray
    at: np.ndarray  # position in the month, 0 to 1
    quote: np.ndarray  # True on weekdays; holidays are ignored

    @classmethod
    def of(cls, first: date, month: np.ndarray) -> Clock:
        count = np.bincount(month)
        begin = np.concatenate([[0], np.cumsum(count)[:-1]])
        at = (np.arange(len(month)) - begin[month] + 0.5) / count[month]
        return cls(month, at, np.array([(first + timedelta(days=i)).weekday() < 5 for i in range(len(month))]))


@dataclass(frozen=True)
class Costs:
    """(paths, days). ``known``: cost per litre before VAT that the regulator can publish that day, in bolivianos."""

    known: np.ndarray
    reference: np.ndarray  # mean of the last quotations, USD/L
    landed: np.ndarray  # what a cargo bought that day costs, USD/L
    fx: np.ndarray
    monthly: np.ndarray  # (paths, days): mean known cost of the current month so far and the five before, for the six-month average


def daily_diesel(p: Paths, h: DailyHistory, clock: Clock, over: np.ndarray | None = None) -> np.ndarray:
    """``p``: paths without a crisis. ``over``: what the crisis multiplies each month by."""
    logs = np.log(p.diesel)
    change = np.diff(logs, axis=1)
    order = np.argsort(h.change, kind="stable")
    ranked = h.change[order]
    k = np.clip(np.searchsorted(ranked, change), 1, len(ranked) - 1)
    pick = order[np.where(change - ranked[k - 1] <= ranked[k] - change, k - 1, k)]
    slot = np.minimum((clock.at * SLOTS).astype(int), SLOTS - 1)
    dev = np.zeros((len(logs), len(clock.month)))
    later = clock.month > 0  # the first month is the starting state
    dev[:, later] = h.shape[pick[:, clock.month[later] - 1], slot[later]]
    x = np.exp(line(logs, clock.month, clock.at) + dev)
    last = np.maximum.accumulate(np.where(clock.quote, np.arange(len(clock.quote)), -1))  # weekends keep Friday's quotation
    x = np.where(last >= 0, x[:, np.maximum(last, 0)], x[:, :1])
    return x if over is None else x * over[:, clock.month]


def trailing(x: np.ndarray, quote: np.ndarray, n: int) -> np.ndarray:
    """Mean of the last ``n`` quotations up to each day. Before the start: the first value."""
    days = np.flatnonzero(quote)
    seen = np.hstack([np.repeat(x[:, :1], n, axis=1), x[:, days]])
    c = np.cumsum(seen, axis=1)
    mean = (c[:, n:] - c[:, :-n]) / n
    k = np.cumsum(quote) - 1
    return np.where(k >= 0, mean[:, np.maximum(k, 0)], x[:, :1])


def costs(diesel: np.ndarray, p: Paths, clock: Clock, local: float, quotations: int, average_months: int = 6) -> Costs:
    fx, extra = p.fx[:, clock.month], p.logistics[:, clock.month]
    ref, rate = trailing(diesel, clock.quote, quotations), trailing(fx, clock.quote, quotations)
    known = half_up((ref + extra) * rate + local, 6)
    return Costs(known, ref, diesel + extra, fx, averaged(known, clock.month, average_months))


def averaged(known: np.ndarray, month: np.ndarray, months: int) -> np.ndarray:
    count = np.bincount(month)
    begin = np.concatenate([[0], np.cumsum(count)[:-1]])
    c = np.hstack([np.zeros((len(known), 1)), np.cumsum(known, axis=1)])
    full = (c[:, begin + count] - c[:, begin]) / count
    day = np.arange(len(month))
    so_far = (c[:, 1:] - c[:, begin[month]]) / (day - begin[month] + 1)
    before = full - shifted_cost(full, months)  # mean of the last months, this one included in full
    return np.where(month == 0, so_far, before[:, month] + (so_far - full[:, month]) / months)  # months before the first: the first


def monthly_costs(p: Paths, clock: Clock, local: float, average_months: int = 6) -> Costs:
    """The accepted reading: the whole month's cost is known on its first day. Used to compare with the accepted simulator."""
    net = half_up(p.diesel * p.fx + p.logistics * p.fx + local, 6)
    mean = net - shifted_cost(net, average_months)
    m = clock.month
    return Costs(net[:, m], p.diesel[:, m], np.round((net - local) / p.fx, 6)[:, m], p.fx[:, m], mean[:, m])


def history_windows(h: DailyHistory, first: date, days: int, start_usd: float) -> tuple[np.ndarray, list[date]]:
    """Real daily prices of every span that starts on the first of a month, scaled to begin at the study's price."""
    at = {d: v for d, v in zip(h.dates, h.usd_per_l)}
    span = [h.dates[0] + timedelta(days=i) for i in range((h.dates[-1] - h.dates[0]).days + 1)]
    full, last = np.empty(len(span)), h.usd_per_l[0]
    for i, d in enumerate(span):
        last = at.get(d, last)
        full[i] = last
    out, begun = [], []
    for i, d in enumerate(span):
        if d.day == 1 and i >= 10 and i + days <= len(span):
            out.append(full[i:i + days] / full[i - 10:i].mean() * start_usd)
            begun.append(d)
    return np.array(out), begun


__all__ = ["Clock", "Costs", "DailyHistory", "costs", "daily_diesel", "history_windows", "monthly_costs", "trailing"]
