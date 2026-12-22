"""S08 typed contracts: scenario models, conditions, stress tapes and the Monte Carlo plan.

Design: R2 §7.3 (scenario engine and Monte Carlo protocol), §9.1a (tail metrics), SLICES.md §S08,
E44–E49 and CHV-05. A *condition* is one complete set of model assumptions. A frequency computed
under a condition is conditional on it: it is never a probability for Bolivia.

Only the diesel return history is observed (S01 proxy). Every exchange-rate, logistics, quota and
demand parameter is an ASSUMPTION.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident
from bdpl.policies.contracts import CalendarSpec, ScheduleSpec
from bdpl.policies.stabilize.contracts import Arm, SupplyTerms
from bdpl.pricing.contracts import TaxRuleVersion, _Frozen

Pos = Annotated[float, Field(gt=0, allow_inf_nan=False)]
NonNeg = Annotated[float, Field(ge=0, allow_inf_nan=False)]
Real = Annotated[float, Field(allow_inf_nan=False)]
Prob = Annotated[float, Field(ge=0, le=1)]
Corr = Annotated[float, Field(gt=-1, lt=1)]
TINY = 1e-9


# --------------------------------------------------------------------------- models


class DieselKind(StrEnum):
    BLOCK = "BLOCK"  # moving-block bootstrap of observed monthly log returns (baseline)
    STATIONARY = "STATIONARY"  # random block lengths with the given mean, circular
    LOG_AR1 = "LOG_AR1"  # mean-reverting log level, block-bootstrapped residuals
    STUDENT_T = "STUDENT_T"  # independent t(4) returns with the observed spread, plus jumps
    NORMAL = "NORMAL"  # independent normal returns; test fixture and thin-tail reference


class DieselModel(_Frozen):
    kind: DieselKind
    block_months: Annotated[int, Field(ge=1, le=36)] = 6
    keep_trend: bool = False  # False: observed returns are centred, so history's trend is not extrapolated
    monthly_sd: Pos | None = None  # None: the observed standard deviation
    jump_probability: Prob = 0.0
    jump_sd: NonNeg = 0.0


class Regime(_Frozen):
    name: Ident
    monthly_drift: Real
    monthly_vol: NonNeg
    entry_jump_mean: NonNeg = 0.0  # log jump in the month the regime is entered from a better one
    entry_jump_sd: NonNeg = 0.0
    daily_usd_quota: NonNeg | None = None  # None: USD limited only by the importer's BOB; 0: freeze


class FxKind(StrEnum):
    FIXED = "FIXED"
    LOGNORMAL = "LOGNORMAL"  # the v0.1 model: constant drift and volatility, USD always available
    REGIME = "REGIME"  # monthly Markov regimes with jumps, quotas and freezes


class FxModel(_Frozen):
    kind: FxKind
    annual_drift: Real = 0.0
    annual_vol: NonNeg = 0.0
    regimes: tuple[Regime, ...] = ()  # best to worst; every path starts in the first
    transition: tuple[tuple[Prob, ...], ...] = ()
    diesel_correlation: Corr = 0.0  # between monthly diesel and FX innovations (normal scores)
    shared_tail: bool = False  # the t(4) scale of STUDENT_T diesel also scales FX: joint extremes
    worsening_multiplier: Annotated[float, Field(ge=1, le=20)] = 1.0  # on moves to a worse regime after a diesel jump

    @model_validator(mode="after")
    def _shape(self) -> FxModel:
        n = len(self.regimes)
        if (self.kind is FxKind.REGIME) != bool(n):
            raise ValueError("regimes belong to the REGIME model, and it needs them")
        if len(self.transition) != n or any(len(r) != n for r in self.transition):
            raise ValueError("the transition matrix must be square, one row per regime")
        if any(abs(sum(r) - 1) > TINY for r in self.transition):
            raise ValueError("each transition row must sum to 1")
        if any(self.worsening_multiplier * sum(r[i + 1:]) > 1 for i, r in enumerate(self.transition)):
            raise ValueError("worsening_multiplier makes a transition probability exceed 1")
        if len({r.name for r in self.regimes}) != n:
            raise ValueError("duplicate regime name")
        return self


class LogisticsModel(_Frozen):
    """Premium, freight and import costs in USD/L: log AR(1) around the starting value."""

    persistence: Annotated[float, Field(ge=0, lt=1)]
    monthly_vol: NonNeg
    diesel_correlation: Corr = 0.0


class Condition(_Frozen):
    condition_id: Ident
    title: str = Field(min_length=1)
    diesel: DieselModel
    fx: FxModel
    logistics: LogisticsModel
    annual_demand_growth: Annotated[float, Field(ge=-0.2, le=0.2)] = 0.0  # known plan, common to every arm
    ignore_quota: bool = False  # counterfactual: same rates, USD always available

    @model_validator(mode="after")
    def _tail(self) -> Condition:
        if self.fx.shared_tail and self.diesel.kind is not DieselKind.STUDENT_T:
            raise ValueError("shared_tail needs the STUDENT_T diesel model")
        return self


# --------------------------------------------------------------------------- start and stress tapes


class Start(_Frozen):
    """Common initial state. Month 0 is the known starting month; shocks begin in month 1."""

    start: date
    months: Annotated[int, Field(ge=2, le=241)]  # month 0 included
    diesel_usd_per_l: Pos
    fx_bob_per_usd: Annotated[float, Field(ge=1)]
    logistics_usd_per_l: Pos
    local_bob_per_l: NonNeg
    litres_per_day: Annotated[int, Field(gt=0)]
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)

    @model_validator(mode="after")
    def _first(self) -> Start:
        if self.start.day != 1:
            raise ValueError("start must be the first day of a month")
        return self


class Step(_Frozen):
    """Multipliers on the starting levels from ``from_month`` to ``to_month`` inclusive (None: to the end)."""

    from_month: Annotated[int, Field(ge=1)]
    to_month: Annotated[int, Field(ge=1)] | None = None
    diesel: Pos = 1.0
    fx: Pos = 1.0
    logistics: Pos = 1.0
    daily_usd_quota: NonNeg | None = None


class StressTape(_Frozen):
    """One deterministic path. Unweighted: it has no probability, and none may be computed from the set."""

    tape_id: Ident
    title: str = Field(min_length=1)
    months: Annotated[int, Field(ge=2, le=241)]
    steps: tuple[Step, ...] = ()
    diesel_annual_drift: Real = 0.0
    fx_annual_drift: Real = 0.0
    history_from: date | None = None  # observed proxy months rescaled to the starting level
    note: str = Field(min_length=1)
    probability: None = None

    @model_validator(mode="after")
    def _content(self) -> StressTape:
        if not (self.steps or self.diesel_annual_drift or self.fx_annual_drift or self.history_from):
            raise ValueError("a stress tape needs a shock")
        return self


# --------------------------------------------------------------------------- experiment


class Namespace(StrEnum):
    """Independent seed families. CHALLENGE is locked: its root is held by the reviewer (E48)."""

    DESIGN = "DESIGN"
    TUNING = "TUNING"
    CHALLENGE = "CHALLENGE"
    FIXTURE = "FIXTURE"


class Seeds(_Frozen):
    root: Annotated[int, Field(ge=0)]  # public
    challenge_commitment: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")] | None = None  # SHA-256 of the secret


class MonteCarlo(_Frozen):
    paths: Annotated[int, Field(ge=2, le=200_000)]
    batch: Annotated[int, Field(ge=2, le=5_000)]  # one substream per batch: more paths never change earlier ones
    horizons_months: tuple[Annotated[int, Field(ge=1)], ...] = Field(min_length=1)
    tail_levels: tuple[Annotated[float, Field(gt=0.5, lt=1)], ...] = Field(min_length=1)
    confidence: Annotated[float, Field(gt=0.5, lt=1)] = 0.95
    bootstrap: Annotated[int, Field(ge=100, le=10_000)] = 500
    material_arrears_bob: NonNeg = 0.0  # unpaid claims up to this amount do not count as a missed payment

    @model_validator(mode="after")
    def _whole(self) -> MonteCarlo:
        if self.paths % self.batch:
            raise ValueError("paths must be a multiple of batch")
        if list(self.horizons_months) != sorted(set(self.horizons_months)):
            raise ValueError("horizons must be distinct and in order")
        return self


class FixtureTest(_Frozen):
    """E45: sample sizes and tolerance fixed before the first run."""

    paths: Annotated[int, Field(ge=1000)]
    months: Annotated[int, Field(ge=12, le=240)]
    max_standard_errors: Pos
    tail_quantile: Annotated[float, Field(gt=0.5, lt=1)]


class ExactReplay(_Frozen):
    """Paths settled again by the accepted S03, S04 and S06 engines."""

    conditions: tuple[Ident, ...] = Field(min_length=1)
    months: Annotated[int, Field(ge=2, le=61)]
    random_paths: tuple[Annotated[int, Field(ge=0)], ...]
    worst_per_arm: Annotated[int, Field(ge=0, le=5)]
    max_money_gap_bob: Pos


class RiskPlan(_Frozen):
    schema_version: Literal[1] = 1
    plan_id: Ident
    title: str
    catalogue: str
    series_id: Ident
    namespace: Namespace = Namespace.DESIGN
    seeds: Seeds
    start: Start
    calendar: CalendarSpec
    schedule: ScheduleSpec
    tax_rule: TaxRuleVersion
    supply: SupplyTerms
    arms: tuple[Arm, ...] = Field(min_length=1)
    paired_with: Ident
    base_condition: Ident
    conditions: tuple[Condition, ...] = Field(min_length=1)
    monte_carlo: MonteCarlo
    stress: tuple[StressTape, ...] = ()
    fixture: FixtureTest
    exact: ExactReplay

    @model_validator(mode="after")
    def _refs(self) -> RiskPlan:
        for what, ids in (("arm", [a.arm_id for a in self.arms]), ("condition", [c.condition_id for c in self.conditions]),
                          ("stress tape", [t.tape_id for t in self.stress])):
            if len(set(ids)) != len(ids):
                raise ValueError(f"duplicate {what} id")
        names = {c.condition_id for c in self.conditions}
        if self.base_condition not in names or not set(self.exact.conditions) <= names:
            raise ValueError("base_condition and exact.conditions must name conditions of the plan")
        if self.paired_with not in {a.arm_id for a in self.arms}:
            raise ValueError("paired_with must name an arm of the plan")
        if self.monte_carlo.horizons_months[-1] >= self.start.months or any(t.months > self.start.months for t in self.stress):
            raise ValueError("a horizon or stress tape is longer than the plan's months")
        if self.exact.months > self.start.months or any(p >= self.monte_carlo.paths for p in self.exact.random_paths):
            raise ValueError("exact replay asks for months or paths the plan does not have")
        return self

    def condition(self, cid: str) -> Condition:
        return next(c for c in self.conditions if c.condition_id == cid)


__all__ = ["Condition", "DieselKind", "DieselModel", "ExactReplay", "FixtureTest", "FxKind", "FxModel", "LogisticsModel",
           "MonteCarlo", "Namespace", "Regime", "RiskPlan", "Seeds", "Start", "Step", "StressTape"]
