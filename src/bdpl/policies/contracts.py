"""S05 typed contracts: decision calendar, dated quotes, rule versions and baseline comparators.

Design: R2 §5 ("Event time is part of correctness"), §6 (policy families P00–P03, one
``decide(state, information_set, config)`` contract), SLICES.md §S05 and E27–E31; decision D04
(monthly ordinary price, 7-day notice candidate) in the G0 record.

Times: every timestamp is UTC; calendar days are Bolivian days (America/La_Paz). A quote's
``period`` is the day it describes and ``available_at`` when it became knowable. A later
revision of the same period is a new ``vintage`` with a later ``available_at``; nothing is
overwritten.

Rule versions are fixed, dated parameter sets. A version is adopted (``adopted_at``) strictly
before the first day it may govern (``effective_from``); a version adopted on or after that day
would govern decisions already taken and is rejected as retroactive (E31). Each version carries
exactly one value per parameter: there is no grid for the replay to choose from.
"""

from __future__ import annotations

from datetime import date, time
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident, UtcDatetime
from bdpl.pricing.contracts import CostCategory, CostComponent, LegalStatus, TaxRuleVersion, Unit, _Frozen

BOLIVIA_TZ = "America/La_Paz"
LA_PAZ = ZoneInfo(BOLIVIA_TZ)

Positive = Annotated[Decimal, Field(gt=0, allow_inf_nan=False)]
Pct = Annotated[Decimal, Field(gt=0, lt=1, allow_inf_nan=False)]
Days = Annotated[int, Field(ge=0, le=366)]

# R2 §6, P03: "Fixed 7/30/60/90 quotation or monthly window".
MOVING_AVERAGE_LENGTHS = (7, 30, 60, 90)


def local_date(ts) -> date:
    """The Bolivian calendar day of a UTC timestamp."""
    return ts.astimezone(LA_PAZ).date()


class Role(StrEnum):
    BENCHMARK = "BENCHMARK"  # international refined-diesel quote, USD/gal
    FX = "FX"  # reference BOB/USD rate


class SeriesSpec(_Frozen):
    """What a tape's quotes for one role are, and how good they are."""

    role: Role
    series_id: Ident
    unit: Literal["USD/gal", "BOB/USD"]
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)

    @model_validator(mode="after")
    def _unit(self) -> SeriesSpec:
        if (self.role is Role.BENCHMARK) != (self.unit == "USD/gal"):
            raise ValueError("BENCHMARK quotes are USD/gal and FX quotes BOB/USD")
        return self


class Quote(_Frozen):
    role: Role
    period: date
    value: Positive
    available_at: UtcDatetime
    vintage: str = Field(default="v1", min_length=1)

    @model_validator(mode="after")
    def _not_before_period(self) -> Quote:
        if local_date(self.available_at) < self.period:
            raise ValueError(f"{self.role.value} quote for {self.period} available before its own day")
        return self


class Holiday(_Frozen):
    on: date
    name: str = Field(min_length=1)


class CalendarSpec(_Frozen):
    """Bolivian business days: Monday to Friday except declared holidays."""

    calendar_id: Ident
    timezone: Literal["America/La_Paz"] = BOLIVIA_TZ
    holidays: tuple[Holiday, ...] = ()
    holidays_evidence: EvidenceClass
    holidays_source: str = Field(min_length=1)

    @model_validator(mode="after")
    def _unique(self) -> CalendarSpec:
        days = [h.on for h in self.holidays]
        if len(set(days)) != len(days):
            raise ValueError("duplicate holiday date")
        return self


class ScheduleKind(StrEnum):
    MONTHLY = "MONTHLY"  # D04: one ordinary decision per month, effective on the 1st
    TRIGGER_DAILY = "TRIGGER_DAILY"  # evaluated every business day; changes only when a trigger fires


class Roll(StrEnum):
    """Where a cutoff that falls on a weekend or holiday moves."""

    PRECEDING = "PRECEDING"  # earlier business day: notice only grows
    FOLLOWING = "FOLLOWING"  # later business day: notice can shrink below the minimum


class ScheduleSpec(_Frozen):
    kind: ScheduleKind
    cutoff_local_time: time = time(12, 0)
    publication_local_time: time = time(18, 0)
    # MONTHLY
    cutoff_days_before_effective: Annotated[int, Field(ge=1, le=28)] = 7
    roll: Roll = Roll.PRECEDING
    min_notice_days: Days = 7
    # TRIGGER_DAILY: effective on publication day + effective_lag_days
    effective_lag_days: Annotated[int, Field(ge=1, le=31)] = 1

    @model_validator(mode="after")
    def _order(self) -> ScheduleSpec:
        if self.publication_local_time < self.cutoff_local_time:
            raise ValueError("the notice cannot be published before the information cutoff")
        return self


