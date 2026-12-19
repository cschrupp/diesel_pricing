"""S03 settlement engine: inter-entity journal, claim lifecycle, BOB/USD cash, FX, collateral and credit.

``settle(tape, prices)`` replays realized events day by day and returns a :class:`Book`: the
journal, the obligation register (claims, invoices, VAT, collateral calls), daily cash and NAV
snapshots, valuation memos and a per-event audit trail. Reports and identity checks are in
:mod:`bdpl.ledger.reports`.

Rules (R2 §4.2, E15–E21):

* Every journal entry balances per entity and per currency. A conversion balances through the
  ``FX_POSITION`` trading account, so its two legs are linked and visible.
* Unrestricted cash never goes negative. A due payment is made from unrestricted cash, then
  from an authorized facility's headroom; whatever is left stays outstanding with its due
  date and days outstanding. Nothing is written off without an authorized ``WRITE_OFF``.
* Collateral is an asset but never spendable; posting it reduces unrestricted cash.
* A valuation change (``FX_MARK``) is a memo, never a cash receipt.
* Day order: the day's events in tape order, then due obligations clear, oldest due first,
  repeated until no further payment is possible (a receipt can fund a later payment the same
  day); interest accrues at month end, before every draw or repayment, and at tape end; then the
  day closes and is snapshotted. A shortfall on any day is kept even if cash arrives later.
"""

from __future__ import annotations

import calendar
import decimal
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum

from bdpl.data.contracts import EvidenceClass
from bdpl.ledger.contracts import (
    Account,
    CapitalInjection,
    CashFlow,
    CollateralCall,
    CollateralRelease,
    CreditFacility,
    CreditRepay,
    Entity,
    Event,
    EventTape,
    FxMark,
    FxTrade,
    Nature,
    Opening,
    Purchase,
    ReserveClosure,
    Sale,
    VatDeclaration,
    WriteOff,
)
from bdpl.pricing.contracts import Currency
from bdpl.pricing.engine import _EVIDENCE_CLAIM, CONTEXT, Claim, PriceResult, weakest

ZERO = Decimal(0)
CENT = Decimal("0.01")
BOB, USD = Currency.BOB, Currency.USD


class SettlementError(ValueError):
    """A tape that cannot be settled honestly (unknown reference, impossible instruction)."""

    def __init__(self, problems: list[str]) -> None:
        self.problems = problems
        super().__init__("; ".join(problems))


class ObligationKind(StrEnum):
    CLAIM = "CLAIM"  # net settlement claim J between fund and importers
    TRADE = "TRADE"  # supplier invoice
    VAT = "VAT"  # declared net VAT owed to the treasury
    COLLATERAL = "COLLATERAL"  # collateral call; paid into COLLATERAL_POSTED


# Debtor's liability account and creditor's asset account per kind (None: memo or external).
_DEBTOR_ACCOUNT = {ObligationKind.CLAIM: Account.CLAIM_PAYABLE, ObligationKind.TRADE: Account.TRADE_PAYABLE,
                   ObligationKind.VAT: Account.VAT_DUE, ObligationKind.COLLATERAL: None}
_CREDITOR_ACCOUNT = {ObligationKind.CLAIM: Account.CLAIM_RECEIVABLE, ObligationKind.TRADE: None,
                     ObligationKind.VAT: Account.TAX_RECEIVABLE, ObligationKind.COLLATERAL: None}


class ObligationState(StrEnum):
    ACCRUED = "ACCRUED"  # not yet due
    PAID = "PAID"
    IN_ARREARS = "IN_ARREARS"  # due and not fully paid
    WRITTEN_OFF = "WRITTEN_OFF"  # closed by an authorized write-off (possibly after partial payment)


@dataclass(frozen=True)
class Posting:
    entity: Entity
    account: Account
    currency: Currency
    amount: Decimal  # + debit, − credit
    flow: CashFlow | None = None  # set on CASH postings only


@dataclass(frozen=True)
class JournalEntry:
    entry_id: str
    on: date
    event_id: str  # source event, or the obligation for a clearing entry
    kind: str
    postings: tuple[Posting, ...]
    memo: str = ""
    trade: tuple[Decimal, Decimal] | None = None  # (USD, BOB/USD) for a conversion


