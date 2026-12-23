"""One fund, one starting contribution: prices, demand, fund, importer, supplier credit and dollars, day by day.

Pricing decisions are the accepted S06 rules (:func:`bdpl.risk.kernel._decide`). What S11 adds:

* **Demand reacts to price.** ``need x (price / starting price)^-elasticity``. Orders follow it.
* **Home output** is sold first and stays outside the fund. The fund settles imported litres only.
* **A valve** (optional): when the month would end below the floor of the fund, the price may pass the cap, up to
  the known cost plus a published surcharge. With ``notice_days`` it can also open between monthly dates.
* **Supplier credit with a limit**, as in the storage study: cargoes ship against the line; what does not fit is
  refused; while a bill is overdue nothing ships.
* **Part of the fund in dollars** (optional). It pays claims when bolivianos run out, and sells dollars to the
  importer when the day's quota is used up. It is topped up only in months without a dollar limit.
* **Dollar reserves** follow what this rule really bought, so a rule that saves imports saves dollars.

The fund gets the contribution on the first day and nothing after it. An unpaid claim stays unpaid until the fund
has money: there is no loan and no rescue.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from bdpl.frontier.contracts import Policy, Setting, Valve
from bdpl.geo.contracts import ReserveMap
from bdpl.risk.kernel import E, OFF, PAID, Caps, Frame, _decide, ceil2, half_up
from bdpl.scenarios.sampler import Paths

LARGEST_ORDER = 1.5  # times a normal cargo, when catching up


@dataclass(frozen=True)
class Dollars:
    rule: ReserveMap
    opening_musd: float
    outflow_musd: np.ndarray  # (paths, months)
    base_landed: float


@dataclass(frozen=True)
class Fund:
    contribution_bob: float
    target_bob: float
    settlement_lag_days: int = 7
    bottomless: bool = False  # counterfactual: every claim is paid on time by an outsider, prices unchanged


def shifted_cost(net: np.ndarray, months: int) -> np.ndarray:
    """What to take off this month's cost to get the mean of the last ``months`` known ones."""
    if months == 1:
        return np.zeros_like(net)
    x = np.hstack([np.repeat(net[:, :1], months - 1, axis=1), net])  # before the start: the starting cost
    c = np.cumsum(np.hstack([np.zeros((len(x), 1)), x]), axis=1)
    return net - (c[:, months:] - c[:, :-months]) / months


def _opened(v: Valve, price: np.ndarray, needed: np.ndarray, known_cost: np.ndarray) -> np.ndarray:
    top = ceil2(known_cost + v.surcharge_max)
    return np.minimum(needed, top if v.step_max is None else np.minimum(top, price + v.step_max))


