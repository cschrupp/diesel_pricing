"""Independent S06 oracle: prices and fund cash from tape JSON, never importing ``bdpl``.

R2 §9 asks for evaluators built without the production engine. Two tools, ``json``/``Decimal`` only:

* :func:`replay_fixed` recomputes the whole price path of pass-through, fixed-cap and corridor arms that
  have no levy and no emergency band, from the cost points known at each cutoff.
* :func:`audit_fund` takes the prices and litres an arm reports and rebuilds claims, cash and arrears from
  the raw cost of each day, for any arm.
"""

from __future__ import annotations

import calendar
import json
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, Decimal, localcontext
from pathlib import Path

D = Decimal
CENT = D("0.01")


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def _d(s: str) -> date:
    return date.fromisoformat(s)


def _span(a: date, b: date) -> list[date]:
    return [a + timedelta(days=i) for i in range((b - a).days + 1)]


def litres(tape: dict, day: date) -> int:
    dem = tape["demand"]
    if "litres_per_day" in dem:
        return dem["litres_per_day"]
    n = calendar.monthrange(day.year, day.month)[1]
    return dem["litres_per_month"] // n + (day.day <= dem["litres_per_month"] % n)


def cost(points: list[dict], day: date) -> tuple[Decimal, Decimal, Decimal]:
    """(reference USD/L, FX, net BOB/L) in effect on ``day``."""
    p = [p for p in points if _d(p["effective_on"]) <= day][-1]
    x, fx = D(p["reference_usd_per_l"]), D(p["fx_bob_per_usd"])
    return x, fx, x * fx + D(p["other_net_bob_per_l"])


def cutoffs(path: dict) -> list[tuple[date, date]]:
    """(effective day, cutoff day): seven days before each month, rolled back over weekends and holidays."""
    start, end = _d(path["start"]), _d(path["end"])
    off = {_d(h["on"]) for h in path["calendar"]["holidays"]}
    out, y, m = [], start.year, start.month
    while True:
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        eff = date(y, m, 1)
        if eff > end:
            return out
        cut = eff - timedelta(days=7)
        while cut.weekday() > 4 or cut in off:
            cut -= timedelta(days=1)
        out.append((eff, cut))


def _band(price: Decimal, cap: dict) -> tuple[Decimal, Decimal]:
    ups = [D(cap["up_abs"])] if "up_abs" in cap else []
    ups += [price * D(cap["up_rel"])] if "up_rel" in cap else []
    downs = [D(cap["down_abs"])] if "down_abs" in cap else []
    downs += [price * D(cap["down_rel"])] if "down_rel" in cap else []
    return ((price - min(downs)).quantize(CENT, rounding=ROUND_CEILING),
            (price + min(ups)).quantize(CENT, rounding=ROUND_FLOOR))


def replay_fixed(tape: dict, arm: dict) -> dict[str, Decimal]:
    """Effective day → price for an arm without levy or emergency band."""
    path, ctl = tape["path"], arm["controller"]
    assert "reserve" not in ctl and "emergency" not in ctl and path["source"] == "DECLARED"
    every, keep = ctl.get("every_n_months", 1), 1 - D(path["tax_rule"]["vat_rate"])
    steps = cutoffs(path)[::every]
    price, out = D(path["initial_price_bob_per_l"]), {}
    for i, (eff, cut) in enumerate(steps):
        to = steps[i + 1][0] - timedelta(days=1) if i + 1 < len(steps) else _d(path["end"])
        noon = datetime(cut.year, cut.month, cut.day, 16, tzinfo=UTC)  # 12:00 in La Paz
        known = [p for p in path["points"] if datetime.fromisoformat(p["available_at"].replace("Z", "+00:00")) <= noon]
        total = volume = D(0)
        for day in _span(eff, to):
            x, fx, net = cost(known, day)
            if "corridor" in ctl:
                lo, hi = D(ctl["corridor"]["lower_usd_per_l"]), D(ctl["corridor"]["upper_usd_per_l"])
                net += (min(hi, max(lo, x)) - x) * fx
            q = litres(tape, day)
            total, volume = total + q * net, volume + q
        with localcontext() as ctx:
            ctx.prec = 50
            target = (total / volume / keep).quantize(CENT, rounding=ROUND_HALF_UP)
        if "cap" in ctl:
            low, high = _band(price, ctl["cap"])
            target = min(max(target, low), high)
        price = out[eff.isoformat()] = target
    return out


def audit_fund(arm: dict, daily: list[dict], keep: Decimal, net_cost) -> list[tuple[str, Decimal, Decimal]]:
    """(day, fund cash, fund arrears) rebuilt from reported price and litres.

    ``net_cost(day)`` must come from the raw inputs, not from the arm's own report.
    """
    fund = arm["fund"]
    lag = fund.get("settlement_lag_days", 0)
    money = {f["on"]: D(f["amount_bob"]) for f in fund.get("funding", [])}
    cash, due_in, due_out, out = D(0), {}, {}, []
    owed = D(0)  # past-due and unpaid
    for row in daily:
        day = _d(row["on"])
        cash += money.get(row["on"], D(0))
        claim = D(row["sold_l"]) * (D(row["price"]) * keep - net_cost(day))
        book = due_in if claim > 0 else due_out
        when = day + timedelta(days=lag)
        book[when] = book.get(when, D(0)) + abs(claim)
        cash += due_in.pop(day, D(0))
        owed += due_out.pop(day, D(0))
        pay = min(cash, owed)
        cash, owed = cash - pay, owed - pay
        out.append((row["on"], cash, owed))
    return out
