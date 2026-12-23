"""S10 typed contracts: purchasing options, tax holidays, support programmes, synthetic groups and the plan.

Design: R2 §2.3, §4.4, §8.2, SLICES.md §S10, E55 to E60, D11. Every supplier offer, group share and delivery
rate is an ASSUMPTION or SYNTHETIC. None describes a real contract or a real household.
"""

from __future__ import annotations

from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident
from bdpl.pricing.contracts import _Frozen
from bdpl.social.contracts import IncidenceSpec, ProgrammeCase

Pos = Annotated[float, Field(gt=0, allow_inf_nan=False)]
NonNeg = Annotated[float, Field(ge=0, allow_inf_nan=False)]
Share = Annotated[float, Field(ge=0, le=1)]
DShare = Annotated[Decimal, Field(ge=0, le=1)]
DPos = Annotated[Decimal, Field(gt=0)]
DNonNeg = Annotated[Decimal, Field(ge=0)]
TENTHS = 10  # sourcing is decided in tenths, the lanes of the S08-GEO exposure map


# --------------------------------------------------------------------------- cost bridge (E55)


class BridgeSpec(_Frozen):
    base_sheet: str  # S02 sheet whose benchmark everyone is moved to
    other_sheets: tuple[str, ...] = Field(min_length=1)
    fx_bob_per_usd: DPos  # stated for the base sheet; the other sheets state none
    note: str = Field(min_length=1)


# --------------------------------------------------------------------------- tax (E56, E57)


class CreditRule(StrEnum):
    REFUNDED = "REFUNDED"  # zero rate: VAT paid on purchases is returned, so none stays in the price
    LOST = "LOST"  # exempt sale: VAT paid on purchases cannot be recovered and becomes a cost


class CreditCase(_Frozen):
    case_id: Ident
    title: str = Field(min_length=1)
    rule: CreditRule
    taxed_input_share: DShare  # part of the net cost on which VAT was paid before the sale

    @model_validator(mode="after")
    def _fit(self) -> CreditCase:
        if self.rule is CreditRule.REFUNDED and self.taxed_input_share:
            raise ValueError("with credits refunded the share of taxed inputs changes nothing; state 0")
        return self


class ScopeCase(_Frozen):
    """Who gets the exemption. ``share_after`` is the exempt sellers' share once buyers follow the lower price."""

    scope_id: Ident
    title: str = Field(min_length=1)
    share: Annotated[Decimal, Field(gt=0, le=1)]
    share_after: Annotated[Decimal, Field(gt=0, le=1)]

    @model_validator(mode="after")
    def _grows(self) -> ScopeCase:
        if self.share_after < self.share:
            raise ValueError("a cheaper seller does not lose buyers")
        return self


class TaxPlanSpec(_Frozen):
    """VAT rate as a share of the normal rate. Months count from the start month 0; dates are announced at the start."""

    plan_id: Ident
    title: str = Field(min_length=1)
    zero_from: Annotated[int, Field(ge=1)] | None = None
    zero_months: Annotated[int, Field(ge=0)] = 0
    return_months: Annotated[int, Field(ge=1)] = 1  # equal steps of the rate back to normal; 1: at once

    @model_validator(mode="after")
    def _shape(self) -> TaxPlanSpec:
        if (self.zero_from is None) != (self.zero_months == 0):
            raise ValueError("a holiday needs both its first month and its length")
        return self


class TaxSpec(_Frozen):
    credits: tuple[CreditCase, ...] = Field(min_length=1)
    capture: tuple[DShare, ...] = Field(min_length=1)  # share of the tax cut that reaches the pump price
    scopes: tuple[ScopeCase, ...] = Field(min_length=1)
    plans: tuple[TaxPlanSpec, ...] = Field(min_length=1)
    cap_bob_per_l: Pos
    fund_seed_bob: Pos
    note: str = Field(min_length=1)

    @model_validator(mode="after")
    def _first(self) -> TaxSpec:
        if self.plans[0].zero_from is not None:
            raise ValueError("the first tax plan is the comparator without a holiday")
        return self


# --------------------------------------------------------------------------- purchasing (E60)


class Offer(_Frozen):
    """A supplier premium or a route freight in USD/L, and the most it can carry in tenths of the programme."""

    name: Ident
    usd_per_l: Annotated[Decimal, Field(gt=0)]
    max_tenths: Annotated[int, Field(ge=1, le=TENTHS)]


class SourcingStress(_Frozen):
    stress_id: Ident
    title: str = Field(min_length=1)
    supplier_tenths: dict[str, Annotated[int, Field(ge=0, le=TENTHS)]] = {}  # capacity left
    route_tenths: dict[str, Annotated[int, Field(ge=0, le=TENTHS)]] = {}


class OptionKind(StrEnum):
    OFFERS = "OFFERS"  # priced from the offer book
    REPORTED = "REPORTED"  # someone's stated costs, supplier mix unchanged


