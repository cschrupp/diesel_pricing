"""S04 supply engine: cargo lots, FIFO inventory, demand service, domestic output and USD availability.

``simulate(tape)`` replays a :class:`SupplyTape` day by day and returns a :class:`SupplyBook`: the
importer's journal (per currency, balanced), cargo lots with their lifecycle and lateness causes,
FIFO stock layers, supplier and domestic obligations, and one :class:`DayRecord` per day.
Reports and identity checks are in :mod:`bdpl.ledger.supply.reports`.

Rules (R2 §4.4, E22–E26):

* ``stock_close = stock_open + discharged imports + domestic output − sales − losses``; stock never
  goes negative or above storage capacity. Sales never exceed stock; each sold litre is drawn once,
  oldest layer first (FIFO), so sold litres carry their origin (imported or domestic).
* National demand is not import volume. Requested, served and unserved litres are kept per day,
  with the eligible (regulated) part separate; eligible litres take the oldest draws of the day.
* A ``PREPAY`` cargo leaves only once fully paid. A USD payment uses USD cash, then BOB converted at
  the executable rate within the day's quota. A freeze or an exhausted quota blocks the payment
  even when BOB cash would cover it: the USD gap, its cause and the BOB on hand are recorded (E23).
* A route outage holds departures and arrivals on that route; a cargo delay moves one lot. Every
  day a lot waits beyond plan is counted by cause, and stockout days list the late lots (E24).
* Quality rejection or supplier default never adds stock; any USD paid becomes a claim on the
  supplier, closed only by a refund or an authorized write-off (E26).
* Day order: the day's events in tape order; arrivals; domestic output; discharge into free
  storage; sales (receipts are cash at once); payments oldest due first, with USD bought as needed;
  departures; then the day closes. Receipts can fund the same day's payments.
"""

from __future__ import annotations

import decimal
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum

from bdpl.ledger.supply.contracts import (
    CargoDelay,
    DemandRate,
    DomesticRate,
    Event,
    FxRegime,
    InventoryLoss,
    Order,
    Origin,
    PaymentTerm,
    QualityRejection,
    Rationing,
    RouteStatus,
    SupplierDefault,
    SupplierRefund,
    SupplyTape,
    WriteOff,
)
from bdpl.pricing.contracts import Currency

ZERO = Decimal(0)
CENT = Decimal("0.01")
BOB, USD = Currency.BOB, Currency.USD
CONTEXT = decimal.Context(prec=50, rounding=decimal.ROUND_HALF_EVEN,
                          traps=[decimal.InvalidOperation, decimal.DivisionByZero, decimal.Overflow])


class Account(StrEnum):
    CASH = "CASH"
    SUPPLIER_ADVANCE = "SUPPLIER_ADVANCE"  # prepaid USD for a cargo not yet arrived
    CARGO_AWAITING = "CARGO_AWAITING"  # arrived, title passed, waiting for storage
    INVENTORY = "INVENTORY"  # in the tank farm, at FIFO cost in the layer's currency
    SUPPLIER_RECEIVABLE = "SUPPLIER_RECEIVABLE"  # USD claim on a supplier after default or rejection
    TRADE_PAYABLE = "TRADE_PAYABLE"  # import invoice after arrival
    DOMESTIC_PAYABLE = "DOMESTIC_PAYABLE"  # domestic producer
    FX_POSITION = "FX_POSITION"  # links the two legs of a conversion
    OPENING_EQUITY = "OPENING_EQUITY"
    SALES_REVENUE = "SALES_REVENUE"
    COST_OF_SALES = "COST_OF_SALES"
    INVENTORY_LOSS = "INVENTORY_LOSS"
    FX_FEE = "FX_FEE"
    WRITEOFF_LOSS = "WRITEOFF_LOSS"


ASSETS = {Account.CASH, Account.SUPPLIER_ADVANCE, Account.CARGO_AWAITING, Account.INVENTORY,
          Account.SUPPLIER_RECEIVABLE}
LIABILITIES = {Account.TRADE_PAYABLE, Account.DOMESTIC_PAYABLE}


