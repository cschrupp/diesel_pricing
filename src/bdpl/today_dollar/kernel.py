"""The day-by-day simulator with costs that move every day and a fund that may be held in dollars.

It joins two earlier copies of the accepted loop, which both stay frozen: the daily costs, the weekly check of the valve and
the four readings of the dollar limit of :mod:`bdpl.today.kernel`, and the fund in dollars of :mod:`bdpl.dollar.kernel`.

* A fund in bolivianos gives the numbers of the first one.
* Monthly costs, a monthly check of the valve and the recorded limit give the numbers of the second one.

Today's rule has no fund, so it is run with the first one.
"""

from __future__ import annotations

import numpy as np

from bdpl.dollar.contracts import Holding
from bdpl.dollar.kernel import Reserve
from bdpl.frontier.contracts import Policy, Setting
from bdpl.frontier.kernel import LARGEST_ORDER, Dollars, Fund, _opened
from bdpl.planning.kernel import Around
from bdpl.risk.kernel import OFF, PAID, Caps, E, Frame, ceil2, half_up
from bdpl.scenarios.sampler import Paths
from bdpl.today.kernel import ROLLING_DAYS
from bdpl.today.link import Link
from bdpl.today.paths import Clock, Costs


def simulate(p: Paths, frame: Frame, policy: Policy, fund: Fund, s: Setting, dollars: Dollars, link: Link, around: Around, holding: Holding, costs: Costs, clock: Clock, horizon: int, *,
             valve_every: int | None = None, demand_price: float | None = None, big_rise: float = 1.0, trace: bool = False
             ) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray], dict[str, np.ndarray]]:
    """(per path, per path and month, per path and day when ``trace``). ``valve_every``: days between checks of the valve; None: on the first of the month."""
    spec, terms = policy.controller, frame.supply
    if spec.corridor or spec.bands or spec.phases or spec.emergency:
        raise ValueError(f"{policy.policy_id}: only pass-through, averages and one fixed cap are supported here")
    n, keep = len(p), 1 - frame.vat
    local, lag = float(terms.local_cost_bob_per_l), fund.settlement_lag_days
    if policy.average_months not in (1, 6):
        raise ValueError(f"{policy.policy_id}: only the current cost and the six-month average are implemented")
    known, usd = costs.known, costs.landed
    caps = Caps([spec.cap]) if spec.cap else None
    one_band = np.zeros(n, dtype=int)
    reserve, mode = Reserve(spec.reserve), np.full(n, OFF)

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

    first_rate, share = p.fx[:, 0], holding.usd_share
    fund_usd = np.floor(fund.contribution_bob * share / first_rate * 100) / 100
    cash = fund.contribution_bob - fund_usd * first_rate  # bolivianos: held on purpose, or waiting for the central bank
    refill_limit = np.inf if holding.refill_musd_month is None else holding.refill_musd_month * 1e6
    may_lend = holding.keeps_musd * 1e6 if holding.lends_dollars else np.inf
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
    level = np.maximum(dollars.opening_musd + holding.reserves_change * fund.contribution_bob / first_rate / 1e6, 0)
    limit, spent, lowest = np.full(n, np.inf), np.zeros(n), level.copy()
    zero = lambda *k: {x: np.zeros(n) for x in k}
    a = zero("broken_days", "max_arrears", "unserved_l", "requested_l", "imported_l", "dry_days", "largest_rise", "largest_fall", "abs_change", "changes", "big_rises", "paid_bob",
             "below_cost_max", "below_cost_days", "infeasible", "emergencies", "valve", "midmonth", "usd_blocked_days", "bob_short_days", "overdue_days", "refused_l", "limited_days", "peak_price",
             "usd_bought", "leaked_l", "refilled_usd", "refill_month_max", "lent_usd", "paid_in_usd", "waiting_max_usd", "waiting_loss_usd", "refill_stopped_days", "filled_days", "empty_days", "worst_gap")
    for k in ("first_break", "first_dry"):
        a[k] = np.full(n, -1.0)
    by_month = {k: np.empty((n, frame.month[end] + 1)) for k in ("price", "cost", "position", "average", "fund_usd", "waiting", "reserves")}
    position = cash + fund_usd * first_rate
    a["lowest_position"] = position.copy()
    tr = {k: np.empty((n, end + 1)) for k in ("price", "cash", "fund_usd", "refill", "lent", "level", "arrears", "position", "ask", "sold", "stock", "sea", "debt", "limit", "claim", "bought", "order", "paid_out", "collected")} if trace else {}
    month_before, gap = price, np.zeros(n)
    for t in range(end + 1):
        m = frame.month[t]
        if t == 0 or frame.month[t - 1] != m:
            a["big_rises"] += price - month_before > big_rise + 0.005
            month_before, first_day, in_month, refilled = price, t, np.zeros(n), np.zeros(n)
            aim_scale = 1 - share + share * p.fx[:, m] / first_rate  # the target and the floor keep their value in dollars
            if m:
                position = position + fund_usd * (p.fx[:, m] - p.fx[:, m - 1])
                a["waiting_loss_usd"] += share * np.maximum(cash, 0) * (1 / p.fx[:, m - 1] - 1 / p.fx[:, m])
                k, r = m - 1, dollars.rule
                level = np.maximum(level + r.fuel_share * (base_day * count[k] * dollars.base_landed - spent) / 1e6 - dollars.outflow_musd[:, k], 0)
                np.minimum(lowest, level, out=lowest)
            spent = np.zeros(n)
            own = p.quota[:, m]
            limit = np.minimum(np.where(np.isnan(own), np.inf, own), link.limit(level))
            total, leak = demand(price, m)
            ask = total - s.home_l_per_day
        new_month = t > 0 and frame.month[t - 1] != m
        v = policy.valve
        if v and v.notice_days and t and t + v.notice_days <= end and (new_month or (valve_every and t % valve_every == 0)):
            now = price  # the price that will be in force once the notice is over
            for day in sorted(d for d in pending if d <= t + v.notice_days):
                now = pending[day]
            c, q0 = known[:, t], v.notice_days * ask
            q = ((count[m] if new_month else ROLLING_DAYS) - v.notice_days) * np.maximum(ask, 1.0)
            needed = ceil2((v.floor_bob * aim_scale - position - q0 * (pending.get(t, price) * keep - c) + q * c) / (q * keep))
            opened = np.maximum(now, _opened(v, now, needed, c / keep))
            a["midmonth"] += opened > now + E
            pending[t + v.notice_days] = opened
        if t in frame.decide:
            _, first, stop = frame.decide[t]
            c = known[:, t]
            start = position + (first - t) * ask * (price * keep - c)
            q = (stop - first) * np.maximum(ask, 1.0)
            charge, mode = reserve.charge(start, fund.target_bob * aim_scale, q, keep, mode)
            base = costs.monthly[:, t] if policy.average_months > 1 else c
            new = np.maximum(half_up(base / keep + charge, 2), 0.01)
            if caps is not None:
                lo, hi = caps.limits(price, one_band)
                new = np.minimum(np.maximum(new, lo), hi)
            if policy.valve:
                needed = ceil2((v.floor_bob * aim_scale - start + q * c) / (q * keep))
                opened = _opened(v, price, needed, c / keep)
                a["valve"] += opened > new + E
                new = np.maximum(new, opened)
            pending[first] = new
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
        claim = sold * margin
        claims[t % (lag + 1)] = claim
        receivable += np.maximum(claim, 0)
        payable += np.maximum(-claim, 0)
        mature = claims[(t - lag) % (lag + 1)] if t >= lag else np.zeros(n)
        got = np.maximum(mature, 0)
        cash, receivable = cash + got, receivable - got
        arrears = arrears + np.maximum(-mature, 0)
        in_usd = np.minimum(fund_usd, arrears / rate)  # dollars first, straight to the supplier
        in_bob = np.minimum(np.maximum(cash, 0), np.maximum(arrears - in_usd * rate, 0))
        cash, fund_usd, out_paid = cash - in_bob, fund_usd - in_usd, in_bob + in_usd * rate
        arrears, payable = arrears - out_paid, payable - out_paid
        paid_usd = paid_usd + in_usd
        a["paid_in_usd"] += in_usd
        refill = np.zeros(n)
        if share:  # the central bank changes what waits
            free = np.isinf(limit)
            want = np.clip(share * np.maximum(cash + fund_usd * rate, 0) / rate - fund_usd, 0, np.maximum(cash, 0) / rate)
            open_ = (free | holding.refill_in_shortage) & (arrears <= 0.005)
            refill = np.where(open_, np.minimum(np.minimum(want, refill_limit - refilled), np.maximum(level * 1e6 - spent, 0)), 0)
            fund_usd, cash, refilled, spent = fund_usd + refill, cash - refill * rate, refilled + refill, spent + refill
            a["refilled_usd"] += refill
            a["refill_stopped_days"] += (want > 1e6) & ~(free | holding.refill_in_shortage)
            np.maximum(a["refill_month_max"], refilled, out=a["refill_month_max"])

        # importer: receives the pump price net of VAT and local costs, and the fund's money
        money = money + sold * (price * keep - local) + in_bob - got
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
        lent = np.minimum(np.minimum(need, afford) - buy, np.maximum(fund_usd - may_lend, 0)) if share else np.zeros(n)
        money = money - (buy + lent) * rate
        cash, fund_usd = cash + lent * rate, fund_usd - lent
        paid_usd = paid_usd + buy + lent
        a["lent_usd"] += lent
        spent = spent + buy
        a["usd_bought"] += buy
        position = cash + fund_usd * rate + receivable - payable
        if share:
            whole = share * np.maximum(cash + fund_usd * rate, 0) / rate
            a["filled_days"] += fund_usd >= 0.9 * whole
            a["empty_days"] += fund_usd < 1e6
            np.maximum(a["waiting_max_usd"], whole - fund_usd, out=a["waiting_max_usd"])

        short = need - buy - lent > PAID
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
        for k, x in (("price", price), ("cost", cost / keep), ("position", position / aim_scale), ("average", in_month / (t - first_day + 1)), ("fund_usd", fund_usd),
                     ("waiting", cash), ("reserves", level)):
            by_month[k][:, m] = x
        if trace:
            row = {"price": price, "cash": cash, "fund_usd": fund_usd, "refill": refill, "lent": lent, "level": level, "arrears": arrears, "position": position, "ask": ask, "sold": sold, "stock": stock + waiting,
                   "sea": sea.sum(axis=0), "debt": owed - paid_usd, "limit": limit, "claim": claim, "bought": buy + lent + in_usd, "order": order,
                   "paid_out": out_paid, "collected": got}
            for k, x in row.items():
                tr[k][:, t] = x
    a["big_rises"] += price - month_before > big_rise + 0.005
    a |= {"end_arrears": np.where(arrears > 0.005, arrears, 0), "end_position": position, "end_position_usd": position / p.fx[:, frame.month[end]], "end_price": price,
          "end_debt_usd": owed - paid_usd, "lowest_reserves_musd": lowest, "end_gap": margin / keep, "end_cost": cost / keep, "end_gap_bob": gap}
    return a, by_month, tr


__all__ = ["simulate"]
