"""Vectorized S06 controllers with fund, importer cash, cargoes and stock: many paths, one day at a time.

The accepted S03, S04 and S06 engines are exact and audit every entry, but take a large fraction of a
second per path. This kernel applies the same rules to thousands of paths in floating point. It adds
no rule of its own: :mod:`bdpl.risk.exact` settles chosen paths with the accepted engines, and every
price, litre and balance must agree. A controller feature the kernel does not implement is refused.

Order of a day (as in S06 and S04): decision at a cutoff; new price; arrivals and discharge; sales;
fund claims, collections and payments; importer receipts; USD purchases within the quota, oldest cargo
first; departures of fully paid cargoes.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

import numpy as np

from bdpl.policies.stabilize.contracts import Arm, CapBand, SupplyTerms
from bdpl.scenarios.sampler import Paths

E = 1e-6  # guard for floor/ceil of values that are whole numbers up to rounding noise
PAID = 1e-4  # USD: a cargo counts as paid within this tolerance
OFF, COLLECT, REFUND = 0, 1, 2


class KernelError(ValueError):
    pass


@dataclass(frozen=True)
class Frame:
    """Calendar and demand shared by every path: day → month, decision days, litres and cargo schedule."""

    month: np.ndarray  # month index of each day
    decide: dict[int, tuple[int, int, int]]  # cutoff day → (month it prices, first day, last day + 1)
    litres: np.ndarray  # requested per day
    orders: dict[int, float]  # day → litres ordered
    vat: float
    initial_price: float
    supply: SupplyTerms
    material_bob: float = 0.0  # unpaid claims above this count as arrears

    @property
    def days(self) -> int:
        return len(self.month)

    def last_day(self, month: int) -> int:
        return int(np.searchsorted(self.month, month, side="right")) - 1


def f(x: Decimal | None) -> float | None:
    return None if x is None else float(x)


def floor2(x):
    return np.floor(x * 100 + E) / 100


def ceil2(x):
    return np.ceil(x * 100 - E) / 100


def half_up(x, decimals: int):
    k = 10.0**decimals
    return np.floor(x * k + 0.5 + E) / k


class Caps:
    """Per-path ordinary band: one row per band of the controller."""

    def __init__(self, bands: list[CapBand]) -> None:
        pick = lambda name: np.array([np.inf if getattr(b, name) is None else float(getattr(b, name)) for b in bands])
        self.up_abs, self.up_rel, self.down_abs, self.down_rel = map(pick, ("up_abs", "up_rel", "down_abs", "down_rel"))

    def limits(self, price, band):
        up = np.minimum(self.up_abs[band], price * self.up_rel[band])
        down = np.minimum(self.down_abs[band], price * self.down_rel[band])
        return np.maximum(ceil2(price - down), 0.01), floor2(price + up)


def supported(arm: Arm) -> None:
    c, fund = arm.controller, arm.fund
    no = [w for w, bad in (("a schedule other than monthly", c.every_n_months != 1), ("a wind-down", c.wind_down_from),
                           ("fund closure", fund.close_at_end), ("more than one funding transfer", len(fund.funding) > 1))
          if bad]
    if no:
        raise KernelError(f"{arm.arm_id}: the kernel does not implement {', '.join(no)}")


# Accumulators reported at each horizon. Money in BOB, prices in BOB/L, days counted from 0.
FIELDS = ("arrears_days", "max_arrears", "first_arrears", "last_arrears", "end_arrears", "owes_at_end", "end_position", "prefunding",
          "infeasible", "emergencies", "unserved_l", "requested_l", "stockout_days", "first_stockout", "usd_blocked_days",
          "bob_short_days", "max_rise", "abs_change", "changes", "max_below_cost", "end_price", "end_gap", "paid_by_consumers")
TRACE = ("price", "cash", "arrears", "position", "sold", "stock", "importer_cash")


def simulate(p: Paths, frame: Frame, arm: Arm, horizons: list[int], *, trace: bool = False
             ) -> tuple[dict[int, dict[str, np.ndarray]], dict[str, np.ndarray]]:
    """Run one arm on every path. Returns metrics per horizon (months after month 0) and, if asked, daily traces."""
    supported(arm)
    spec, terms = arm.controller, frame.supply
    n, keep = len(p), 1 - frame.vat
    rows = np.arange(n)
    local = float(terms.local_cost_bob_per_l)
    net = half_up(p.diesel * p.fx + p.logistics * p.fx + local, 6)  # S06 settlement cost, six decimals
    usd = np.round((net - local) / p.fx, 6)
    shift = np.zeros_like(net)
    if spec.corridor:
        lo, hi = float(spec.corridor.lower_usd_per_l), float(spec.corridor.upper_usd_per_l)
        shift = (p.diesel - np.clip(p.diesel, lo, hi)) * p.fx
    quota = np.where(np.isnan(p.quota), np.inf, p.quota)

    bands = [b.cap for b in spec.bands] or [x.cap for x in spec.phases] or ([spec.cap] if spec.cap else [])
    caps = Caps(bands) if bands else None
    band = np.full(n, len(spec.bands) - 1 if spec.bands else 0)
    in_band, mode = np.zeros(n, dtype=int), np.full(n, OFF)
    used = np.zeros((n, len(frame.decide)), dtype=bool)

    lag, lead = arm.fund.settlement_lag_days, terms.lead_time_days
    price = np.full(n, frame.initial_price)
    pending: dict[int, np.ndarray] = {}
    cash, receivable, payable, arrears = (np.zeros(n) for _ in range(4))
    claims = np.zeros((lag + 1, n))
    stock = np.full(n, float(frame.litres[:lead].sum() + terms.buffer_days * frame.litres[0]))
    waiting, sea = np.zeros(n), np.zeros((lead + 1, n))
    money, carry = np.full(n, float(terms.opening_cash_bob)), np.zeros(n)
    lots = sorted(frame.orders)
    size = np.array([frame.orders[d] for d in lots] + [0.0])
    due = np.full((n, len(lots) + 1), np.inf)  # cumulative USD that must be paid for each cargo to leave
    owed, paid_usd, nxt = np.zeros(n), np.zeros(n), np.zeros(n, dtype=int)
    seed = float(sum(x.amount_bob for x in arm.fund.funding))

    a = {k: np.zeros(n) for k in FIELDS}
    for k in ("first_arrears", "last_arrears", "first_stockout"):
        a[k][:] = -1
    running, position = np.zeros(n), np.zeros(n)
    ends = {frame.last_day(h): h for h in horizons}
    out: dict[int, dict[str, np.ndarray]] = {}
    tr = {k: np.empty((n, frame.days)) for k in TRACE} if trace else {}
    lot_of = {d: i for i, d in enumerate(lots)}
    epoch = 0

    for t in range(max(ends) + 1):
        m = frame.month[t]
        if t in frame.decide:
            target_month, first, stop = frame.decide[t]
            c, s = net[:, m], shift[:, m]
            q_before, q = frame.litres[t:first].sum(), frame.litres[first:stop].sum()
            start = position + q_before * (price * keep - c)
            new, band, in_band, mode = _decide(spec, caps, price, c, s, start, q, keep, band, in_band, mode, used, epoch,
                                               float(arm.fund.floor_bob), a)
            pending[first] = new
            epoch += 1
        if t in pending:
            new = pending.pop(t)
            move = new - price
            np.maximum(a["max_rise"], move, out=a["max_rise"])
            a["abs_change"] += np.abs(move)
            a["changes"] += 1
            price = new
        req, cost, rate = frame.litres[t], net[:, m], p.fx[:, m]

        waiting += sea[t % (lead + 1)]
        sea[t % (lead + 1)] = 0
        take = np.minimum(waiting, float(terms.storage_capacity_l) - stock)
        stock, waiting = stock + take, waiting - take
        sold = np.minimum(req, stock)
        stock = stock - sold

        if t == 0:
            cash += seed
        margin = price * keep - cost
        claim = sold * margin
        claims[t % (lag + 1)] = claim
        receivable += np.maximum(claim, 0)
        payable += np.maximum(-claim, 0)
        mature = claims[(t - lag) % (lag + 1)] if t >= lag else np.zeros(n)
        got = np.maximum(mature, 0)
        cash += got
        receivable -= got
        arrears += np.maximum(-mature, 0)
        out_paid = np.minimum(cash, arrears)
        cash, arrears, payable = cash - out_paid, arrears - out_paid, payable - out_paid
        position = cash + receivable - payable

        carry += sold * (price * keep - local) + out_paid - got
        sells = sold > 0
        per = np.maximum(np.floor(np.where(sells, carry / np.where(sells, sold, 1), 0) * 1e8 + E) / 1e8, 1e-8)
        handed = np.where(sells, per * sold, 0)
        carry -= handed
        money += handed

        if t in lot_of:
            owed += size[lot_of[t]] * usd[:, m]
            due[:, lot_of[t]] = owed
        need = owed - paid_usd
        limit = quota[:, m]
        by_bob = np.floor(money / rate * 100 + 1e-5) / 100
        buy = np.maximum(np.minimum(np.minimum(need, limit), by_bob), 0)
        money -= buy * rate
        paid_usd += buy
        while True:
            ready = due[rows, nxt] <= paid_usd + PAID
            if not ready.any():
                break
            sea[(t + lead) % (lead + 1)] += np.where(ready, size[nxt], 0)
            nxt += ready

        short = need - buy > PAID
        no_usd = short & (limit - buy <= 0)
        a["usd_blocked_days"] += no_usd
        a["bob_short_days"] += short & ~no_usd
        bad = arrears > max(frame.material_bob, 0.005)
        a["arrears_days"] += bad
        a["first_arrears"] = np.where(bad & (a["first_arrears"] < 0), t, a["first_arrears"])
        a["last_arrears"] = np.where(bad, t, a["last_arrears"])
        np.maximum(a["max_arrears"], np.where(arrears > 0.005, arrears, 0), out=a["max_arrears"])
        running += claim
        np.maximum(a["prefunding"], -running, out=a["prefunding"])
        dry = sold < req
        a["unserved_l"] += req - sold
        a["requested_l"] += req
        a["stockout_days"] += dry
        a["first_stockout"] = np.where(dry & (a["first_stockout"] < 0), t, a["first_stockout"])
        np.maximum(a["max_below_cost"], -margin / keep, out=a["max_below_cost"])
        a["paid_by_consumers"] += sold * price
        if trace:
            for k, v in zip(TRACE, (price, cash, arrears, position, sold, stock, money)):
                tr[k][:, t] = v
        if t in ends:
            a["end_arrears"], a["end_position"] = np.where(arrears > 0.005, arrears, 0), position
            a["owes_at_end"] = bad.astype(float)
            a["end_price"], a["end_gap"] = price, margin / keep
            out[ends[t]] = {k: v.copy() for k, v in a.items()}
    return out, tr


def _decide(spec, caps, before, cost, shift, start, litres, keep, band, in_band, mode, used, epoch, floor, a):
    """One monthly decision for every path: the steps of ``bdpl.policies.stabilize.controllers``."""
    n = len(before)
    economic, reference = cost / keep, (cost - shift) / keep
    levy = refund = np.zeros(n)
    r = spec.reserve
    if r is not None:
        aim = float(r.target_bob)
        mode = np.where((mode == COLLECT) & (start >= aim) | (mode == REFUND) & (start <= aim), OFF, mode)
        low = start < float(r.start_below) * aim
        if aim == 0:
            low = start < 0
        mode = np.where(mode == OFF, np.where(low, COLLECT, np.where(start > float(r.refund_above) * aim, REFUND, OFF)), mode)
        per = np.abs(aim - start) / keep / litres
        paced = np.maximum(float(r.levy_min), per / r.recovery_months)
        levy = np.where(mode == COLLECT, np.minimum(np.minimum(float(r.levy_max), per), paced), 0)
        refund = np.where(mode == REFUND, np.minimum(float(r.refund_max), per), 0)
    target = np.maximum(half_up(reference + levy - refund, 2), 0.01)

    old = band
    if spec.bands:
        band = _health_band(spec, caps, before, cost, economic, start, litres, keep, band)
    elif spec.phases:
        enter = np.array([float(x.enter_at_bob) for x in spec.phases] + [np.inf])
        leave = np.array([float(x.leave_below_bob) for x in spec.phases])
        wait = np.array([x.min_decisions_before for x in spec.phases] + [0])
        back = (band > 0) & (start < leave[band])
        on = ~back & (start >= enter[band + 1]) & (in_band >= wait[band + 1])
        band = band - back + on
    in_band = np.where(band == old, in_band + 1, 1)

    price = target
    if caps is not None:
        lo, hi = caps.limits(before, band)
        price = np.minimum(np.maximum(target, lo), hi)
    ends_at = lambda x: start + litres * (x * keep - cost)
    short = ends_at(price) < floor - 0.005
    e = spec.emergency
    if e is not None:
        run = np.zeros(n, dtype=int)
        alive = np.ones(n, dtype=bool)
        for k in range(1, min(e.max_consecutive, epoch) + 1):
            alive = alive & used[:, epoch - k]
            run += alive
        recent = used[:, max(0, epoch - e.window_decisions + 1):epoch].sum(axis=1)
        free = (run < e.max_consecutive) & (recent < e.max_uses)
        up = np.minimum(np.inf if e.up_abs is None else float(e.up_abs), np.inf if e.up_rel is None else before * float(e.up_rel))
        needed = ceil2((floor - start + litres * cost) / (litres * keep))
        ceiling = np.minimum(floor2(before + up), np.maximum(target, ceil2(economic)))
        use = short & free & (ceiling > price + E)
        price = np.where(use, np.minimum(needed, ceiling), price)
        used[:, epoch] = use
        a["emergencies"] += use
        short = ends_at(price) < floor - 0.005
    a["infeasible"] += short
    return price, band, in_band, mode


def _health_band(spec, caps, price, cost, economic, position, litres, keep, band):
    x, run, worst = price, np.zeros_like(price), np.zeros_like(price)
    for _ in range(spec.outlook_months):
        lo, hi = caps.limits(x, band)
        x = np.minimum(np.maximum(economic, lo), hi)
        run = run + litres * (x * keep - cost)
        worst = np.minimum(worst, run)
    health = (position + worst) / float(spec.reserve.target_bob)
    floors = np.array([-np.inf if b.min_health is None else float(b.min_health) for b in spec.bands])
    new = band
    for _ in spec.bands:  # weaker reserve: widen at once
        new = new + (health < floors[new])
    widened = new > band
    for _ in spec.bands:  # stronger reserve: tighten only past the margin
        better = ~widened & (new > 0) & (health >= floors[np.maximum(new - 1, 0)] + float(spec.band_margin))
        new = new - better
    return new


__all__ = ["FIELDS", "Frame", "KernelError", "TRACE", "simulate", "supported"]