class Window(StrEnum):
    LAST_N_QUOTES = "LAST_N_QUOTES"  # the N latest benchmark periods known at cutoff
    PRIOR_CALENDAR_MONTH = "PRIOR_CALENDAR_MONTH"  # every quote of the last full month before the cutoff day


class StaleRule(StrEnum):
    HOLD_PRIOR = "HOLD_PRIOR"  # keep the price in force, logged, for at most max_fallback_epochs decisions
    BLOCK = "BLOCK"  # no decision at all; the notice says why


class RuleVersion(_Frozen):
    """One dated, fixed parameter set of a policy. See the module docstring for E31."""

    version_id: Ident
    adopted_at: UtcDatetime
    effective_from: date
    legal_status: LegalStatus
    instrument_ids: tuple[Ident, ...] = ()
    window: Window
    n_quotes: Annotated[int, Field(ge=1, le=400)] | None = None
    min_quotes: Annotated[int, Field(ge=1, le=31)] | None = None
    max_lookback_days: Annotated[int, Field(ge=1, le=400)]
    fx_quotes: Annotated[int, Field(ge=1, le=31)] = 1  # mean of the latest N FX quotes
    max_quote_age_days: Annotated[int, Field(ge=0, le=60)]
    stale_rule: StaleRule
    max_fallback_epochs: Days = 0
    trigger_pct: Pct | None = None
    trigger_inclusive: bool | None = None
    trigger_status: LegalStatus | None = None
    note: str = ""

    @model_validator(mode="after")
    def _consistent(self) -> RuleVersion:
        if local_date(self.adopted_at) >= self.effective_from:
            raise ValueError(f"{self.version_id}: adopted {self.adopted_at.isoformat()} on or after its effective "
                             f"date {self.effective_from}; a retroactive rule is rejected")
        if (self.window is Window.LAST_N_QUOTES) != (self.n_quotes is not None):
            raise ValueError(f"{self.version_id}: n_quotes is required exactly for LAST_N_QUOTES")
        if (self.window is Window.PRIOR_CALENDAR_MONTH) != (self.min_quotes is not None):
            raise ValueError(f"{self.version_id}: min_quotes is required exactly for PRIOR_CALENDAR_MONTH")
        trig = (self.trigger_pct, self.trigger_inclusive, self.trigger_status)
        if any(x is not None for x in trig) and any(x is None for x in trig):
            raise ValueError(f"{self.version_id}: trigger_pct, trigger_inclusive and trigger_status go together")
        if self.stale_rule is StaleRule.BLOCK and self.max_fallback_epochs:
            raise ValueError(f"{self.version_id}: BLOCK allows no fallback epochs")
        if self.legal_status is LegalStatus.VERIFIED and not self.instrument_ids:
            raise ValueError(f"{self.version_id}: a VERIFIED version must name its instruments")
        return self


class Family(StrEnum):
    P00_ORACLE = "P00_ORACLE"  # same-period realized cost; infeasible information, economic bound only
    P01_ANH = "P01_ANH"  # effective-dated ANH rule: moving average with a ±trigger; exact or proxy
    P02_MONTHLY_PASS_THROUGH = "P02_MONTHLY_PASS_THROUGH"  # prior observable month, no cap
    P03_MOVING_AVERAGE = "P03_MOVING_AVERAGE"  # fixed 7/30/60/90 quotation window, monthly


class RequestedLabel(StrEnum):
    EXACT = "EXACT"
    PROXY = "PROXY"