class LotState(StrEnum):
    ORDERED = "ORDERED"  # not departed: awaiting payment or an open route
    IN_TRANSIT = "IN_TRANSIT"
    AWAITING_DISCHARGE = "AWAITING_DISCHARGE"  # arrived, accepted, waiting for storage
    DISCHARGED = "DISCHARGED"
    REJECTED = "REJECTED"
    DEFAULTED = "DEFAULTED"


class Cause(StrEnum):
    """Why a payment or a cargo is late. One cause per obligation-day; a lot may collect several."""

    FX_FROZEN = "FX_FROZEN"  # provider sells no USD
    FX_QUOTA_EXHAUSTED = "FX_QUOTA_EXHAUSTED"  # today's USD quota used up
    BOB_INSUFFICIENT = "BOB_INSUFFICIENT"  # not enough BOB to buy or pay
    ROUTE_OUTAGE = "ROUTE_OUTAGE"
    CARGO_DELAY = "CARGO_DELAY"
    STORAGE_FULL = "STORAGE_FULL"
    SUPPLIER_DEFAULT = "SUPPLIER_DEFAULT"
    QUALITY_REJECTION = "QUALITY_REJECTION"


class ObligationKind(StrEnum):
    PREPAYMENT = "PREPAYMENT"  # a commitment, not a liability: the cargo waits until it is paid
    INVOICE = "INVOICE"  # import invoice on arrival (TRADE_PAYABLE)
    DOMESTIC = "DOMESTIC"  # domestic producer (DOMESTIC_PAYABLE)


_PAY_DEBIT = {ObligationKind.PREPAYMENT: Account.SUPPLIER_ADVANCE, ObligationKind.INVOICE: Account.TRADE_PAYABLE,
              ObligationKind.DOMESTIC: Account.DOMESTIC_PAYABLE}


class SupplyError(ValueError):
    def __init__(self, problems: list[str]) -> None:
        self.problems = problems
        super().__init__("; ".join(problems))


@dataclass(frozen=True)
class Posting:
    account: Account
    currency: Currency
    amount: Decimal  # + debit, − credit


@dataclass(frozen=True)
class JournalEntry:
    entry_id: str
    on: date
    source: str
    kind: str
    postings: tuple[Posting, ...]
    memo: str = ""
    fx: tuple[Decimal, Decimal, Decimal] | None = None  # (USD bought, BOB/USD, fee BOB)


@dataclass
class Layer:
    layer_id: str
    source: str  # lot, opening layer or domestic day
    origin: Origin
    currency: Currency
    cost_per_l: Decimal
    received_on: date
    litres_in: Decimal
    sold: Decimal = ZERO
    eligible_sold: Decimal = ZERO
    lost: Decimal = ZERO

    @property
    def remaining(self) -> Decimal:
        return self.litres_in - self.sold - self.lost


@dataclass
class Obligation:
    obligation_id: str
    kind: ObligationKind
    currency: Currency
    amount: Decimal
    created_on: date
    due_on: date
    counterparty: str
    lot_id: str | None
    seq: int
    paid: Decimal = ZERO
    cancelled: Decimal = ZERO
    payments: list[tuple[date, Decimal]] = field(default_factory=list)
    shortfall_days: int = 0
    first_shortfall_on: date | None = None
    max_shortfall: Decimal = ZERO
    causes: Counter = field(default_factory=Counter)

    @property
    def outstanding(self) -> Decimal:
        return self.amount - self.paid - self.cancelled


@dataclass
class Lot:
    spec: Order
    seq: int
    planned_departure: date
    state: LotState = LotState.ORDERED
    obligation_id: str | None = None
    departed_on: date | None = None
    eta: date | None = None
    arrived_on: date | None = None
    discharged: Decimal = ZERO
    discharged_on: date | None = None
    closed_on: date | None = None
    reject_reason: str | None = None
    receivable: Decimal = ZERO
    refunded: Decimal = ZERO
    written_off: Decimal = ZERO
    wait_days: Counter = field(default_factory=Counter)  # days beyond plan, by cause
    delays: list[tuple[date, int, str]] = field(default_factory=list)

    @property
    def planned_eta(self) -> date:
        return self.planned_departure + timedelta(days=self.spec.lead_time_days)

    @property
    def value_usd(self) -> Decimal:
        return self.spec.litres * self.spec.usd_per_l

    @property
    def awaiting(self) -> Decimal:
        return self.spec.litres - self.discharged if self.state is LotState.AWAITING_DISCHARGE else ZERO

    @property
    def receivable_open(self) -> Decimal:
        return self.receivable - self.refunded - self.written_off


