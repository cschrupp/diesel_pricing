"""S10 support contracts: voucher programme, claims, synthetic groups and support instruments (R2 §8.2, E58, E59)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident
from bdpl.pricing.contracts import _Frozen

Money = Annotated[Decimal, Field(ge=0, decimal_places=2, allow_inf_nan=False)]
Litres = Annotated[Decimal, Field(gt=0, decimal_places=2, allow_inf_nan=False)]
Rate = Annotated[Decimal, Field(gt=0, decimal_places=4, allow_inf_nan=False)]
Share = Annotated[Decimal, Field(ge=0, le=1)]


# --------------------------------------------------------------------------- entitlement ledger (E58)


class Oversubscription(StrEnum):
    FIRST_COME = "FIRST_COME"  # claims are paid in order until the money ends
    PRO_RATA = "PRO_RATA"  # every valid claim of a month gets the same fraction


class Entitlement(_Frozen):
    """A capped right to a benefit per litre in one month. ``holder`` is a made-up code, never a person."""

    voucher_id: Ident
    holder: Ident
    category: Ident
    month: date  # first day; valid in that month only
    max_litres: Litres

    @model_validator(mode="after")
    def _month(self) -> Entitlement:
        if self.month.day != 1:
            raise ValueError("an entitlement's month is its first day")
        return self


class Claim(_Frozen):
    claim_id: Ident
    voucher_id: Ident
    on: date
    litres: Litres  # verified sale
    provider: Ident
    receipt: Ident  # the provider's own number for the sale; one sale can be claimed once
    audited_ineligible: bool = False  # a later audit finds the holder should not have had it: leakage, already paid


class Programme(_Frozen):
    programme_id: Ident
    appropriation_bob: Money
    administration_bob: Money
    benefit_bob_per_l: Rate
    eligible_categories: tuple[Ident, ...] = Field(min_length=1)
    fully_reserved: bool  # True: no entitlement is issued unless its full value is set aside
    rule: Oversubscription
    monthly_ceiling_bob: Money | None = None
    reimbursement_lag_days: Annotated[int, Field(ge=0, le=120)]

    @model_validator(mode="after")
    def _money(self) -> Programme:
        if self.administration_bob > self.appropriation_bob:
            raise ValueError("administration exceeds the appropriation")
        if self.rule is Oversubscription.PRO_RATA and self.monthly_ceiling_bob is None:
            raise ValueError("PRO_RATA needs a monthly ceiling: later months' claims are not known when a month is settled")
        return self


class ProgrammeCase(_Frozen):
    case_id: Ident
    title: str = Field(min_length=1)
    programme: Programme
    entitlements: tuple[Entitlement, ...] = Field(min_length=1)  # in order of application
    claims: tuple[Claim, ...]
    closes_on: date

    @model_validator(mode="after")
    def _order(self) -> ProgrammeCase:
        if any(b.on < a.on for a, b in zip(self.claims, self.claims[1:])):
            raise ValueError("claims must be in date order")
        if self.claims and self.claims[-1].on > self.closes_on:
            raise ValueError("a claim after the programme closed")
        for ids in ([e.voucher_id for e in self.entitlements], [c.claim_id for c in self.claims]):
            if len(set(ids)) != len(ids):
                raise ValueError("duplicate id")
        return self


# --------------------------------------------------------------------------- incidence (E59)


class Range(_Frozen):
    """An assumed value with its low and high. No distribution, so no average and no probability."""

    low: Share
    mid: Share
    high: Share

    @model_validator(mode="after")
    def _order(self) -> Range:
        if not self.low <= self.mid <= self.high:
            raise ValueError("low <= mid <= high")
        return self

    def at(self, level: str) -> Decimal:
        return getattr(self, level.lower())


class Group(_Frozen):
    """A synthetic group of diesel users. Belonging to a group is not the same as being vulnerable."""

    group_id: Ident
    title: str = Field(min_length=1)
    litres_share: Share  # of national diesel bought directly
    vulnerable_users: Range  # part of the group's own burden that falls on vulnerable people
    passed_on: Range  # part of a price change the group passes to its customers
    vulnerable_customers: Range  # part of what is passed on that reaches vulnerable people


class InstrumentKind(StrEnum):
    VAT_CUT = "VAT_CUT"
    CASH = "CASH"
    VOUCHER = "VOUCHER"
    TRANSIT = "TRANSIT"


class Instrument(_Frozen):
    kind: InstrumentKind
    title: str = Field(min_length=1)
    administration: Range  # part of the budget
    uptake: Range  # part of the benefits offered that is claimed
    leakage: Range  # part of what is paid that goes to people outside the target
    reaches_price: Range  # VAT_CUT, TRANSIT: part that reaches the pump price or the fare
    groups: tuple[Ident, ...] = ()  # VOUCHER, TRANSIT: groups served
    capped: bool  # spending cannot exceed the budget by design

    @model_validator(mode="after")
    def _served(self) -> Instrument:
        if (self.kind in (InstrumentKind.VOUCHER, InstrumentKind.TRANSIT)) != bool(self.groups):
            raise ValueError(f"{self.kind}: vouchers and transit support name the groups they serve, the others none")
        return self


class IncidenceSpec(_Frozen):
    groups: tuple[Group, ...] = Field(min_length=2)
    instruments: tuple[Instrument, ...] = Field(min_length=2)
    annual_budgets_bob: tuple[Annotated[Decimal, Field(gt=0)], ...] = Field(min_length=1)
    demand_overrun: Share  # litres above plan, to show which budgets hold
    crisis_overlay: Ident  # S08-GEO overlay whose price rise is compensated
    evidence_class: Literal[EvidenceClass.SYNTHETIC]
    source_ref: str = Field(min_length=1)

    @model_validator(mode="after")
    def _sum(self) -> IncidenceSpec:
        if sum(g.litres_share for g in self.groups) != 1:
            raise ValueError("litres shares must sum to one")
        ids = {g.group_id for g in self.groups}
        if len(ids) != len(self.groups) or any(set(i.groups) - ids for i in self.instruments):
            raise ValueError("duplicate or unknown group")
        if len({i.kind for i in self.instruments}) != len(self.instruments):
            raise ValueError("one instrument per kind")
        return self


__all__ = ["Claim", "Entitlement", "Group", "IncidenceSpec", "Instrument", "InstrumentKind", "Oversubscription", "Programme", "ProgrammeCase",
           "Range"]