class PolicySpec(_Frozen):
    policy_id: Ident
    family: Family
    title: str = Field(min_length=1)
    schedule: ScheduleSpec | None = None
    versions: tuple[RuleVersion, ...] = ()
    requested_label: RequestedLabel = RequestedLabel.PROXY
    exact_target: Ident | None = None  # S01 replay target that gates an EXACT label

    @model_validator(mode="after")
    def _family(self) -> PolicySpec:
        f = self.family
        if f is Family.P00_ORACLE:
            if self.schedule is not None or self.versions:
                raise ValueError("the oracle has no calendar and no rule versions: it is not a decision rule")
            if self.requested_label is RequestedLabel.EXACT:
                raise ValueError("the oracle is an infeasible bound and can never be exact")
            return self
        if self.schedule is None or not self.versions:
            raise ValueError(f"{self.policy_id}: an implementable policy needs a schedule and at least one version")
        ids = [v.version_id for v in self.versions]
        starts = [v.effective_from for v in self.versions]
        if len(set(ids)) != len(ids) or len(set(starts)) != len(starts):
            raise ValueError(f"{self.policy_id}: duplicate version id or effective date")
        if starts != sorted(starts):
            raise ValueError(f"{self.policy_id}: versions must be listed by effective date")
        for v in self.versions:
            if f is Family.P01_ANH:
                if v.trigger_pct is None or v.window is not Window.LAST_N_QUOTES:
                    raise ValueError(f"{v.version_id}: P01 is a quote moving average with a trigger")
            else:
                if v.trigger_pct is not None:
                    raise ValueError(f"{v.version_id}: only P01 has a trigger")
                if self.schedule.kind is not ScheduleKind.MONTHLY:
                    raise ValueError(f"{self.policy_id}: P02 and P03 decide monthly")
            if f is Family.P02_MONTHLY_PASS_THROUGH and v.window is not Window.PRIOR_CALENDAR_MONTH:
                raise ValueError(f"{v.version_id}: P02 passes through the prior calendar month")
            if f is Family.P03_MOVING_AVERAGE and (v.window is not Window.LAST_N_QUOTES
                                                   or v.n_quotes not in MOVING_AVERAGE_LENGTHS):
                raise ValueError(f"{v.version_id}: P03 uses a fixed 7, 30, 60 or 90 quote window")
        if self.requested_label is RequestedLabel.EXACT and self.exact_target is None:
            raise ValueError(f"{self.policy_id}: an EXACT request must name the S01 replay target that gates it")
        return self


class PriceTemplate(_Frozen):
    """The cost lines common to every policy in a tape, except the benchmark (R2 §6: same assumptions)."""

    template_id: Ident
    grade: str = Field(min_length=1)
    delivery_point: str = Field(min_length=1)
    components: tuple[CostComponent, ...] = Field(min_length=1)
    tax_rule: TaxRuleVersion
    source_note: str = ""

    @model_validator(mode="after")
    def _no_benchmark(self) -> PriceTemplate:
        for c in self.components:
            if c.category is CostCategory.BENCHMARK:
                raise ValueError("the benchmark line comes from the decision's quotes, not the template")
            if c.observation is not None:
                raise ValueError("template lines carry amounts; dated inputs go in the quote tape")
            if c.unit not in (Unit.BOB_PER_L, Unit.USD_PER_L):
                raise ValueError("template lines are BOB/L or USD/L")
        return self


class InitialState(_Frozen):
    price_bob_per_l: Positive
    reference_benchmark_usd_per_gal: Positive  # benchmark behind the price in force (P01 trigger base)
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)


class ReplayTape(_Frozen):
    schema_version: int = 1
    tape_id: Ident
    title: str = Field(min_length=1)
    start: date  # first day of the daily schedule; the initial price is in force on it
    end: date
    calendar: CalendarSpec
    benchmark: SeriesSpec
    fx: SeriesSpec
    quotes: tuple[Quote, ...] = Field(min_length=1)
    template: PriceTemplate
    initial: InitialState
    policies: tuple[PolicySpec, ...] = Field(min_length=1)
    source_note: str = ""

    @model_validator(mode="after")
    def _consistent(self) -> ReplayTape:
        if self.end <= self.start:
            raise ValueError("end must follow start")
        if self.benchmark.role is not Role.BENCHMARK or self.fx.role is not Role.FX:
            raise ValueError("benchmark and fx series specs have the wrong roles")
        keys = [(q.role, q.period, q.vintage) for q in self.quotes]
        if len(set(keys)) != len(keys):
            raise ValueError("duplicate quote (role, period, vintage)")
        seen: dict[tuple[Role, date], list] = {}
        for q in self.quotes:
            seen.setdefault((q.role, q.period), []).append(q.available_at)
        for (role, period), times in seen.items():
            if len(set(times)) != len(times):
                raise ValueError(f"two vintages of {role.value} {period} share one release time")
        ids = [p.policy_id for p in self.policies]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate policy_id")
        if sum(p.family is Family.P00_ORACLE for p in self.policies) > 1:
            raise ValueError("at most one oracle per tape")
        return self


__all__ = [
    "BOLIVIA_TZ", "LA_PAZ", "MOVING_AVERAGE_LENGTHS", "CalendarSpec", "Family", "Holiday", "InitialState",
    "PolicySpec", "PriceTemplate", "Quote", "ReplayTape", "RequestedLabel", "Role", "Roll", "RuleVersion",
    "ScheduleKind", "ScheduleSpec", "SeriesSpec", "StaleRule", "Window", "local_date",
]
