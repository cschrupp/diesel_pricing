"""S06 typed contracts: cost paths, controllers P02/P04/P05/P06/P11, fund terms and supply terms.

Design: R2 §4.3 (fund), §5 (event time), §6 and §6.1 (policy families, recovery), SLICES.md §S06 and
E32–E37; R2-A1 (P06-CHV, CHV-02, CHV-03); decision D04 (bounded transparent emergency, explicit
infeasibility, no unconditional guarantee) and D10 (compare start zero with an explicit seed).

This is a sub-package of :mod:`bdpl.policies` so the accepted S05 code digest does not move.

Every price limit applies to the **total** published BOB tariff: cost, levy, refund, VAT and
rounding together. Amounts are exact ``Decimal``; days are Bolivian (America/La_Paz).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident, UtcDatetime
from bdpl.policies.contracts import CalendarSpec, ScheduleKind, ScheduleSpec, local_date
from bdpl.pricing.contracts import TaxRuleVersion, _Frozen

Positive = Annotated[Decimal, Field(gt=0, allow_inf_nan=False)]
NonNeg = Annotated[Decimal, Field(ge=0, allow_inf_nan=False)]
Rate = Annotated[Decimal, Field(gt=0, lt=1, allow_inf_nan=False)]
Finite = Annotated[Decimal, Field(allow_inf_nan=False)]
WholeLitres = Annotated[int, Field(gt=0)]


# --------------------------------------------------------------------------- cost paths


class CostPoint(_Frozen):
    """Net economic cost from ``effective_on`` until the next point: ``reference × fx + other``.

    ``available_at`` is when it became knowable. It may precede ``effective_on`` (a cost already
    contracted) or fall on that day (a surprise).
    """

    effective_on: date
    reference_usd_per_l: Positive
    fx_bob_per_usd: Annotated[Decimal, Field(ge=1, allow_inf_nan=False)]
    other_net_bob_per_l: NonNeg
    available_at: UtcDatetime

    @model_validator(mode="after")
    def _not_late(self) -> CostPoint:
        if local_date(self.available_at) > self.effective_on:
            raise ValueError(f"cost of {self.effective_on} known only later: settlement would use an unknown cost")
        return self


class DeclaredPath(_Frozen):
    """A deterministic challenge path with its own calendar, tax rule and starting price."""

    source: Literal["DECLARED"] = "DECLARED"
    start: date
    end: date
    calendar: CalendarSpec
    schedule: ScheduleSpec
    tax_rule: TaxRuleVersion
    initial_price_bob_per_l: Positive
    points: tuple[CostPoint, ...] = Field(min_length=1)
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)

    @model_validator(mode="after")
    def _consistent(self) -> DeclaredPath:
        if self.end <= self.start:
            raise ValueError("end must follow start")
        if self.schedule.kind is not ScheduleKind.MONTHLY:
            raise ValueError("S06 controllers decide on the monthly ordinary calendar (D04)")
        days = [p.effective_on for p in self.points]
        if days != sorted(set(days)):
            raise ValueError("cost points must have distinct dates in order")
        if days[0] > self.start:
            raise ValueError("the first cost point must be in effect on the start day")
        if self.tax_rule.iehd_bob_per_l:
            raise ValueError("a non-zero IEHD is not supported: its settlement treatment is unverified")
        return self


class ReplayPath(_Frozen):
    """Realized cost and decision signals from an S05 replay tape.

    ``signal_policy`` is an S05 monthly comparator. Its decisions say what was known at each cutoff
    (benchmark and FX statistics); a held or blocked S05 decision gives no signal, and the controller
    holds. Realized daily cost is the S05 oracle's, used for settlement only, never for a decision.
    """

    source: Literal["S05_REPLAY"] = "S05_REPLAY"
    tape: str = Field(min_length=1)  # relative to the S06 plan's directory
    signal_policy: Ident


class DemandPlan(_Frozen):
    """Eligible litres requested; exogenous and common to every arm (no price elasticity)."""

    litres_per_day: WholeLitres | None = None
    litres_per_month: WholeLitres | None = None  # spread over the real days of each month, in whole litres
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)

    @model_validator(mode="after")
    def _one(self) -> DemandPlan:
        if (self.litres_per_day is None) == (self.litres_per_month is None):
            raise ValueError("give exactly one of litres_per_day or litres_per_month")
        return self


# --------------------------------------------------------------------------- controllers


class Family(StrEnum):
    P02_PASS_THROUGH = "P02_PASS_THROUGH"  # uncapped comparator with the same fund and calendar
    P04_FIXED_CAP = "P04_FIXED_CAP"
    P05_ADAPTIVE_CAP = "P05_ADAPTIVE_CAP"
    P06_CORRIDOR = "P06_CORRIDOR"  # USD corridor on the reference; with a cap it is the hybrid (CHV-03)
    P11_LAUNCH = "P11_LAUNCH"


class CapBand(_Frozen):
    """Largest total-tariff move per decision. With both an absolute and a relative limit, the tighter binds."""

    up_abs: Positive | None = None
    up_rel: Rate | None = None
    down_abs: Positive | None = None
    down_rel: Rate | None = None

    @model_validator(mode="after")
    def _bounded(self) -> CapBand:
        if self.up_abs is None and self.up_rel is None:
            raise ValueError("a cap needs an upward limit")
        if self.down_abs is None and self.down_rel is None:
            raise ValueError("a cap needs a downward limit")
        return self


class EmergencyRule(_Frozen):
    """Published wider upward limit. Bounded in size, in consecutive use and in use per window."""

    up_abs: Positive | None = None
    up_rel: Rate | None = None
    max_consecutive: Annotated[int, Field(ge=1, le=6)]
    max_uses: Annotated[int, Field(ge=1, le=12)]
    window_decisions: Annotated[int, Field(ge=1, le=36)]
    authority: str = Field(min_length=1)

    @model_validator(mode="after")
    def _bounded(self) -> EmergencyRule:
        if self.up_abs is None and self.up_rel is None:
            raise ValueError("an emergency band without a limit is an unlimited price floor; rejected")
        if self.max_uses > self.window_decisions:
            raise ValueError("max_uses exceeds window_decisions: the emergency would be permanent")
        return self


class ReserveRule(_Frozen):
    """Levy and refund around a reserve target, with hysteresis. Both sit inside the capped tariff.

    Collection starts below ``start_below × target`` and stops at the target. Refund starts above
    ``refund_above × target`` and stops at the target. The levy aims to close the gap within
    ``recovery_months``, never below ``levy_min`` (so recovery is finite) nor above ``levy_max``.
    """

    target_bob: NonNeg
    levy_min: Positive
    levy_max: Positive
    recovery_months: Annotated[int, Field(ge=1, le=60)]
    refund_max: Positive
    start_below: Annotated[Decimal, Field(gt=0, le=1)] = Decimal("0.9")
    refund_above: Annotated[Decimal, Field(ge=1, le=5)] = Decimal("1.1")

    @model_validator(mode="after")
    def _order(self) -> ReserveRule:
        if self.levy_min > self.levy_max:
            raise ValueError("levy_min exceeds levy_max")
        return self


class HealthBand(_Frozen):
    """P05: the cap that applies while forward-looking reserve health is at least ``min_health``."""

    band_id: Ident
    min_health: Finite | None  # None only for the last (weakest) band
    cap: CapBand


class LaunchPhase(_Frozen):
    """P11: the cap of one phase. A phase is entered only when the reserve warrants it, never by date alone."""

    phase_id: Ident
    enter_at_bob: NonNeg  # fund position needed to enter
    leave_below_bob: NonNeg  # fall back to the previous phase below this position
    min_decisions_before: Annotated[int, Field(ge=0, le=24)] = 0  # decisions spent in the previous phase first
    cap: CapBand

    @model_validator(mode="after")
    def _hysteresis(self) -> LaunchPhase:
        if self.leave_below_bob > self.enter_at_bob:
            raise ValueError(f"{self.phase_id}: leave_below_bob above enter_at_bob would flip every decision")
        return self


class Corridor(_Frozen):
    """R2-A1 component corridor in USD/L on the reference only. It does not cap the BOB pump tariff."""

    lower_usd_per_l: Positive
    upper_usd_per_l: Positive

    @model_validator(mode="after")
    def _order(self) -> Corridor:
        if self.lower_usd_per_l > self.upper_usd_per_l:
            raise ValueError("corridor lower bound above upper bound")
        return self


class ControllerSpec(_Frozen):
    family: Family
    adopted_at: UtcDatetime
    every_n_months: Literal[1, 2, 3] = 1  # alternative schedules: monthly, bimonthly, quarterly
    cap: CapBand | None = None
    bands: tuple[HealthBand, ...] = ()
    band_margin: NonNeg = Decimal("0.10")  # extra health needed to move to a tighter band
    outlook_months: Annotated[int, Field(ge=1, le=36)] = 6  # P05 forward-looking loss horizon
    phases: tuple[LaunchPhase, ...] = ()
    corridor: Corridor | None = None
    reserve: ReserveRule | None = None
    emergency: EmergencyRule | None = None
    wind_down_from: date | None = None  # from this effective date the reserve target is zero
    wind_down_surplus: Literal["TREASURY", "CONSUMERS"] = "TREASURY"  # who gets what is left (per statute, D10)

    @model_validator(mode="after")
    def _family(self) -> ControllerSpec:
        f = self.family
        if (f is Family.P05_ADAPTIVE_CAP) != bool(self.bands):
            raise ValueError("health bands belong to P05, and P05 needs them")
        if (f is Family.P11_LAUNCH) != bool(self.phases):
            raise ValueError("launch phases belong to P11, and P11 needs them")
        if f is Family.P06_CORRIDOR and self.corridor is None:
            raise ValueError("P06 needs a corridor")
        if f is not Family.P06_CORRIDOR and self.corridor is not None:
            raise ValueError("only P06 has a corridor")
        if f is Family.P04_FIXED_CAP and self.cap is None:
            raise ValueError("P04 needs a cap")
        if f in (Family.P02_PASS_THROUGH, Family.P05_ADAPTIVE_CAP, Family.P11_LAUNCH) and self.cap is not None:
            raise ValueError(f"{f.value} takes no fixed cap")
        capped = self.cap is not None or self.bands or self.phases
        if self.emergency is not None and not capped:
            raise ValueError("an emergency band widens a cap; this controller has none")
        if self.bands:
            if self.reserve is None:
                raise ValueError("P05 health is measured against a reserve target: give a reserve rule")
            if self.reserve.target_bob == 0:
                raise ValueError("P05 needs a positive reserve target")
            levels = [b.min_health for b in self.bands]
            if levels[-1] is not None or any(x is None for x in levels[:-1]):
                raise ValueError("exactly the last health band has no minimum")
            nums = levels[:-1]
            if any(b >= a for a, b in zip(nums, nums[1:])):
                raise ValueError("health bands must run from strongest to weakest")
            if len({b.band_id for b in self.bands}) != len(self.bands):
                raise ValueError("duplicate band_id")
        if self.phases:
            if self.phases[0].enter_at_bob != 0:
                raise ValueError("the first launch phase must be open to an empty fund")
            if any(b.enter_at_bob < a.enter_at_bob for a, b in zip(self.phases, self.phases[1:])):
                raise ValueError("later launch phases cannot need less reserve")
            if len({p.phase_id for p in self.phases}) != len(self.phases):
                raise ValueError("duplicate phase_id")
        if self.wind_down_from is not None and self.reserve is None:
            raise ValueError("a wind-down needs a reserve rule to settle liabilities and return the surplus")
        return self


# --------------------------------------------------------------------------- fund and supply terms


class Funding(_Frozen):
    """One explicit, finite, authorized transfer from the treasury to the fund. There is no other support."""

    on: date
    amount_bob: Positive
    authorization: str = Field(min_length=1)


class FundTerms(_Frozen):
    settlement_lag_days: Annotated[int, Field(ge=0, le=90)] = 0
    funding: tuple[Funding, ...] = ()  # empty: starts from zero
    floor_bob: NonNeg = Decimal(0)  # projected position the controller must not plan below
    close_at_end: bool = False  # attempt the S03 reserve closure after the last claim falls due


class SupplyTerms(_Frozen):
    """Import programme run through S04: equal-cover prepaid cargoes, so unpaid suppliers mean no cargo."""

    cargo_every_days: Annotated[int, Field(ge=1, le=60)]
    lead_time_days: Annotated[int, Field(ge=1, le=120)]
    buffer_days: Annotated[int, Field(ge=0, le=120)]
    storage_capacity_l: WholeLitres
    opening_cash_bob: NonNeg
    local_cost_bob_per_l: NonNeg  # part of the net cost paid locally at sale; the rest buys the cargo in USD
    daily_usd_quota: NonNeg | None = None
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)


class Arm(_Frozen):
    arm_id: Ident
    title: str = Field(min_length=1)
    controller: ControllerSpec
    fund: FundTerms = FundTerms()


class ControlTape(_Frozen):
    """One environment and the controllers compared on it: same cost path, information and demand."""

    schema_version: Literal[1] = 1
    tape_id: Ident
    title: str = Field(min_length=1)
    path: Annotated[DeclaredPath | ReplayPath, Field(discriminator="source")]
    demand: DemandPlan
    supply: SupplyTerms | None = None  # None: demand is served in full by assumption
    arms: tuple[Arm, ...] = Field(min_length=1)
    source_note: str = ""

    @model_validator(mode="after")
    def _unique(self) -> ControlTape:
        ids = [a.arm_id for a in self.arms]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate arm_id")
        return self


__all__ = [
    "Arm", "CapBand", "ControlTape", "ControllerSpec", "Corridor", "CostPoint", "DeclaredPath", "DemandPlan",
    "EmergencyRule", "Family", "FundTerms", "Funding", "HealthBand", "LaunchPhase", "ReplayPath", "ReserveRule",
    "SupplyTerms",
]
