"""S09 typed contracts: hedge account tapes, mandates, money programmes and the experiment plan.

Design: R2 §8.1 (hedge experiment and custody constraints), SLICES.md §S09, E50-E54, CHV-06, CHV-07 and
the hedge parts of GEO-08 and GEO-09. The hedge account is a separate USD account: it is not the
stabilization fund and its money is never mixed with it. Money leaves it only through dated transfers.

Every option or forward price here is HYPOTHETICAL. No market quote is held.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident
from bdpl.data.normalize import LITRES_PER_US_GALLON
from bdpl.pricing.contracts import _Frozen
from bdpl.scenarios.contracts import StressTape

CONTRACT_L = 42_000 * LITRES_PER_US_GALLON  # NY Harbor ULSD futures contract [R21]: 158,987.294928 L
Money = Annotated[Decimal, Field(gt=0, allow_inf_nan=False)]
NonNeg = Annotated[Decimal, Field(ge=0, allow_inf_nan=False)]
Share = Annotated[float, Field(ge=0, le=1)]
PosF = Annotated[float, Field(gt=0, allow_inf_nan=False)]
NonNegF = Annotated[float, Field(ge=0, allow_inf_nan=False)]


class Instrument(StrEnum):
    FUTURES = "FUTURES"  # long: gains and losses are paid in cash at every mark
    CALL = "CALL"  # bought: premium up front, never a further payment
    COLLAR = "COLLAR"  # bought call and sold put: cheaper, but the put is an obligation with collateral


# --------------------------------------------------------------------------- hedge account tape (exact engine)


class _Event(_Frozen):
    event_id: Ident
    on: date
    note: str = ""


class Fund(_Event):
    """Capital placed in the hedge account. ``source`` says whose money it is (CHV-07)."""

    type: Literal["FUND"] = "FUND"
    usd: Money
    source: Literal["FISCAL_USD", "INTERNAL_LEVY", "OTHER"]
    authorization: str = Field(min_length=1)


class Facility(_Event):
    """A finite contingent credit line. ``available: false`` records one that was sought and is not there."""

    type: Literal["FACILITY"] = "FACILITY"
    limit_usd: Money
    annual_rate: NonNeg
    commitment_rate: NonNeg  # yearly, on the undrawn part
    maturity: date
    provider: str = Field(min_length=1)
    authorization: str = Field(min_length=1)
    available: bool = True


class Exposure(_Event):
    """Documented expected USD import volume for one month. A later record for the same month replaces it."""

    type: Literal["EXPOSURE"] = "EXPOSURE"
    month: date
    litres: NonNeg
    document: str = Field(min_length=1)


class Open(_Event):
    """One hedge trade. Prices are USD per litre on the hedge benchmark; quantity in whole contracts."""

    type: Literal["OPEN"] = "OPEN"
    trade_id: Ident
    instrument: Instrument
    contracts: Annotated[int, Field(ge=1)]
    covers: date  # month whose imports it covers; it expires on the first day
    forward: Money
    call_strike: Money | None = None
    put_strike: Money | None = None
    premium_usd_per_l: Decimal = Decimal(0)  # net; negative when the sold put is worth more
    fee_usd: NonNeg = Decimal(0)
    call_value: NonNeg = Decimal(0)  # fair value per litre when opened, without the seller's loading: sets the first collateral
    put_value: NonNeg = Decimal(0)
    counterparty: str = Field(min_length=1)
    quote_class: Literal["HYPOTHETICAL"] = "HYPOTHETICAL"

    @model_validator(mode="after")
    def _legs(self) -> Open:
        want = {Instrument.FUTURES: (False, False), Instrument.CALL: (True, False), Instrument.COLLAR: (True, True)}[self.instrument]
        if (self.call_strike is not None, self.put_strike is not None) != want:
            raise ValueError(f"{self.trade_id}: a {self.instrument} needs strikes (call, put) = {want}")
        if self.put_strike is not None and self.put_strike >= self.call_strike:
            raise ValueError(f"{self.trade_id}: the put strike must be below the call strike")
        if self.instrument is Instrument.FUTURES and self.premium_usd_per_l:
            raise ValueError(f"{self.trade_id}: a futures contract has no premium")
        if self.covers <= self.on:
            raise ValueError(f"{self.trade_id}: covers a month that already began")
        return self


class Close(_Event):
    """Sell a position before expiry at the mark in force. A roll is a close and a new open."""

    type: Literal["CLOSE"] = "CLOSE"
    trade_id: Ident
    fee_usd: NonNeg = Decimal(0)


class LegValue(_Frozen):
    trade_id: Ident
    forward: Money
    call: NonNeg = Decimal(0)  # value per litre of the bought call
    put: NonNeg = Decimal(0)  # value per litre of the sold put


class Mark(_Event):
    """Prices of the day: the hedge benchmark, and each open trade's forward and option values."""

    type: Literal["MARK"] = "MARK"
    benchmark: Money
    values: tuple[LegValue, ...] = ()


