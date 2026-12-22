"""S08-GEO typed contracts: events, exposure map, dollar reserves and the experiment plan.

Design: R2 §7.4, GEO_SCENARIO_CATALOG.md, SLICES.md §S08-GEO, GEO-01 to GEO-12. An event describes
what happens outside Bolivia's control, channel by channel. It has no probability: the field exists
only to be null. Severities are illustrative envelopes from the catalogue, not forecasts.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident
from bdpl.pricing.contracts import _Frozen

Pos = Annotated[float, Field(gt=0, allow_inf_nan=False)]
NonNeg = Annotated[float, Field(ge=0, allow_inf_nan=False)]
Real = Annotated[float, Field(allow_inf_nan=False)]
Share = Annotated[float, Field(ge=0, le=1)]
FAMILIES = tuple(f"GS{i:02d}" for i in range(1, 13))
LANES = 10  # a route or supplier is split into ten equal lanes; capacity is lost lane by lane


class Channel(StrEnum):
    DIESEL = "DIESEL"  # direct mode: relative change of the refined diesel benchmark
    CRUDE = "CRUDE"  # decomposed mode: relative change of crude
    CRACK = "CRACK"  # decomposed mode: USD/L added to the diesel-crude margin
    BASIS = "BASIS"  # decomposed mode: USD/L between the local benchmark and the one a hedge settles on
    PREMIUM = "PREMIUM"  # relative
    FREIGHT = "FREIGHT"  # relative; one route or all
    INSURANCE = "INSURANCE"  # USD/L; one route or all
    FX = "FX"  # relative change of BOB per USD
    USD_QUOTA = "USD_QUOTA"  # share of the normal daily USD need that cannot be bought
    USD_OUTFLOW = "USD_OUTFLOW"  # USD million a month leaving the liquid reserves for other reasons
    ROUTE_CAPACITY = "ROUTE_CAPACITY"  # share of the lanes of a route closed
    LEAD_TIME = "LEAD_TIME"  # days added to a cargo's voyage; one route or all
    SUPPLIER_CAPACITY = "SUPPLIER_CAPACITY"  # share of a supplier's lots no longer eligible or available
    DEMAND = "DEMAND"  # relative change of litres asked


RELATIVE = {Channel.DIESEL, Channel.CRUDE, Channel.PREMIUM, Channel.FREIGHT, Channel.FX, Channel.DEMAND}
SHARES = {Channel.USD_QUOTA, Channel.ROUTE_CAPACITY, Channel.SUPPLIER_CAPACITY}
ADDITIVE = {Channel.CRACK, Channel.BASIS, Channel.INSURANCE, Channel.USD_OUTFLOW, Channel.LEAD_TIME}
SCOPED = {Channel.FREIGHT, Channel.INSURANCE, Channel.LEAD_TIME, Channel.ROUTE_CAPACITY, Channel.SUPPLIER_CAPACITY}
DECOMPOSED = {Channel.CRUDE, Channel.CRACK, Channel.BASIS}
PHYSICAL = {Channel.ROUTE_CAPACITY, Channel.LEAD_TIME, Channel.SUPPLIER_CAPACITY, Channel.DEMAND}
ALL = "ALL"


class DriverMode(StrEnum):
    DIRECT = "DIRECT"
    DECOMPOSED = "DECOMPOSED"


class Overlap(StrEnum):
    """What two events do to one channel at the same time. Without a rule the overlap is refused."""

    SHARED = "SHARED"  # same cause: the larger effect applies once
    COMPOUND = "COMPOUND"  # separate causes: effects combine


class Effect(_Frozen):
    channel: Channel
    driver: Ident  # the cause; two events with the same driver must not count it twice
    magnitudes: tuple[Real, ...] = Field(min_length=1)  # one per severity, mild to severe
    scope: str = ALL  # route or supplier
    residual: Share = 0.0  # part that remains after recovery; 1: permanent
    residuals: tuple[Share, ...] | None = None  # per severity, instead of ``residual``
    overlap: Overlap | None = None

    @model_validator(mode="after")
    def _valid(self) -> Effect:
        c, m = self.channel, self.magnitudes
        if c in RELATIVE and any(x <= -1 for x in m):
            raise ValueError(f"{c}: a relative change must stay above -100%")
        if c in SHARES and any(not 0 <= x <= 1 for x in m):
            raise ValueError(f"{c}: a share must be between 0 and 1")
        if c in (Channel.USD_OUTFLOW, Channel.LEAD_TIME, Channel.INSURANCE) and any(x < 0 for x in m):
            raise ValueError(f"{c}: must not be negative")
        if c is Channel.LEAD_TIME and any(x != int(x) for x in m):
            raise ValueError("LEAD_TIME: whole days")
        if self.scope != ALL and c not in SCOPED:
            raise ValueError(f"{c} affects the whole market: it has no route or supplier scope")
        if self.residuals is not None and len(self.residuals) != len(m):
            raise ValueError("residuals need one value per severity")
        return self


class GeoEventSpec(_Frozen):
    """One external event. Its onset, duration and shape are never shown to a pricing rule."""

    event_id: Ident
    version: Annotated[int, Field(ge=1)] = 1
    title: str = Field(min_length=1)
    geography: str = Field(min_length=1)
    exposure: str = Field(min_length=1)  # how it reaches Bolivia, and what is unproven about that
    evidence_ids: tuple[str, ...] = Field(min_length=1)
    evidence_class: EvidenceClass
    onset: date
    onset_step_days: tuple[int, ...] | None = None  # per duration index, days added to the onset
    durations_days: tuple[Annotated[int, Field(ge=1)] | None, ...] = Field(min_length=1)  # None: to the end
    ramp_days: Annotated[int, Field(ge=0, le=365)] = 0
    recovery_days: Annotated[int, Field(ge=0, le=720)] = 0
    escalation: tuple[tuple[Annotated[int, Field(ge=1)], Pos], ...] = ()  # (days after onset, multiple of the effect)
    default_in_transit: bool = False  # cargoes at sea with an affected supplier are lost; payments become a claim
    effects: tuple[Effect, ...] = Field(min_length=1)
    probability: None = None
    reviewer: str | None = None

    @model_validator(mode="after")
    def _shape(self) -> GeoEventSpec:
        keys = [(e.channel, e.scope) for e in self.effects]
        if len(set(keys)) != len(keys):
            raise ValueError(f"{self.event_id}: one effect per channel and scope")
        used = {e.channel for e in self.effects}
        if Channel.DIESEL in used and used & DECOMPOSED:
            raise ValueError(f"{self.event_id}: a direct diesel change already contains crude, margin and basis")
        n = {len(e.magnitudes) for e in self.effects}
        if len(n) != 1:
            raise ValueError(f"{self.event_id}: every effect needs the same number of severities")
        if self.onset_step_days is not None and len(self.onset_step_days) != len(self.durations_days):
            raise ValueError(f"{self.event_id}: onset_step_days needs one value per duration")
        if self.default_in_transit and Channel.SUPPLIER_CAPACITY not in used:
            raise ValueError(f"{self.event_id}: default_in_transit needs an affected supplier")
        if [d for d, _ in self.escalation] != sorted({d for d, _ in self.escalation}):
            raise ValueError(f"{self.event_id}: escalation days must be distinct and in order")
        return self


class Substitute(_Frozen):
    """The only replacement allowed for lost supply. None declared: none exists."""

    supplier: Ident
    replaces: str  # affected supplier
    max_share: Share  # of the lots lost
    premium: NonNeg  # relative to the landed USD price
    extra_days: Annotated[int, Field(ge=0, le=90)]


class Family(_Frozen):
    """One catalogue family: a grid of severities by durations over one or two events."""

    family: Literal[FAMILIES]  # type: ignore[valid-type]
    title: str = Field(min_length=1)
    mode: DriverMode
    events: tuple[GeoEventSpec, ...] = Field(min_length=1)
    substitutes: tuple[Substitute, ...] = ()
    severity_labels: tuple[str, ...] = Field(min_length=1)
    duration_labels: tuple[str, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _grid(self) -> Family:
        for e in self.events:
            if len(e.effects[0].magnitudes) != len(self.severity_labels) or len(e.durations_days) != len(self.duration_labels):
                raise ValueError(f"{self.family}/{e.event_id}: grid and labels differ in size")
            check_mode(self.mode, e)
        if len({e.event_id for e in self.events}) != len(self.events):
            raise ValueError(f"{self.family}: duplicate event id")
        return self


def check_mode(mode: DriverMode, e: GeoEventSpec) -> None:
    used = {x.channel for x in e.effects}
    if mode is DriverMode.DIRECT and used & DECOMPOSED:
        raise ValueError(f"{e.event_id}: DIRECT mode refuses {sorted(used & DECOMPOSED)}; the diesel price already has them")
    if mode is DriverMode.DECOMPOSED and Channel.DIESEL in used:
        raise ValueError(f"{e.event_id}: DECOMPOSED mode refuses a direct diesel change")


class Baseline(_Frozen):
    """USD/L before any event. The parts must add up to the S08 starting cost."""

    crude: Pos
    crack: Real
    premium: NonNeg
    freight: NonNeg
    import_costs: NonNeg
    embedded: tuple[Channel, ...] = ()  # costs already inside the benchmark: no event may add them again
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)


class Lane(_Frozen):
    name: Ident
    share: Annotated[float, Field(gt=0, le=1)]


class ExposureMap(_Frozen):
    """Which part of the import programme uses each supplier and route. Synthetic until contracts are seen."""

    routes: tuple[Lane, ...] = Field(min_length=1)
    suppliers: tuple[Lane, ...] = Field(min_length=1)
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)

    @model_validator(mode="after")
    def _sums(self) -> ExposureMap:
        for group in (self.routes, self.suppliers):
            if abs(sum(x.share for x in group) - 1) > 1e-9 or len({x.name for x in group}) != len(group):
                raise ValueError("shares must sum to one, with distinct names")
            if any(abs(x.share * LANES - round(x.share * LANES)) > 1e-9 for x in group):
                raise ValueError(f"shares must be multiples of 1/{LANES}")
        return self


class ReserveMap(_Frozen):
    """Assumed link from the central bank's liquid dollars to the daily USD the importer can buy.

    At or above ``comfort`` there is no limit. Below it the daily limit falls in a straight line,
    from ``full_quota`` to nothing at ``floor``.
    """

    map_id: Ident
    comfort_musd: Pos
    floor_musd: NonNeg
    full_quota_usd: Pos
    fuel_share: Share  # part of a dearer fuel bill paid from these reserves

    @model_validator(mode="after")
    def _order(self) -> ReserveMap:
        if self.floor_musd >= self.comfort_musd:
            raise ValueError("floor must be below comfort")
        return self


class ReserveSpec(_Frozen):
    opening_musd: Pos
    maps: tuple[ReserveMap, ...] = Field(min_length=1)  # the first is used by the atlas
    evidence_class: EvidenceClass
    source_ref: str = Field(min_length=1)
    note: str = ""


class Overlay(_Frozen):
    """An event added to the ordinary S08 paths. Results are conditional on the event happening."""

    overlay_id: Ident
    title: str = Field(min_length=1)
    events: tuple[GeoEventSpec, ...] = ()
    link: bool = True  # False: no reserves model at all, which is S08 as accepted
    reserve_map: Ident | None = None
    buffer_days: Annotated[int, Field(ge=0, le=60)] | None = None  # None: as in S08
    opening_musd: Pos | None = None

    @model_validator(mode="after")
    def _cheap(self) -> Overlay:
        for e in self.events:
            check_mode(DriverMode.DIRECT, e)
            if {x.channel for x in e.effects} & PHYSICAL:
                raise ValueError(f"{self.overlay_id}: overlays carry prices and dollars only")
            if e.onset.day != 1 or e.escalation or e.ramp_days or e.recovery_days or len(e.durations_days) != 1:
                raise ValueError(f"{self.overlay_id}: overlay events are single, month-aligned steps")
        return self


class ReverseGrid(_Frozen):
    grid_id: Ident
    title: str = Field(min_length=1)
    vary: Literal["DIESEL", "USD_OUTFLOW"]
    levels: tuple[NonNeg, ...] = Field(min_length=2)
    months: tuple[Annotated[int, Field(ge=1)], ...] = Field(min_length=1)
    fixed_outflow_musd: NonNeg = 0.0

    @model_validator(mode="after")
    def _order(self) -> ReverseGrid:
        if list(self.levels) != sorted(set(self.levels)) or list(self.months) != sorted(set(self.months)):
            raise ValueError("levels and months must be distinct and in order")
        return self


class Variant(_Frozen):
    """GEO-06: same first shock, different continuation."""

    variant_id: Ident
    title: str
    event: GeoEventSpec


class Window(_Frozen):
    window_id: Ident
    title: str = Field(min_length=1)
    first: date
    last: date
    fx_note: str = Field(min_length=1)
    confounders: str = Field(min_length=1)


class IndicatorRule(_Frozen):
    """GEO-10: fixed before the first run. An indicator is kept only if every condition holds."""

    horizons: tuple[Annotated[int, Field(ge=1, le=12)], ...]
    decision_horizon: Annotated[int, Field(ge=1, le=12)]
    min_train: Annotated[int, Field(ge=36)]
    max_t_statistic: Annotated[float, Field(lt=0)]
    coverage_80_low: Share
    coverage_80_high: Share
    rise: Pos  # Brier event


class IndicatorSource(_Frozen):
    indicator_id: Ident
    title: str
    status: Literal["HELD", "MISSING"]
    vintage: str = Field(min_length=1)
    reason: str = ""


class GeoPlan(_Frozen):
    schema_version: Literal[1] = 1
    plan_id: Ident
    title: str
    base_plan: str  # the accepted S08 plan: arms, start, calendar, supply and seeds come from it
    crude_file: str
    crude_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    months: Annotated[int, Field(ge=13, le=37)]  # atlas horizon, month 0 included
    baseline: Baseline
    exposure: ExposureMap
    reserves: ReserveSpec
    families: tuple[Family, ...]
    traced: tuple[int, int]  # severity and duration index settled again by every accepted engine
    variants: tuple[Variant, ...]
    overlay_condition: Ident
    overlay_months: Annotated[int, Field(ge=12, le=120)]
    overlay_paths: Annotated[int, Field(ge=2)]
    overlays: tuple[Overlay, ...]
    hypothetical_weights: tuple[Share, ...]  # GEO-11: weights of the linked crisis, stated, not estimated
    reverse: tuple[ReverseGrid, ...]
    windows: tuple[Window, ...]
    indicator_rule: IndicatorRule
    indicators: tuple[IndicatorSource, ...]
    unseen_commitment: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")] | None = None  # GEO-12, reviewer's file

    @model_validator(mode="after")
    def _refs(self) -> GeoPlan:
        if tuple(f.family for f in self.families) != FAMILIES:
            raise ValueError("all twelve families are mandatory, in order")
        for ids in ([o.overlay_id for o in self.overlays], [v.variant_id for v in self.variants], [m.map_id for m in self.reserves.maps]):
            if len(set(ids)) != len(ids):
                raise ValueError("duplicate id")
        maps = {m.map_id for m in self.reserves.maps}
        if any(o.reserve_map and o.reserve_map not in maps for o in self.overlays):
            raise ValueError("unknown reserve map")
        scopes = {x.name for x in (*self.exposure.routes, *self.exposure.suppliers)} | {ALL}
        events = [e for f in self.families for e in f.events] + [v.event for v in self.variants] + [e for o in self.overlays for e in o.events]
        for e in events:
            for x in e.effects:
                if x.scope not in scopes:
                    raise ValueError(f"{e.event_id}: {x.scope} is not in the exposure map")
                if x.channel in self.baseline.embedded:
                    raise ValueError(f"{e.event_id}: {x.channel} is already inside the benchmark price")
        return self


class UnseenCase(_Frozen):
    case_id: Ident
    mode: DriverMode
    events: tuple[GeoEventSpec, ...] = Field(min_length=1)
    substitutes: tuple[Substitute, ...] = ()

    @model_validator(mode="after")
    def _one(self) -> UnseenCase:
        for e in self.events:
            check_mode(self.mode, e)
            if len(e.effects[0].magnitudes) != 1 or len(e.durations_days) != 1:
                raise ValueError(f"{e.event_id}: an unseen case has one severity and one duration")
        return self


class UnseenSet(_Frozen):
    """GEO-12: the reviewer's own cases. Written after the rules are frozen; the author sees only its SHA-256."""

    set_id: Ident
    author: str = Field(min_length=1)
    cases: tuple[UnseenCase, ...] = Field(min_length=1)