@dataclass(frozen=True)
class Draw:
    layer_id: str
    origin: Origin
    litres: Decimal
    eligible: Decimal


@dataclass(frozen=True)
class Shortfall:
    obligation_id: str
    kind: ObligationKind
    currency: Currency
    outstanding: Decimal
    cause: Cause


@dataclass(frozen=True)
class DayRecord:
    on: date
    open_l: Decimal
    arrived_l: Decimal  # accepted arrivals (discharged or waiting)
    discharged_l: Decimal
    domestic_l: Decimal
    domestic_curtailed_l: Decimal
    lost_l: Decimal
    requested_l: Decimal
    eligible_requested_l: Decimal
    sold_l: Decimal
    eligible_sold_l: Decimal
    close_l: Decimal
    awaiting_l: Decimal  # cargo arrived but not discharged at day end
    draws: tuple[Draw, ...]
    receipts_bob: Decimal
    cash: Mapping[Currency, Decimal]
    fx_rate: Decimal
    fx_quota: Decimal | None
    fx_frozen: bool
    usd_due: Decimal  # USD obligations due and outstanding when payments started
    usd_bought: Decimal
    usd_gap: Decimal  # USD due and unpaid at day end
    bob_covers_usd_gap: bool  # BOB on hand would have bought the gap at the day's rate
    shortfalls: tuple[Shortfall, ...]
    late_lots: tuple[tuple[str, str, Decimal, tuple[str, ...]], ...]  # lot, state, missing litres, causes
    routes_closed: tuple[str, ...]

    @property
    def unserved_l(self) -> Decimal:
        return self.requested_l - self.sold_l

    @property
    def eligible_unserved_l(self) -> Decimal:
        return self.eligible_requested_l - self.eligible_sold_l


@dataclass(frozen=True)
class AuditRecord:
    event_id: str
    on: date
    type: str
    status: str  # POSTED or REJECTED
    entries: tuple[str, ...]
    reasons: tuple[str, ...]


