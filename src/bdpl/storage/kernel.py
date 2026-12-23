"""The S08 simulator with stock decisions: orders follow a reserve target instead of a fixed schedule.

Fund, prices, importer cash, dollar purchases and sales follow :mod:`bdpl.risk.kernel` line by line;
with ``Rule.PLAN`` the two agree, which the run checks. What is new:

* **Orders.** At each order date the importer replaces what was sold and moves towards the target
  reserve, by at most ``flexible_share`` of a normal cargo.
* **Who pays for extra stock.** A separate stock account pays for every litre ordered beyond
  replacement, and is repaid when stock is run down. Importer and price fund are not charged for it.
* **Dollars.** Extra stock is bought from the same liquid reserves and under the same daily limit as
  everything else. S10 took them from outside the model.
* **Tanks.** Working capacity is the reserve plus one cargo cycle. The rest waits outside.

* **Supplier credit** (optional). Cargoes ship on the order day against a revolving line. The importer keeps
  its debt at a usual level and lets it grow to the limit when it lacks dollars or bolivianos. What does not
  fit is refused; it can be asked again later, up to the largest normal order. Bills fall due after the term, and while one is overdue nothing ships, if so chosen.

The opening pipeline is shown as cargoes at sea, not as fuel in tanks as in S06. Sales are the same.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from bdpl.geo.contracts import ReserveMap
from bdpl.policies.stabilize.contracts import Arm
from bdpl.risk.kernel import E, FIELDS, OFF, PAID, Caps, Frame, _decide, half_up, supported
from bdpl.scenarios.sampler import Paths
from bdpl.storage.contracts import Rule, RuleTerms

DAYS_A_YEAR = 365


@dataclass(frozen=True)
class Dollars:
    """The S08-GEO reserves link, computed as the path unfolds because stock purchases change it."""

    rule: ReserveMap
    opening_musd: float
    outflow_musd: np.ndarray  # (paths, months)
    base_landed: float


@dataclass(frozen=True)
class Stock:
    rule: Rule
    size_days: int
    opening_days: int
    terms: RuleTerms
    tank_l: float | None = None  # None: size plus one cargo cycle
    targets: np.ndarray | None = None  # PLANNER only: (paths, months) in days
    average: np.ndarray | None = None  # CHEAP: recent average price known at each month, (paths, months)


@dataclass(frozen=True)
class Credit:
    limit_usd: float
    usual_usd: float  # debt carried in normal times, and on the first day
    term_days: int
    halt_when_overdue: bool = True


def recent_average(diesel: np.ndarray, before: np.ndarray, months: int) -> np.ndarray:
    """Mean of the ``months`` months before each month. ``before``: observed prices ahead of the first."""
    x = np.hstack([np.tile(before[-months:], (len(diesel), 1)), diesel])
    c = np.cumsum(np.hstack([np.zeros((len(x), 1)), x]), axis=1)
    return (c[:, months:-1] - c[:, :-months - 1]) / months


def target_days(s: Stock, m: int, now: np.ndarray, p: Paths, level: np.ndarray, known: np.ndarray, limited: np.ndarray, warned: np.ndarray) -> np.ndarray:
    """Reserve wanted this month. ``now``: the target in force; ``known``: last month's published liquid reserves."""
    t, full = s.terms, np.full(len(now), float(s.size_days))
    low = np.minimum(full, float(max(t.floor_days, s.opening_days)))
    match s.rule:
        case Rule.STEADY:
            return full
        case Rule.PLANNER:
            return s.targets[:, m]
        case Rule.DOLLARS:
            return np.where(~limited & (known >= t.plentiful_musd), full, now)
        case Rule.WARNING:
            return np.where(warned, full, low)
    ratio = p.diesel[:, m] / s.average[:, m]
    held = np.where(ratio > t.dear_above, low, np.maximum(now, low))
    cheap = np.where(ratio < t.cheap_below, full, held)
    return cheap if s.rule is Rule.CHEAP else np.where(warned, full, cheap)


