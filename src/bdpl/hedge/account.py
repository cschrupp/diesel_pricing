"""The hedge account, exactly: payoffs, premium dates, margin, settlement, defaults and transfers.

A day runs in this order: money due to the account arrives; old unpaid obligations are paid; then the
day's events in tape order. A mark pays futures gains and losses in cash, settles the trades whose
month has begun, and recomputes collateral. Rules that never bend:

* cash is never negative. What cannot be paid stays as an unpaid obligation, in view;
* posted collateral is an asset but cannot be spent or transferred;
* a margin call that cannot be met closes every margined trade that day at the mark;
* no trade may exceed the documented exposure of its month, and none is opened without the money for
  its premium, fee and first margin;
* a payout is a receivable until its payment date. It is not cash.

The journal is double entry and balances in each currency.
"""

from __future__ import annotations

import decimal
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum

from bdpl.hedge.contracts import (
    CONTRACT_L,
    Close,
    CounterpartyDefault,
    Exposure,
    Facility,
    Fund,
    HedgeTape,
    Instrument,
    Mark,
    Open,
    TopUp,
    Transfer,
)
from bdpl.pricing.engine import CONTEXT

ZERO = Decimal(0)
YEAR = Decimal(360)
CENT = Decimal("0.01")


class AccountError(ValueError):
    pass


class Acc(StrEnum):
    CASH = "CASH"
    COLLATERAL = "COLLATERAL_POSTED"
    PAYOUT_DUE = "PAYOUT_RECEIVABLE"
    UNPAID = "UNPAID_OBLIGATIONS"
    DEBT = "CREDIT_DRAWN"
    INTEREST_DUE = "INTEREST_PAYABLE"
    CAPITAL = "CAPITAL"
    FX_POSITION = "FX_POSITION"  # links the two currency legs of a conversion
    TO_FUND = "TRANSFERRED_TO_FUND"
    PREMIUM = "PREMIUM"
    FEE = "FEES"
    RESULT = "PAYOFFS_AND_MARGIN_RESULT"
    DEFAULT = "COUNTERPARTY_LOSS"
    INTEREST = "INTEREST_EXPENSE"


@dataclass(frozen=True)
class Entry:
    on: date
    ref: str
    what: str
    legs: tuple[tuple[Acc, str, Decimal], ...]  # account, currency, + debit / − credit


@dataclass
class Position:
    trade: Open
    litres: Decimal
    forward: Decimal  # last mark
    call: Decimal = ZERO  # value per litre
    put: Decimal = ZERO

    @property
    def margined(self) -> bool:
        return self.trade.instrument is not Instrument.CALL


@dataclass(frozen=True)
class DayState:
    on: date
    cash: Decimal
    collateral: Decimal
    receivable: Decimal
    unpaid: Decimal
    debt: Decimal
    interest_due: Decimal


@dataclass
class Settlement:
    """What one trade ended up paying."""

    trade_id: str
    covers: date
    litres: Decimal
    benchmark: Decimal
    payoff_usd: Decimal  # + received, − paid
    paid_on: date
    how: str