@dataclass
class Obligation:
    obligation_id: str
    kind: ObligationKind
    debtor: Entity
    creditor: Entity | str
    currency: Currency
    amount: Decimal
    accrued_on: date
    due_on: date
    source_event: str
    seq: int
    paid: Decimal = ZERO
    written_off: Decimal = ZERO
    payments: list[tuple[date, Decimal]] = field(default_factory=list)
    first_shortfall_on: date | None = None
    shortfall_days: int = 0
    max_shortfall: Decimal = ZERO
    detail: dict[str, str] = field(default_factory=dict)

    @property
    def outstanding(self) -> Decimal:
        return self.amount - self.paid - self.written_off

    def state(self, on: date) -> ObligationState:
        if self.outstanding == 0:
            return ObligationState.WRITTEN_OFF if self.written_off else ObligationState.PAID
        return ObligationState.IN_ARREARS if on >= self.due_on else ObligationState.ACCRUED

    def days_outstanding(self, on: date) -> int:
        """Days past due at ``on`` (0 if not due or settled)."""
        return max((on - self.due_on).days, 0) if self.outstanding and on >= self.due_on else 0


@dataclass
class Facility:
    spec: CreditFacility
    drawn: Decimal = ZERO
    interest_payable: Decimal = ZERO
    accrued_to: date | None = None
    draws: list[tuple[date, Decimal]] = field(default_factory=list)
    interest_paid: Decimal = ZERO

    @property
    def headroom(self) -> Decimal:
        return self.spec.limit - self.drawn


@dataclass(frozen=True)
class AuditRecord:
    event_id: str
    on: date
    type: str
    status: str  # POSTED, REJECTED, BLOCKED
    entries: tuple[str, ...]
    reasons: tuple[str, ...]
    detail: Mapping[str, str]


@dataclass(frozen=True)
class SaleRecord:
    event_id: str
    on: date
    litres: Decimal
    pump_price: Decimal
    vat_per_l: Decimal
    compensated_cost: Decimal
    levy_per_l: Decimal
    levy_in_vat_base: bool | None
    claim_j: Decimal  # q × (P − T − C): + owed to fund, − owed by fund
    levy_part: Decimal  # q × levy, inside J (reporting split only)
    cost_source: str
    claim: Claim
    obligation_id: str | None


@dataclass(frozen=True)
class Valuation:
    on: date
    event_id: str
    entity: Entity
    usd_net_position: Decimal
    old_rate: Decimal
    new_rate: Decimal
    gain_bob: Decimal  # memo only: never cash


@dataclass(frozen=True)
class DaySnapshot:
    on: date
    mark: Decimal
    cash: Mapping[tuple[Entity, Currency], Decimal]
    flows: Mapping[tuple[Entity, Currency], Mapping[CashFlow, Decimal]]
    collateral: Mapping[tuple[Entity, Currency], Decimal]
    nav_bob: Mapping[Entity, Decimal]
    arrears: Mapping[tuple[Entity, Currency], Decimal]  # past-due unpaid by debtor
    credit_drawn: Mapping[tuple[Entity, Currency], Decimal]