@dataclass
class SupplyBook:
    tape: SupplyTape
    journal: list[JournalEntry] = field(default_factory=list)
    balances: Counter = field(default_factory=Counter)  # (account, currency) -> Decimal
    layers: list[Layer] = field(default_factory=list)
    lots: dict[str, Lot] = field(default_factory=dict)
    obligations: dict[str, Obligation] = field(default_factory=dict)
    days: list[DayRecord] = field(default_factory=list)
    audit: list[AuditRecord] = field(default_factory=list)
    routes_open: dict[str, bool] = field(default_factory=dict)
    fx: FxRegime | None = None
    demand: DemandRate | None = None
    domestic: DomesticRate | None = None
    fx_used_today: Decimal = ZERO
    _seq: int = 0

    # ----------------------------------------------------------------- books

    def bal(self, account: Account, currency: Currency) -> Decimal:
        return self.balances.get((account, currency), ZERO)

    def cash(self, currency: Currency) -> Decimal:
        return self.bal(Account.CASH, currency)

    @property
    def stock(self) -> Decimal:
        return sum((ly.remaining for ly in self.layers), ZERO)

    def post(self, on: date, source: str, kind: str, postings: list[Posting], memo: str = "",
             fx: tuple[Decimal, Decimal, Decimal] | None = None) -> str:
        postings = [p for p in postings if p.amount != 0]
        sums: Counter = Counter()
        for p in postings:
            sums[p.currency] += p.amount
        if any(v != 0 for v in sums.values()):
            raise AssertionError(f"{source}: unbalanced entry {dict(sums)}")
        for p in postings:
            self.balances[(p.account, p.currency)] += p.amount
            if p.account is Account.CASH and self.balances[(p.account, p.currency)] < 0:
                raise AssertionError(f"{source}: {p.currency} cash would go negative")
        entry_id = f"J{len(self.journal) + 1:05d}"
        self.journal.append(JournalEntry(entry_id, on, source, kind, tuple(postings), memo, fx))
        return entry_id

    def obligation(self, kind: ObligationKind, currency: Currency, amount: Decimal, on: date, due: date,
                   counterparty: str, lot_id: str | None, oid: str) -> Obligation:
        self._seq += 1
        if oid in self.obligations:
            raise AssertionError(f"duplicate obligation {oid}")
        ob = Obligation(oid, kind, currency, amount, on, due, counterparty, lot_id, self._seq)
        self.obligations[oid] = ob
        return ob

    def record(self, ev: Event, status: str, entries: list[str] | None = None, reasons: list[str] | None = None) -> None:
        self.audit.append(AuditRecord(ev.event_id, ev.on, ev.type, status, tuple(entries or ()), tuple(reasons or ())))

    def add_layer(self, layer_id: str, source: str, origin: Origin, currency: Currency, cost: Decimal, on: date,
                  litres: Decimal) -> Layer:
        ly = Layer(layer_id, source, origin, currency, cost, on, litres)
        self.layers.append(ly)
        return ly

    def take_fifo(self, litres: Decimal) -> list[tuple[Layer, Decimal]]:
        out, left = [], litres
        for ly in self.layers:
            if left == 0:
                break
            take = min(ly.remaining, left)
            if take > 0:
                out.append((ly, take))
                left -= take
        if left:
            raise AssertionError("FIFO draw beyond stock")
        return out

    # ----------------------------------------------------------------- FX

    def quota_left(self) -> Decimal | None:
        assert self.fx is not None
        if self.fx.frozen:
            return ZERO
        if self.fx.daily_quota_usd is None:
            return None
        return max(self.fx.daily_quota_usd - self.fx_used_today, ZERO)

    def buy_usd(self, need: Decimal, on: date, source: str) -> Decimal:
        """Buy up to ``need`` USD with BOB within today's quota; returns USD bought (cents, rounded down)."""
        assert self.fx is not None
        left = self.quota_left()
        rate, fee = self.fx.bob_per_usd, self.fx.fee_rate
        with decimal.localcontext(CONTEXT):
            by_bob = (self.cash(BOB) / (rate * (1 + fee))).quantize(CENT, rounding=decimal.ROUND_DOWN)
        usd = min(need, by_bob) if left is None else min(need, left, by_bob)
        if usd <= 0:
            return ZERO
        bob, fee_bob = usd * rate, usd * rate * fee
        self.post(on, source, "FX_PURCHASE", [
            Posting(Account.CASH, USD, usd), Posting(Account.FX_POSITION, USD, -usd),
            Posting(Account.FX_POSITION, BOB, bob), Posting(Account.CASH, BOB, -bob),
            Posting(Account.FX_FEE, BOB, fee_bob), Posting(Account.CASH, BOB, -fee_bob)],
            memo=f"{usd} USD at {rate} from {self.fx.provider}", fx=(usd, rate, fee_bob))
        self.fx_used_today += usd
        return usd

    def shortfall_cause(self, ob: Obligation) -> Cause:
        if ob.currency is BOB:
            return Cause.BOB_INSUFFICIENT
        assert self.fx is not None
        if self.fx.frozen:
            return Cause.FX_FROZEN
        left = self.quota_left()
        if left is not None and left == 0:
            return Cause.FX_QUOTA_EXHAUSTED
        return Cause.BOB_INSUFFICIENT

    # ----------------------------------------------------------------- payments

    def pay(self, ob: Obligation, on: date) -> Decimal:
        need = ob.outstanding
        have = self.cash(ob.currency)
        if ob.currency is USD and have < need:
            self.buy_usd(need - have, on, ob.obligation_id)
            have = self.cash(USD)
        amt = min(need, have)
        if amt <= 0:
            return ZERO
        self.post(on, ob.obligation_id, f"PAY_{ob.kind.value}", [
            Posting(_PAY_DEBIT[ob.kind], ob.currency, amt), Posting(Account.CASH, ob.currency, -amt)],
            memo=f"to {ob.counterparty}; {'full' if amt == need else 'partial'}")
        ob.paid += amt
        ob.payments.append((on, amt))
        return amt

    def clear(self, on: date) -> list[Shortfall]:
        while True:
            due = sorted((o for o in self.obligations.values() if o.outstanding > 0 and o.due_on <= on),
                         key=lambda o: (o.due_on, o.seq))
            if not any(self.pay(o, on) > 0 for o in due):
                break
        out = []
        for ob in sorted(self.obligations.values(), key=lambda o: o.seq):
            if ob.outstanding > 0 and ob.due_on <= on:
                cause = self.shortfall_cause(ob)
                ob.shortfall_days += 1
                ob.first_shortfall_on = ob.first_shortfall_on or on
                ob.max_shortfall = max(ob.max_shortfall, ob.outstanding)
                ob.causes[cause] += 1
                out.append(Shortfall(ob.obligation_id, ob.kind, ob.currency, ob.outstanding, cause))
        return out