@dataclass
class Account:
    tape: HedgeTape
    cash: Decimal = ZERO
    collateral: Decimal = ZERO
    journal: list[Entry] = field(default_factory=list)
    open: dict[str, Position] = field(default_factory=dict)
    due_in: list[list] = field(default_factory=list)  # [due, amount, counterparty, ref]
    unpaid: list[list] = field(default_factory=list)  # [since, amount, ref]
    exposure: dict[date, Decimal] = field(default_factory=dict)
    covered: defaultdict = field(default_factory=lambda: defaultdict(Decimal))
    settlements: list[Settlement] = field(default_factory=list)
    notes: list[dict[str, str]] = field(default_factory=list)  # rejections, margin events, overhedge, shortfalls
    days: list[DayState] = field(default_factory=list)
    line: Facility | None = None
    debt: Decimal = ZERO
    interest_due: Decimal = ZERO
    benchmark: Decimal | None = None
    today: date | None = None

    # ------------------------------------------------------------- journal

    def post(self, ref: str, what: str, *legs: tuple[Acc, str, Decimal]) -> None:
        legs = tuple(x for x in legs if x[2])
        for c in {x[1] for x in legs}:
            if sum(x[2] for x in legs if x[1] == c) != 0:
                raise AccountError(f"{ref}: unbalanced {c} entry")
        if legs:
            self.journal.append(Entry(self.today, ref, what, legs))

    def note(self, kind: str, ref: str, detail: str, usd: Decimal = ZERO) -> None:
        self.notes.append({"on": self.today.isoformat(), "kind": kind, "ref": ref, "detail": detail, "usd": str(usd)})

    # ------------------------------------------------------------- cash

    def _credit_left(self) -> Decimal:
        ln = self.line
        return ln.limit_usd - self.debt if ln and ln.available and self.today < ln.maturity else ZERO

    def draw(self, need: Decimal, ref: str) -> None:
        """Bring cash up to ``need`` with the credit line, as far as its limit goes."""
        x = min(max(need - self.cash, ZERO), self._credit_left())
        if x:
            self.cash += x
            self.debt += x
            self.post(ref, "credit drawn", (Acc.CASH, "USD", x), (Acc.DEBT, "USD", -x))

    def owe(self, amount: Decimal, ref: str, account: Acc, what: str) -> None:
        """An obligation due now: paid from cash, then credit; the rest stays unpaid."""
        if amount <= 0:
            return
        self.draw(amount, ref)
        pay = min(self.cash, amount)
        self.cash -= pay
        rest = amount - pay
        self.post(ref, what, (account, "USD", amount), (Acc.CASH, "USD", -pay), (Acc.UNPAID, "USD", -rest))
        if rest:
            self.unpaid.append([self.today, rest, ref])
            self.note("UNPAID", ref, f"{what}: not enough USD", rest)

    def pay_old(self) -> None:
        for u in self.unpaid:
            self.draw(u[1], u[2])
            pay = min(self.cash, u[1])
            if pay:
                self.cash -= pay
                u[1] -= pay
                self.post(u[2], "old obligation paid", (Acc.UNPAID, "USD", pay), (Acc.CASH, "USD", -pay))
        self.unpaid = [u for u in self.unpaid if u[1]]

    # ------------------------------------------------------------- collateral

    def required(self) -> Decimal:
        """Initial margin on every margined trade, plus what the sold puts are worth beyond the bought calls."""
        ps = [p for p in self.open.values() if p.margined]
        first = sum((self.tape.margin.initial_rate * p.forward * p.litres for p in ps), ZERO)
        short = sum(((p.put - p.call) * p.litres for p in ps), ZERO)
        return (first + max(short, ZERO)) / (1 - self.tape.margin.haircut)

    def margin(self, ref: str) -> None:
        need = self.required() - self.collateral
        if need > 0:
            self.draw(need, ref)
            if self.cash < need or self.unpaid:
                self.note("MARGIN_CALL_UNMET", ref, f"call of {need:.2f} USD, cash {self.cash:.2f}: every margined trade is closed", need - self.cash)
                self.close_out(ref)
                return
        self.cash -= need
        self.collateral += need
        self.post(ref, "collateral posted" if need > 0 else "collateral returned", (Acc.COLLATERAL, "USD", need), (Acc.CASH, "USD", -need))
        if self.unpaid:
            self.pay_old()
            if self.unpaid and self.collateral:
                self.note("MARGIN_CALL_UNMET", ref, "losses are still unpaid: every margined trade is closed", self.unpaid[0][1])
                self.close_out(ref)

    def close_out(self, ref: str) -> None:
        back, self.collateral = self.collateral, ZERO
        self.cash += back
        self.post(ref, "collateral returned", (Acc.CASH, "USD", back), (Acc.COLLATERAL, "USD", -back))
        net = ZERO
        for tid in [t for t, p in self.open.items() if p.margined]:
            net += self._leave(tid, "FORCED")
        self._book(net, ref, "forced close-out at the mark")
        self.pay_old()

    def _leave(self, tid: str, how: str) -> Decimal:
        """Take a trade off the book at its mark. Futures were already paid to the mark."""
        p = self.open.pop(tid)
        value = ZERO if p.trade.instrument is Instrument.FUTURES else (p.call - p.put) * p.litres
        self.covered[p.trade.covers] -= p.litres
        self.settlements.append(Settlement(tid, p.trade.covers, p.litres, self.benchmark, value, self.today, how))
        return value

    def _book(self, net: Decimal, ref: str, what: str) -> None:
        if net > 0:
            self.cash += net
            self.post(ref, what, (Acc.CASH, "USD", net), (Acc.RESULT, "USD", -net))
        else:
            self.owe(-net, ref, Acc.RESULT, what)

    # ------------------------------------------------------------- events

    def fund(self, e: Fund) -> None:
        self.cash += e.usd
        self.post(e.event_id, f"capital from {e.source}: {e.authorization}", (Acc.CASH, "USD", e.usd), (Acc.CAPITAL, "USD", -e.usd))

    def facility(self, e: Facility) -> None:
        if self.line:
            raise AccountError("one credit line per account")
        self.line = e
        if not e.available:
            self.note("CREDIT_UNAVAILABLE", e.event_id, f"{e.provider}: sought, not granted; nothing can be drawn", e.limit_usd)

    def top_up(self, e: TopUp) -> None:
        want = e.bob / e.bob_per_usd
        got = min(want, e.usd_available)
        if got < want:
            self.note("NO_USD_FOR_SALE", e.event_id, f"BOB on hand buys {want:.2f} USD; only {e.usd_available} for sale", want - got)
        if got:
            self.cash += got
            bob = got * e.bob_per_usd
            self.post(e.event_id, f"USD bought: {e.authorization}", (Acc.CASH, "USD", got), (Acc.FX_POSITION, "USD", -got),
                      (Acc.FX_POSITION, "BOB", bob), (Acc.CAPITAL, "BOB", -bob))

    def set_exposure(self, e: Exposure) -> None:
        self.exposure[e.month] = e.litres
        over = self.covered[e.month] - e.litres * self.tape.max_cover
        if over > 0:
            self.note("OVERHEDGED", e.event_id, f"{e.month}: {over:.0f} L covered beyond the documented volume ({e.document})")

    def open_trade(self, e: Open) -> None:
        litres = e.contracts * CONTRACT_L
        room = self.exposure.get(e.covers, ZERO) * self.tape.max_cover - self.covered[e.covers]
        first = e.premium_usd_per_l * litres + e.fee_usd
        margin = ZERO if e.instrument is Instrument.CALL else (
            self.tape.margin.initial_rate * e.forward + max(e.put_value - e.call_value, ZERO)) * litres / (1 - self.tape.margin.haircut)
        why = None
        if e.trade_id in self.open or any(s.trade_id == e.trade_id for s in self.settlements):
            raise AccountError(f"{e.trade_id}: used twice")
        if litres > room:
            why = f"{litres:.0f} L exceeds the {max(room, ZERO):.0f} L of documented exposure left for {e.covers}"
        elif self.unpaid or first + margin > self.cash + self._credit_left():
            why = f"needs {first + margin:.2f} USD, has {self.cash:.2f}"
        if why:
            self.note("TRADE_REFUSED", e.trade_id, why)
            return
        if e.premium_usd_per_l >= 0:
            self.owe(e.premium_usd_per_l * litres, e.trade_id, Acc.PREMIUM, "premium paid at the start")
        else:
            got = -e.premium_usd_per_l * litres
            self.cash += got
            self.post(e.trade_id, "net premium received", (Acc.CASH, "USD", got), (Acc.PREMIUM, "USD", -got))
        self.owe(e.fee_usd, e.trade_id, Acc.FEE, "fee")
        self.covered[e.covers] += litres
        self.open[e.trade_id] = Position(e, litres, e.forward, e.call_value, e.put_value)

    def close(self, e: Close) -> None:
        if e.trade_id not in self.open:
            raise AccountError(f"{e.trade_id}: nothing to close")
        self._book(self._leave(e.trade_id, "CLOSED"), e.event_id, "position closed at the mark")
        self.owe(e.fee_usd, e.event_id, Acc.FEE, "fee")

    def mark(self, e: Mark) -> None:
        self.benchmark = e.benchmark
        value = {v.trade_id: v for v in e.values}
        flow = ZERO
        for tid, p in self.open.items():
            over = p.trade.covers <= self.today
            if not over and tid not in value:
                raise AccountError(f"{e.event_id}: no value for the open trade {tid}")
            forward = e.benchmark if over else value[tid].forward
            if p.trade.instrument is Instrument.FUTURES:
                flow += (forward - p.forward) * p.litres
            p.forward = forward
            p.call, p.put = (ZERO, ZERO) if over else (value[tid].call, value[tid].put)
        self._book(flow, e.event_id, "futures gains and losses of the day")
        for tid in [t for t, p in self.open.items() if p.trade.covers <= self.today]:
            self.settle(tid, e)

    def settle(self, tid: str, e: Mark) -> None:
        p = self.open.pop(tid)
        t, due = p.trade, self.today + timedelta(days=self.tape.payout_lag_days)
        call, put = payoff(t, e.benchmark)
        if call:
            x = call * p.litres
            self.due_in.append([due, x, t.counterparty, tid])
            self.post(tid, "call pays", (Acc.PAYOUT_DUE, "USD", x), (Acc.RESULT, "USD", -x))
        self.owe(put * p.litres, tid, Acc.RESULT, "sold put pays out")
        self.settlements.append(Settlement(tid, t.covers, p.litres, e.benchmark, (call - put) * p.litres, due if call else self.today, "EXPIRED"))

    def default(self, e: CounterpartyDefault) -> None:
        for d in self.due_in:
            if d[2] == e.counterparty:
                lost = d[1] * (1 - e.recovery)
                self.post(e.event_id, "payout lost to the counterparty's failure", (Acc.DEFAULT, "USD", lost), (Acc.PAYOUT_DUE, "USD", -lost))
                self.note("COUNTERPARTY_LOSS", e.event_id, f"{d[3]}: {e.recovery} of the payout expected on {e.recovery_on}", lost)
                d[0], d[1] = e.recovery_on, d[1] - lost
        for tid in [t for t, p in self.open.items() if p.trade.counterparty == e.counterparty]:
            p = self.open.pop(tid)
            self.covered[p.trade.covers] -= p.litres
            self.note("COVER_LOST", e.event_id, f"{tid}: {p.litres:.0f} L for {p.trade.covers} no longer covered", p.call * p.litres)

    def transfer(self, e: Transfer) -> None:
        self.draw(e.usd, e.event_id)
        x = min(e.usd, self.cash)
        if x < e.usd:
            self.note("TRANSFER_CUT", e.event_id, f"asked {e.usd}, free cash {self.cash:.2f}; collateral stays posted", e.usd - x)
        if not x:
            return
        self.cash -= x
        bob = x * e.bob_per_usd
        self.post(e.event_id, f"USD sold for {e.purpose}", (Acc.FX_POSITION, "USD", x), (Acc.CASH, "USD", -x), (Acc.TO_FUND, "BOB", bob),
                  (Acc.FX_POSITION, "BOB", -bob))

    def interest(self) -> None:
        ln = self.line
        if not ln or not ln.available or self.today > ln.maturity:
            return
        x = (self.debt * ln.annual_rate + (ln.limit_usd - self.debt) * ln.commitment_rate) / YEAR
        self.interest_due += x
        self.post(ln.event_id, "interest and commitment fee of the day", (Acc.INTEREST, "USD", x), (Acc.INTEREST_DUE, "USD", -x))
        if self.today == ln.maturity:
            debt, extra, self.debt, self.interest_due = self.debt, self.interest_due, ZERO, ZERO
            self.owe(debt, ln.event_id, Acc.DEBT, "credit repaid")
            self.owe(extra, ln.event_id, Acc.INTEREST_DUE, "interest paid")

    # ------------------------------------------------------------- the day

    def run(self) -> Account:
        by: dict[date, list] = defaultdict(list)
        for e in self.tape.events:
            by[e.on].append(e)
        do = {Fund: self.fund, Facility: self.facility, TopUp: self.top_up, Exposure: self.set_exposure, Open: self.open_trade, Close: self.close,
              Mark: self.mark, CounterpartyDefault: self.default, Transfer: self.transfer}
        d = self.tape.start
        while d <= self.tape.end:
            self.today = d
            for r in [r for r in self.due_in if r[0] <= d]:
                self.cash += r[1]
                self.post(r[3], "payout received", (Acc.CASH, "USD", r[1]), (Acc.PAYOUT_DUE, "USD", -r[1]))
            self.due_in = [r for r in self.due_in if r[0] > d]
            self.pay_old()
            for e in by[d]:
                do[type(e)](e)
                if isinstance(e, (Mark, Open, Close)):
                    self.margin(e.event_id)
            self.interest()
            self.days.append(DayState(d, self.cash, self.collateral, sum((r[1] for r in self.due_in), ZERO), sum((u[1] for u in self.unpaid), ZERO),
                                      self.debt, self.interest_due))
            d += timedelta(days=1)
        return self