@dataclass
class Book:
    tape: EventTape
    journal: list[JournalEntry] = field(default_factory=list)
    obligations: dict[str, Obligation] = field(default_factory=dict)
    facilities: dict[str, Facility] = field(default_factory=dict)
    balances: defaultdict[tuple[Entity, Account, Currency], Decimal] = field(
        default_factory=lambda: defaultdict(Decimal))
    collateral: defaultdict[tuple[Entity, Currency, str], Decimal] = field(default_factory=lambda: defaultdict(Decimal))
    audit: list[AuditRecord] = field(default_factory=list)
    sales: list[SaleRecord] = field(default_factory=list)
    valuations: list[Valuation] = field(default_factory=list)
    snapshots: list[DaySnapshot] = field(default_factory=list)
    marks: list[FxMark] = field(default_factory=list)
    vat_out: list[list] = field(default_factory=list)  # [date, amount, declared]
    vat_in: list[list] = field(default_factory=list)
    vat_carry: Decimal = ZERO
    vat_declarations: list[dict[str, str]] = field(default_factory=list)
    investment: defaultdict[Currency, Decimal] = field(default_factory=lambda: defaultdict(Decimal))
    closure: dict[str, str] | None = None
    claims_used: list[Claim] = field(default_factory=list)
    _day_flows: defaultdict = field(default_factory=lambda: defaultdict(lambda: defaultdict(Decimal)))
    _seq: int = 0

    # ----------------------------------------------------------------- helpers

    @property
    def mark(self) -> Decimal:
        return self.marks[-1].bob_per_usd

    @property
    def fund_closed(self) -> bool:
        return self.closure is not None

    def bal(self, entity: Entity, account: Account, currency: Currency) -> Decimal:
        return self.balances[(entity, account, currency)]

    def cash(self, entity: Entity, currency: Currency) -> Decimal:
        return self.bal(entity, Account.CASH, currency)

    def post(self, on: date, event_id: str, kind: str, postings: list[Posting], memo: str = "",
             trade: tuple[Decimal, Decimal] | None = None) -> str:
        postings = [p for p in postings if p.amount != 0]
        sums: defaultdict[tuple[Entity, Currency], Decimal] = defaultdict(Decimal)
        for p in postings:
            sums[(p.entity, p.currency)] += p.amount
            if (p.account is Account.CASH) != (p.flow is not None):
                raise AssertionError(f"{event_id}: cash postings and only cash postings carry a flow")
        bad = {k: v for k, v in sums.items() if v != 0}
        if bad:
            raise AssertionError(f"{event_id}: unbalanced entry {bad}")
        for p in postings:
            self.balances[(p.entity, p.account, p.currency)] += p.amount
            if p.account is Account.CASH:
                if self.balances[(p.entity, Account.CASH, p.currency)] < 0:
                    raise AssertionError(f"{event_id}: {p.entity} {p.currency} cash would go negative")
                self._day_flows[(p.entity, p.currency)][p.flow] += p.amount
        entry_id = f"J{len(self.journal) + 1:05d}"
        self.journal.append(JournalEntry(entry_id, on, event_id, kind, tuple(postings), memo, trade))
        return entry_id

    def obligation(self, kind: ObligationKind, debtor: Entity, creditor: Entity | str, currency: Currency,
                   amount: Decimal, on: date, due: date, source: str, **detail: str) -> Obligation:
        self._seq += 1
        oid = f"{kind.value}-{source}"
        if oid in self.obligations:
            raise AssertionError(f"duplicate obligation {oid}")
        ob = Obligation(oid, kind, debtor, creditor, currency, amount, on, due, source, self._seq, detail=detail)
        self.obligations[oid] = ob
        return ob

    def facility_for(self, entity: Entity, currency: Currency) -> Facility | None:
        return next((f for f in self.facilities.values()
                     if f.spec.entity is entity and f.spec.currency is currency), None)

    # ----------------------------------------------------------------- credit

    def accrue_interest(self, fac: Facility, on: date, event_id: str) -> None:
        start = fac.accrued_to or on
        days = (on - start).days
        fac.accrued_to = on
        if days <= 0 or not fac.drawn or not fac.spec.annual_rate:
            return
        with decimal.localcontext(CONTEXT):
            # Interest is charged in centavos (assumption: a lender's statement); every other amount is an exact
            # product of finite decimals, so the books never carry a non-terminating quotient.
            interest = (fac.drawn * fac.spec.annual_rate * days / fac.spec.day_count).quantize(
                CENT, rounding=decimal.ROUND_HALF_EVEN)
        if not interest:
            return
        e, c = fac.spec.entity, fac.spec.currency
        self.post(on, event_id, "INTEREST_ACCRUAL", [
            Posting(e, Account.INTEREST_EXPENSE, c, interest), Posting(e, Account.INTEREST_PAYABLE, c, -interest)],
            memo=f"{fac.spec.facility_id}: {fac.drawn} × {fac.spec.annual_rate} × {days}/{fac.spec.day_count}")
        fac.interest_payable += interest

    def draw(self, fac: Facility, amount: Decimal, on: date, event_id: str) -> str:
        self.accrue_interest(fac, on, event_id)
        e, c = fac.spec.entity, fac.spec.currency
        fac.drawn += amount
        fac.draws.append((on, amount))
        return self.post(on, event_id, "CREDIT_DRAW", [
            Posting(e, Account.CASH, c, amount, CashFlow.EXTERNAL_FUNDING), Posting(e, Account.CREDIT_DRAWN, c, -amount)],
            memo=f"{fac.spec.facility_id} from {fac.spec.provider}; drawn {fac.drawn} of {fac.spec.limit}")

    # ----------------------------------------------------------------- clearing

    def pay(self, ob: Obligation, on: date) -> list[str]:
        """Pay as much of a due obligation as unrestricted cash and facility headroom allow."""
        entries: list[str] = []
        due = ob.outstanding
        avail = self.cash(ob.debtor, ob.currency)
        if avail < due:
            fac = self.facility_for(ob.debtor, ob.currency)
            if fac and fac.spec.auto_draw and fac.headroom > 0 and on >= fac.spec.on:
                entries.append(self.draw(fac, min(due - avail, fac.headroom), on, ob.obligation_id))
                avail = self.cash(ob.debtor, ob.currency)
        amt = due if avail >= due else (avail if self.tape.allow_partial_payment else ZERO)
        if amt <= 0:
            return entries
        d, c = ob.debtor, ob.currency
        if ob.kind is ObligationKind.COLLATERAL:
            postings = [Posting(d, Account.COLLATERAL_POSTED, c, amt), Posting(d, Account.CASH, c, -amt, CashFlow.ENCUMBER)]
            self.collateral[(d, c, str(ob.creditor))] += amt
        else:
            postings = [Posting(d, _DEBTOR_ACCOUNT[ob.kind], c, amt), Posting(d, Account.CASH, c, -amt, CashFlow.PAYMENT)]
            if isinstance(ob.creditor, Entity):
                postings += [Posting(ob.creditor, Account.CASH, c, amt, CashFlow.RECEIPT),
                             Posting(ob.creditor, _CREDITOR_ACCOUNT[ob.kind], c, -amt)]
        ob.paid += amt
        ob.payments.append((on, amt))
        entries.append(self.post(on, ob.obligation_id, f"PAY_{ob.kind.value}", postings,
                                 memo=f"{d} → {ob.creditor}; {'full' if amt == due else 'partial'} payment"))
        return entries

    def clear(self, on: date) -> None:
        while True:
            due = sorted((o for o in self.obligations.values() if o.outstanding > 0 and o.due_on <= on),
                         key=lambda o: (o.due_on, o.seq))
            progressed = False
            for ob in due:
                before = ob.outstanding
                self.pay(ob, on)
                progressed |= ob.outstanding != before
            if not progressed:
                break
        for ob in self.obligations.values():
            if ob.outstanding > 0 and ob.due_on <= on:
                if ob.first_shortfall_on is None:
                    ob.first_shortfall_on = on
                ob.shortfall_days += 1
                ob.max_shortfall = max(ob.max_shortfall, ob.outstanding)

    # ----------------------------------------------------------------- snapshot

    def nav(self, entity: Entity, rate: Decimal) -> Decimal:
        with decimal.localcontext(CONTEXT):
            total = ZERO
            for (e, a, c), v in self.balances.items():
                if e is entity and a.nature in (Nature.ASSET, Nature.LIABILITY):
                    total += v * (rate if c is USD else 1)
            return total

    def snapshot(self, on: date) -> None:
        keys = [(e, c) for e in Entity for c in Currency]
        arrears: defaultdict[tuple[Entity, Currency], Decimal] = defaultdict(Decimal)
        for ob in self.obligations.values():
            if ob.outstanding > 0 and ob.due_on <= on:
                arrears[(ob.debtor, ob.currency)] += ob.outstanding
        drawn: defaultdict[tuple[Entity, Currency], Decimal] = defaultdict(Decimal)
        for f in self.facilities.values():
            drawn[(f.spec.entity, f.spec.currency)] += f.drawn
        self.snapshots.append(DaySnapshot(
            on=on, mark=self.mark,
            cash={k: self.cash(*k) for k in keys},
            flows={k: dict(self._day_flows.get(k, {})) for k in keys},
            collateral={k: self.bal(k[0], Account.COLLATERAL_POSTED, k[1]) for k in keys},
            nav_bob={e: self.nav(e, self.mark) for e in Entity},
            arrears=dict(arrears), credit_drawn=dict(drawn),
        ))
        self._day_flows = defaultdict(lambda: defaultdict(Decimal))

    def record(self, ev: Event, status: str, entries: list[str], reasons: list[str] | None = None,
               **detail: str) -> None:
        self.audit.append(AuditRecord(ev.event_id, ev.on, ev.type, status, tuple(entries), tuple(reasons or ()),
                                      detail))


