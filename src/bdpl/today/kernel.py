"""The accepted day-by-day simulator with costs that move every day, today's price rule, and a chosen dollar limit.

A copy of the frozen loop of :mod:`bdpl.planning.kernel`. What changes:

* The cost is known, and settled, day by day: the mean of the last quotations, as the regulator computes it.
* ``today``: the rule in force since November 2026. When the mean moves out of the band around the reference behind the
  current price, the price goes to the full cost the next day. There is no fund: the importer keeps or bears the difference.
* The valve can be checked every few days, because the cost no longer moves only on the first of the month.
* The dollar limit is a :class:`bdpl.today.link.Link`.

Fed with monthly costs, a monthly check of the valve and the recorded limit, it gives the numbers of the accepted simulator.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from bdpl.frontier.contracts import Policy, Setting
from bdpl.frontier.kernel import LARGEST_ORDER, Dollars, Fund, _opened
from bdpl.planning.kernel import Around
from bdpl.risk.kernel import OFF, PAID, Caps, E, Frame, _decide, ceil2, half_up
from bdpl.scenarios.sampler import Paths
from bdpl.today.link import Link
from bdpl.today.paths import Clock, Costs, trailing

ROLLING_DAYS = 30  # what the valve looks ahead when it is checked inside the month


@dataclass(frozen=True)
class TodayRule:
    quotations: int = 7
    band: float = 0.05
    follows_rate: bool = False  # True: the band is measured in bolivianos, so a move of the dollar alone also changes the price


def price_at(pending: dict[int, np.ndarray], price: np.ndarray, t: int) -> np.ndarray:
    return pending.get(t, price)


def simulate(p: Paths, frame: Frame, policy: Policy, fund: Fund, s: Setting, dollars: Dollars, link: Link, around: Around, costs: Costs, clock: Clock, horizon: int, *, today: TodayRule | None = None, valve_every: int | None = None, demand_price: float | None = None, big_rise: float = 1.0, trace: bool = False
             ) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray], dict[str, np.ndarray]]:
    """(per path, per path and month, per path and day when ``trace``). ``valve_every``: days between checks of the valve; None: on the first of the month."""
    spec, terms = policy.controller, frame.supply
    if spec.reserve is not None:
        spec = spec.model_copy(update={"reserve": spec.reserve.model_copy(update={"target_bob": fund.target_bob})})
    n, keep = len(p), 1 - frame.vat
    local, lag = float(terms.local_cost_bob_per_l), fund.settlement_lag_days
    if spec.corridor or policy.average_months not in (1, 6):
        raise ValueError(f"{policy.policy_id}: only the current cost and the six-month average are implemented")
    known, usd = costs.known, costs.landed
    reference = costs.reference if today is None or not today.follows_rate else costs.reference * trailing(costs.fx, clock.quote, today.quotations)
    in_force = reference[:, 0].copy()  # the reference behind the price of the day
    bands = [b.cap for b in spec.bands] or [x.cap for x in spec.phases] or ([spec.cap] if spec.cap else [])
    caps = Caps(bands) if bands else None
    band = np.full(n, len(spec.bands) - 1 if spec.bands else 0)
    in_band, mode = np.zeros(n, dtype=int), np.full(n, OFF)
    used = np.zeros((n, len(frame.decide)), dtype=bool)

    lead, cycle, p0 = terms.lead_time_days, terms.cargo_every_days, frame.initial_price
    usual_price = p0 if demand_price is None else demand_price
    usual_leak = around.leak(np.full(n, p0), p.fx[:, 0], 0)  # part of the need already, whatever it is today

    def demand(price: np.ndarray, m: int) -> tuple[np.ndarray, np.ndarray]:
        leak = s.need_l_per_day * np.maximum(around.leak(price, p.fx[:, m], m) - usual_leak, 0)
        return np.maximum(s.need_l_per_day * around.need[:, m] * (price / usual_price) ** -s.elasticity, s.home_l_per_day) + leak, leak

    price, pending = np.full(n, p0), {}
    total, leak = demand(price, 0)
    base_day = s.need_l_per_day - s.home_l_per_day  # imports at the starting price
    ask = total - s.home_l_per_day

    cash = np.full(n, fund.contribution_bob)
    receivable, payable, arrears = (np.zeros(n) for _ in range(3))
    claims = np.zeros((lag + 1, n))
    slots = lead + int(around.delay_days.max()) + 1  # a late cargo needs more days at sea
    stock, waiting, sea = np.full(n, s.stock_days * base_day), np.zeros(n), np.zeros((slots, n))
    for t in range(0, lead, cycle):  # bought before the first day
        sea[t] += base_day * cycle
    position_l = stock + sea.sum(axis=0)
    tank = (s.stock_days + cycle) * base_day
    money = np.full(n, float(terms.opening_cash_bob))
    limit_usd, usual_usd, term = s.credit_limit_usd, s.credit_limit_usd * s.credit_used, s.credit_term_days
    end = frame.last_day(horizon)
    billed = np.zeros((n, end + 1))  # running total of USD shipped
    paid_usd = np.zeros(n)
    matured = lambda t: usual_usd * min(max(t + 1, 0) / term, 1) + (billed[:, t - term] if t >= term else 0)

    count = np.bincount(frame.month)
    level = np.full(n, float(dollars.opening_musd))
    limit, spent, lowest = np.full(n, np.inf), np.zeros(n), level.copy()
    zero = lambda *k: {x: np.zeros(n) for x in k}
    a = zero("broken_days", "max_arrears", "unserved_l", "requested_l", "imported_l", "dry_days", "largest_rise", "largest_fall", "abs_change", "changes", "big_rises", "paid_bob",
             "below_cost_max", "below_cost_days", "infeasible", "emergencies", "valve", "midmonth", "usd_blocked_days", "bob_short_days", "overdue_days", "refused_l", "limited_days", "peak_price",
             "usd_bought", "leaked_l", "worst_gap")
    for k in ("first_break", "first_dry"):
        a[k] = np.full(n, -1.0)
    by_month = {k: np.empty((n, frame.month[end] + 1)) for k in ("price", "cost", "position", "average")}
    position = cash.copy()
    a["lowest_position"] = position.copy()
    tr = {k: np.empty((n, end + 1)) for k in ("price", "cash", "arrears", "position", "ask", "sold", "stock", "sea", "debt", "limit", "claim", "bought", "order", "paid_out", "collected")} if trace else {}
    epoch, month_before, gap = 0, price, np.zeros(n)
    for t in range(end + 1):
        m = frame.month[t]
        if t == 0 or frame.month[t - 1] != m:
            a["big_rises"] += price - month_before > big_rise + 0.005
            month_before, first_day, in_month = price, t, np.zeros(n)
            if m:
                k, r = m - 1, dollars.rule
                level = np.maximum(level + r.fuel_share * (base_day * count[k] * dollars.base_landed - spent) / 1e6 - dollars.outflow_musd[:, k], 0)
                np.minimum(lowest, level, out=lowest)
            spent = np.zeros(n)
            own = p.quota[:, m]
            limit = np.minimum(np.where(np.isnan(own), np.inf, own), link.limit(level))
            total, leak = demand(price, m)
            ask = total - s.home_l_per_day
        new_month = t > 0 and frame.month[t - 1] != m
        v = policy.valve if today is None else None
        if v and v.notice_days and t and t + v.notice_days <= end and (new_month or (valve_every and t % valve_every == 0)):
            now = price  # the price that will be in force once the notice is over
            for day in sorted(d for d in pending if d <= t + v.notice_days):
                now = pending[day]
            c, q0 = known[:, t], v.notice_days * ask
            q = ((count[m] if new_month else ROLLING_DAYS) - v.notice_days) * np.maximum(ask, 1.0)
            needed = ceil2((v.floor_bob - position - q0 * (price_at(pending, price, t) * keep - c) + q * c) / (q * keep))
            opened = np.maximum(now, _opened(v, now, needed, c / keep))
            a["midmonth"] += opened > now + E
            pending[t + v.notice_days] = opened
        if today is not None and t and clock.quote[t - 1]:  # yesterday's quotation moved the mean out of the band: new price today
            x = reference[:, t - 1]
            hit = np.abs(x / in_force - 1) >= today.band - 1e-12
            in_force = np.where(hit, x, in_force)
            pending[t] = np.where(hit, half_up(known[:, t - 1] / keep, 2), price)
        if today is None and t in frame.decide:
            _, first, stop = frame.decide[t]
            c = known[:, t]
            start = position + (first - t) * ask * (price * keep - c)
            q = (stop - first) * np.maximum(ask, 1.0)
            new, band, in_band, mode = _decide(spec, caps, price, c, c - (costs.monthly[:, t] if policy.average_months > 1 else c), start, q, keep, band, in_band, mode, used, epoch, 0.0, a)
            if policy.valve:
                needed = ceil2((v.floor_bob - start + q * c) / (q * keep))
                opened = _opened(v, price, needed, c / keep)
                a["valve"] += opened > new + E
                new = np.maximum(new, opened)
            pending[first] = new
            epoch += 1
        if t in pending:
            new = pending.pop(t)
            move = new - price
            np.maximum(a["largest_fall"], -move, out=a["largest_fall"])
            np.maximum(a["largest_rise"], new - month_before, out=a["largest_rise"])  # since the last day of the month before
            a["abs_change"] += np.abs(move)
            a["changes"] += move != 0
            price = new
            total, leak = demand(price, m)
            ask = total - s.home_l_per_day
        cost, rate = known[:, t], costs.fx[:, t]

        waiting += sea[t % slots]
        sea[t % slots] = 0
        take = np.minimum(waiting, np.maximum(tank - stock, 0))
        stock, waiting = stock + take, waiting - take
        sold = np.minimum(ask, stock)
        stock, position_l = stock - sold, position_l - sold

        # fund: a claim per imported litre, settled after the lag
        margin = price * keep - cost
        gap = gap + sold * margin
        np.minimum(a["worst_gap"], gap, out=a["worst_gap"])
        claim = sold * margin if today is None else np.zeros(n)  # today's rule has no fund: the importer keeps the difference
        claims[t % (lag + 1)] = claim
        receivable += np.maximum(claim, 0)
        payable += np.maximum(-claim, 0)
        mature = claims[(t - lag) % (lag + 1)] if t >= lag else np.zeros(n)
        got = np.maximum(mature, 0)
        cash, receivable = cash + got, receivable - got
        arrears = arrears + np.maximum(-mature, 0)
        out_paid = np.minimum(np.maximum(cash, 0), arrears)
        cash, arrears, payable = cash - out_paid, arrears - out_paid, payable - out_paid

        # importer: receives the pump price net of VAT and local costs, and the fund's money
        money = money + sold * (price * keep - local) + out_paid - got
        owed = usual_usd + (billed[:, t - 1] if t else 0)
        order = np.zeros(n)
        if t % cycle == 0 and t + lead <= end:
            want_l = np.maximum((lead + cycle + s.stock_days - 1) * ask - position_l, 0)
            room = np.maximum(limit_usd - (owed - paid_usd), 0)
            late = matured(t - 1) - paid_usd > PAID
            a["refused_l"] += np.where(late & s.halt_when_overdue, want_l, 0)
            room = np.where(late & s.halt_when_overdue, 0, room)
            most = np.minimum(want_l, LARGEST_ORDER * cycle * ask)
            order = np.minimum(most, np.floor(room / usd[:, t] + E))
            a["refused_l"] += np.where(late & s.halt_when_overdue, 0, most - order)
            order = order * (1 - around.lost[:, m])  # a lost cargo is neither shipped nor billed
            sea[(t + lead + around.delay_days[:, m]) % slots, np.arange(n)] += order
            position_l = position_l + order
        owed = owed + order * usd[:, t]
        billed[:, t] = owed - usual_usd
        usual = np.minimum(usual_usd, np.maximum(limit_usd - cycle * ask * usd[:, t], 0))
        need = np.maximum(np.maximum(owed - paid_usd - usual, matured(t) - paid_usd), 0)
        afford = np.maximum(money, 0) / rate
        buy = np.minimum(np.minimum(need, limit), afford)
        money = money - buy * rate
        paid_usd = paid_usd + buy
        spent = spent + buy
        a["usd_bought"] += buy
        position = cash + receivable - payable

        short = need - buy > PAID
        no_usd = short & (limit - buy <= PAID)
        a["usd_blocked_days"] += no_usd
        a["bob_short_days"] += short & ~no_usd
        a["limited_days"] += np.isfinite(limit)
        late = matured(t) - paid_usd > PAID
        a["overdue_days"] += late
        broken = arrears > frame.material_bob
        fresh = broken & (a["first_break"] < 0)
        a["broken_days"] += broken
        a["first_break"] = np.where(fresh, t, a["first_break"])
        np.maximum(a["max_arrears"], np.where(arrears > 0.005, arrears, 0), out=a["max_arrears"])
        np.minimum(a["lowest_position"], position, out=a["lowest_position"])
        lost = ask - sold
        dry = lost > 1e-6 * np.maximum(ask, 1)
        a["unserved_l"] += lost
        a["leaked_l"] += leak * (1 - lost / total)
        a["requested_l"] += total
        a["imported_l"] += sold
        a["dry_days"] += dry
        a["first_dry"] = np.where(dry & (a["first_dry"] < 0), t, a["first_dry"])
        below = -margin / keep
        np.maximum(a["below_cost_max"], below, out=a["below_cost_max"])
        a["below_cost_days"] += below > 0.005
        a["paid_bob"] += (total - lost) * price
        np.maximum(a["peak_price"], price, out=a["peak_price"])
        in_month = in_month + price
        for k, x in (("price", price), ("cost", cost / keep), ("position", position), ("average", in_month / (t - first_day + 1))):
            by_month[k][:, m] = x
        if trace:
            row = {"price": price, "cash": cash, "arrears": arrears, "position": position, "ask": ask, "sold": sold, "stock": stock + waiting,
                   "sea": sea.sum(axis=0), "debt": owed - paid_usd, "limit": limit, "claim": claim, "bought": buy, "order": order,
                   "paid_out": out_paid, "collected": got}
            for k, x in row.items():
                tr[k][:, t] = x
    a["big_rises"] += price - month_before > big_rise + 0.005
    a |= {"end_arrears": np.where(arrears > 0.005, arrears, 0), "end_position": position, "end_position_usd": position / p.fx[:, frame.month[end]], "end_price": price,
          "end_debt_usd": owed - paid_usd, "lowest_reserves_musd": lowest, "end_gap": margin / keep, "end_cost": cost / keep, "end_gap_bob": gap, "end_money": money}
    return a, by_month, tr


__all__ = ["TodayRule", "simulate"]
