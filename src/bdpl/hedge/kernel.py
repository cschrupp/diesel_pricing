"""The S08 simulator with a hedge account beside the fund: many paths, one day at a time.

The day is the one of :mod:`bdpl.risk.kernel`, whose decision code is used as it is. Only what S09 adds is
new: the USD account, its trades, and the dollars it hands over. With no extra money the results equal the
accepted S08 simulator bit for bit (tested), and :mod:`bdpl.hedge.exact` settles chosen paths with the exact
hedge account and the accepted S03, S04 and S06 engines.

How dollars reach the fund. The account sells USD at the rate of the day in two cases, and only from cash
that no open trade may still call for:

* the fund cannot pay claims due today: the BOB arrive before the fund pays;
* the importer has BOB for its cargo but the day's USD limit is used up: the BOB reach the fund next day.

Either way the dollars sold can be bought for fuel that same day, on top of the day's limit.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from bdpl.hedge.contracts import CONTRACT_L, Instrument, Mandate, Terms
from bdpl.hedge.quotes import Quotes
from bdpl.policies.stabilize.contracts import Arm
from bdpl.risk.kernel import FIELDS, OFF, PAID, Caps, E, Frame, _decide, half_up, supported
from bdpl.scenarios.sampler import Paths

LOT = float(CONTRACT_L)
ACCOUNT = ("premium", "fees", "payouts", "margin_result", "seller_loss", "sold_for_claims", "sold_for_imports", "usd_days", "calls_unmet",
           "unpaid_usd", "covered_l", "sold_l_covered_months", "overhedged_l", "peak_collateral", "end_usd", "collected", "paid",
           "to_fund_bob", "refused_months")
TRACE = ("price", "cash", "arrears", "position", "sold", "stock", "importer_cash", "usd_cash", "collateral", "receivable", "for_claims", "for_imports",
         "unpaid")


@dataclass(frozen=True)
class Months:
    """Calendar months of the run: a cost column may be shorter than a month (S08-GEO segments)."""

    of_day: np.ndarray
    first: tuple[int, ...]  # first day of each month
    litres: np.ndarray  # published plan per month

    @classmethod
    def of(cls, dates: list, litres: np.ndarray) -> Months:
        k = np.array([(d.year - dates[0].year) * 12 + d.month - dates[0].month for d in dates])
        first = tuple(int(i) for i in np.flatnonzero(np.r_[True, k[1:] != k[:-1]]))
        return cls(k, first, np.add.reduceat(litres, first))


@dataclass
class Trades:
    """What was bought, for replay: (day, month covered, contracts, forward, call strike, put strike, premium per litre)."""

    rows: list[tuple[int, int, float, float, float, float, float]]
    held: dict[int, float]  # month → litres still covered when it began; a forced close-out leaves none


def simulate(p: Paths, bench: np.ndarray, frame: Frame, months: Months, arm: Arm, m: Mandate | None, terms: Terms, quotes: Quotes | None,
             usd: float, *, trace: bool = False) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray], Trades]:
    """One arm with ``usd`` dollars in the account and, if given, a hedge mandate. ``bench``: hedge benchmark per cost column."""
    supported(arm)
    spec, sup = arm.controller, frame.supply
    n, keep = len(p), 1 - frame.vat
    rows, zero = np.arange(n), np.zeros(n)
    local = float(sup.local_cost_bob_per_l)
    net = half_up(p.diesel * p.fx + p.logistics * p.fx + local, 6)
    usd_l = np.round((net - local) / p.fx, 6)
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

    lag, lead, days = arm.fund.settlement_lag_days, sup.lead_time_days, frame.days
    price = np.full(n, frame.initial_price)
    pending: dict[int, np.ndarray] = {}
    cash, receivable, payable, arrears = (np.zeros(n) for _ in range(4))
    claims = np.zeros((lag + 1, n))
    stock = np.full(n, float(frame.litres[:lead].sum() + sup.buffer_days * frame.litres[0]))
    waiting, sea = np.zeros(n), np.zeros((lead + 1, n))
    money, carry = np.full(n, float(sup.opening_cash_bob)), np.zeros(n)
    lots = sorted(frame.orders)
    size = np.array([frame.orders[d] for d in lots] + [0.0])
    due = np.full((n, len(lots) + 1), np.inf)
    owed, paid_usd, nxt = np.zeros(n), np.zeros(n), np.zeros(n, dtype=int)
    seed = float(sum(x.amount_bob for x in arm.fund.funding))
    a = {k: np.zeros(n) for k in (*FIELDS, *ACCOUNT)}
    for k in ("first_arrears", "last_arrears", "first_stockout"):
        a[k][:] = -1
    running, position = np.zeros(n), np.zeros(n)
    lot_of = {d: i for i, d in enumerate(lots)}
    epoch = 0
    tr = {k: np.empty((n, days)) for k in TRACE} if trace else {}

    book = _Book(n, len(months.first), m, terms, quotes, a, float(usd))
    next_day = np.zeros(n)  # BOB that reach the fund tomorrow
    sold_month, asked_month = np.zeros(n), 0.0
    first_of = {d: k for k, d in enumerate(months.first)}

    for t in range(days):
        c_ = frame.month[t]
        if t in frame.decide:
            target_month, first, stop = frame.decide[t]
            c, s = net[:, c_], shift[:, c_]
            q_before, q = frame.litres[t:first].sum(), frame.litres[first:stop].sum()
            start = position + q_before * (price * keep - c)
            new, band, in_band, mode = _decide(spec, caps, price, c, s, start, q, keep, band, in_band, mode, used, epoch, float(arm.fund.floor_bob), a)
            pending[first] = new
            epoch += 1
        if t in pending:
            new = pending.pop(t)
            move = new - price
            np.maximum(a["max_rise"], move, out=a["max_rise"])
            a["abs_change"] += np.abs(move)
            a["changes"] += 1
            price = new
        req, cost, rate = frame.litres[t], net[:, c_], p.fx[:, c_]

        waiting += sea[t % (lead + 1)]
        sea[t % (lead + 1)] = 0
        take = np.minimum(waiting, float(sup.storage_capacity_l) - stock)
        stock, waiting = stock + take, waiting - take
        sold = np.minimum(req, stock)
        stock = stock - sold

        if t in first_of or c_ != frame.month[t - 1]:
            k = int(months.of_day[t])
            if t in first_of and k:
                book.audit(k - 1, sold_month)
            served = sold_month / asked_month if asked_month else np.ones(n)
            book.new_prices(t, k, p.diesel[:, c_], bench[:, c_], t in first_of, months.litres, served)
            if t in first_of:
                sold_month, asked_month = np.zeros(n), 0.0
        else:
            book.receive(t)
        sold_month = sold_month + sold
        asked_month += req

        if t == 0:
            cash += seed
        cash += next_day
        margin = price * keep - cost
        claim = sold * margin
        claims[t % (lag + 1)] = claim
        receivable += np.maximum(claim, 0)
        payable += np.maximum(-claim, 0)
        mature = claims[(t - lag) % (lag + 1)] if t >= lag else zero
        got = np.maximum(mature, 0)
        cash += got
        receivable -= got
        arrears += np.maximum(-mature, 0)
        help_ = book.sell(np.maximum(arrears - cash, 0) / rate, rate, "sold_for_claims", days - t)
        cash += help_ * rate
        out_paid = np.minimum(cash, arrears)
        cash, arrears, payable = cash - out_paid, arrears - out_paid, payable - out_paid
        a["collected"] += got
        a["paid"] += out_paid

        carry += sold * (price * keep - local) + out_paid - got
        sells = sold > 0
        per = np.maximum(np.floor(np.where(sells, carry / np.where(sells, sold, 1), 0) * 1e8 + E) / 1e8, 1e-8)
        handed = np.where(sells, per * sold, 0)
        carry -= handed
        money += handed

        if t in lot_of:
            owed += size[lot_of[t]] * usd_l[:, c_]
            due[:, lot_of[t]] = owed
        need = owed - paid_usd
        limit = quota[:, c_] + help_
        by_bob = np.floor(money / rate * 100 + 1e-5) / 100
        gap = np.maximum(np.minimum(need, by_bob) - limit, 0)
        more = book.sell(gap, rate, "sold_for_imports", days - t)
        next_day = more * rate
        limit = limit + more
        position = cash + receivable - payable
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
            for name, v in zip(TRACE, (price, cash, arrears, position, sold, stock, money, book.cash, book.posted, book.waiting_in(), help_, more,
                                       book.unpaid)):
                tr[name][:, t] = v
    book.audit(int(months.of_day[-1]), sold_month)
    a["end_arrears"], a["end_position"] = np.where(arrears > 0.005, arrears, 0), position + next_day
    a["owes_at_end"] = bad.astype(float)
    a["end_price"], a["end_gap"] = price, margin / keep
    a["end_usd"] = book.cash + book.posted + book.waiting_in() - book.unpaid
    a["unpaid_usd"] = book.unpaid
    a["end_rate"] = rate.copy()
    a["end_fund_cash"] = cash + next_day
    a["end_importer_bob"] = money
    return a, tr, Trades(book.trades, book.held)


class _Book:
    """The hedge account of every path. Amounts in USD, prices in USD/L on the hedge benchmark."""

    def __init__(self, n: int, months: int, m: Mandate | None, terms: Terms, q: Quotes | None, a: dict[str, np.ndarray], usd: float) -> None:
        self.m, self.terms, self.q, self.a, self.last = m, terms, q, a, months - 1
        self.cash, self.posted, self.unpaid = np.full(n, usd), np.zeros(n), np.zeros(n)
        shape = (n, months + 1)
        self.contracts, self.mark, self.kc, self.kp, self.covered = (np.zeros(shape) for _ in range(5))
        self.incoming: dict[int, np.ndarray] = {}
        self.failed = np.zeros(n, dtype=bool)
        self.reserved = np.zeros(n)  # kept for margin calls on open trades
        self.margined = m is not None and m.instrument is not Instrument.CALL
        self.trades: list[tuple[int, int, float, float, float, float, float]] = []
        self.held: dict[int, float] = {}
        self.none = np.zeros(n)

    def waiting_in(self) -> np.ndarray:
        return sum(self.incoming.values(), self.none)

    def receive(self, t: int) -> None:
        if t in self.incoming:
            self.cash = self.cash + self.incoming.pop(t)
            back = np.minimum(self.cash, self.unpaid)
            self.cash, self.unpaid = self.cash - back, self.unpaid - back

    def sell(self, want: np.ndarray, rate: np.ndarray, name: str, days_left: int) -> np.ndarray:
        """USD sold for BOB, in whole cents. Collateral and the margin reserve are out of reach."""
        free = np.maximum(self.cash - self.reserved, 0)
        x = np.floor(np.minimum(np.ceil(want * 100 - E) / 100, free) * 100 + E) / 100
        x = np.where(self.unpaid > 0, 0, x)
        self.cash = self.cash - x
        self.a[name] += x
        self.a["usd_days"] += x * days_left
        self.a["to_fund_bob"] += x * rate
        return x

    def new_prices(self, t: int, k: int, spot: np.ndarray, bench: np.ndarray, month_starts: bool, plan: np.ndarray, served: np.ndarray) -> None:
        self.receive(t)
        m = self.m
        if m is None:
            return
        a, terms, H = self.a, self.terms, m.months_ahead
        ahead = [e for e in range(k + 1, min(k + H, self.last) + 1)]
        fwd = {e: spot * self.q.forward[e - k] for e in ahead}
        # futures: gains and losses in cash
        flow = self.none
        if m.instrument is Instrument.FUTURES:
            for e in (*([k] if month_starts else []), *ahead):
                now = bench if e == k else fwd[e]
                flow = flow + self.contracts[:, e] * LOT * (now - self.mark[:, e])
                self.mark[:, e] = now
            a["margin_result"] += flow
        # the month that begins: options expire
        if month_starts and m.instrument is not Instrument.FUTURES:
            q = self.contracts[:, k] * LOT
            pay = q * np.maximum(bench - self.kc[:, k], 0)
            if m.seller_fails_above_usd:
                fails = ~self.failed & (pay > m.seller_fails_above_usd)
                if fails.any():
                    late = np.where(fails, pay * terms.recovery, 0)
                    self.incoming[t + terms.recovery_days] = self.incoming.get(t + terms.recovery_days, self.none) + late
                    a["seller_loss"] += np.where(fails, pay, 0) - late
                    a["payouts"] += late
                    pay = np.where(fails, 0, pay)
                    self.failed |= fails
                    self.contracts[fails, k + 1:] = 0
                    self.covered[fails, k + 1:] = 0
            due = t + m.payout_lag_days
            self.incoming[due] = self.incoming.get(due, self.none) + pay
            a["payouts"] += pay
            if m.instrument is Instrument.COLLAR:
                cost = q * np.maximum(self.kp[:, k] - bench, 0)
                a["margin_result"] -= cost
                flow = flow - cost
        if month_starts:
            self.contracts[:, k] = 0
        self._settle_margin(flow, ahead, fwd, k, spot)
        if month_starts:
            for e in ahead if k == 0 else [e for e in ahead if e == k + H]:
                self._buy(t, k, e, spot, fwd, plan[e] * served)
        if self.margined:
            need, _ = self._needs(ahead, fwd, k, spot)  # calls and puts net across the account
            total = self.cash + self.posted
            self.posted = np.minimum(need, total)
            self.cash = total - self.posted
            np.maximum(a["peak_collateral"], self.posted, out=a["peak_collateral"])
            notional = sum((self.contracts[:, e] * LOT * fwd[e] for e in ahead), self.none)
            self.reserved = terms.stress_buffer * notional

    def _needs(self, ahead: list[int], fwd: dict[int, np.ndarray], k: int, spot: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """(collateral required, what the options are worth to us) at today's prices."""
        first = sum((self.contracts[:, e] * LOT * fwd[e] for e in ahead), self.none) * self.terms.initial_margin
        worth = self.none
        if self.m.instrument is Instrument.COLLAR:
            for e in ahead:
                h, lots = e - k, self.contracts[:, e] * LOT
                worth = worth + lots * spot * (self.q.call(h, self.kc[:, e] / spot) - self.q.put(h, self.kp[:, e] / spot))
        return first + np.maximum(-worth, 0), worth

    def _settle_margin(self, flow: np.ndarray, ahead: list[int], fwd: dict[int, np.ndarray], k: int, spot: np.ndarray) -> None:
        if not self.margined:
            return
        need, worth = self._needs(ahead, fwd, k, spot)
        equity = self.cash + self.posted + flow - self.unpaid
        shut = (equity < need) & (self.contracts[:, ahead].sum(axis=1) > 0 if ahead else False)
        if shut.any():
            self.a["calls_unmet"] += shut
            self.a["margin_result"] += np.where(shut, worth, 0)
            equity = equity + np.where(shut, worth, 0)
            need = np.where(shut, 0, need)
            self.contracts[np.ix_(shut, ahead)] = 0
            self.covered[np.ix_(shut, ahead)] = 0
        self.posted = np.where(equity > 0, np.minimum(need, equity), 0)
        self.cash = np.maximum(equity - self.posted, 0)
        self.unpaid = np.maximum(-equity, 0)
        np.maximum(self.a["peak_collateral"], self.posted, out=self.a["peak_collateral"])

    def _buy(self, t: int, k: int, e: int, spot: np.ndarray, fwd: dict[int, np.ndarray], litres: np.ndarray) -> None:
        m, terms, h = self.m, self.terms, e - k
        f = fwd[e]
        kc, kp, premium = f * (1 + m.call_above), self.none, self.none
        extra = self.none  # collateral a new collar needs because the put is worth more than the call
        if m.instrument is Instrument.FUTURES:
            kc = self.none
        else:
            fair = spot * self.q.call(h, kc / spot)
            premium = fair * (1 + m.loading)
            if m.instrument is Instrument.COLLAR:
                kp = f * (1 - m.put_below)
                put = spot * self.q.put(h, kp / spot)
                premium = premium - put * (1 - m.loading)
                extra = np.maximum(put - fair, 0)
        want = np.floor(m.cover * litres / LOT + E)
        lock = terms.initial_margin * f + extra if self.margined else self.none
        spare = self.cash
        if self.margined:  # leave enough for an adverse move on what is already open and on the new trade
            held = sum((self.contracts[:, x] * LOT * fwd[x] for x in fwd), self.none)
            spare = self.cash - terms.stress_buffer * held
        unit = LOT * (np.maximum(premium, 0) + lock + (terms.stress_buffer * f if self.margined else 0)) + terms.fee_usd_per_contract
        lots = np.maximum(np.minimum(want, np.floor(spare / unit + E)), 0)
        lots = lots - (lots * unit > np.maximum(spare, 0))  # never a cent more than there is: the exact account refuses such a trade
        lots = np.where(self.failed | (self.unpaid > 0), 0, lots)
        self.a["refused_months"] += (lots < want)
        self.contracts[:, e], self.mark[:, e], self.kc[:, e], self.kp[:, e], self.covered[:, e] = lots, f, kc, kp, lots * LOT
        cost, fee, post = lots * LOT * premium, lots * terms.fee_usd_per_contract, lots * LOT * lock
        self.a["premium"] += cost
        self.a["fees"] += fee
        self.cash = self.cash - cost - fee - post
        self.posted = self.posted + post
        if len(lots) == 1 and lots[0]:
            self.trades.append((t, e, float(lots[0]), float(f[0]), float(kc[0]), float(kp[0]), float(premium[0])))

    def audit(self, k: int, sold: np.ndarray) -> None:
        """Compare what was covered with what was really imported and sold that month."""
        c = self.covered[:, k]
        if len(c) == 1:
            self.held[k] = float(c[0])
        self.a["covered_l"] += c
        self.a["sold_l_covered_months"] += np.where(c > 0, sold, 0)
        self.a["overhedged_l"] += np.maximum(c - sold, 0)


__all__ = ["ACCOUNT", "LOT", "Months", "TRACE", "Trades", "simulate"]