# --------------------------------------------------------------------------- event handlers


def _fund_closed(book: Book, ev: Event, *entities: Entity) -> bool:
    if book.fund_closed and Entity.FUND in entities:
        book.record(ev, "REJECTED", [], ["fund closed by reserve closure"])
        return True
    return False


def _opening(book: Book, ev: Opening) -> None:
    if _fund_closed(book, ev, ev.entity):
        return
    e = book.post(ev.on, ev.event_id, "OPENING", [
        Posting(ev.entity, Account.CASH, ev.currency, ev.amount, CashFlow.EXTERNAL_FUNDING),
        Posting(ev.entity, Account.OPENING_EQUITY, ev.currency, -ev.amount)])
    book.record(ev, "POSTED", [e])


def _capital(book: Book, ev: CapitalInjection) -> None:
    if _fund_closed(book, ev, Entity.FUND):
        return
    have = book.cash(Entity.TREASURY, ev.currency)
    if have < ev.amount:
        book.record(ev, "REJECTED", [], [f"treasury {ev.currency} cash {have} < {ev.amount}"])
        return
    e = book.post(ev.on, ev.event_id, "CAPITAL_INJECTION", [
        Posting(Entity.TREASURY, Account.INVESTMENT_IN_FUND, ev.currency, ev.amount),
        Posting(Entity.TREASURY, Account.CASH, ev.currency, -ev.amount, CashFlow.PAYMENT),
        Posting(Entity.FUND, Account.CASH, ev.currency, ev.amount, CashFlow.EXTERNAL_FUNDING),
        Posting(Entity.FUND, Account.CAPITAL, ev.currency, -ev.amount)], memo=ev.authorization)
    book.investment[ev.currency] += ev.amount
    book.record(ev, "POSTED", [e], authorization=ev.authorization)