# --------------------------------------------------------------------------- events


def _order(book: SupplyBook, ev: Order) -> None:
    planned = ev.on + timedelta(days=ev.pay_within_days) if ev.term is PaymentTerm.PREPAY else ev.on
    book._seq += 1
    lot = Lot(ev, book._seq, planned)
    book.lots[ev.lot_id] = lot
    if ev.term is PaymentTerm.PREPAY:
        ob = book.obligation(ObligationKind.PREPAYMENT, USD, lot.value_usd, ev.on, planned, ev.supplier, ev.lot_id,
                             f"PREPAY-{ev.lot_id}")
        lot.obligation_id = ob.obligation_id
    book.record(ev, "POSTED")


def _close_lot_claim(book: SupplyBook, lot: Lot, on: date, source: str, kind: str) -> list[str]:
    """Move any USD paid for a lot that will never arrive from advance to a claim on the supplier."""
    entries = []
    if lot.obligation_id:
        ob = book.obligations[lot.obligation_id]
        ob.cancelled += ob.outstanding  # the commitment ends; nothing more is owed
        if ob.paid:
            lot.receivable = ob.paid
            entries.append(book.post(on, source, kind, [
                Posting(Account.SUPPLIER_RECEIVABLE, USD, ob.paid), Posting(Account.SUPPLIER_ADVANCE, USD, -ob.paid)],
                memo=f"{lot.spec.lot_id}: {ob.paid} USD paid to {lot.spec.supplier} becomes a claim"))
    lot.closed_on = on
    return entries


def _default(book: SupplyBook, ev: SupplierDefault) -> None:
    lot = book.lots[ev.lot_id]
    if lot.state not in (LotState.ORDERED, LotState.IN_TRANSIT):
        book.record(ev, "REJECTED", reasons=[f"lot is {lot.state}: a default applies only before arrival"])
        return
    lot.state = LotState.DEFAULTED
    book.record(ev, "POSTED", _close_lot_claim(book, lot, ev.on, ev.event_id, "SUPPLIER_DEFAULT"))


def _rejection(book: SupplyBook, ev: QualityRejection) -> None:
    lot = book.lots[ev.lot_id]
    if lot.state not in (LotState.ORDERED, LotState.IN_TRANSIT):
        book.record(ev, "REJECTED", reasons=[f"lot is {lot.state}: inspection applies on arrival"])
        return
    lot.reject_reason = ev.reason
    book.record(ev, "POSTED")


def _delay(book: SupplyBook, ev: CargoDelay) -> None:
    lot = book.lots[ev.lot_id]
    if lot.state is not LotState.IN_TRANSIT:
        book.record(ev, "REJECTED", reasons=[f"lot is {lot.state}: a cargo delay applies in transit"])
        return
    assert lot.eta is not None
    lot.eta += timedelta(days=ev.days)
    lot.delays.append((ev.on, ev.days, ev.cause))
    lot.wait_days[Cause.CARGO_DELAY] += ev.days
    book.record(ev, "POSTED")


