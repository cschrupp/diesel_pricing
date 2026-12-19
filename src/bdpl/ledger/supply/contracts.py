"""S04 typed contracts: cargo lots, inventory, demand, domestic output, routes and USD availability.

Design: R2 §4.4 ("Physical supply, demand and procurement"), SLICES.md §S04 and E22–E26.
The model is a national aggregate (one tank farm, one importer book): R2 asks for national
aggregate and synthetic route scenarios first; regional and sector geography wait for a data gate.

Quantities are exact ``Decimal`` litres; amounts are exact ``Decimal`` in the account currency.
Days are Bolivian calendar days (America/La_Paz). Rates set by ``DEMAND_RATE``, ``DOMESTIC_RATE``
and ``FX_REGIME`` hold from their date until the next change.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident
from bdpl.pricing.contracts import Currency, _Frozen

Litres = Annotated[Decimal, Field(gt=0, allow_inf_nan=False)]
NonNeg = Annotated[Decimal, Field(ge=0, allow_inf_nan=False)]
Positive = Annotated[Decimal, Field(gt=0, allow_inf_nan=False)]
Share = Annotated[Decimal, Field(ge=0, le=1, allow_inf_nan=False)]
Days = Annotated[int, Field(ge=0, le=366)]


class Origin(StrEnum):
    IMPORTED = "IMPORTED"
    DOMESTIC = "DOMESTIC"


class PaymentTerm(StrEnum):
    """When the supplier is paid. ``PREPAY``: the cargo leaves only once fully paid (E26)."""

    PREPAY = "PREPAY"  # due on order date + pay_within_days; ships when fully paid
    ON_ARRIVAL = "ON_ARRIVAL"  # ships on order; invoiced on arrival, due arrival + pay_within_days


class Rationing(StrEnum):
    """How served litres are split when stock cannot meet demand (a policy input, not a finding)."""

    PRO_RATA = "PRO_RATA"  # eligible and other demand are served in the same proportion
    ELIGIBLE_FIRST = "ELIGIBLE_FIRST"  # eligible (regulated) demand is served first


class _Event(_Frozen):
    event_id: Ident
    on: date
    note: str = ""


class FxRegime(_Event):
    """USD availability for the importer: executable rate, daily quota and freeze (E23).

    ``daily_quota_usd`` ``None`` means no quota is declared (USD limited only by BOB cash);
    ``frozen`` means the provider sells no USD at all, whatever BOB the importer holds.
    """

    type: Literal["FX_REGIME"] = "FX_REGIME"
    bob_per_usd: Positive
    daily_quota_usd: NonNeg | None
    frozen: bool = False
    fee_rate: Decimal = Field(default=Decimal(0), ge=0, lt=Decimal("0.1"))
    provider: str = Field(min_length=1)
    evidence_class: EvidenceClass

    @model_validator(mode="after")
    def _rate(self) -> FxRegime:
        if self.bob_per_usd < 1:
            raise ValueError("BOB/USD rate < 1 looks inverted")
        return self


class DemandRate(_Event):
    """Requested litres per day from this date on, the eligible share and the importer's cash per litre sold.

    ``cash_bob_per_l`` is what the importer keeps per sold litre after VAT and the fund settlement
    (under S03, ``P − T − J/q = C``). It is an input here; S04 does not reprice or retax.
    """

    type: Literal["DEMAND_RATE"] = "DEMAND_RATE"
    litres_per_day: NonNeg
    eligible_share: Share
    cash_bob_per_l: Positive
    evidence_class: EvidenceClass


class DomesticRate(_Event):
    """Domestic refinery output delivered into the tank farm per day, its cost and payment term."""

    type: Literal["DOMESTIC_RATE"] = "DOMESTIC_RATE"
    litres_per_day: NonNeg
    cost_bob_per_l: Positive
    pay_within_days: Days = 0
    producer: str = Field(min_length=1)
    evidence_class: EvidenceClass


class Order(_Event):
    """An import cargo lot: supplier, route, litres, USD price per litre delivered, payment term and lead time."""

    type: Literal["ORDER"] = "ORDER"
    lot_id: Ident
    supplier: str = Field(min_length=1)
    route: Ident
    litres: Litres
    usd_per_l: Positive
    term: PaymentTerm
    pay_within_days: Days = 0
    lead_time_days: int = Field(ge=1, le=180)
    evidence_class: EvidenceClass


class RouteStatus(_Event):
    """Open or close a route. While closed, nothing departs or arrives on it (E24)."""

    type: Literal["ROUTE_STATUS"] = "ROUTE_STATUS"
    route: Ident
    open: bool
    reason: str = Field(min_length=1)


class CargoDelay(_Event):
    """A lot already in transit arrives ``days`` later (E24)."""

    type: Literal["CARGO_DELAY"] = "CARGO_DELAY"
    lot_id: Ident
    days: int = Field(ge=1, le=180)
    cause: str = Field(min_length=1)


class QualityRejection(_Event):
    """The lot fails inspection when it arrives: nothing enters stock; a prepayment becomes a claim (E26)."""

    type: Literal["QUALITY_REJECTION"] = "QUALITY_REJECTION"
    lot_id: Ident
    reason: str = Field(min_length=1)


class SupplierDefault(_Event):
    """The supplier will not deliver a lot that has not arrived; any USD paid becomes a claim on it (E26)."""

    type: Literal["SUPPLIER_DEFAULT"] = "SUPPLIER_DEFAULT"
    lot_id: Ident
    reason: str = Field(min_length=1)


class SupplierRefund(_Event):
    type: Literal["SUPPLIER_REFUND"] = "SUPPLIER_REFUND"
    lot_id: Ident
    usd_amount: Positive


class WriteOff(_Event):
    """Authorized write-off of a claim on a supplier; there is no other way to drop one."""

    type: Literal["WRITE_OFF"] = "WRITE_OFF"
    lot_id: Ident
    usd_amount: Positive
    authorization: str = Field(min_length=1)


class InventoryLoss(_Event):
    """Litres lost from the tank farm (evaporation, measurement, theft); taken oldest first."""

    type: Literal["LOSS"] = "LOSS"
    litres: Litres
    reason: str = Field(min_length=1)


Event = Annotated[
    FxRegime | DemandRate | DomesticRate | Order | RouteStatus | CargoDelay | QualityRejection | SupplierDefault
    | SupplierRefund | WriteOff | InventoryLoss,
    Field(discriminator="type"),
]


class OpeningStock(_Frozen):
    """A layer of stock on hand at the start, with its origin and unit cost (FIFO layer)."""

    layer_id: Ident
    litres: Litres
    origin: Origin
    cost_currency: Currency
    cost_per_l: Positive
    evidence_class: EvidenceClass


class SupplyTape(_Frozen):
    """Realized supply events for one national aggregate book, from ``start`` to ``end`` inclusive."""

    schema_version: Literal[1] = 1
    tape_id: Ident
    title: str = Field(min_length=1)
    evidence_class: EvidenceClass
    start: date
    end: date
    storage_capacity_l: Litres
    opening_stock: tuple[OpeningStock, ...] = ()
    opening_cash_bob: NonNeg = Decimal(0)
    opening_cash_usd: NonNeg = Decimal(0)
    routes: tuple[Ident, ...] = Field(min_length=1)
    rationing: Rationing = Rationing.PRO_RATA
    fx: FxRegime
    demand: DemandRate
    domestic: DomesticRate
    events: tuple[Event, ...]
    source_note: str = ""

    @model_validator(mode="after")
    def _consistent(self) -> SupplyTape:
        if self.end < self.start:
            raise ValueError("end before start")
        for e in (self.fx, self.demand, self.domestic):
            if e.on != self.start:
                raise ValueError(f"{e.event_id}: opening {e.type} must be dated {self.start}")
        ids = [e.event_id for e in (self.fx, self.demand, self.domestic, *self.events)]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate event_id")
        if len(set(self.routes)) != len(self.routes):
            raise ValueError("duplicate route")
        layers = [s.layer_id for s in self.opening_stock]
        if len(layers) != len(set(layers)):
            raise ValueError("duplicate opening layer_id")
        if sum((s.litres for s in self.opening_stock), Decimal(0)) > self.storage_capacity_l:
            raise ValueError("opening stock exceeds storage capacity")
        if any(b.on < a.on for a, b in zip(self.events, self.events[1:])):
            raise ValueError("events must be in date order (same-day events run in tape order)")
        lots: set[str] = set()
        for e in self.events:
            if not self.start <= e.on <= self.end:
                raise ValueError(f"{e.event_id}: date {e.on} outside tape {self.start}..{self.end}")
            if isinstance(e, Order):
                if e.lot_id in lots or e.lot_id in layers:
                    raise ValueError(f"duplicate lot_id {e.lot_id}")
                lots.add(e.lot_id)
            if isinstance(e, (Order, RouteStatus)) and e.route not in self.routes:
                raise ValueError(f"{e.event_id}: undeclared route {e.route}")
            if isinstance(e, (CargoDelay, QualityRejection, SupplierDefault, SupplierRefund, WriteOff)) \
                    and e.lot_id not in lots:
                raise ValueError(f"{e.event_id}: lot {e.lot_id} not ordered before this event")
        return self