def _sale(book: Book, ev: Sale, prices: Mapping[str, PriceResult], vat_rates: Mapping[str, Decimal]) -> None:
    if ev.cost_ref is not None:
        if ev.cost_ref not in prices:
            raise SettlementError([f"{ev.event_id}: unknown S02 cost_ref {ev.cost_ref}"])
        r = prices[ev.cost_ref]
        cost, vat_rate, claim = r.net_bob_per_l, vat_rates[ev.cost_ref], r.claim
        source = f"S02 {r.sheet_id} net ({r.basis}, claim {r.claim.value})"
    else:
        cost, vat_rate = ev.compensated_cost_bob_per_l, ev.vat_rate
        claim = weakest([_EVIDENCE_CLAIM[ev.cost_evidence], Claim.SCENARIO])  # explicit VAT rate is an assumption
        source = f"explicit ({ev.cost_evidence.value})"
    book.claims_used.append(claim)
    q, p, levy = ev.litres, ev.pump_price_bob_per_l, ev.levy_bob_per_l
    with decimal.localcontext(CONTEXT):
        vat_base = p if (not levy or ev.levy_in_vat_base) else p - levy
        t = vat_rate * vat_base
        j = q * (p - t - cost)
        gross_cash, vat_total, revenue = q * p, q * t, q * (p - t)
        levy_part = q * levy
    if j and book.fund_closed:
        book.record(ev, "REJECTED", [], ["fund closed by reserve closure: no counterparty for the claim"])
        return
    entries = [book.post(ev.on, ev.event_id, "SALE", [
        Posting(Entity.IMPORTER, Account.CASH, BOB, gross_cash, CashFlow.RECEIPT),
        Posting(Entity.IMPORTER, Account.SALES_REVENUE, BOB, -revenue),
        Posting(Entity.IMPORTER, Account.VAT_OUTPUT_PAYABLE, BOB, -vat_total),
        Posting(Entity.TREASURY, Account.TAX_RECEIVABLE, BOB, vat_total),
        Posting(Entity.TREASURY, Account.TAX_REVENUE, BOB, -vat_total)],
        memo=f"{q} L at {p} BOB/L gross; VAT {vat_rate} × {vat_base}")]
    book.vat_out.append([ev.on, vat_total, False])
    oid = None
    if j:
        debtor, creditor = (Entity.IMPORTER, Entity.FUND) if j > 0 else (Entity.FUND, Entity.IMPORTER)
        a = abs(j)
        entries.append(book.post(ev.on, ev.event_id, "CLAIM_ACCRUAL", [
            Posting(debtor, Account.SETTLEMENT_EXPENSE, BOB, a), Posting(debtor, Account.CLAIM_PAYABLE, BOB, -a),
            Posting(creditor, Account.CLAIM_RECEIVABLE, BOB, a), Posting(creditor, Account.SETTLEMENT_INCOME, BOB, -a)],
            memo=f"J = {q} × ({p} − {t} − {cost}) = {j}; levy part {levy_part} inside J"))
        ob = book.obligation(ObligationKind.CLAIM, debtor, creditor, BOB, a, ev.on,
                             ev.on + timedelta(days=ev.settlement_lag_days), ev.event_id,
                             j=str(j), levy_part=str(levy_part))
        oid = ob.obligation_id
    book.sales.append(SaleRecord(ev.event_id, ev.on, q, p, t, cost, levy, ev.levy_in_vat_base, j, levy_part,
                                 source, claim, oid))
    book.record(ev, "POSTED", entries, claim_j=str(j), vat_per_l=str(t), compensated_cost=str(cost),
                cost_source=source, **({"obligation": oid} if oid else {}))


def _purchase(book: Book, ev: Purchase) -> None:
    if _fund_closed(book, ev, ev.entity):
        return
    with decimal.localcontext(CONTEXT):
        total = ev.net_amount + ev.input_vat_bob
    postings = [Posting(ev.entity, Account.PURCHASE_COST, ev.currency, ev.net_amount),
                Posting(ev.entity, Account.VAT_INPUT_CREDIT, ev.currency, ev.input_vat_bob),
                Posting(ev.entity, Account.TRADE_PAYABLE, ev.currency, -total)]
    if ev.input_vat_bob:
        postings += [Posting(Entity.TREASURY, Account.TAX_REVENUE, BOB, ev.input_vat_bob),
                     Posting(Entity.TREASURY, Account.TAX_RECEIVABLE, BOB, -ev.input_vat_bob)]
        book.vat_in.append([ev.on, ev.input_vat_bob, False])
    e = book.post(ev.on, ev.event_id, "PURCHASE", postings, memo=f"invoice from {ev.supplier}, due {ev.due}")
    ob = book.obligation(ObligationKind.TRADE, ev.entity, ev.supplier, ev.currency, total, ev.on, ev.due, ev.event_id)
    book.record(ev, "POSTED", [e], obligation=ob.obligation_id)