def _refund(book: SupplyBook, ev: SupplierRefund | WriteOff) -> None:
    lot = book.lots[ev.lot_id]
    if ev.usd_amount > lot.receivable_open:
        book.record(ev, "REJECTED", reasons=[f"{ev.usd_amount} exceeds the open claim {lot.receivable_open}"])
        return
    if isinstance(ev, SupplierRefund):
        lot.refunded += ev.usd_amount
        e = book.post(ev.on, ev.event_id, "SUPPLIER_REFUND", [
            Posting(Account.CASH, USD, ev.usd_amount), Posting(Account.SUPPLIER_RECEIVABLE, USD, -ev.usd_amount)])
    else:
        lot.written_off += ev.usd_amount
        e = book.post(ev.on, ev.event_id, "WRITE_OFF", [
            Posting(Account.WRITEOFF_LOSS, USD, ev.usd_amount), Posting(Account.SUPPLIER_RECEIVABLE, USD, -ev.usd_amount)],
            memo=ev.authorization)
    book.record(ev, "POSTED", [e])


def _loss(book: SupplyBook, ev: InventoryLoss, lost: list[Decimal]) -> None:
    if ev.litres > book.stock:
        book.record(ev, "REJECTED", reasons=[f"loss {ev.litres} L exceeds stock {book.stock} L"])
        return
    entries = []
    for ly, take in book.take_fifo(ev.litres):
        ly.lost += take
        v = take * ly.cost_per_l
        entries.append(book.post(ev.on, ev.event_id, "LOSS", [
            Posting(Account.INVENTORY_LOSS, ly.currency, v), Posting(Account.INVENTORY, ly.currency, -v)],
            memo=f"{take} L from {ly.layer_id}: {ev.reason}"))
    lost.append(ev.litres)
    book.record(ev, "POSTED", entries)


def _apply(book: SupplyBook, ev: Event, lost: list[Decimal]) -> None:
    match ev:
        case FxRegime():
            book.fx = ev
            book.record(ev, "POSTED")
        case DemandRate():
            book.demand = ev
            book.record(ev, "POSTED")
        case DomesticRate():
            book.domestic = ev
            book.record(ev, "POSTED")
        case RouteStatus():
            book.routes_open[ev.route] = ev.open
            book.record(ev, "POSTED")
        case Order():
            _order(book, ev)
        case CargoDelay():
            _delay(book, ev)
        case QualityRejection():
            _rejection(book, ev)
        case SupplierDefault():
            _default(book, ev)
        case SupplierRefund() | WriteOff():
            _refund(book, ev)
        case InventoryLoss():
            _loss(book, ev, lost)


# --------------------------------------------------------------------------- day steps


def _arrivals(book: SupplyBook, on: date) -> Decimal:
    accepted = ZERO
    for lot in sorted(book.lots.values(), key=lambda x: x.seq):
        if lot.state is not LotState.IN_TRANSIT or lot.eta is None or lot.eta > on:
            continue
        if not book.routes_open[lot.spec.route]:
            lot.eta = on + timedelta(days=1)
            lot.wait_days[Cause.ROUTE_OUTAGE] += 1
            continue
        lot.arrived_on = on
        if lot.reject_reason is not None:
            lot.state = LotState.REJECTED
            _close_lot_claim(book, lot, on, lot.spec.lot_id, "QUALITY_REJECTION")
            continue
        lot.state = LotState.AWAITING_DISCHARGE
        accepted += lot.spec.litres
        v = lot.value_usd
        if lot.spec.term is PaymentTerm.PREPAY:
            book.post(on, lot.spec.lot_id, "ARRIVAL", [
                Posting(Account.CARGO_AWAITING, USD, v), Posting(Account.SUPPLIER_ADVANCE, USD, -v)],
                memo=f"{lot.spec.litres} L prepaid")
        else:
            ob = book.obligation(ObligationKind.INVOICE, USD, v, on, on + timedelta(days=lot.spec.pay_within_days),
                                 lot.spec.supplier, lot.spec.lot_id, f"INVOICE-{lot.spec.lot_id}")
            lot.obligation_id = ob.obligation_id
            book.post(on, lot.spec.lot_id, "ARRIVAL", [
                Posting(Account.CARGO_AWAITING, USD, v), Posting(Account.TRADE_PAYABLE, USD, -v)],
                memo=f"{lot.spec.litres} L invoiced, due {ob.due_on}")
    return accepted