def payoff(t: Open, benchmark: Decimal) -> tuple[Decimal, Decimal]:
    """(call pays us, sold put costs us) per litre at expiry. Futures are paid day by day and give nothing here."""
    call = max(benchmark - t.call_strike, ZERO) if t.call_strike is not None else ZERO
    put = max(t.put_strike - benchmark, ZERO) if t.put_strike is not None else ZERO
    return call, put


def run_tape(tape: HedgeTape) -> Account:
    with decimal.localcontext(CONTEXT):
        a = Account(tape).run()
        balance(a)
        return a


def balance(a: Account) -> dict[tuple[Acc, str], Decimal]:
    """Trial balance. It must give back the cash, collateral, receivables and debts the engine reports."""
    b: dict[tuple[Acc, str], Decimal] = defaultdict(Decimal)
    for e in a.journal:
        for acc, cur, x in e.legs:
            b[(acc, cur)] += x
    last = a.days[-1]
    want = {Acc.CASH: last.cash, Acc.COLLATERAL: last.collateral, Acc.PAYOUT_DUE: last.receivable, Acc.UNPAID: -last.unpaid, Acc.DEBT: -last.debt,
            Acc.INTEREST_DUE: -last.interest_due}
    tiny = Decimal("1e-9")
    for acc, x in want.items():
        if abs(b[(acc, "USD")] - x) > tiny:
            raise AccountError(f"{acc}: journal {b[(acc, 'USD')]}, engine {x}")
    if min(d.cash for d in a.days) < 0 or min(d.collateral for d in a.days) < 0:
        raise AccountError("negative cash or collateral")
    return dict(b)


