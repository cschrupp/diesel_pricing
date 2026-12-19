"""S03 typed contracts: entities, accounts, journal postings and the realized event tape.

Design: R2 §4.2 ("Settlement boundary and two ledgers") and SLICES.md §S03 as amended by R2-A1;
decision D03 (daily BOB/USD, accrual/payable and cleared cash, finite external funding).

Amounts are exact ``Decimal`` in the currency of the account; nothing is rounded to cents
(settlement precision and cent allocation are open questions for the tax reviewer). Dates
are Bolivian calendar days (America/La_Paz); within a day, events run in tape order and then
due obligations clear (see :mod:`bdpl.ledger.engine`).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident
from bdpl.pricing.contracts import Currency, FxKind, _Frozen

Amount = Annotated[Decimal, Field(gt=0, allow_inf_nan=False)]
NonNeg = Annotated[Decimal, Field(ge=0, allow_inf_nan=False)]
Rate = Annotated[Decimal, Field(gt=0, allow_inf_nan=False)]


class Entity(StrEnum):
    """Entities inside the settlement boundary, each with its own books (R2 §4.2).

    Consumers, suppliers, FX providers and credit providers are outside the boundary; they
    appear only as named counterparties.
    """

    FUND = "FUND"  # stabilization fund (smoothing account)
    IMPORTER = "IMPORTER"  # regulated importers/distributors, aggregated
    TREASURY = "TREASURY"  # general fiscal account


class Nature(StrEnum):
    ASSET = "ASSET"
    LIABILITY = "LIABILITY"
    EQUITY = "EQUITY"
    INCOME = "INCOME"
    EXPENSE = "EXPENSE"


class Account(StrEnum):
    CASH = "CASH"  # unrestricted cleared cash
    COLLATERAL_POSTED = "COLLATERAL_POSTED"  # encumbered: an asset, never spendable
    CLAIM_RECEIVABLE = "CLAIM_RECEIVABLE"  # settlement claim owed to this entity
    CLAIM_PAYABLE = "CLAIM_PAYABLE"  # settlement claim owed by this entity
    TRADE_PAYABLE = "TRADE_PAYABLE"  # supplier invoices
    VAT_OUTPUT_PAYABLE = "VAT_OUTPUT_PAYABLE"  # gross VAT on sales, not yet declared
    VAT_INPUT_CREDIT = "VAT_INPUT_CREDIT"  # input VAT credit: an offset, never cash
    VAT_DUE = "VAT_DUE"  # declared net VAT owed to the treasury
    TAX_RECEIVABLE = "TAX_RECEIVABLE"  # treasury: net VAT accrued, not yet collected
    CREDIT_DRAWN = "CREDIT_DRAWN"
    INTEREST_PAYABLE = "INTEREST_PAYABLE"
    INVESTMENT_IN_FUND = "INVESTMENT_IN_FUND"  # treasury: seed capital at cost
    FX_POSITION = "FX_POSITION"  # currency trading account: links the two legs of a conversion
    OPENING_EQUITY = "OPENING_EQUITY"
    CAPITAL = "CAPITAL"  # fund: contributed capital (reserve inception) less returns
    SALES_REVENUE = "SALES_REVENUE"  # net of VAT
    SETTLEMENT_INCOME = "SETTLEMENT_INCOME"
    SETTLEMENT_EXPENSE = "SETTLEMENT_EXPENSE"
    PURCHASE_COST = "PURCHASE_COST"  # no inventory before S04: purchases are expensed
    FX_FEE = "FX_FEE"
    INTEREST_EXPENSE = "INTEREST_EXPENSE"
    TAX_REVENUE = "TAX_REVENUE"  # treasury: net VAT on accrual
    FUND_RESULT = "FUND_RESULT"  # treasury: closure proceeds less seed capital
    WRITEOFF_GAIN = "WRITEOFF_GAIN"
    WRITEOFF_LOSS = "WRITEOFF_LOSS"

    @property
    def nature(self) -> Nature:
        return _NATURE[self]


_NATURE = {
    **dict.fromkeys(
        [Account.CASH, Account.COLLATERAL_POSTED, Account.CLAIM_RECEIVABLE, Account.VAT_INPUT_CREDIT,
         Account.TAX_RECEIVABLE, Account.INVESTMENT_IN_FUND], Nature.ASSET),
    **dict.fromkeys(
        [Account.CLAIM_PAYABLE, Account.TRADE_PAYABLE, Account.VAT_OUTPUT_PAYABLE, Account.VAT_DUE,
         Account.CREDIT_DRAWN, Account.INTEREST_PAYABLE], Nature.LIABILITY),
    **dict.fromkeys([Account.FX_POSITION, Account.OPENING_EQUITY, Account.CAPITAL], Nature.EQUITY),
    **dict.fromkeys([Account.SALES_REVENUE, Account.SETTLEMENT_INCOME, Account.TAX_REVENUE, Account.FUND_RESULT,
                     Account.WRITEOFF_GAIN], Nature.INCOME),
    **dict.fromkeys([Account.SETTLEMENT_EXPENSE, Account.PURCHASE_COST, Account.FX_FEE, Account.INTEREST_EXPENSE,
                     Account.WRITEOFF_LOSS], Nature.EXPENSE),
}
assert set(_NATURE) == set(Account)


class CashFlow(StrEnum):
    """Why unrestricted cash moved; the terms of R2 §4.2's cash identity."""

    RECEIPT = "RECEIPT"
    PAYMENT = "PAYMENT"
    CONVERSION_IN = "CONVERSION_IN"
    CONVERSION_OUT = "CONVERSION_OUT"
    EXTERNAL_FUNDING = "EXTERNAL_FUNDING"  # opening balance, seed capital, credit draw (and its repayment)
    ENCUMBER = "ENCUMBER"  # cash posted as collateral
    RELEASE = "RELEASE"  # collateral returned


