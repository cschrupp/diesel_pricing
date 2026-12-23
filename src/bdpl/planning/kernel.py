"""The S11 simulator with what surrounds the fund allowed to move: an economic contraction, diesel leaving over the
borders, and cargoes that are lost or late.

The accepted S11 kernel is frozen (its evidence is a digest of its code), so this is a copy of its daily loop without the
fund's own dollars and the bottomless counterfactual. With nothing around it, both give the same numbers
(``test_equals_s11_*``). Pricing rules, valve and credit are S11's.

**Border.** Diesel leaves when the pump price, in dollars, falls below the neighbours' price by more than a threshold.
The outflow is a share of the national need and grows with the gap up to a limit. It is bought abroad, paid by the
fund when sold below cost, and uses dollars like any other litre. Fuel coming in when Bolivia is dearer is not modelled.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from bdpl.frontier.contracts import Policy, Setting
from bdpl.frontier.kernel import LARGEST_ORDER, Dollars, Fund, _opened, shifted_cost
from bdpl.planning.contracts import Border
from bdpl.risk.kernel import E, OFF, PAID, Caps, Frame, _decide, ceil2, half_up
from bdpl.scenarios.sampler import Paths


@dataclass(frozen=True)
class Around:
    """All (paths, months)."""

    need: np.ndarray  # national need, 1 = usual
    neighbour_usd: np.ndarray  # pump price across the border, USD/L
    lost: np.ndarray  # share of the cargoes ordered in the month that never load
    delay_days: np.ndarray  # extra days at sea of the cargoes ordered in the month, whole numbers
    border: Border | None = None

    @classmethod
    def usual(cls, shape: tuple[int, int]) -> Around:
        return cls(np.ones(shape), np.zeros(shape), np.zeros(shape), np.zeros(shape, dtype=int))

    def leak(self, price: np.ndarray, fx: np.ndarray, m: int) -> np.ndarray:
        """Share of the national need that leaves."""
        b = self.border
        if b is None:
            return np.zeros(len(price))
        gap = 1 - price / (self.neighbour_usd[:, m] * fx)
        return np.clip(b.slope * (gap - b.threshold), 0, b.most)


def simulate(p: Paths, frame: Frame, policy: Policy, fund: Fund, s: Setting, dollars: Dollars, around: Around, horizon: int, *, big_rise: float = 1.0, trace: bool = False
             ) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray], dict[str, np.ndarray]]:
    """(per path, per path and month, per path and day when ``trace``)."""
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
    usual_leak = around.leak(np.full(n, p0), p.fx[:, 0], 0)  # part of the need already, whatever it is today

    def demand(price: np.ndarray, m: int) -> tuple[np.ndarray, np.ndarray]:
        leak = s.need_l_per_day * np.maximum(around.leak(price, p.fx[:, m], m) - usual_leak, 0)
        return np.maximum(s.need_l_per_day * around.need[:, m] * (price / p0) ** -s.elasticity, s.home_l_per_day) + leak, leak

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
             "usd_bought", "leaked_l")
    for k in ("first_break", "first_dry"):
        a[k] = np.full(n, -1.0)
    by_month = {k: np.empty((n, frame.month[end] + 1)) for k in ("price", "cost", "position", "average")}
    position = cash.copy()
    a["lowest_position"] = position.copy()
    tr = {k: np.empty((n, end + 1)) for k in ("price", "cash", "arrears", "position", "ask", "sold", "stock", "sea", "debt", "limit", "claim", "bought", "order", "paid_out", "collected")} if trace else {}
    epoch, month_before = 0, price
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
            own, r = p.quota[:, m], dollars.rule
            part = np.clip((level - r.floor_musd) / (r.comfort_musd - r.floor_musd), 0, 1)
            limit = np.minimum(np.where(np.isnan(own), np.inf, own), np.where(level >= r.comfort_musd, np.inf, np.round(r.full_quota_usd * part)))
            total, leak = demand(price, m)
            ask = total - s.home_l_per_day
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
            total, leak = demand(price, m)
            ask = total - s.home_l_per_day
        cost, rate = net[:, m], p.fx[:, m]

        waiting += sea[t % slots]
        sea[t % slots] = 0
        take = np.minimum(waiting, np.maximum(tank - stock, 0))
        stock, waiting = stock + take, waiting - take
        sold = np.minimum(ask, stock)
        stock, position_l = stock - sold, position_l - sold

        # fund: a claim per imported litre, settled after the lag
        margin = price * keep - cost
        claim = sold * margin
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
            order = np.minimum(most, np.floor(room / usd[:, m] + E))
            a["refused_l"] += np.where(late & s.halt_when_overdue, 0, most - order)
            order = order * (1 - around.lost[:, m])  # a lost cargo is neither shipped nor billed
            sea[(t + lead + around.delay_days[:, m]) % slots, np.arange(n)] += order
            position_l = position_l + order
        owed = owed + order * usd[:, m]
        billed[:, t] = owed - usual_usd
        usual = np.minimum(usual_usd, np.maximum(limit_usd - cycle * ask * usd[:, m], 0))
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
          "end_debt_usd": owed - paid_usd, "lowest_reserves_musd": lowest, "end_gap": margin / keep, "end_cost": cost / keep}
    return a, by_month, tr


__all__ = ["Around", "simulate"]