def peak_need(flows: list[tuple[date, Decimal]]) -> Decimal:
    """CHV-06: the least opening cash that keeps the balance at or above zero, in payment order."""
    low = run = ZERO
    for _, x in sorted(flows, key=lambda f: f[0]):
        run += x
        low = min(low, run)
    return -low


def attribution(litres: Decimal, covered: Decimal, before: dict[str, Decimal], after: dict[str, Decimal], payout_usd: Decimal) -> dict[str, Decimal]:
    """Why a month's imports cost more in BOB, and which part the hedge gave back.

    ``before`` and ``after`` hold ``benchmark``, ``basis`` (local minus hedge benchmark), ``logistics`` in
    USD/L and ``fx``. USD lines move at the old rate; the exchange rate then moves once, on the new USD cost.
    """
    x0 = before["fx"]
    usd1 = after["benchmark"] + after["basis"] + after["logistics"]
    out = {k: litres * (after[k] - before[k]) * x0 for k in ("benchmark", "basis", "logistics")}
    out["fx"] = litres * usd1 * (after["fx"] - x0)
    rise = after["benchmark"] - before["benchmark"]
    out |= {"total": sum(out.values(), ZERO), "payout": payout_usd * after["fx"], "uncovered_volume": max(litres - covered, ZERO) * rise * x0,
            "overhedged_litres": max(covered - litres, ZERO)}
    out["left"] = out["total"] - out["payout"]
    return out


__all__ = ["Acc", "Account", "AccountError", "attribution", "balance", "payoff", "peak_need", "run_tape"]