class Transfer(_Event):
    """USD sold for BOB at the executable rate and handed to the stabilization fund: two linked legs."""

    type: Literal["TRANSFER"] = "TRANSFER"
    usd: Money
    bob_per_usd: Money
    purpose: Literal["CLAIMS", "IMPORTS"]


class TopUp(_Event):
    """BOB offered for USD. Only ``usd_available`` is sold that day, whatever BOB is on hand (GEO-09)."""

    type: Literal["TOP_UP"] = "TOP_UP"
    bob: Money
    bob_per_usd: Money
    usd_available: NonNeg
    authorization: str = Field(min_length=1)


class CounterpartyDefault(_Event):
    """The seller of the options fails: open trades are void, and a share of what it owes is paid later."""

    type: Literal["COUNTERPARTY_DEFAULT"] = "COUNTERPARTY_DEFAULT"
    counterparty: str = Field(min_length=1)
    recovery: Annotated[Decimal, Field(ge=0, le=1)]
    recovery_on: date


Event = Annotated[Fund | Facility | Exposure | Open | Close | Mark | Transfer | TopUp | CounterpartyDefault, Field(discriminator="type")]


class MarginTerms(_Frozen):
    """Collateral for futures and sold puts. Assumed: exchanges set and change these."""

    initial_rate: NonNeg  # share of the notional at the current forward
    haircut: Annotated[Decimal, Field(ge=0, lt=1)] = Decimal(0)  # part of posted collateral that does not count


class HedgeTape(_Frozen):
    schema_version: Literal[1] = 1
    tape_id: Ident
    title: str = Field(min_length=1)
    start: date
    end: date
    margin: MarginTerms
    max_cover: Annotated[Decimal, Field(gt=0, le=1)] = Decimal(1)  # share of documented exposure that may be hedged
    payout_lag_days: Annotated[int, Field(ge=0, le=120)]
    events: tuple[Event, ...]
    note: str = ""

    @model_validator(mode="after")
    def _ordered(self) -> HedgeTape:
        ids = [e.event_id for e in self.events]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate event_id")
        if any(b.on < a.on for a, b in zip(self.events, self.events[1:])):
            raise ValueError("events must be in date order")
        if any(not self.start <= e.on <= self.end for e in self.events):
            raise ValueError("an event is outside the tape")
        return self


# --------------------------------------------------------------------------- programmes


class Mandate(_Frozen):
    """What the hedge account may do. It buys cover for documented imports only, and never sells calls."""

    instrument: Instrument
    cover: Annotated[float, Field(gt=0, le=1)]  # share of the month's expected imports
    months_ahead: Annotated[int, Field(ge=1, le=12)]
    call_above: NonNegF = 0.0  # call strike this share above the forward
    put_below: Annotated[float, Field(gt=0, lt=1)] | None = None
    loading: NonNegF  # seller's margin over the fair value; it also cheapens the put we sell
    payout_lag_days: Annotated[int, Field(ge=1, le=120)] = 5
    seller_fails_above_usd: PosF | None = None  # stress: the seller fails when it owes more than this in one month

    @model_validator(mode="after")
    def _legs(self) -> Mandate:
        if (self.instrument is Instrument.COLLAR) != (self.put_below is not None):
            raise ValueError("put_below belongs to a collar, and a collar needs it")
        if self.instrument is Instrument.FUTURES and (self.call_above or self.loading):
            raise ValueError("futures have no strike and no option loading")
        if self.instrument is not Instrument.CALL and self.seller_fails_above_usd:
            raise ValueError("the seller-failure stress is for bought calls")
        return self


class Place(StrEnum):
    """Where the same extra money is put."""

    NOWHERE = "NOWHERE"  # S08 as accepted: no extra money
    FUND_BOB = "FUND_BOB"  # bolivianos in the stabilization fund
    IMPORTER_BOB = "IMPORTER_BOB"  # bolivianos as the importer's working capital
    USD = "USD"  # dollars in the separate account