def _fx_trade(book: Book, ev: FxTrade) -> None:
    if _fund_closed(book, ev, ev.entity):
        return
    e, usd = ev.entity, ev.usd_amount
    with decimal.localcontext(CONTEXT):
        bob = usd * ev.bob_per_usd
    if ev.buy is USD:
        need, have = bob + ev.fee_bob, book.cash(e, BOB)
        if have < need:
            book.record(ev, "REJECTED", [], [f"{e} BOB cash {have} < {need} (amount + fee)"])
            return
        legs = [Posting(e, Account.CASH, USD, usd, CashFlow.CONVERSION_IN), Posting(e, Account.FX_POSITION, USD, -usd),
                Posting(e, Account.FX_POSITION, BOB, bob), Posting(e, Account.CASH, BOB, -bob, CashFlow.CONVERSION_OUT)]
    else:
        have = book.cash(e, USD)
        if have < usd or book.cash(e, BOB) + bob < ev.fee_bob:
            book.record(ev, "REJECTED", [], [f"{e} USD cash {have} < {usd} or fee not covered"])
            return
        legs = [Posting(e, Account.CASH, USD, -usd, CashFlow.CONVERSION_OUT), Posting(e, Account.FX_POSITION, USD, usd),
                Posting(e, Account.FX_POSITION, BOB, -bob), Posting(e, Account.CASH, BOB, bob, CashFlow.CONVERSION_IN)]
    # Linked legs and the fee in one entry: the fee is an expense, not part of the rate.
    legs += [Posting(e, Account.FX_FEE, BOB, ev.fee_bob), Posting(e, Account.CASH, BOB, -ev.fee_bob, CashFlow.PAYMENT)]
    j = book.post(ev.on, ev.event_id, "FX_TRADE", legs, trade=(usd, ev.bob_per_usd),
                  memo=f"buy {ev.buy}: {usd} USD at {ev.bob_per_usd} = {bob} BOB; fee {ev.fee_bob} BOB to {ev.provider}")
    book.record(ev, "POSTED", [j], bob_leg=str(bob), usd_leg=str(usd), fee_bob=str(ev.fee_bob))


def _fx_mark(book: Book, ev: FxMark) -> None:
    old = book.mark
    with decimal.localcontext(CONTEXT):
        for e in Entity:
            pos = sum((v for (en, a, c), v in book.balances.items()
                       if en is e and c is USD and a.nature in (Nature.ASSET, Nature.LIABILITY)), ZERO)
            if pos:
                book.valuations.append(Valuation(ev.on, ev.event_id, e, pos, old, ev.bob_per_usd,
                                                 pos * (ev.bob_per_usd - old)))
    book.marks.append(ev)
    book.record(ev, "POSTED", [], ["valuation memo only; no journal cash entry"], old=str(old), new=str(ev.bob_per_usd))


def _collateral_call(book: Book, ev: CollateralCall) -> None:
    if _fund_closed(book, ev, ev.entity):
        return
    ob = book.obligation(ObligationKind.COLLATERAL, ev.entity, ev.counterparty, ev.currency, ev.amount, ev.on, ev.on,
                         ev.event_id)
    book.record(ev, "POSTED", [], ["memo obligation; paid into COLLATERAL_POSTED when cash allows"],
                obligation=ob.obligation_id)


def _collateral_release(book: Book, ev: CollateralRelease) -> None:
    key = (ev.entity, ev.currency, ev.counterparty)
    if book.collateral[key] < ev.amount:
        book.record(ev, "REJECTED", [], [f"only {book.collateral[key]} posted with {ev.counterparty}"])
        return
    book.collateral[key] -= ev.amount
    e = book.post(ev.on, ev.event_id, "COLLATERAL_RELEASE", [
        Posting(ev.entity, Account.CASH, ev.currency, ev.amount, CashFlow.RELEASE),
        Posting(ev.entity, Account.COLLATERAL_POSTED, ev.currency, -ev.amount)])
    book.record(ev, "POSTED", [e])


