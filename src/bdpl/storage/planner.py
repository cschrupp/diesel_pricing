"""Perfect foresight by dynamic programming: what the best possible trader could do.

One step a month. The state is the reserve in days, on a grid. A month buys demand plus the change
in reserve, within the dollars that can be bought. Litres that cannot be served cost a stated harm.
"""

from __future__ import annotations

import numpy as np

BIG = 1e18


def plan(landed: np.ndarray, buyable: np.ndarray, demand: np.ndarray, day_l: float, grid: np.ndarray, opening: int, floor: float, move_days: float,
         finance: float, lost_usd: float) -> tuple[np.ndarray, np.ndarray]:
    """(reserve in days at the end of each month, cost beyond buying demand at each month's price in USD).

    ``landed`` and ``buyable`` (litres, inf: no limit) are (paths, months). ``opening`` indexes ``grid``. Below ``floor`` the plan goes only
    when dollars do not cover demand. Stock left at the end is worth the last month's price.
    """
    n, months = landed.shape
    g, S = np.asarray(grid, dtype=float), len(grid)
    change = g[None, :] - g[:, None]  # from row to column
    value = -np.broadcast_to((g * day_l)[None, :], (n, S)) * landed[:, -1:]
    choice = np.empty((n, months, S), dtype=np.int16)
    for m in range(months - 1, -1, -1):
        scarce = (buyable[:, m] < demand[m])[:, None, None]
        lost = np.maximum(demand[m] + change[None] * day_l - buyable[:, m][:, None, None], 0)
        # dearer than any trade, so stock is never raised by leaving people without fuel
        bad = (np.abs(change)[None] > move_days + 1e-9) & ~(scarce & (change[None] < 0)) | (g[None, None, :] < floor - 1e-9) & (change[None] < 0) & ~scarce
        lost = np.where((change[None] > 0) & (lost > 0), BIG, lost)
        cost = change[None] * day_l * landed[:, m][:, None, None] + finance / 12 * g[None, None, :] * day_l * landed[:, m][:, None, None] + lost_usd * lost
        total = np.where(bad, BIG, cost) + value[:, None, :]
        choice[:, m] = total.argmin(axis=2)
        value = np.take_along_axis(total, choice[:, m][:, :, None].astype(np.int64), axis=2)[:, :, 0]
    out, at, rows = np.empty((n, months)), np.full(n, opening), np.arange(n)
    for m in range(months):
        at = choice[rows, m, at]
        out[:, m] = g[at]
    return out, value[:, opening] + g[opening] * day_l * landed[:, 0]


def follow(targets: np.ndarray, landed: np.ndarray, day_l: float, opening_days: float, move_days: float, finance: float) -> dict[str, np.ndarray]:
    """The same accounts for given targets, when dollars are never short. Positive ``trade``: money made."""
    n, months = landed.shape
    now, trade, carry = np.full(n, float(opening_days)), np.zeros(n), np.zeros(n)
    trade -= now * day_l * landed[:, 0]
    for m in range(months):
        new = now + np.clip(targets[:, m] - now, -move_days, move_days)
        trade -= (new - now) * day_l * landed[:, m]
        carry += finance / 12 * new * day_l * landed[:, m]
        now = new
    return {"trade": trade + now * day_l * landed[:, -1], "finance": carry}


__all__ = ["follow", "plan"]