class Programme(_Frozen):
    programme_id: Ident
    title: str = Field(min_length=1)
    place: Place
    mandate: Mandate | None = None
    from_reserves: bool = True  # with a reserves model: the dollars come out of the central bank's
    core: bool = False  # also run in the other conditions and crises

    @model_validator(mode="after")
    def _money(self) -> Programme:
        if self.mandate and self.place is not Place.USD:
            raise ValueError("a hedge needs its own USD account")
        return self


class QuoteSpec(_Frozen):
    """Hypothetical quotes: the average payoff over separate pricing paths of the base condition, plus a loading."""

    paths: Annotated[int, Field(ge=500)]
    windows: Annotated[int, Field(ge=1, le=60)]  # start months pooled per path
    quote_class: Literal["HYPOTHETICAL"] = "HYPOTHETICAL"
    note: str = Field(min_length=1)


class Terms(_Frozen):
    """Common money and margin terms. All assumed."""

    capital_usd: PosF
    initial_margin: Share
    stress_buffer: Share  # adverse price move that margined trades must be able to pay before they are opened
    fee_usd_per_contract: NonNegF
    recovery: Share
    recovery_days: Annotated[int, Field(ge=1, le=720)]
    credit_rate: NonNegF
    commitment_rate: NonNegF
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)


class RetentionRule(_Frozen):
    """Fixed before the first full run. A hedge is kept for S11 only if every condition holds."""

    against: tuple[Ident, ...] = Field(min_length=1)  # equal-money alternatives without a hedge
    standard_errors: PosF
    note: str = Field(min_length=1)


class Crisis(_Frozen):
    """An event set on the ordinary paths with the S08-GEO reserves link. Conditional on the event."""

    crisis_id: Ident
    title: str = Field(min_length=1)
    overlay: Ident  # of the S08-GEO plan
    benchmark_share: Share = 1.0  # part of the diesel rise that also reaches the hedge benchmark


class GeoCheck(_Frozen):
    """GEO-08: one atlas case, hedged."""

    case_id: Ident
    arm_id: Ident


class HedgePlan(_Frozen):
    schema_version: Literal[1] = 1
    plan_id: Ident
    title: str
    base_plan: str  # S08: arms, start, calendar, supply, seeds
    geo_plan: str  # S08-GEO: events, reserves link
    benchmark_file: str
    benchmark_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    arms: tuple[Ident, ...] = Field(min_length=1)
    months: Annotated[int, Field(ge=12, le=60)]
    paths: Annotated[int, Field(ge=2)]
    base_condition: Ident
    conditions: tuple[Ident, ...]  # besides the base condition
    terms: Terms
    quotes: QuoteSpec
    programmes: tuple[Programme, ...]
    retention: RetentionRule
    crises: tuple[Crisis, ...]
    stress: tuple[Ident, ...]  # S08 stress tapes, by id
    extra_stress: tuple[StressTape, ...] = ()
    geo_checks: tuple[GeoCheck, ...]
    exact_paths: tuple[Annotated[int, Field(ge=0)], ...]
    max_money_gap: PosF
    hand_tapes: tuple[str, ...]

    @model_validator(mode="after")
    def _refs(self) -> HedgePlan:
        ids = [p.programme_id for p in self.programmes]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate programme")
        if not set(self.retention.against) <= set(ids):
            raise ValueError("the retention rule names an unknown programme")
        if any(p.mandate for p in self.programmes if p.programme_id in self.retention.against):
            raise ValueError("a hedge cannot be its own comparator")
        if self.programmes[0].place is not Place.NOWHERE:
            raise ValueError("the first programme must be the one without extra money")
        if max((p.mandate.months_ahead for p in self.programmes if p.mandate), default=0) >= self.months:
            raise ValueError("a hedge reaches beyond the plan")
        return self


__all__ = ["CONTRACT_L", "Close", "CounterpartyDefault", "Crisis", "Exposure", "Facility", "Fund", "GeoCheck", "HedgePlan", "HedgeTape",
           "Instrument", "LegValue", "Mandate", "MarginTerms", "Mark", "Open", "Place", "Programme", "QuoteSpec", "RetentionRule", "Terms", "TopUp",
           "Transfer"]