def simulate(p: Paths, frame: Frame, policy: Policy, fund: Fund, s: Setting, dollars: Dollars, horizon: int, *, big_rise: float = 1.0, trace: bool = False
             ) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    spec, terms = policy.controller, frame.supply
    if spec.reserve is not None:
        spec = spec.model_copy(update={"reserve": spec.reserve.model_copy(update={"target_bob": fund.target_bob})})
    n, keep = len(p), 1 - frame.vat
    local, lag = float(terms.local_cost_bob_per_l), fund.settlement_lag_days
    net = half_up(p.diesel * p.fx + p.logistics * p.fx + local, 6)
    usd = np.round((net - local) / p.fx, 6)
    shift = shifted_cost(net, policy.average_months)
    if spec.corridor:
        shift = (p.diesel - np.clip(p.diesel, float(spec.corridor.lower_usd_per_l), float(spec.corridor.upper_usd_per_l))) * p.fx * policy.coverage
    bands = [b.cap for b in spec.bands] or [x.cap for x in spec.phases] or ([spec.cap] if spec.cap else [])
    caps = Caps(bands) if bands else None
    band = np.full(n, len(spec.bands) - 1 if spec.bands else 0)
    in_band, mode = np.zeros(n, dtype=int), np.full(n, OFF)
    used = np.zeros((n, len(frame.decide)), dtype=bool)

    lead, cycle, p0 = terms.lead_time_days, terms.cargo_every_days, frame.initial_price
    demand = lambda price: np.maximum(s.need_l_per_day * (price / p0) ** -s.elasticity, s.home_l_per_day)
    price, pending = np.full(n, p0), {}
    total = demand(price)
    base_day = s.need_l_per_day - s.home_l_per_day  # imports at the starting price
    ask = total - s.home_l_per_day

    first_rate = p.fx[:, 0]
    fund_usd = np.floor(fund.contribution_bob * s.fund_usd_share / first_rate * 100) / 100
    cash = fund.contribution_bob - fund_usd * first_rate
    receivable, payable, arrears = (np.zeros(n) for _ in range(3))
    claims = np.zeros((lag + 1, n))
    stock, waiting, sea = np.full(n, s.stock_days * base_day), np.zeros(n), np.zeros((lead + 1, n))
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
    level = dollars.opening_musd - fund_usd / 1e6  # the fund's own dollars come out of the same reserves
    limit, spent, lowest = np.full(n, np.inf), np.zeros(n), level.copy()
    zero = lambda *k: {x: np.zeros(n) for x in k}
    a = zero("broken_days", "max_arrears", "unserved_l", "requested_l", "imported_l", "dry_days", "largest_rise", "largest_fall", "abs_change", "changes", "big_rises", "paid_bob",
             "below_cost_max", "below_cost_days", "infeasible", "emergencies", "valve", "midmonth", "usd_blocked_days", "bob_short_days", "overdue_days", "refused_l", "limited_days", "peak_price",
             "unserved_after_break_l", "usd_bought")
    for k in ("first_break", "last_break", "first_overdue", "first_dry", "first_dry_after_break", "first_low"):
        a[k] = np.full(n, -1.0)
    a["break_price"], a["break_gap"] = np.full(n, np.nan), np.full(n, np.nan)
    position = cash + fund_usd * first_rate
    a["lowest_position"] = position.copy()
    tr = {k: np.empty((n, end + 1)) for k in ("price", "cash", "fund_usd", "arrears", "position", "ask", "sold", "stock", "sea", "money", "debt", "limit", "claim",
                                              "bought", "order", "paid_out", "collected")} if trace else {}
    epoch, month_before = 0, price
    for t in range(end + 1):
        m = frame.month[t]
        if t == 0 or frame.month[t - 1] != m:
            a["big_rises"] += price - month_before > big_rise + 0.005
            month_before = price
            if m:
                k, r = m - 1, dollars.rule
                level = np.maximum(level + r.fuel_share * (base_day * count[k] * dollars.base_landed - spent) / 1e6 - dollars.outflow_musd[:, k], 0)
                np.minimum(lowest, level, out=lowest)
            spent = np.zeros(n)
            own, r = p.quota[:, m], dollars.rule
            part = np.clip((level - r.floor_musd) / (r.comfort_musd - r.floor_musd), 0, 1)
            limit = np.minimum(np.where(np.isnan(own), np.inf, own), np.where(level >= r.comfort_musd, np.inf, np.round(r.full_quota_usd * part)))
            if s.fund_usd_share and m:  # top up the dollars while they are freely sold
                rate = p.fx[:, m]
                want = s.fund_usd_share * np.maximum(cash + fund_usd * rate, 0) / rate
                add = np.where(np.isinf(limit) & (arrears <= 0), np.clip(want - fund_usd, 0, np.maximum(cash, 0) / rate), 0)
                fund_usd, cash, spent = fund_usd + add, cash - add * rate, spent + add
            v = policy.valve
            if v and v.notice_days and m:  # the cost of the new month is out: is the fund still safe at this month's price?
                now = pending.get(t, price)
                c, q0, q = net[:, m], v.notice_days * ask, (count[m] - v.notice_days) * np.maximum(ask, 1.0)
                needed = ceil2((v.floor_bob - position - q0 * (now * keep - c) + q * c) / (q * keep))
                opened = np.maximum(now, _opened(v, now, needed, c / keep))
                a["midmonth"] += opened > now + E
                pending[t + v.notice_days] = opened
        if t in frame.decide:
            _, first, stop = frame.decide[t]
            c = net[:, m]
            start = position + (first - t) * ask * (price * keep - c)
            q = (stop - first) * np.maximum(ask, 1.0)
            new, band, in_band, mode = _decide(spec, caps, price, c, shift[:, m], start, q, keep, band, in_band, mode, used, epoch, 0.0, a)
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
            total = demand(price)
            ask = total - s.home_l_per_day
        cost, rate = net[:, m], p.fx[:, m]

        waiting += sea[t % (lead + 1)]
        sea[t % (lead + 1)] = 0
        take = np.minimum(waiting, np.maximum(tank - stock, 0))
        stock, waiting = stock + take, waiting - take
        sold = np.minimum(ask, stock)
        stock, position_l = stock - sold, position_l - sold

        # fund: a claim per imported litre, settled after the lag; bolivianos first, then dollars
        margin = price * keep - cost
        claim = sold * margin
        claims[t % (lag + 1)] = claim
        receivable += np.maximum(claim, 0)
        payable += np.maximum(-claim, 0)
        mature = claims[(t - lag) % (lag + 1)] if t >= lag else np.zeros(n)
        got = np.maximum(mature, 0)
        cash, receivable = cash + got, receivable - got
        arrears = arrears + np.maximum(-mature, 0)
        in_bob = arrears if fund.bottomless else np.minimum(np.maximum(cash, 0), arrears)
        in_usd = np.minimum(fund_usd, (arrears - in_bob) / rate)
        cash, fund_usd = cash - in_bob, fund_usd - in_usd
        out_paid = in_bob + in_usd * rate
        arrears, payable = arrears - out_paid, payable - out_paid

        # importer: receives the pump price net of VAT and local costs, and the fund's money
        money = money + sold * (price * keep - local) + in_bob - got
        paid_usd = paid_usd + in_usd
        owed = usual_usd + (billed[:, t - 1] if t else 0)
        order = np.zeros(n)
        if t % cycle == 0 and t + lead <= end:
            want_l = np.maximum((lead + cycle + s.stock_days - 1) * ask - position_l, 0)
            room = np.maximum(limit_usd - (owed - paid_usd), 0)
            late = matured(t - 1) - paid_usd > PAID
            a["refused_l"] += np.where(late & s.halt_when_overdue, want_l, 0)
            room = np.where(late & s.halt_when_overdue, 0, room)
            most = np.minimum(want_l, LARGEST_ORDER * cycle * ask)
            order = np.minimum(most, np.floor(room / usd[:, m] + E))
            a["refused_l"] += np.where(late & s.halt_when_overdue, 0, most - order)
            sea[(t + lead) % (lead + 1)] += order
            position_l = position_l + order
        owed = owed + order * usd[:, m]
        billed[:, t] = owed - usual_usd
        usual = np.minimum(usual_usd, np.maximum(limit_usd - cycle * ask * usd[:, m], 0))
        need = np.maximum(np.maximum(owed - paid_usd - usual, matured(t) - paid_usd), 0)
        afford = np.maximum(money, 0) / rate
        buy = np.minimum(np.minimum(need, limit), afford)
        swap = np.minimum(np.minimum(need, afford) - buy, fund_usd)  # the fund sells dollars at the market rate
        money = money - (buy + swap) * rate
        cash, fund_usd = cash + swap * rate, fund_usd - swap
        paid_usd = paid_usd + buy + swap
        spent = spent + buy
        a["usd_bought"] += buy
        position = cash + fund_usd * rate + receivable - payable

        short = need - buy - swap > PAID
        no_usd = short & (limit - buy <= PAID)
        a["usd_blocked_days"] += no_usd
        a["bob_short_days"] += short & ~no_usd
        a["limited_days"] += np.isfinite(limit)
        late = matured(t) - paid_usd > PAID
        a["overdue_days"] += late
        a["first_overdue"] = np.where(late & (a["first_overdue"] < 0), t, a["first_overdue"])
        broken = arrears > frame.material_bob
        fresh = broken & (a["first_break"] < 0)
        a["broken_days"] += broken
        a["first_break"] = np.where(fresh, t, a["first_break"])
        a["break_price"] = np.where(fresh, price, a["break_price"])
        a["break_gap"] = np.where(fresh, cost / keep - price, a["break_gap"])
        a["first_low"] = np.where((position < fund.target_bob / 2) & (a["first_low"] < 0), t, a["first_low"])
        a["last_break"] = np.where(broken, t, a["last_break"])
        np.maximum(a["max_arrears"], np.where(arrears > 0.005, arrears, 0), out=a["max_arrears"])
        np.minimum(a["lowest_position"], position, out=a["lowest_position"])
        lost = ask - sold
        dry = lost > 1e-6 * np.maximum(ask, 1)
        since = a["first_break"] >= 0
        a["unserved_l"] += lost
        a["unserved_after_break_l"] += np.where(since, lost, 0)
        a["requested_l"] += total
        a["imported_l"] += sold
        a["dry_days"] += dry
        a["first_dry"] = np.where(dry & (a["first_dry"] < 0), t, a["first_dry"])
        a["first_dry_after_break"] = np.where(dry & since & (a["first_dry_after_break"] < 0), t, a["first_dry_after_break"])
        below = -margin / keep
        np.maximum(a["below_cost_max"], below, out=a["below_cost_max"])
        a["below_cost_days"] += below > 0.005
        a["paid_bob"] += (total - lost) * price
        np.maximum(a["peak_price"], price, out=a["peak_price"])
        if trace:
            row = {"price": price, "cash": cash, "fund_usd": fund_usd, "arrears": arrears, "position": position, "ask": ask, "sold": sold, "stock": stock + waiting,
                   "sea": sea.sum(axis=0), "money": money, "debt": owed - paid_usd, "limit": limit, "claim": claim, "bought": buy + swap, "order": order,
                   "paid_out": out_paid, "collected": got}
            for k, x in row.items():
                tr[k][:, t] = x
    a["big_rises"] += price - month_before > big_rise + 0.005
    a |= {"end_arrears": np.where(arrears > 0.005, arrears, 0), "end_position": position, "end_position_usd": position / p.fx[:, frame.month[end]], "end_price": price,
          "end_debt_usd": owed - paid_usd, "lowest_reserves_musd": lowest, "end_gap": margin / keep, "end_cost": cost / keep}
    return a, tr


__all__ = ["Dollars", "Fund", "simulate", "shifted_cost"]