# --------------------------------------------------------------------------- events


class _Event(_Frozen):
    event_id: Ident
    on: date
    note: str = ""


class Opening(_Event):
    type: Literal["OPENING"] = "OPENING"
    entity: Entity
    currency: Currency
    amount: Amount


class CapitalInjection(_Event):
    """Reserve inception: seed capital from the treasury to the fund (voluntary; rejected without cash)."""

    type: Literal["CAPITAL_INJECTION"] = "CAPITAL_INJECTION"
    currency: Currency
    amount: Amount
    authorization: str = Field(min_length=1)


class Sale(_Event):
    """Eligible litres sold at the posted gross pump price; the claim accrues on the sale (not on delivery).

    ``J = q × (P − T − C)``. Positive J is owed by importers to the fund, negative J by the fund
    to importers. A levy included in ``P`` is inside J already: it is split out for reporting
    only and never received a second time (E16). VAT is inclusive: ``T = vat_rate × (P − levy)``
    when the levy is outside the VAT base, ``vat_rate × P`` when inside.
    """

    type: Literal["SALE"] = "SALE"
    litres: Amount
    pump_price_bob_per_l: Amount
    cost_ref: Ident | None = None  # S02 sheet: compensated net cost and tax rule
    compensated_cost_bob_per_l: NonNeg | None = None
    vat_rate: Decimal | None = Field(default=None, ge=0, lt=1)
    cost_evidence: EvidenceClass | None = None
    levy_bob_per_l: NonNeg = Decimal(0)
    levy_in_vat_base: bool | None = None
    settlement_lag_days: int = Field(ge=0, le=366)

    @model_validator(mode="after")
    def _one_cost_source(self) -> Sale:
        explicit = (self.compensated_cost_bob_per_l, self.vat_rate, self.cost_evidence)
        if self.cost_ref is not None:
            if any(v is not None for v in explicit):
                raise ValueError("give cost_ref (an S02 sheet) or explicit cost, VAT rate and evidence, not both")
        elif any(v is None for v in explicit):
            raise ValueError("without cost_ref, compensated_cost_bob_per_l, vat_rate and cost_evidence are required")
        if self.levy_bob_per_l and self.levy_in_vat_base is None:
            raise ValueError("a levy needs levy_in_vat_base: its tax treatment must be explicit (E16)")
        return self


class Purchase(_Event):
    """A supplier invoice (BOB or USD) owed by an entity, payable on ``due``. Input VAT only in BOB."""

    type: Literal["PURCHASE"] = "PURCHASE"
    entity: Entity
    supplier: str = Field(min_length=1)
    currency: Currency
    net_amount: Amount
    input_vat_bob: NonNeg = Decimal(0)
    due: date

    @model_validator(mode="after")
    def _vat(self) -> Purchase:
        if self.input_vat_bob and self.currency is not Currency.BOB:
            raise ValueError("input VAT is a BOB credit; record a USD invoice without it")
        if self.due < self.on:
            raise ValueError("due date before invoice date")
        return self


