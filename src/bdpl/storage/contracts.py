"""Typed plan of the refill-timing and storage study.

A *reserve* is counted in days of demand kept above the cargoes in the regular pipeline. Tanks must
also hold one cargo cycle, so a reserve of K days needs K + cycle days of working capacity.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident
from bdpl.pricing.contracts import _Frozen

Pos = Annotated[float, Field(gt=0, allow_inf_nan=False)]
NonNeg = Annotated[float, Field(ge=0, allow_inf_nan=False)]
Share = Annotated[float, Field(ge=0, le=1)]
Days = Annotated[int, Field(ge=0, le=120)]


class Rule(StrEnum):
    PLAN = "PLAN"  # the accepted S08 order schedule; used to prove agreement with that simulator
    STEADY = "STEADY"  # keep the tanks full, whatever the price
    CHEAP = "CHEAP"  # fill when diesel is below its recent average, run down when above
    DOLLARS = "DOLLARS"  # add stock only while dollars are plentiful
    WARNING = "WARNING"  # small stock in calm times, fill when dollars start to get scarce
    CHEAP_OR_WARNING = "CHEAP_OR_WARNING"
    PLANNER = "PLANNER"  # knows every future price and dollar limit; cannot exist


class RuleTerms(_Frozen):
    """Every threshold, fixed before the first full run."""

    floor_days: Days  # what a timing rule keeps when it runs stock down
    average_months: Annotated[int, Field(ge=2, le=36)]
    cheap_below: Pos  # price over its average
    dear_above: Pos
    plentiful_musd: Pos  # DOLLARS adds stock only above this level of liquid reserves
    warning_musd: Pos  # WARNING fills below it
    warning_fx_rise: Pos  # or after a monthly rise of the exchange rate above this
    warning_months: Annotated[int, Field(ge=1, le=36)]  # how long a warning lasts
    flexible_share: Share  # an order may differ from what was sold by this share of a normal cargo

    @model_validator(mode="after")
    def _order(self) -> RuleTerms:
        if self.cheap_below > self.dear_above:
            raise ValueError("cheap_below must not exceed dear_above")
        return self


class StorageCosts(_Frozen):
    finance_rate: NonNeg  # a year, on the value of the extra fuel
    build_usd_per_m3: tuple[Pos, Pos, Pos]  # low, middle, high
    life_years: Annotated[int, Field(ge=5, le=60)]
    operate_usd_per_m3_year: NonNeg
    existing_m3: tuple[Pos, Pos]  # low, high: what need not be built
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)


class Scenario(_Frozen):
    scenario_id: Ident
    title: str = Field(min_length=1)
    overlay_id: Ident  # an accepted S08-GEO overlay: its events, moved to the onsets below


class Variant(_Frozen):
    """One assumption changed, everything else equal."""

    variant_id: Ident
    title: str = Field(min_length=1)
    flexible_share: Share | None = None
    reserve_map: Ident | None = None
    pricing_rule: Ident | None = None
    condition: Ident | None = None
    scenarios: tuple[Ident, ...] = Field(min_length=1)


class AdoptionRule(_Frozen):
    """Fixed before the first full run. A timing rule replaces STEADY only if every condition holds."""

    at_days: Days
    cheaper_conditions: tuple[Ident, ...]  # mean cost below STEADY, whole paired interval below zero, on ordinary paths
    max_extra_unserved: Share  # in any scenario


class SizeCase(_Frozen):
    """What a best size depends on and no data here can settle."""

    years_between_crises: tuple[Pos, ...]
    lost_litre_usd: tuple[Pos, ...]  # harm of a litre not served, beyond the fuel not bought
    central_years: Pos
    central_usd: Pos

    @model_validator(mode="after")
    def _central(self) -> SizeCase:
        if self.central_years not in self.years_between_crises or self.central_usd not in self.lost_litre_usd:
            raise ValueError("the central case must be in the table")
        return self


class CreditCase(_Frozen):
    """Suppliers ship on credit up to a limit. Orders that do not fit are refused, not queued."""

    limits_musd: tuple[Pos, ...] = Field(min_length=1)
    used_shares: tuple[Share, ...] = Field(min_length=1)  # debt carried in normal times over the limit; also the opening debt
    term_days: Annotated[int, Field(ge=1, le=360)]
    central_musd: Pos
    size_days: tuple[Days, ...] = Field(min_length=1)
    scenarios: tuple[Ident, ...] = Field(min_length=1)
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)

    @model_validator(mode="after")
    def _central(self) -> CreditCase:
        if self.central_musd not in self.limits_musd:
            raise ValueError("the central limit must be in the grid")
        return self


class StoragePlan(_Frozen):
    schema_version: Literal[1] = 1
    plan_id: Ident
    title: str
    geo_plan: str
    months: Annotated[int, Field(ge=12, le=60)]
    paths: Annotated[int, Field(ge=2)]
    pricing_rule: Ident
    condition: Ident
    opening_days: Days
    sizes: tuple[Days, ...] = Field(min_length=2)
    rules: tuple[Rule, ...] = Field(min_length=1)
    terms: RuleTerms
    onset_months: tuple[Annotated[int, Field(ge=1)], ...] = Field(min_length=1)  # shared out over the paths in turn
    crisis_months: Annotated[int, Field(ge=1, le=24)]
    scenarios: tuple[Scenario, ...] = Field(min_length=1)
    variants: tuple[Variant, ...]
    variant_sizes: tuple[Days, ...]
    planner_lost_litre_usd: Pos
    costs: StorageCosts
    adoption: AdoptionRule
    size_case: SizeCase
    credit: CreditCase

    @model_validator(mode="after")
    def _refs(self) -> StoragePlan:
        if list(self.sizes) != sorted(set(self.sizes)) or self.sizes[0] != self.opening_days:
            raise ValueError("sizes must be in order and start at the opening reserve")
        if not {*self.variant_sizes, self.adoption.at_days} <= set(self.sizes):
            raise ValueError("variant and adoption sizes must be in the grid")
        if Rule.PLAN in self.rules or Rule.STEADY not in self.rules:
            raise ValueError("STEADY is the reference; PLAN is only for the agreement check")
        names = {s.scenario_id for s in self.scenarios}
        if "ORDINARY" not in names or "LINKED" not in names or any(not set(v.scenarios) <= names for v in self.variants):
            raise ValueError("ORDINARY and LINKED are required, and variants use declared scenarios")
        if not set(self.credit.scenarios) <= names:
            raise ValueError("credit cases use declared scenarios")
        if not set(self.adoption.cheaper_conditions) <= {self.condition, *(v.condition for v in self.variants if v.condition)}:
            raise ValueError("the adoption rule names a condition that is not run")
        if max(self.onset_months) + self.crisis_months > self.months:
            raise ValueError("a crisis would run past the horizon")
        return self


__all__ = ["AdoptionRule", "CreditCase", "Rule", "RuleTerms", "Scenario", "SizeCase", "StorageCosts", "StoragePlan", "Variant"]