def _domestic(book: SupplyBook, on: date) -> tuple[Decimal, Decimal]:
    d = book.domestic
    assert d is not None
    room = book.tape.storage_capacity_l - book.stock
    made = min(d.litres_per_day, room)
    if made > 0:
        lid = f"DOM-{on.isoformat()}"
        book.add_layer(lid, d.event_id, Origin.DOMESTIC, BOB, d.cost_bob_per_l, on, made)
        v = made * d.cost_bob_per_l
        book.obligation(ObligationKind.DOMESTIC, BOB, v, on, on + timedelta(days=d.pay_within_days), d.producer,
                        None, f"DOMESTIC-{on.isoformat()}")
        book.post(on, lid, "DOMESTIC_RECEIPT", [
            Posting(Account.INVENTORY, BOB, v), Posting(Account.DOMESTIC_PAYABLE, BOB, -v)],
            memo=f"{made} L from {d.producer}")
    return made, d.litres_per_day - made


def _discharge(book: SupplyBook, on: date) -> Decimal:
    total = ZERO
    waiting = sorted((x for x in book.lots.values() if x.state is LotState.AWAITING_DISCHARGE),
                     key=lambda x: (x.arrived_on, x.seq))
    for lot in waiting:
        room = book.tape.storage_capacity_l - book.stock
        take = min(lot.awaiting, room)
        if take > 0:
            n = sum(1 for ly in book.layers if ly.source == lot.spec.lot_id) + 1
            book.add_layer(f"{lot.spec.lot_id}#{n}", lot.spec.lot_id, Origin.IMPORTED, USD, lot.spec.usd_per_l, on, take)
            v = take * lot.spec.usd_per_l
            book.post(on, lot.spec.lot_id, "DISCHARGE", [
                Posting(Account.INVENTORY, USD, v), Posting(Account.CARGO_AWAITING, USD, -v)], memo=f"{take} L")
            lot.discharged += take
            total += take
        if lot.awaiting == 0:
            lot.state = LotState.DISCHARGED
            lot.discharged_on = lot.closed_on = on
        else:
            lot.wait_days[Cause.STORAGE_FULL] += 1
    return total


def _sales(book: SupplyBook, on: date) -> tuple[Decimal, Decimal, Decimal, Decimal, tuple[Draw, ...], Decimal]:
    dm = book.demand
    assert dm is not None
    requested = dm.litres_per_day
    eligible_req = requested * dm.eligible_share
    sold = min(requested, book.stock)
    if book.tape.rationing is Rationing.PRO_RATA:
        eligible = sold * dm.eligible_share
    else:
        eligible = min(sold, eligible_req)
    draws: list[Draw] = []
    if sold == 0:
        return requested, eligible_req, ZERO, ZERO, (), ZERO
    elig_left = eligible
    for ly, take in book.take_fifo(sold):
        el = min(take, elig_left)
        elig_left -= el
        ly.sold += take
        ly.eligible_sold += el
        draws.append(Draw(ly.layer_id, ly.origin, take, el))
        v = take * ly.cost_per_l
        book.post(on, f"SALES-{on.isoformat()}", "COST_OF_SALES", [
            Posting(Account.COST_OF_SALES, ly.currency, v), Posting(Account.INVENTORY, ly.currency, -v)],
            memo=f"{take} L from {ly.layer_id}")
    receipts = sold * dm.cash_bob_per_l
    book.post(on, f"SALES-{on.isoformat()}", "SALES", [
        Posting(Account.CASH, BOB, receipts), Posting(Account.SALES_REVENUE, BOB, -receipts)],
        memo=f"{sold} L at {dm.cash_bob_per_l} BOB/L importer cash")
    return requested, eligible_req, sold, eligible, tuple(draws), receipts


def _departures(book: SupplyBook, on: date, today: Mapping[str, Cause]) -> None:
    for lot in sorted(book.lots.values(), key=lambda x: x.seq):
        if lot.state is not LotState.ORDERED:
            continue
        ob = book.obligations.get(lot.obligation_id) if lot.obligation_id else None
        if ob is not None and ob.outstanding > 0:
            cause = today.get(ob.obligation_id)  # a due payment that failed today: count the day by its cause
            if cause is not None:
                lot.wait_days[cause] += 1
            continue
        if not book.routes_open[lot.spec.route]:
            lot.wait_days[Cause.ROUTE_OUTAGE] += 1
            continue
        lot.state = LotState.IN_TRANSIT
        lot.departed_on = on
        lot.eta = on + timedelta(days=lot.spec.lead_time_days)