def _vat_declaration(book: Book, ev: VatDeclaration) -> None:
    if ev.entity is not Entity.IMPORTER:
        raise SettlementError([f"{ev.event_id}: only IMPORTER sales carry VAT in S03"])
    with decimal.localcontext(CONTEXT):
        out = sum((r[1] for r in book.vat_out if not r[2] and r[0] <= ev.period_end), ZERO)
        inp = sum((r[1] for r in book.vat_in if not r[2] and r[0] <= ev.period_end), ZERO)
        available = inp + book.vat_carry
        used = min(out, available)
        net = out - used
        carry = available - used
    for r in book.vat_out + book.vat_in:
        if r[0] <= ev.period_end:
            r[2] = True
    book.vat_carry = carry
    entries = []
    if out:
        entries.append(book.post(ev.on, ev.event_id, "VAT_DECLARATION", [
            Posting(ev.entity, Account.VAT_OUTPUT_PAYABLE, BOB, out),
            Posting(ev.entity, Account.VAT_INPUT_CREDIT, BOB, -used),
            Posting(ev.entity, Account.VAT_DUE, BOB, -net)],
            memo=f"output {out} − credits used {used} = {net}; credit carried {carry}"))
    oid = None
    if net:
        oid = book.obligation(ObligationKind.VAT, ev.entity, Entity.TREASURY, BOB, net, ev.on, ev.due,
                              ev.event_id, period_end=str(ev.period_end)).obligation_id
    rec = {"event_id": ev.event_id, "period_end": str(ev.period_end), "declared_on": str(ev.on), "due": str(ev.due),
           "output_vat": str(out), "input_credit": str(inp), "credit_used": str(used), "net_due": str(net),
           "credit_carried": str(carry), "obligation": oid or ""}
    book.vat_declarations.append(rec)
    book.record(ev, "POSTED", entries, **{k: v for k, v in rec.items() if k != "event_id"})


def _facility(book: Book, ev: CreditFacility) -> None:
    if _fund_closed(book, ev, ev.entity):
        return
    if ev.facility_id in book.facilities or book.facility_for(ev.entity, ev.currency):
        raise SettlementError([f"{ev.event_id}: one facility per entity and currency ({ev.facility_id})"])
    book.facilities[ev.facility_id] = Facility(ev, accrued_to=ev.on)
    book.record(ev, "POSTED", [], ["facility registered; draws only on shortfall (auto_draw) and within limit"],
                limit=str(ev.limit), provider=ev.provider, authorization=ev.authorization)


def _repay(book: Book, ev: CreditRepay) -> None:
    fac = book.facilities.get(ev.facility_id)
    if fac is None:
        raise SettlementError([f"{ev.event_id}: unknown facility {ev.facility_id}"])
    book.accrue_interest(fac, ev.on, ev.event_id)
    e, c = fac.spec.entity, fac.spec.currency
    if ev.principal > fac.drawn:
        book.record(ev, "REJECTED", [], [f"principal {ev.principal} > drawn {fac.drawn}"])
        return
    with decimal.localcontext(CONTEXT):
        need = fac.interest_payable + ev.principal
    if book.cash(e, c) < need:
        book.record(ev, "REJECTED", [], [f"{e} {c} cash {book.cash(e, c)} < interest + principal {need}"])
        return
    interest = fac.interest_payable
    j = book.post(ev.on, ev.event_id, "CREDIT_REPAY", [
        Posting(e, Account.INTEREST_PAYABLE, c, interest), Posting(e, Account.CASH, c, -interest, CashFlow.PAYMENT),
        Posting(e, Account.CREDIT_DRAWN, c, ev.principal),
        Posting(e, Account.CASH, c, -ev.principal, CashFlow.EXTERNAL_FUNDING)],
        memo=f"{fac.spec.facility_id}: interest {interest} to {fac.spec.provider}, principal {ev.principal}")
    fac.interest_paid += interest
    fac.interest_payable = ZERO
    fac.drawn -= ev.principal
    book.record(ev, "POSTED", [j], interest=str(interest), principal=str(ev.principal))


def _write_off(book: Book, ev: WriteOff) -> None:
    ob = book.obligations.get(ev.obligation_id)
    if ob is None:
        raise SettlementError([f"{ev.event_id}: unknown obligation {ev.obligation_id}"])
    if ev.amount > ob.outstanding:
        book.record(ev, "REJECTED", [], [f"write-off {ev.amount} > outstanding {ob.outstanding}"])
        return
    d, c = ob.debtor, ob.currency
    postings = []
    if _DEBTOR_ACCOUNT[ob.kind]:
        postings += [Posting(d, _DEBTOR_ACCOUNT[ob.kind], c, ev.amount), Posting(d, Account.WRITEOFF_GAIN, c, -ev.amount)]
    if isinstance(ob.creditor, Entity) and _CREDITOR_ACCOUNT[ob.kind]:
        postings += [Posting(ob.creditor, Account.WRITEOFF_LOSS, c, ev.amount),
                     Posting(ob.creditor, _CREDITOR_ACCOUNT[ob.kind], c, -ev.amount)]
    entries = [book.post(ev.on, ev.event_id, "WRITE_OFF", postings, memo=ev.authorization)] if postings else []
    ob.written_off += ev.amount
    book.record(ev, "POSTED", entries, obligation=ob.obligation_id, authorization=ev.authorization)


