"""Independent S05 oracle: calendar and decision replay from tape JSON, never importing ``bdpl``.

R2 §9 asks for evaluators built without the production engine. This module reads a tape with
``json``, ``datetime`` and ``Decimal`` only and follows the rules written in the S05 README:

* monthly cutoff = effective day − N calendar days, rolled over weekends and listed holidays;
  publication the same day; notice = effective − cutoff day;
* information set = latest vintage per period released by the cutoff instant (12:00 La Paz =
  16:00 UTC) for periods on or before the cutoff day;
* staleness, lookback and fallback limits as declared; window never widened;
* price = round_half_up(((mean/3.785411784) × FX + Σ BOB/L lines) / (1 − VAT), 0.01);
* P01 fires when |mean/ref − 1| > trigger (or = trigger when inclusive).

It covers only BOB/L template lines and the assumed rounding the fixtures use.
"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, localcontext
from pathlib import Path

D = Decimal
GAL = D("3.785411784")
LA_PAZ_OFFSET = timedelta(hours=-4)  # Bolivia: UTC-4, no daylight saving


def _d(s: str) -> date:
    return date.fromisoformat(s)


def _utc(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(UTC)


def instant(day: date, hhmm: str) -> datetime:
    h, m = int(hhmm[:2]), int(hhmm[3:5])
    return datetime(day.year, day.month, day.day, h, m, tzinfo=UTC) - LA_PAZ_OFFSET


def business(day: date, holidays: set[date]) -> bool:
    return day.weekday() < 5 and day not in holidays


def monthly_cutoffs(start: date, end: date, n: int, roll: str, holidays: set[date]) -> list[tuple[date, date]]:
    out = []
    y, m = start.year, start.month
    while True:
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        eff = date(y, m, 1)
        if eff > end:
            return out
        cut = eff - timedelta(days=n)
        step = timedelta(days=-1 if roll == "PRECEDING" else 1)
        while not business(cut, holidays):
            cut += step
        out.append((eff, cut))


def _known(quotes, role, cut_at, cut_day):
    best = {}
    for q in quotes:
        if q["role"] != role or _utc(q["available_at"]) > cut_at or _d(q["period"]) > cut_day:
            continue
        p = q["period"]
        if p not in best or _utc(q["available_at"]) > _utc(best[p]["available_at"]):
            best[p] = q
    return [best[p] for p in sorted(best)]


def gross(t: dict, mean: Decimal, fx: Decimal) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = 50
        local = sum(D(c["amount"]) for c in t["template"]["components"])
        assert all(c["unit"] == "BOB/L" for c in t["template"]["components"])
        vat = D(t["template"]["tax_rule"]["vat_rate"])
        return ((mean / GAL) * fx + local) / (1 - vat)


def _mean(xs):
    with localcontext() as ctx:
        ctx.prec = 50
        return sum(xs, D(0)) / len(xs)


def replay_policy(t: dict, pid: str) -> list[dict]:
    """Expected decisions of one implementable policy: effective, cutoff, status, price_after."""
    pol = next(p for p in t["policies"] if p["policy_id"] == pid)
    sch, holidays = pol["schedule"], {_d(h["on"]) for h in t["calendar"]["holidays"]}
    start, end = _d(t["start"]), _d(t["end"])
    if sch["kind"] == "MONTHLY":
        eps = monthly_cutoffs(start, end, sch["cutoff_days_before_effective"], sch["roll"], holidays)
    else:
        lag = timedelta(days=sch["effective_lag_days"])
        eps, day = [], start
        while day + lag <= end:
            if business(day, holidays):
                eps.append((day + lag, day))
            day += timedelta(days=1)
    price, ref, fallbacks = D(t["initial"]["price_bob_per_l"]), D(t["initial"]["reference_benchmark_usd_per_gal"]), 0
    out = []
    for eff, cut in eps:
        cut_at = instant(cut, sch["cutoff_local_time"][:5])
        rec = {"effective_from": eff.isoformat(), "cutoff_date": cut.isoformat(), "notice_days": (eff - cut).days}
        if sch["kind"] == "MONTHLY" and ((eff - cut).days < sch["min_notice_days"] or cut >= eff):
            out.append(rec | {"status": "BLOCKED_NOTICE", "price_after": str(price)})
            continue
        live = [v for v in pol["versions"] if _d(v["effective_from"]) <= cut and _utc(v["adopted_at"]) <= cut_at]
        v = live[-1]
        bench, fxq = _known(t["quotes"], "BENCHMARK", cut_at, cut), _known(t["quotes"], "FX", cut_at, cut)
        floor = cut - timedelta(days=v["max_lookback_days"])
        ok = True
        if v["window"] == "LAST_N_QUOTES":
            win = [q for q in bench[-v["n_quotes"]:] if _d(q["period"]) >= floor]
            ok &= len(win) == v["n_quotes"]
        else:
            last = date(cut.year, cut.month, 1) - timedelta(days=1)
            win = [q for q in bench if last.replace(day=1) <= _d(q["period"]) <= last]
            ok &= len(win) >= v["min_quotes"] and last >= floor
        fwin = [q for q in fxq[-v["fx_quotes"]:] if _d(q["period"]) >= floor]
        ok &= len(fwin) == v["fx_quotes"]
        age = cut - timedelta(days=v["max_quote_age_days"])
        ok &= bool(bench) and bool(fxq) and _d(bench[-1]["period"]) >= age and _d(fxq[-1]["period"]) >= age
        if not ok:
            if v["stale_rule"] == "HOLD_PRIOR" and fallbacks < v["max_fallback_epochs"]:
                fallbacks += 1
                out.append(rec | {"status": "FALLBACK_HOLD", "price_after": str(price)})
            else:
                out.append(rec | {"status": "BLOCKED_DATA", "price_after": str(price)})
            continue
        fallbacks = 0
        mean = _mean([D(q["value"]) for q in win])
        fx = _mean([D(q["value"]) for q in fwin])
        cand = gross(t, mean, fx).quantize(D("0.01"), rounding=ROUND_HALF_UP)
        new = cand
        if pol["family"] == "P01_ANH":
            with localcontext() as ctx:
                ctx.prec = 50
                ch = abs(mean / ref - 1)
            pct = D(v["trigger_pct"])
            if ch > pct or (v["trigger_inclusive"] and ch == pct):
                ref = mean
            else:
                new = price
        else:
            ref = mean
        out.append(rec | {"status": "CHANGE" if new != price else "NO_CHANGE", "price_after": str(new),
                          "window": [q["period"] for q in win]})
        price = new
    return out


def load(path: Path) -> dict:
    return json.loads(path.read_text())