def _late(book: SupplyBook, on: date) -> tuple[tuple[str, str, Decimal, tuple[str, ...]], ...]:
    out = []
    for lot in sorted(book.lots.values(), key=lambda x: x.seq):
        if lot.planned_eta > on or lot.state is LotState.DISCHARGED:
            continue
        causes = {str(c) for c, n in lot.wait_days.items() if n}
        if lot.state is LotState.DEFAULTED:
            causes.add(Cause.SUPPLIER_DEFAULT.value)
        if lot.state is LotState.REJECTED:
            causes.add(Cause.QUALITY_REJECTION.value)
        out.append((lot.spec.lot_id, lot.state.value, lot.spec.litres - lot.discharged, tuple(sorted(causes))))
    return tuple(out)


def simulate(tape: SupplyTape) -> SupplyBook:
    """Replay a supply tape day by day. Every litre and every unit of currency is accounted for."""
    book = SupplyBook(tape)
    book.routes_open = dict.fromkeys(tape.routes, True)
    for ccy, amt in ((BOB, tape.opening_cash_bob), (USD, tape.opening_cash_usd)):
        if amt:
            book.post(tape.start, "OPENING", "OPENING_CASH", [
                Posting(Account.CASH, ccy, amt), Posting(Account.OPENING_EQUITY, ccy, -amt)])
    for s in tape.opening_stock:
        book.add_layer(s.layer_id, s.layer_id, s.origin, s.cost_currency, s.cost_per_l, tape.start, s.litres)
        v = s.litres * s.cost_per_l
        book.post(tape.start, s.layer_id, "OPENING_STOCK", [
            Posting(Account.INVENTORY, s.cost_currency, v), Posting(Account.OPENING_EQUITY, s.cost_currency, -v)])
    by_day: dict[date, list[Event]] = {}
    for ev in tape.events:
        by_day.setdefault(ev.on, []).append(ev)
    for ev in (tape.fx, tape.demand, tape.domestic):
        _apply(book, ev, [])
    day = tape.start
    while day <= tape.end:
        book.fx_used_today = ZERO
        open_l = book.stock
        lost: list[Decimal] = []
        for ev in by_day.get(day, []):
            _apply(book, ev, lost)
        arrived = _arrivals(book, day)
        dom, curtailed = _domestic(book, day)
        discharged = _discharge(book, day)
        requested, elig_req, sold, elig, draws, receipts = _sales(book, day)
        usd_due = sum((o.outstanding for o in book.obligations.values()
                       if o.currency is USD and o.outstanding > 0 and o.due_on <= day), ZERO)
        bought_before = book.fx_used_today
        shortfalls = book.clear(day)
        _departures(book, day, {s.obligation_id: s.cause for s in shortfalls})
        assert book.fx is not None
        usd_gap = sum((s.outstanding for s in shortfalls if s.currency is USD), ZERO)
        rate, fee = book.fx.bob_per_usd, book.fx.fee_rate
        book.days.append(DayRecord(
            on=day, open_l=open_l, arrived_l=arrived, discharged_l=discharged, domestic_l=dom,
            domestic_curtailed_l=curtailed, lost_l=sum(lost, ZERO), requested_l=requested,
            eligible_requested_l=elig_req, sold_l=sold, eligible_sold_l=elig, close_l=book.stock,
            awaiting_l=sum((x.awaiting for x in book.lots.values()), ZERO), draws=draws, receipts_bob=receipts,
            cash={c: book.cash(c) for c in Currency}, fx_rate=rate, fx_quota=book.fx.daily_quota_usd,
            fx_frozen=book.fx.frozen, usd_due=usd_due, usd_bought=book.fx_used_today - bought_before,
            usd_gap=usd_gap, bob_covers_usd_gap=bool(usd_gap) and book.cash(BOB) >= usd_gap * rate * (1 + fee),
            shortfalls=tuple(shortfalls), late_lots=_late(book, day),
            routes_closed=tuple(r for r, o in book.routes_open.items() if not o)))
        day += timedelta(days=1)
    return book


__all__ = ["Account", "Cause", "DayRecord", "LotState", "ObligationKind", "SupplyBook", "SupplyError", "simulate"]
