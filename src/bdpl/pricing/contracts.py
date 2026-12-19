"""S02 typed contracts: units, FX, cost components, tax rules and cost sheets.

Design: R2 §4.1 and SLICES.md §S02 as amended by R2-A1. Every amount is an exact
``Decimal``; every component declares its currency, unit, evidence class, source and
which other cost categories it already contains, so a cost cannot be counted twice
without the engine noticing (E12). Reference FX (``X_ref``, for the price reference)
and executable FX (``X_exec``, for cash actually paid) are distinct types of rate.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident

# Exact by definition (US customary gallon = 231 in^3); same constant as S01.
LITRES_PER_US_GALLON = Decimal("3.785411784")
LITRES_PER_M3 = Decimal(1000)


class _Frozen(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class Currency(StrEnum):
    USD = "USD"
    BOB = "BOB"


class Unit(StrEnum):
    """Price-per-volume units accepted on a cost line. Anything else is rejected."""

    USD_PER_L = "USD/L"
    USD_PER_GAL = "USD/gal"
    USD_PER_M3 = "USD/m3"
    BOB_PER_L = "BOB/L"
    BOB_PER_M3 = "BOB/m3"

    @property
    def currency(self) -> Currency:
        return Currency(self.value.split("/")[0])

    @property
    def litres_per_unit_volume(self) -> Decimal:
        return {"L": Decimal(1), "gal": LITRES_PER_US_GALLON, "m3": LITRES_PER_M3}[self.value.split("/")[1]]


class CostCategory(StrEnum):
    """Cost lines of R2 §4.1 and the DS 5716 formula C = PR+PRE+CTrans+CAlm+CInsp+CFin+CAd+OCL.

    ``IMPORT_COSTS`` is the aggregate line used by reported breakdowns; it must declare
    which detailed categories it covers through ``includes``.
    """

    BENCHMARK = "BENCHMARK"  # PR: international reference quote
    PREMIUM = "PREMIUM"  # PRE: supplier premium / differential
    FREIGHT = "FREIGHT"  # CTrans: maritime, pipeline and land legs to the point
    INSURANCE = "INSURANCE"
    FOREIGN_FEES = "FOREIGN_FEES"
    STORAGE = "STORAGE"  # CAlm
    INSPECTION = "INSPECTION"  # CInsp
    FINANCING = "FINANCING"  # CFin
    CUSTOMS = "CUSTOMS"  # CAd
    OTHER_LOCAL = "OTHER_LOCAL"  # OCL
    IMPORT_COSTS = "IMPORT_COSTS"  # reported aggregate of the local import lines
    FX_SPREAD = "FX_SPREAD"
    DOMESTIC_TRANSPORT = "DOMESTIC_TRANSPORT"
    LOSSES = "LOSSES"
    MARGIN = "MARGIN"  # commercial margins (wholesale/retail stages)


# Waterfall and comparison order.
CATEGORY_ORDER: tuple[CostCategory, ...] = tuple(CostCategory)


class PricingBasis(StrEnum):
    """What a sheet represents (D02: parity, actual or mix are separate things)."""

    IMPORT_PARITY = "IMPORT_PARITY"  # marginal parity at reference FX
    ACTUAL_LOT = "ACTUAL_LOT"  # one acquired lot at executable FX
    REPORTED_BREAKDOWN = "REPORTED_BREAKDOWN"  # someone's stated breakdown, arithmetic only


class FxKind(StrEnum):
    REFERENCE = "REFERENCE"  # published/official reference rate; not a promise of USD
    EXECUTABLE = "EXECUTABLE"  # rate at which USD was or can be bought


class FxRate(_Frozen):
    """A BOB per USD rate. Only the ``BOB/USD`` quote is accepted (E11).

    A ``USD/BOB`` quote is rejected unless mapped with :meth:`from_quote` and
    ``map_inverse=True``; the original quote is kept in ``inverted_from``.
    """

    fx_id: Ident
    kind: FxKind
    bob_per_usd: Decimal = Field(gt=0)
    as_of: date | None = None
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)
    includes_spread: bool = False  # executable rate already embeds the provider's spread
    inverted_from: Decimal | None = None  # USD/BOB quote this rate was explicitly mapped from

    @model_validator(mode="after")
    def _plausible(self) -> FxRate:
        if not self.bob_per_usd.is_finite():
            raise ValueError("FX rate must be finite")
        if self.bob_per_usd < 1:
            # The boliviano has never been stronger than the dollar; a value below 1
            # is almost certainly a USD/BOB quote passed without mapping.
            raise ValueError(f"BOB/USD rate {self.bob_per_usd} < 1 looks inverted; map a USD/BOB quote explicitly")
        if self.kind is FxKind.REFERENCE and self.includes_spread:
            raise ValueError("a reference rate cannot embed an execution spread")
        return self

    @classmethod
    def from_quote(cls, value: Decimal, quote: str, *, map_inverse: bool = False, **fields) -> FxRate:
        if quote == "BOB/USD":
            return cls(bob_per_usd=value, **fields)
        if quote == "USD/BOB":
            if not map_inverse:
                raise ValueError("USD/BOB quote rejected; pass map_inverse=True to convert it explicitly")
            if value <= 0:
                raise ValueError("FX quote must be positive")
            return cls(bob_per_usd=Decimal(1) / value, inverted_from=value, **fields)
        raise ValueError(f"unsupported FX quote {quote!r}; expected BOB/USD")


class ObservationRef(_Frozen):
    """Take the amount from an S01 observation instead of typing it in."""

    series_id: Ident
    period: date


class CostComponent(_Frozen):
    component_id: Ident
    category: CostCategory
    amount: Decimal | None = Field(default=None, ge=0)  # None when taken from ``observation``
    unit: Unit
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)
    observation: ObservationRef | None = None
    includes: tuple[CostCategory, ...] = ()  # other categories already inside this amount
    excluded_reason: str | None = None  # zero line kept on purpose, with the reason
    delivery_point: str | None = None
    note: str = ""

    @model_validator(mode="after")
    def _consistent(self) -> CostComponent:
        if (self.amount is None) == (self.observation is None):
            raise ValueError("give exactly one of amount or observation")
        if self.amount is not None and not self.amount.is_finite():
            raise ValueError("amount must be finite")
        if self.category in self.includes:
            raise ValueError("a component cannot include its own category")
        if len(set(self.includes)) != len(self.includes):
            raise ValueError("duplicate category in includes")
        if self.excluded_reason is not None and self.amount != 0:
            raise ValueError("an excluded component must have amount 0")
        if self.category is CostCategory.IMPORT_COSTS and not self.includes:
            raise ValueError("an IMPORT_COSTS aggregate must declare the categories it covers (includes)")
        return self


class LegalStatus(StrEnum):
    VERIFIED = "VERIFIED"  # read from an archived instrument with a verified effective date
    ASSUMED = "ASSUMED"  # interpretation used for research; labels the result SCENARIO
    UNAVAILABLE = "UNAVAILABLE"  # not known; no number may be invented


class RoundingMode(StrEnum):
    HALF_UP = "ROUND_HALF_UP"
    HALF_EVEN = "ROUND_HALF_EVEN"
    HALF_DOWN = "ROUND_HALF_DOWN"


class RoundingRule(_Frozen):
    """Final pump-price rounding. Only ``authoritative`` rules may produce an exact rounded claim."""

    final_quantum: Decimal = Decimal("0.01")
    mode: RoundingMode = RoundingMode.HALF_UP
    authoritative: bool = False
    instrument_id: Ident | None = None
    note: str = ""

    @model_validator(mode="after")
    def _authority_named(self) -> RoundingRule:
        if self.authoritative and self.instrument_id is None:
            raise ValueError("an authoritative rounding rule must name its instrument")
        if self.final_quantum <= 0:
            raise ValueError("final_quantum must be positive")
        return self


class TaxRuleVersion(_Frozen):
    """VAT (IVA) and IEHD treatment. VAT uses the inclusive convention VAT = rate × gross.

    IEHD is a per-litre placeholder until its amount and its place in the VAT base are
    verified; a non-zero IEHD with an unknown base position cannot be computed.
    """

    rule_id: Ident
    legal_status: LegalStatus
    instruments: tuple[Ident, ...] = ()
    vat_rate: Decimal = Field(ge=0, lt=1)
    vat_status: LegalStatus
    iehd_bob_per_l: Decimal | None = Field(default=None, ge=0)
    iehd_status: LegalStatus
    iehd_in_vat_base: bool | None = None
    rounding: RoundingRule = RoundingRule()
    note: str = ""

    @model_validator(mode="after")
    def _consistent(self) -> TaxRuleVersion:
        if (self.iehd_bob_per_l is None) != (self.iehd_status is LegalStatus.UNAVAILABLE):
            raise ValueError("iehd_bob_per_l must be None exactly when iehd_status is UNAVAILABLE")
        if self.iehd_bob_per_l and self.iehd_in_vat_base is None:
            raise ValueError("a non-zero IEHD needs iehd_in_vat_base (its position in the VAT base)")
        if self.legal_status is LegalStatus.VERIFIED:
            parts = (self.vat_status, self.iehd_status)
            if any(p is not LegalStatus.VERIFIED for p in parts) or not self.rounding.authoritative:
                raise ValueError("a VERIFIED tax rule needs verified VAT, IEHD and authoritative rounding")
            if not self.instruments:
                raise ValueError("a VERIFIED tax rule must name its instruments")
        return self


class CostSheet(_Frozen):
    """One cost build-up at one delivery point, grade and date."""

    schema_version: int = 1
    sheet_id: Ident
    title: str = Field(min_length=1)
    basis: PricingBasis
    grade: str = Field(min_length=1)
    delivery_point: str = Field(min_length=1)
    incoterm: str | None = None
    price_date: date | None = None
    fx: FxRate | None = None
    components: tuple[CostComponent, ...] = Field(min_length=1)
    tax_rule: TaxRuleVersion
    source_note: str = ""

    @model_validator(mode="after")
    def _consistent(self) -> CostSheet:
        ids = [c.component_id for c in self.components]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate component_id")
        needs_fx = any(c.unit.currency is Currency.USD for c in self.components)
        if needs_fx and self.fx is None:
            raise ValueError("USD components need an FX rate")
        if self.fx is not None:
            if self.basis is PricingBasis.IMPORT_PARITY and self.fx.kind is not FxKind.REFERENCE:
                raise ValueError("import parity uses reference FX; executable FX belongs to actual lots")
            if self.basis is PricingBasis.ACTUAL_LOT and self.fx.kind is not FxKind.EXECUTABLE:
                raise ValueError("an actual lot is converted at executable FX")
        return self


class Lot(_Frozen):
    lot_id: Ident
    volume_l: Decimal = Field(gt=0)
    sheet: CostSheet

    @model_validator(mode="after")
    def _actual(self) -> Lot:
        if self.sheet.basis is not PricingBasis.ACTUAL_LOT:
            raise ValueError("a lot's sheet must have basis ACTUAL_LOT")
        if any(c.category is CostCategory.MARGIN for c in self.sheet.components):
            raise ValueError("a lot carries acquisition cost only; commercial margins are not part of it")
        return self


class DomesticSupply(_Frozen):
    """Domestic refinery output, costed from an independent source (never assumed = parity)."""

    volume_l: Decimal = Field(gt=0)
    cost_bob_per_l: Decimal = Field(ge=0)
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)


class ActualCostBook(_Frozen):
    """Weighted actual cost C_mix = (Σ Q_i C_i + Q_dom C_dom) / Q_delivered (R2 §4.1)."""

    schema_version: int = 1
    book_id: Ident
    title: str = Field(min_length=1)
    lots: tuple[Lot, ...] = Field(min_length=1)
    domestic: DomesticSupply | None = None
    losses_l: Decimal = Field(default=Decimal(0), ge=0)
    delivered_l: Decimal = Field(gt=0)
    inventory_method: str = Field(min_length=1)
    source_note: str = ""

    @model_validator(mode="after")
    def _conserved(self) -> ActualCostBook:
        ids = [lot.lot_id for lot in self.lots]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate lot_id")
        received = sum((lot.volume_l for lot in self.lots), Decimal(0))
        if self.domestic is not None:
            received += self.domestic.volume_l
        if received - self.losses_l != self.delivered_l:
            raise ValueError(f"volume not conserved: received {received} - losses {self.losses_l} != delivered {self.delivered_l}")
        rules = {lot.sheet.tax_rule for lot in self.lots}
        if len(rules) != 1:
            raise ValueError("all lots in a book must use the same tax rule")
        return self
