"""Events → one time-stamped shock tape, and from it costs, exchange rate and daily USD limit.

Everything is laid out day by day on the scenario calendar. A pricing rule never sees the tape: it
sees the cost and the fund as they stand at its cutoff, as in S06.

Channel accounting (GEO-03, GEO-07):

* direct and decomposed diesel changes never mix on one tape;
* two events that touch one channel at the same time need a declared rule. Same driver: the larger
  effect applies once. Different drivers: effects combine. Anything else is refused;
* the exchange rate multiplies the USD cost lines once, in the S06 cost, and is never added here.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

import numpy as np

from bdpl.geo.contracts import (
    ADDITIVE,
    ALL,
    RELATIVE,
    SCOPED,
    Baseline,
    Channel,
    DriverMode,
    Effect,
    ExposureMap,
    Family,
    GeoEventSpec,
    Overlap,
    ReserveMap,
    Substitute,
    check_mode,
)
from bdpl.scenarios.sampler import FX_DECIMALS, NO_REGIME, USD_DECIMALS, Paths

WEEK = 7
LABELS = ("NORMAL", "CRISIS", "RECOVERY")  # latent: for reports only


class ShockError(ValueError):
    pass


@dataclass(frozen=True)
class Case:
    """A tape before composition: which events, at which severity and duration."""

    case_id: str
    mode: DriverMode
    events: tuple[GeoEventSpec, ...]
    severity: int
    duration: int
    substitutes: tuple[Substitute, ...] = ()


@dataclass(frozen=True)
class GeoShockTape:
    case: Case
    dates: tuple[date, ...]
    channels: dict[tuple[Channel, str], np.ndarray]  # one value per day; absent: no change
    regime: np.ndarray  # latent label index
    onsets: tuple[tuple[date, GeoEventSpec], ...]

    def get(self, c: Channel, scope: str = ALL) -> np.ndarray:
        return self.channels.get((c, scope), np.zeros(len(self.dates)))

    def digest(self) -> str:
        h = hashlib.sha256(f"{self.case.case_id}|{self.dates[0]}|{len(self.dates)}".encode())
        for (c, s), v in sorted(self.channels.items()):
            h.update(f"{c}|{s}".encode() + np.rint(v * 1e6).astype("<i8").tobytes())
        return h.hexdigest()


def expand(f: Family) -> list[Case]:
    return [Case(f"{f.family}_{s}_{d}", f.mode, f.events, i, j, f.substitutes)
            for i, s in enumerate(f.severity_labels) for j, d in enumerate(f.duration_labels)]


def onset(e: GeoEventSpec, duration: int) -> date:
    return e.onset + timedelta(days=e.onset_step_days[duration] if e.onset_step_days else 0)


def profile(e: GeoEventSpec, duration: int, dates: Sequence[date]) -> tuple[np.ndarray, np.ndarray]:
    """(active, fading): multiple of the effect in force, and the part of it that recovery removes.

    During the event ``active`` is 1 (or the escalation multiple, or the weekly ramp) and ``fading`` 1.
    After it, ``active`` stays at its last value and ``fading`` steps down weekly to 0.
    """
    t = np.array([(d - onset(e, duration)).days for d in dates])
    active = (t >= 0).astype(float)
    if e.ramp_days:
        active = np.where(t >= 0, np.minimum((t // WEEK + 1) * WEEK / e.ramp_days, 1), 0)
    for day, multiple in e.escalation:
        active = np.where(t >= day, multiple, active)
    length = e.durations_days[duration]
    if length is None:
        return active, np.ones(len(t))
    after = t - length
    last = np.where(after >= 0, active[np.flatnonzero(after < 0)[-1]] if (after < 0).any() else 1.0, active)
    fade = np.where(after < 0, 1.0, 0.0)
    if e.recovery_days:
        fade = np.where(after >= 0, np.maximum(1 - (after // WEEK + 1) * WEEK / e.recovery_days, 0), 1.0)
    return last, fade


def _series(e: GeoEventSpec, x: Effect, case: Case, dates: Sequence[date]) -> np.ndarray:
    active, fade = profile(e, case.duration, dates)
    left = x.residual if x.residuals is None else x.residuals[case.severity]
    v = x.magnitudes[case.severity] * active * (left + (1 - left) * fade)
    if x.channel in RELATIVE and (v <= -1).any():
        raise ShockError(f"{case.case_id}/{e.event_id}: {x.channel} would fall by 100% or more")
    if x.channel is Channel.LEAD_TIME:
        return np.ceil(v - 1e-9)
    return v if x.channel in RELATIVE or x.channel in ADDITIVE else np.minimum(v, 1.0)


def _combine(channel: Channel, name: str, parts: list[tuple[str, Effect, np.ndarray]]) -> np.ndarray:
    by_driver: dict[str, np.ndarray] = {}
    for i, (ev, x, v) in enumerate(parts):
        for other, y, u in parts[:i]:
            if not ((v != 0) & (u != 0)).any():
                continue
            want = Overlap.SHARED if x.driver == y.driver else Overlap.COMPOUND
            if ev == other or x.overlap is not want or y.overlap is not want:
                raise ShockError(f"{name}: {channel} is changed by {other} and {ev} at the same time; both must declare "
                                 f"{want.value} (driver {'shared' if x.driver == y.driver else 'different'})")
            if want is Overlap.SHARED and ((v * u) < 0).any():
                raise ShockError(f"{name}: {other} and {ev} share a driver but move {channel} in opposite directions")
        old = by_driver.get(x.driver)
        by_driver[x.driver] = v if old is None else np.where(np.abs(v) > np.abs(old), v, old)
    vs = list(by_driver.values())
    if channel in ADDITIVE:
        return np.sum(vs, axis=0)
    if channel in RELATIVE:
        return np.prod([1 + v for v in vs], axis=0) - 1
    return 1 - np.prod([1 - v for v in vs], axis=0)


def compose(case: Case, exposure: ExposureMap, dates: Sequence[date]) -> GeoShockTape:
    """Every event of a case on one calendar, each driver counted once."""
    routes, suppliers = [r.name for r in exposure.routes], [s.name for s in exposure.suppliers]
    raw: list[tuple[str, Effect, np.ndarray]] = []
    regime = np.zeros(len(dates), dtype=int)
    for e in case.events:
        check_mode(case.mode, e)
        raw += [(e.event_id, x, _series(e, x, case, dates)) for x in e.effects]
        active, fade = profile(e, case.duration, dates)
        regime = np.where((active > 0) & (fade == 1), 1, np.where((active > 0) & (regime != 1), 2, regime))
    out: dict[tuple[Channel, str], np.ndarray] = {}
    for c in Channel:
        mine = [r for r in raw if r[1].channel is c]
        if not mine:
            continue
        targets = [ALL] if c not in SCOPED else suppliers if c is Channel.SUPPLIER_CAPACITY else routes
        for t in targets:
            hit = [r for r in mine if r[1].scope in (ALL, t)]
            if hit:
                out[(c, t)] = _combine(c, case.case_id, hit)
    return GeoShockTape(case, tuple(dates), out, regime, tuple((onset(e, case.duration), e) for e in case.events))


# --------------------------------------------------------------------------- costs


@dataclass(frozen=True)
class Costs:
    """USD/L day by day. ``freight`` and ``insurance`` are per route; the averages enter the national cost."""

    diesel: np.ndarray
    hedge_benchmark: np.ndarray  # what a hedge would settle on: diesel without the local basis
    premium: np.ndarray
    freight: dict[str, np.ndarray]
    insurance: dict[str, np.ndarray]
    logistics: np.ndarray  # premium + average freight and insurance + import costs
    fx: np.ndarray

    @property
    def landed(self) -> np.ndarray:
        return self.diesel + self.logistics


def _average(x: dict[str, np.ndarray], exposure: ExposureMap) -> np.ndarray:
    return np.sum([r.share * x[r.name] for r in exposure.routes], axis=0)


def costs(t: GeoShockTape, b: Baseline, exposure: ExposureMap, fx: float) -> Costs:
    diesel = np.full(len(t.dates), b.crude + b.crack)
    basis = t.get(Channel.BASIS)
    if t.case.mode is DriverMode.DIRECT:
        diesel = diesel * (1 + t.get(Channel.DIESEL))
    else:
        diesel = b.crude * (1 + t.get(Channel.CRUDE)) + b.crack + t.get(Channel.CRACK) + basis
    premium = b.premium * (1 + t.get(Channel.PREMIUM))
    freight = {r.name: b.freight * (1 + t.get(Channel.FREIGHT, r.name)) for r in exposure.routes}
    insurance = {r.name: t.get(Channel.INSURANCE, r.name) for r in exposure.routes}
    logistics = premium + _average(freight, exposure) + _average(insurance, exposure) + b.import_costs
    if (diesel <= 0).any():
        raise ShockError(f"{t.case.case_id}: the diesel price would not be positive")
    return Costs(diesel, diesel - basis, premium, freight, insurance, logistics, fx * (1 + t.get(Channel.FX)))


# --------------------------------------------------------------------------- dollars


def reserve_path(landed: np.ndarray, litres: np.ndarray, base_landed: float, days: np.ndarray, outflow_musd: np.ndarray,
                 other_cap_usd: np.ndarray, m: ReserveMap, opening_musd: float) -> tuple[np.ndarray, np.ndarray]:
    """(liquid reserves at the start of each month in USD million, daily USD limit they allow; NaN: none).

    ``landed`` is (paths, months) in USD/L and ``litres`` the published plan per month. In normal times
    inflows just cover needs. A dearer fuel bill drains the reserves by the extra it costs, but only
    by dollars actually sold: a limit that rations fuel also slows the drain. ``other_cap_usd`` is the
    most that can be sold in the month for other reasons. The plan, not what an arm really imported,
    sets the bill, so every rule faces the same dollar shortage.
    """
    n, months = landed.shape
    start, limit = np.empty((n, months)), np.empty((n, months))
    level = np.full(n, float(opening_musd))
    for k in range(months):
        start[:, k] = level
        part = np.clip((level - m.floor_musd) / (m.comfort_musd - m.floor_musd), 0, 1)
        limit[:, k] = np.where(level >= m.comfort_musd, np.nan, np.round(m.full_quota_usd * part))
        sold = np.fmin(np.fmin(litres[k] * landed[:, k], limit[:, k] * days[k]), other_cap_usd[:, k])
        level = np.maximum(level + m.fuel_share * (litres[k] * base_landed - sold) / 1e6 - outflow_musd[k], 0)
    return start, limit


@dataclass(frozen=True)
class Lines:
    """A shock tape as cost segments: a new one each month and whenever something changes."""

    tape: GeoShockTape
    costs: Costs
    quota: np.ndarray  # per day; NaN: no limit
    reserves: np.ndarray  # start of each month
    starts: tuple[int, ...]  # first day of each segment
    segment: np.ndarray  # segment of each day

    def paths(self) -> Paths:
        i = list(self.starts)
        row = lambda a, k: np.round(a[i], k)[None, :]
        c = self.costs
        return Paths(row(c.diesel, USD_DECIMALS), row(c.fx, FX_DECIMALS), self.quota[i][None, :], row(c.logistics, USD_DECIMALS),
                     np.full((1, len(i)), NO_REGIME))


def lines(t: GeoShockTape, b: Baseline, exposure: ExposureMap, fx: float, litres_per_day: np.ndarray, m: ReserveMap | None,
          opening_musd: float) -> Lines:
    c = costs(t, b, exposure, fx)
    base = b.crude + b.crack + b.premium + b.freight + b.import_costs
    month = np.array([(d.year - t.dates[0].year) * 12 + d.month - t.dates[0].month for d in t.dates])
    first = np.flatnonzero(np.r_[True, month[1:] != month[:-1]])
    count = np.diff(np.r_[first, len(month)])
    total = lambda v: np.add.reduceat(v, first)
    cut = t.get(Channel.USD_QUOTA)
    daily = np.where(cut > 0, np.round((1 - cut) * litres_per_day * base), np.nan)
    reserves = np.full(len(first), np.nan)
    if m is not None:
        cap = total(np.fmin(daily, litres_per_day * c.landed))
        r, limit = reserve_path((total(c.landed) / count)[None, :], total(litres_per_day), base, count, total(t.get(Channel.USD_OUTFLOW)) / count,
                                cap[None, :], m, opening_musd)
        reserves, daily = r[0], np.fmin(daily, limit[0][month])
    watch = np.vstack([np.round(c.diesel, 9), np.round(c.fx, 9), np.round(c.logistics, 9), np.nan_to_num(daily, nan=-1), month,
                       *(np.round(v, 9) for v in (*c.freight.values(), *c.insurance.values()))])
    new = np.r_[True, (watch[:, 1:] != watch[:, :-1]).any(axis=0)]
    return Lines(t, c, daily, reserves, tuple(int(i) for i in np.flatnonzero(new)), np.cumsum(new) - 1)


def attribution(t: GeoShockTape, c: Costs, b: Baseline, exposure: ExposureMap, fx: float, local: float) -> dict[str, Any]:
    """Net cost on its dearest day, split by channel in BOB/L. USD lines at the old rate, then the exchange rate once."""
    net = c.landed * c.fx + local
    i = int(np.argmax(net))
    j = i if net[i] > net[0] + 1e-9 else int(np.argmin(net))
    d = {"DIESEL": c.diesel[j] - c.diesel[0], "PREMIUM": c.premium[j] - b.premium,
         "FREIGHT": _average(c.freight, exposure)[j] - b.freight, "INSURANCE": _average(c.insurance, exposure)[j]}
    if t.case.mode is DriverMode.DECOMPOSED:
        d.pop("DIESEL")
        d = {"CRUDE": b.crude * t.get(Channel.CRUDE)[j], "CRACK": t.get(Channel.CRACK)[j], "BASIS": t.get(Channel.BASIS)[j]} | d
    parts = {k: float(v * fx) for k, v in d.items()}
    parts["FX"] = float(c.landed[j] * (c.fx[j] - fx))
    return {"on": t.dates[j].isoformat(), "base_net_bob_per_l": float(net[0]), "net_bob_per_l": float(net[j]), "parts": parts,
            "unexplained": float(net[j] - net[0] - sum(parts.values()))}


__all__ = ["Case", "Costs", "GeoShockTape", "LABELS", "Lines", "ShockError", "attribution", "compose", "costs", "expand", "lines",
           "onset", "profile", "reserve_path"]