def simulate(p: Paths, frame: Frame, arm: Arm, horizon: int, stock_rule: Stock, dollars: Dollars | None, *, credit: Credit | None = None,
             trace: bool = False) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    """Every path under one pricing rule and one refill rule, to the end of month ``horizon``."""
    supported(arm)
    spec, terms, s = arm.controller, frame.supply, stock_rule
    n, keep, rows = len(p), 1 - frame.vat, np.arange(len(p))
    local = float(terms.local_cost_bob_per_l)
    net = half_up(p.diesel * p.fx + p.logistics * p.fx + local, 6)
    usd = np.round((net - local) / p.fx, 6)
    shift = np.zeros_like(net)
    if spec.corridor:
        shift = (p.diesel - np.clip(p.diesel, float(spec.corridor.lower_usd_per_l), float(spec.corridor.upper_usd_per_l))) * p.fx

    bands = [b.cap for b in spec.bands] or [x.cap for x in spec.phases] or ([spec.cap] if spec.cap else [])
    caps = Caps(bands) if bands else None
    band = np.full(n, len(spec.bands) - 1 if spec.bands else 0)
    in_band, mode = np.zeros(n, dtype=int), np.full(n, OFF)
    used = np.zeros((n, len(frame.decide)), dtype=bool)

    lag, lead, cycle = arm.fund.settlement_lag_days, terms.lead_time_days, terms.cargo_every_days
    day = frame.litres[0]
    price, pending = np.full(n, frame.initial_price), {}
    cash, receivable, payable, arrears = (np.zeros(n) for _ in range(4))
    claims = np.zeros((lag + 1, n))
    stock, waiting, sea = np.full(n, float(s.opening_days * day)), np.zeros(n), np.zeros((lead + 1, n))
    for t in range(0, lead, cycle):  # cargoes bought before the first day
        sea[t] += frame.litres[t:min(t + cycle, lead)].sum()
    tank = float((s.size_days + cycle) * day) if s.tank_l is None else s.tank_l
    money, carry = np.full(n, float(terms.opening_cash_bob)), np.zeros(n)
    lots = sorted(frame.orders)
    size = np.zeros((n, len(lots) + 1))
    due = np.full((n, len(lots) + 1), np.inf)
    owed, paid_usd, nxt = np.zeros(n), np.zeros(n), np.zeros(n, dtype=int)
    seed = float(sum(x.amount_bob for x in arm.fund.funding))

    # position: litres in tanks, waiting, at sea and ordered. After an order, a reserve of K days means up_to(K).
    up_to = lambda k: (k + lead + cycle - 1) * day
    after = np.full(n, float(up_to(s.opening_days)))
    position_l = stock + sea.sum(axis=0)
    want = np.full(n, float(s.opening_days))
    bought = np.zeros(n)  # USD net, by the stock account
    held_usd_days, extra_paid_max = np.zeros(n), np.zeros(n)
    since = np.zeros(n)

    months = p.diesel.shape[1]
    per_month = np.bincount(frame.month, weights=frame.litres)
    count = np.bincount(frame.month)
    level = np.full(n, np.inf if dollars is None else float(dollars.opening_musd))
    levels = np.empty((n, months))
    limit, known = np.full(n, np.inf), level.copy()
    extra_usd, last_warning, lowest = np.zeros(n), np.full(n, -10**6), level.copy()
    limited_months = np.zeros(n)

    a = {k: np.zeros(n) for k in FIELDS}
    for k in ("first_arrears", "last_arrears", "first_stockout"):
        a[k][:] = -1
    running, position = np.zeros(n), np.zeros(n)
    end = frame.last_day(horizon)
    tr = {k: np.empty((n, end + 1)) for k in ("price", "cash", "arrears", "position", "sold", "stock", "importer_cash", "physical", "limit", "bought")} if trace else {}
    lot_of, epoch = {d: i for i, d in enumerate(lots)}, 0
    waited = np.zeros(n)
    debt_days, most_debt, overdue_days, cut_orders = (np.zeros(n) for _ in range(4))
    if credit:
        owed += credit.usual_usd  # opening debt; it falls due evenly over one term

    def matured(t: int) -> np.ndarray:
        """USD due by the end of day ``t``: the opening debt in equal parts, then each cargo after its term."""
        old = credit.usual_usd * min(max(t + 1, 0) / credit.term_days, 1)
        return old + (billed[:, t - credit.term_days] if t >= credit.term_days else 0)

    billed = np.zeros((n, end + 1)) if credit else None  # running total of USD shipped
    for t in range(end + 1):
        m = frame.month[t]
        if t == 0 or frame.month[t - 1] != m:
            if dollars is not None and m > 0:  # close last month, as geo.shocks.reserve_path, plus the stock account
                k, r = m - 1, dollars.rule
                landed = p.diesel[:, k] + p.logistics[:, k]
                cap = np.fmin(np.where(np.isfinite(limit), limit, np.nan) * count[k], p.quota[:, k] * count[k])
                sold_usd = np.fmin(np.maximum(per_month[k] * landed + extra_usd, 0), cap)
                known = level
                level = np.maximum(level + r.fuel_share * (per_month[k] * dollars.base_landed - sold_usd) / 1e6 - dollars.outflow_musd[:, k], 0)
            extra_usd = np.zeros(n)
            levels[:, m] = level
            own = p.quota[:, m]
            limit = np.where(np.isnan(own), np.inf, own)
            if dollars is not None:
                r = dollars.rule
                part = np.clip((level - r.floor_musd) / (r.comfort_musd - r.floor_musd), 0, 1)
                limit = np.minimum(limit, np.where(level >= r.comfort_musd, np.inf, np.round(r.full_quota_usd * part)))
            limited = np.isfinite(limit)
            limited_months += limited
            np.minimum(lowest, level, out=lowest)
            if s.rule is not Rule.PLAN:
                rise = p.fx[:, m] / p.fx[:, m - 1] - 1 if m else np.zeros(n)
                sign = (known < s.terms.warning_musd) | (rise > s.terms.warning_fx_rise) | limited
                last_warning = np.where(sign, m, last_warning)
                want = target_days(s, m, want, p, level, known, limited, m - last_warning < s.terms.warning_months)
        if t in frame.decide:
            target_month, first, stop = frame.decide[t]
            c, sh = net[:, m], shift[:, m]
            q_before, q = frame.litres[t:first].sum(), frame.litres[first:stop].sum()
            start = position + q_before * (price * keep - c)
            new, band, in_band, mode = _decide(spec, caps, price, c, sh, start, q, keep, band, in_band, mode, used, epoch, float(arm.fund.floor_bob), a)
            pending[first] = new
            epoch += 1
        if t in pending:
            new = pending.pop(t)
            np.maximum(a["max_rise"], new - price, out=a["max_rise"])
            a["changes"] += 1
            price = new
        req, cost, rate = frame.litres[t], net[:, m], p.fx[:, m]

        waiting += sea[t % (lead + 1)]
        sea[t % (lead + 1)] = 0
        take = np.minimum(waiting, np.maximum(tank - stock, 0))
        stock, waiting = stock + take, waiting - take
        sold = np.minimum(req, stock)
        stock = stock - sold
        position_l -= sold
        since += sold
        waited += waiting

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
            i = lot_of[t]
            if s.rule is Rule.PLAN:
                order, extra = np.full(n, frame.orders[t]), np.zeros(n)
            else:
                replace = np.maximum(after - position_l, 0)
                room = s.terms.flexible_share * frame.orders[t]
                order = np.maximum(np.clip(np.rint(up_to(want) - position_l), replace - room, replace + room), 0)
                extra = order - replace
            wanted_position = position_l + order
            if credit:
                room = np.maximum(credit.limit_usd - (owed - paid_usd), 0)
                room = np.where((matured(t - 1) - paid_usd > PAID) & credit.halt_when_overdue, 0, room)
                most = np.minimum(order, (1 + s.terms.flexible_share) * frame.orders[t])
                fits = np.minimum(most, np.floor(room / usd[:, m] + E))
                cut_orders += fits < most
                extra = np.where(order > 0, extra * fits / np.maximum(order, 1), extra)
                order = fits
                sea[(t + lead) % (lead + 1)] += order
            size[:, i] = order
            position_l += order
            after = wanted_position  # a refused order is still wanted next time
            since = np.zeros(n)
            spent = extra * usd[:, m]
            bought += spent
            extra_usd += spent
            money += spent * rate
            owed += order * usd[:, m]
            due[:, i] = owed
        need = owed - paid_usd
        if credit:
            billed[:, t] = owed - credit.usual_usd
            # pay what is due, and bring the debt back to its usual level with room for the next cargo
            usual = np.minimum(credit.usual_usd, np.maximum(credit.limit_usd - cycle * day * usd[:, m], 0))
            need = np.maximum(np.maximum(need - usual, matured(t) - paid_usd), 0)
        by_bob = np.floor(money / rate * 100 + 1e-5) / 100
        buy = np.maximum(np.minimum(np.minimum(need, limit), by_bob), 0)
        money -= buy * rate
        paid_usd += buy
        while credit is None:
            ready = due[rows, nxt] <= paid_usd + PAID
            if not ready.any():
                break
            sea[(t + lead) % (lead + 1)] += np.where(ready, size[rows, nxt], 0)
            nxt += ready

        if credit:
            debt = owed - paid_usd
            debt_days += debt
            np.maximum(most_debt, debt, out=most_debt)
            overdue_days += matured(t) - paid_usd > PAID
        physical = stock + waiting + sea.sum(axis=0)  # paid for
        extra_paid = np.maximum(physical - (up_to(s.opening_days) - since), 0)
        held_usd_days += extra_paid * usd[:, m]
        np.maximum(extra_paid_max, extra_paid, out=extra_paid_max)

        short = need - buy > PAID
        no_usd = short & (limit - buy <= 0)
        a["usd_blocked_days"] += no_usd
        a["bob_short_days"] += short & ~no_usd
        bad = arrears > max(frame.material_bob, 0.005)
        a["arrears_days"] += bad
        np.maximum(a["max_arrears"], np.where(arrears > 0.005, arrears, 0), out=a["max_arrears"])
        dry = sold < req
        a["unserved_l"] += req - sold
        a["requested_l"] += req
        a["stockout_days"] += dry
        a["first_stockout"] = np.where(dry & (a["first_stockout"] < 0), t, a["first_stockout"])
        if trace:
            for k, v in (("price", price), ("cash", cash), ("arrears", arrears), ("position", position), ("sold", sold), ("stock", stock),
                         ("importer_cash", money), ("physical", physical), ("limit", limit), ("bought", bought)):
                tr[k][:, t] = v
    # stock still held beyond the opening reserve, at the last price
    left = position_l - (up_to(s.opening_days) - since)
    if credit:
        a |= {"average_debt_usd": debt_days / (end + 1), "most_debt_usd": most_debt, "overdue_days": overdue_days, "cut_orders": cut_orders}
    a |= {"trade_usd": left * usd[:, frame.month[end]] - bought, "extra_usd_years": held_usd_days / DAYS_A_YEAR, "extra_l_max": extra_paid_max,
          "waiting_l_days": waited, "lowest_reserves_musd": lowest, "limited_months": limited_months, "extra_l_end": left}
    if trace:
        tr["levels"] = levels[:, :horizon + 1]
    return a, tr


__all__ = ["Credit", "Dollars", "Stock", "recent_average", "simulate", "target_days"]
