"""S07 typed contracts: forecast plan, prespecified criteria, forward curves, anchors and ablation tapes.

Design: R2 §6.1 (anchor), §7.2 (forecast experiment), H04, SLICES.md §S07, E38–E43 and CHV-04 (R2-A1).

An anchor is an information signal, never an accounting cost. A forward curve is used only as
quoted: no maturity is interpolated, no missing basis is assumed, and only a curve made of
``OBSERVATION`` quotes may be called measured. Pass criteria live in the plan, not in the code
that computes results.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident, UtcDatetime
from bdpl.policies.contracts import CalendarSpec, ScheduleKind, ScheduleSpec, local_date
from bdpl.policies.stabilize.contracts import ControllerSpec, DemandPlan
from bdpl.pricing.contracts import TaxRuleVersion, _Frozen

Positive = Annotated[Decimal, Field(gt=0, allow_inf_nan=False)]
NonNeg = Annotated[Decimal, Field(ge=0, allow_inf_nan=False)]
Finite = Annotated[Decimal, Field(allow_inf_nan=False)]
Unit01 = Annotated[float, Field(gt=0, lt=1)]
Horizon = Annotated[int, Field(ge=1, le=24)]


class ModelId(StrEnum):
    NO_CHANGE = "NO_CHANGE"
    MEAN_12 = "MEAN_12"
    SEASONAL_NAIVE = "SEASONAL_NAIVE"
    LOG_AR1 = "LOG_AR1"
    DIFF_AR1 = "DIFF_AR1"  # challenger: AR(1) on monthly log changes, no drift
    EW_VOL = "EW_VOL"  # challenger: no-change centre, spread scaled by current volatility


class ReleaseRule(_Frozen):
    """Assumed release of a monthly average: this day of the following month. Not a real vintage."""

    day_of_next_month: Annotated[int, Field(ge=1, le=20)]
    hour_utc: Annotated[int, Field(ge=0, le=23)]
    evidence_class: Literal[EvidenceClass.ASSUMPTION]
    source_ref: str = Field(min_length=1)


class RetentionRule(_Frozen):
    """When a challenger replaces the baseline. Every condition must hold; otherwise the baseline stays."""

    baseline: ModelId
    decision_horizon: Horizon
    max_t_statistic: Annotated[float, Field(lt=0)]  # HAC t of the CRPS difference at the decision horizon
    coverage_80_low: Unit01
    coverage_80_high: Unit01
    coverage_horizons: tuple[Horizon, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _order(self) -> RetentionRule:
        if not self.coverage_80_low < 0.8 < self.coverage_80_high:
            raise ValueError("the coverage range must contain 0.80")
        return self


class ForecastSpec(_Frozen):
    series_id: Ident
    release: ReleaseRule
    min_train: Annotated[int, Field(ge=36)]
    horizons: tuple[Horizon, ...] = Field(min_length=1)
    baselines: tuple[ModelId, ...] = Field(min_length=1)
    challengers: tuple[ModelId, ...]
    ew_lambda: Unit01
    tail_event_rise: Unit01  # Brier event: price more than this share above the origin price
    retention: RetentionRule

    @model_validator(mode="after")
    def _consistent(self) -> ForecastSpec:
        if list(self.horizons) != sorted(set(self.horizons)):
            raise ValueError("horizons must be distinct and in order")
        ids = [*self.baselines, *self.challengers]
        if len(set(ids)) != len(ids):
            raise ValueError("a model is listed twice")
        r = self.retention
        if r.baseline not in self.baselines:
            raise ValueError("the retention baseline must be one of the baselines")
        if not {r.decision_horizon, *r.coverage_horizons} <= set(self.horizons):
            raise ValueError("retention horizons must be evaluated horizons")
        if self.min_train <= max(self.horizons) + 12:
            raise ValueError("min_train leaves too few past errors at the longest horizon")
        return self


# --------------------------------------------------------------------------- corridor bands (CHV-04)


class BandMethod(StrEnum):
    TAIL_MEAN = "TAIL_MEAN"  # mean of the lowest and highest share of months (R40 uses 6 of 22)
    QUANTILE = "QUANTILE"
    EW_QUANTILE = "EW_QUANTILE"  # quantiles with exponentially declining weights
    VOL_ADJUSTED = "VOL_ADJUSTED"  # trailing-12 median times exp(±z σ √12)
    FORWARD_ANCHORED = "FORWARD_ANCHORED"  # needs a measured curve


class BandSpec(_Frozen):
    band_id: Ident
    method: BandMethod
    window_months: Annotated[int, Field(ge=12)] | None = None  # None: expanding
    tail: Unit01 | None = None  # share of months per tail, or lower quantile
    half_life_months: Annotated[float, Field(gt=0)] | None = None
    z: Annotated[float, Field(gt=0)] | None = None

    @model_validator(mode="after")
    def _needs(self) -> BandSpec:
        m = self.method
        if (m in (BandMethod.TAIL_MEAN, BandMethod.QUANTILE, BandMethod.EW_QUANTILE)) != (self.tail is not None):
            raise ValueError(f"{self.band_id}: tail belongs to tail-mean and quantile bands, and they need it")
        if self.tail is not None and self.tail >= 0.5:
            raise ValueError(f"{self.band_id}: each tail must be below one half")
        if (m is BandMethod.EW_QUANTILE) != (self.half_life_months is not None):
            raise ValueError(f"{self.band_id}: half_life_months belongs to EW_QUANTILE")
        if (m is BandMethod.VOL_ADJUSTED) != (self.z is not None):
            raise ValueError(f"{self.band_id}: z belongs to VOL_ADJUSTED")
        return self


# --------------------------------------------------------------------------- forward curve (E41)


class CurveQuote(_Frozen):
    contract_month: date  # first day of the delivery month
    settled_on: date
    available_at: UtcDatetime
    usd_per_gal: Positive

    @model_validator(mode="after")
    def _dates(self) -> CurveQuote:
        if self.contract_month.day != 1:
            raise ValueError("contract_month must be the first of a month")
        if local_date(self.available_at) < self.settled_on:
            raise ValueError(f"settlement of {self.settled_on} available before its own day")
        if self.contract_month <= self.settled_on:
            raise ValueError(f"contract {self.contract_month} already in delivery on {self.settled_on}")
        return self


class ForwardCurve(_Frozen):
    curve_id: Ident
    benchmark_id: Ident
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)
    quotes: tuple[CurveQuote, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _unique(self) -> ForwardCurve:
        keys = [(q.settled_on, q.contract_month) for q in self.quotes]
        if len(set(keys)) != len(keys):
            raise ValueError("two settlements for the same contract and day")
        return self


class Basis(_Frozen):
    """Add to a ``from_benchmark`` quote to express it as ``to_benchmark``."""

    from_benchmark: Ident
    to_benchmark: Ident
    usd_per_gal: Finite
    available_at: UtcDatetime
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)


class ForwardSpec(_Frozen):
    target_benchmark: Ident
    tenor_months: tuple[Annotated[int, Field(ge=1, le=36)], ...] = Field(min_length=1)
    max_age_days: Annotated[int, Field(ge=0, le=31)]


# --------------------------------------------------------------------------- anchors and ablation


class ModelTerm(_Frozen):
    model: ModelId
    horizon: Horizon


class AnchorSpec(_Frozen):
    """``A = w_h H + w_f F + w_m M`` (R2 §6.1). Published reference = (1 − blend) × known + blend × A."""

    blend: Annotated[Decimal, Field(gt=0, le=1)]
    w_history: NonNeg = Decimal(0)
    w_forward: NonNeg = Decimal(0)
    w_model: NonNeg = Decimal(0)
    history_months: Literal[6, 12, 24] | None = None
    forward: ForwardSpec | None = None
    model: ModelTerm | None = None
    fallback: Literal["NO_ANCHOR", "HISTORY_ONLY"] = "NO_ANCHOR"  # when a term is missing; always recorded

    @model_validator(mode="after")
    def _weights(self) -> AnchorSpec:
        if self.w_history + self.w_forward + self.w_model != 1:
            raise ValueError("anchor weights must sum to one")
        if (self.w_forward > 0) != (self.forward is not None):
            raise ValueError("a forward weight needs a forward spec, and only then")
        if (self.w_model > 0) != (self.model is not None):
            raise ValueError("a model weight needs a model, and only then")
        if (self.w_history > 0 or self.fallback == "HISTORY_ONLY") != (self.history_months is not None):
            raise ValueError("history_months is needed exactly when history is used or is the fallback")
        return self


class Chassis(_Frozen):
    """One S06 controller with its fund seed, shared by every anchor variant."""

    chassis_id: Ident
    title: str = Field(min_length=1)
    controller: ControllerSpec
    seed_bob: NonNeg = Decimal(0)  # one explicit treasury transfer on the first day of every tape


class AnchorArm(_Frozen):
    arm_id: Ident
    title: str = Field(min_length=1)
    anchor: AnchorSpec | None = None  # None: the unmodified S06 controller
    synthetic_only: bool = False  # needs a curve, which only synthetic tapes have


class MonthlyValue(_Frozen):
    month: date
    usd_per_l: Positive


class AblationTape(_Frozen):
    """One monthly USD reference path. ``values`` empty: the plan's observed proxy series."""

    tape_id: Ident
    title: str = Field(min_length=1)
    start: date
    end: date
    values: tuple[MonthlyValue, ...] = ()
    curve: str | None = None  # relative to the plan
    note: str = ""

    @model_validator(mode="after")
    def _months(self) -> AblationTape:
        if self.start.day != 1 or self.end <= self.start:
            raise ValueError("start must be the first of a month, before end")
        ms = [v.month for v in self.values]
        if any(m.day != 1 for m in ms) or any((b.year - a.year) * 12 + b.month - a.month != 1 for a, b in zip(ms, ms[1:])):
            raise ValueError("values must be consecutive months")
        if self.curve and not self.values:
            raise ValueError("a synthetic curve cannot be attached to observed prices")
        return self