class FxTrade(_Event):
    """A conversion at an executable rate; two linked legs plus an explicit fee (E18)."""

    type: Literal["FX_TRADE"] = "FX_TRADE"
    entity: Entity
    buy: Currency
    usd_amount: Amount
    bob_per_usd: Rate
    fee_bob: NonNeg = Decimal(0)
    provider: str = Field(min_length=1)

    @model_validator(mode="after")
    def _rate(self) -> FxTrade:
        if self.bob_per_usd < 1:
            raise ValueError("BOB/USD rate < 1 looks inverted")
        return self


class FxMark(_Event):
    """Marking rate for valuation. A valuation change is never cash (E18)."""

    type: Literal["FX_MARK"] = "FX_MARK"
    bob_per_usd: Rate
    kind: FxKind
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)


class CollateralCall(_Event):
    """Cash to be posted as collateral (e.g. margin) on ``on``; unmet calls stay outstanding."""

    type: Literal["COLLATERAL_CALL"] = "COLLATERAL_CALL"
    entity: Entity
    currency: Currency
    amount: Amount
    counterparty: str = Field(min_length=1)


class CollateralRelease(_Event):
    type: Literal["COLLATERAL_RELEASE"] = "COLLATERAL_RELEASE"
    entity: Entity
    currency: Currency
    amount: Amount
    counterparty: str = Field(min_length=1)


class VatDeclaration(_Event):
    """Declare net VAT for sales and purchases on or before ``period_end``; payable on ``due``."""

    type: Literal["VAT_DECLARATION"] = "VAT_DECLARATION"
    entity: Entity = Entity.IMPORTER
    period_end: date
    due: date

    @model_validator(mode="after")
    def _dates(self) -> VatDeclaration:
        if not (self.period_end <= self.on <= self.due):
            raise ValueError("need period_end <= declaration date <= due")
        return self


class CreditFacility(_Event):
    """A finite, authorized credit line: limit, provider, cost and whether shortfalls draw on it."""

    type: Literal["CREDIT_FACILITY"] = "CREDIT_FACILITY"
    facility_id: Ident
    entity: Entity
    currency: Currency
    limit: Amount
    annual_rate: NonNeg
    day_count: Literal[360, 365] = 360
    provider: str = Field(min_length=1)
    authorization: str = Field(min_length=1)
    auto_draw: bool = True


class CreditRepay(_Event):
    """Pay accrued interest, then ``principal``; rejected if unrestricted cash is short."""

    type: Literal["CREDIT_REPAY"] = "CREDIT_REPAY"
    facility_id: Ident
    principal: NonNeg


class WriteOff(_Event):
    """Authorized write-off of an outstanding obligation; there is no other way to drop one."""

    type: Literal["WRITE_OFF"] = "WRITE_OFF"
    obligation_id: str = Field(min_length=1)
    amount: Amount
    authorization: str = Field(min_length=1)


class ReserveClosure(_Event):
    """Wind the fund down: return all cash to the treasury. Blocked while anything is outstanding."""

    type: Literal["RESERVE_CLOSURE"] = "RESERVE_CLOSURE"
    authorization: str = Field(min_length=1)


Event = Annotated[
    Opening | CapitalInjection | Sale | Purchase | FxTrade | FxMark | CollateralCall | CollateralRelease
    | VatDeclaration | CreditFacility | CreditRepay | WriteOff | ReserveClosure,
    Field(discriminator="type"),
]


class ClearingOrder(StrEnum):
    """How due obligations queue for cash on a day (R2 §4.2 "actual clearing order")."""

    DUE_THEN_ID = "DUE_THEN_ID"  # oldest due first, then accrual order


class EventTape(_Frozen):
    """Realized events for one settlement book, from ``start`` to ``end`` inclusive."""

    schema_version: Literal[1] = 1
    tape_id: Ident
    title: str = Field(min_length=1)
    evidence_class: EvidenceClass
    start: date
    end: date
    mark: FxMark  # opening marking rate
    allow_partial_payment: bool = True
    clearing_order: ClearingOrder = ClearingOrder.DUE_THEN_ID
    events: tuple[Event, ...]
    source_note: str = ""

    @model_validator(mode="after")
    def _ordered(self) -> EventTape:
        if self.end < self.start:
            raise ValueError("end before start")
        ids = [e.event_id for e in self.events]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate event_id")
        for e in self.events:
            if not self.start <= e.on <= self.end:
                raise ValueError(f"{e.event_id}: date {e.on} outside tape {self.start}..{self.end}")
        if any(b.on < a.on for a, b in zip(self.events, self.events[1:])):
            raise ValueError("events must be in date order (same-day events run in tape order)")
        return self