class PurchasingOption(_Frozen):
    option_id: Ident
    title: str = Field(min_length=1)
    kind: OptionKind
    limit_tenths: Annotated[int, Field(ge=1, le=TENTHS)] | None = None  # most per supplier and per route; None: today's shares
    sheet: str | None = None  # REPORTED: S02 sheet
    extra_stock_days: Annotated[int, Field(ge=0, le=30)] = 0
    note: str = Field(min_length=1)

    @model_validator(mode="after")
    def _kind(self) -> PurchasingOption:
        if (self.kind is OptionKind.REPORTED) != (self.sheet is not None):
            raise ValueError(f"{self.option_id}: a reported option names its sheet, an offer option does not")
        if self.kind is OptionKind.REPORTED and self.limit_tenths is not None:
            raise ValueError(f"{self.option_id}: reported costs keep today's suppliers and routes")
        return self


class StockCost(_Frozen):
    level: Literal["LOW", "MID", "HIGH"]
    finance_rate: Share  # a year, on the value of the extra stock
    storage_usd_per_m3_month: NonNeg


class PurchasingSpec(_Frozen):
    suppliers: tuple[Offer, ...] = Field(min_length=2)
    routes: tuple[Offer, ...] = Field(min_length=2)
    stresses: tuple[SourcingStress, ...] = Field(min_length=1)
    limits_tenths: tuple[Annotated[int, Field(ge=1, le=TENTHS)], ...] = Field(min_length=1)
    stock_costs: tuple[StockCost, StockCost, StockCost]
    options: tuple[PurchasingOption, ...] = Field(min_length=1)
    rules: tuple[Ident, ...]  # S08 arms, on the ordinary paths and overlays
    overlays: tuple[Ident, ...]  # S08-GEO overlays
    physical_rules: tuple[Ident, ...]  # S08 arms, on the physical cases
    physical_families: tuple[str, ...]
    physical_start_shifts_days: tuple[Annotated[int, Field(ge=0, le=90)], ...] = Field(min_length=1)  # which cargo is at sea depends on the day an event starts
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)

    @model_validator(mode="after")
    def _refs(self) -> PurchasingSpec:
        for ids in ([o.name for o in self.suppliers], [o.name for o in self.routes], [o.option_id for o in self.options],
                    [s.stress_id for s in self.stresses]):
            if len(set(ids)) != len(ids):
                raise ValueError("duplicate id")
        if self.options[0].limit_tenths is not None or self.options[0].extra_stock_days or self.options[0].kind is not OptionKind.OFFERS:
            raise ValueError("the first purchasing option is today's programme, unchanged")
        s, r = {o.name for o in self.suppliers}, {o.name for o in self.routes}
        if any(set(x.supplier_tenths) - s or set(x.route_tenths) - r for x in self.stresses):
            raise ValueError("a stress names an unknown supplier or route")
        if self.physical_start_shifts_days[0] != 0 or len(set(self.physical_start_shifts_days)) != len(self.physical_start_shifts_days):
            raise ValueError("start shifts: the accepted S08-GEO date first, then other days")
        if [c.level for c in self.stock_costs] != ["LOW", "MID", "HIGH"]:
            raise ValueError("stock costs: LOW, MID, HIGH")
        if self.evidence_class not in (EvidenceClass.ASSUMPTION, EvidenceClass.SYNTHETIC):
            raise ValueError("the offer book is invented; it cannot claim to be an observation")
        return self


# --------------------------------------------------------------------------- plan


class MeasuresPlan(_Frozen):
    schema_version: Literal[1] = 1
    plan_id: Ident
    title: str
    geo_plan: str  # accepted S08-GEO plan; the S08 plan comes with it
    paths: Annotated[int, Field(ge=2)]
    months: Annotated[int, Field(ge=24, le=120)]
    bridge: BridgeSpec
    tax: TaxSpec
    purchasing: PurchasingSpec
    programmes: tuple[ProgrammeCase, ...] = Field(min_length=1)
    incidence: IncidenceSpec

    @model_validator(mode="after")
    def _ids(self) -> MeasuresPlan:
        for ids in ([c.case_id for c in self.programmes], [p.plan_id for p in self.tax.plans], [c.case_id for c in self.tax.credits],
                    [s.scope_id for s in self.tax.scopes]):
            if len(set(ids)) != len(ids):
                raise ValueError("duplicate id")
        if any((p.zero_from or 0) + p.zero_months + p.return_months > self.months for p in self.tax.plans):
            raise ValueError("a tax plan ends after the horizon")
        return self


__all__ = ["BridgeSpec", "CreditCase", "CreditRule", "MeasuresPlan", "Offer", "OptionKind", "PurchasingOption", "PurchasingSpec", "ScopeCase",
           "SourcingStress", "StockCost", "TENTHS", "TaxPlanSpec", "TaxSpec"]