def _closure(book: Book, ev: ReserveClosure) -> None:
    if book.fund_closed:
        book.record(ev, "REJECTED", [], ["fund already closed"])
        return
    reasons = []
    for ob in book.obligations.values():
        if ob.outstanding and Entity.FUND in (ob.debtor, ob.creditor):
            reasons.append(f"{ob.obligation_id} outstanding {ob.outstanding} {ob.currency} "
                           f"({'owed by' if ob.debtor is Entity.FUND else 'owed to'} the fund, due {ob.due_on})")
    for fac in book.facilities.values():
        if fac.spec.entity is Entity.FUND:
            book.accrue_interest(fac, ev.on, ev.event_id)
            if fac.drawn or fac.interest_payable:
                reasons.append(f"{fac.spec.facility_id}: drawn {fac.drawn}, interest {fac.interest_payable}")
    for c in Currency:
        if book.bal(Entity.FUND, Account.COLLATERAL_POSTED, c):
            reasons.append(f"collateral posted {book.bal(Entity.FUND, Account.COLLATERAL_POSTED, c)} {c}")
    if reasons:
        book.record(ev, "BLOCKED", [], reasons)
        return
    entries, detail = [], {}
    with decimal.localcontext(CONTEXT):
        for c in Currency:
            cash, inv = book.cash(Entity.FUND, c), book.investment[c]
            if not cash and not inv:
                continue
            result = cash - inv
            entries.append(book.post(ev.on, ev.event_id, "RESERVE_CLOSURE", [
                Posting(Entity.FUND, Account.CAPITAL, c, cash),
                Posting(Entity.FUND, Account.CASH, c, -cash, CashFlow.EXTERNAL_FUNDING),
                Posting(Entity.TREASURY, Account.CASH, c, cash, CashFlow.RECEIPT),
                Posting(Entity.TREASURY, Account.INVESTMENT_IN_FUND, c, -inv),
                Posting(Entity.TREASURY, Account.FUND_RESULT, c, -result)],
                memo=f"return {cash} {c} against seed {inv}; result {result}"))
            detail[f"returned_{c.value}"] = str(cash)
            detail[f"seed_{c.value}"] = str(inv)
            detail[f"result_{c.value}"] = str(result)
            book.investment[c] = ZERO
    book.closure = {"on": str(ev.on), "event_id": ev.event_id, "authorization": ev.authorization, **detail}
    book.record(ev, "POSTED", entries, authorization=ev.authorization, **detail)


# --------------------------------------------------------------------------- driver


def _month_end(d: date) -> bool:
    return d.day == calendar.monthrange(d.year, d.month)[1]


def settle(tape: EventTape, prices: Mapping[str, PriceResult] | None = None,
           vat_rates: Mapping[str, Decimal] | None = None) -> Book:
    """Replay a tape. ``prices``/``vat_rates`` map S02 sheet IDs to results and their tax rule's VAT rate."""
    with decimal.localcontext(CONTEXT):
        return _settle(tape, prices or {}, vat_rates or {})


def _settle(tape: EventTape, prices: Mapping[str, PriceResult], vat_rates: Mapping[str, Decimal]) -> Book:
    book = Book(tape)
    book.marks.append(tape.mark)
    by_day: defaultdict[date, list[Event]] = defaultdict(list)
    for ev in tape.events:
        by_day[ev.on].append(ev)
    handlers = {
        "OPENING": _opening, "CAPITAL_INJECTION": _capital, "PURCHASE": _purchase, "FX_TRADE": _fx_trade,
        "FX_MARK": _fx_mark, "COLLATERAL_CALL": _collateral_call, "COLLATERAL_RELEASE": _collateral_release,
        "VAT_DECLARATION": _vat_declaration, "CREDIT_FACILITY": _facility, "CREDIT_REPAY": _repay,
        "WRITE_OFF": _write_off, "RESERVE_CLOSURE": _closure,
    }
    d = tape.start
    while d <= tape.end:
        for ev in by_day.get(d, ()):
            if isinstance(ev, Sale):
                _sale(book, ev, prices, vat_rates)
            else:
                handlers[ev.type](book, ev)
        book.clear(d)
        if _month_end(d) or d == tape.end:
            for fac in book.facilities.values():
                book.accrue_interest(fac, d, f"ACCRUAL-{d.isoformat()}")
        book.snapshot(d)
        d += timedelta(days=1)
    return book


def claim_label(book: Book) -> Claim:
    """Weakest of the tape's evidence, the S02 costs used and every marking rate."""
    parts = [_EVIDENCE_CLAIM[book.tape.evidence_class], *book.claims_used,
             *(_EVIDENCE_CLAIM[m.evidence_class] for m in book.marks)]
    return weakest(parts)


__all__ = ["Book", "JournalEntry", "Obligation", "ObligationKind", "ObligationState", "Posting", "SettlementError",
           "claim_label", "settle", "EvidenceClass"]