class AblationRule(_Frozen):
    """When an anchor is kept (H04). Every condition must hold for a chassis; otherwise it is rejected."""

    min_windows_steadier: Annotated[int, Field(ge=1)]
    min_windows_not_costlier: Annotated[int, Field(ge=1)]
    max_prefunding_ratio: Positive
    persistent_tape: Ident


class AblationPlan(_Frozen):
    calendar: CalendarSpec
    schedule: ScheduleSpec
    tax_rule: TaxRuleVersion
    fx_bob_per_usd: Positive
    other_net_bob_per_l: NonNeg
    demand: DemandPlan
    basis: Basis | None = None
    chassis: tuple[Chassis, ...] = Field(min_length=1)
    arms: tuple[AnchorArm, ...] = Field(min_length=2)
    tapes: tuple[str, ...] = Field(min_length=1)  # relative to the plan
    rule: AblationRule

    @model_validator(mode="after")
    def _consistent(self) -> AblationPlan:
        if self.schedule.kind is not ScheduleKind.MONTHLY:
            raise ValueError("anchors are tested on the monthly ordinary calendar (D04)")
        if [a.anchor for a in self.arms].count(None) != 1 or self.arms[0].anchor is not None:
            raise ValueError("the first arm, and only it, must be the controller without an anchor")
        for ids in ([a.arm_id for a in self.arms], [c.chassis_id for c in self.chassis]):
            if len(set(ids)) != len(ids):
                raise ValueError("duplicate ID")
        return self


class CurveCheck(_Frozen):
    """One adapter case to report: a synthetic curve read at a cutoff for an effective month."""

    check_id: Ident
    curve: str | None  # relative to the plan; None: no curve held
    with_basis: bool = True
    cutoff: UtcDatetime
    effective_from: date


class ForecastPlan(_Frozen):
    schema_version: Literal[1] = 1
    plan_id: Ident
    title: str
    catalogue: str
    forecast: ForecastSpec
    anchor_history_months: tuple[Literal[6, 12, 24], ...]
    anchor_model: ModelTerm
    anchor_targets_months: tuple[Annotated[int, Field(ge=6, le=36)], ...]
    forward: ForwardSpec
    measured_curve_note: str = Field(min_length=1)  # why no measured curve is used
    curve_checks: tuple[CurveCheck, ...] = ()
    bands: tuple[BandSpec, ...]
    late_origins: Annotated[int, Field(ge=12)]
    ablation: AblationPlan
