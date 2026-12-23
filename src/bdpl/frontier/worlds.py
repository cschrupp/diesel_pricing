"""Paths of every world: S08 conditions, and S08-GEO crises starting on several dates."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date

import numpy as np

from bdpl.frontier.contracts import FrontierPlan, World
from bdpl.frontier.kernel import Dollars
from bdpl.geo.contracts import ALL, Channel, DriverMode, Overlay
from bdpl.geo.experiment import Geo, overlay_paths
from bdpl.geo.shocks import Case, compose
from bdpl.policies.calendar import days
from bdpl.risk import exact
from bdpl.risk.kernel import Frame
from bdpl.scenarios.contracts import Condition, RiskPlan
from bdpl.scenarios.sampler import NO_REGIME, Paths, sample
from bdpl.scenarios.seeds import SeedBook


@dataclass(frozen=True)
class Lab:
    """Everything a worker needs. ``frame`` holds the calendar and the starting price; its litres are not used."""

    plan: FrontierPlan
    geo: Geo
    fx: RiskPlan
    book: SeedBook
    frame: Frame

    @property
    def base_landed(self) -> float:
        b = self.geo.plan.baseline
        return b.crude + b.crack + b.premium + b.freight + b.import_costs

    def condition(self, cid: str) -> Condition:
        for p in (self.geo.risk.plan, self.fx):
            for c in p.conditions:
                if c.condition_id == cid:
                    return c
        raise KeyError(f"unknown condition {cid}")

    def overlay(self, oid: str) -> Overlay:
        return next(o for o in self.geo.plan.overlays if o.overlay_id == oid)

    def dollars(self, drain: np.ndarray) -> Dollars:
        r = self.geo.plan.reserves
        return Dollars(r.maps[0], r.opening_musd, drain, self.base_landed)


def moved(o: Overlay, onset: date, months: int) -> Overlay:
    """The crisis from ``onset`` for whole months. Its size and what stays after it are as accepted in S08-GEO."""
    k = onset.month - 1 + months
    end = date(onset.year + k // 12, k % 12 + 1, 1)
    events = tuple(e.model_copy(update={"onset": onset, "durations_days": ((end - onset).days,)}) for e in o.events)
    return o.model_copy(update={"events": events, "link": False})


def crisis(lab: Lab, o: Overlay, p: Paths, onset_month: int) -> tuple[Paths, np.ndarray]:
    months = p.diesel.shape[1]
    w = lab.geo.world(months)
    o = moved(o, w.months[onset_month], lab.plan.crisis_months)
    q, _ = overlay_paths(lab.geo, o, p, months)
    dates = days(w.months[0], w.end)
    first = [i for i, d in enumerate(dates) if d.day == 1]
    t = compose(Case(o.overlay_id, DriverMode.DIRECT, o.events, 0, 0), lab.geo.plan.exposure, dates)
    return q, t.get(Channel.USD_OUTFLOW, ALL)[first]


def world_paths(lab: Lab, w: World, batch: int) -> tuple[Paths, np.ndarray, np.ndarray]:
    """(paths, USD million leaving the reserves per path and month, onset month of each path or -1)."""
    c, months = lab.geo.risk, lab.plan.months + 1
    start = c.plan.start.model_copy(update={"months": months})
    if w.accepted_paths:  # the same path numbers as in the accepted run, whatever the batch size here
        size, first = lab.fx.monte_carlo.batch, batch * lab.plan.batch
        book = SeedBook(lab.fx.seeds)
        need = range(first // size, (first + lab.plan.batch - 1) // size + 1)
        parts = [sample(lab.condition(w.condition), lab.fx.start, c.history, book, lab.fx.namespace, i, size) for i in need]
        rows = slice(first - need[0] * size, first - need[0] * size + lab.plan.batch)
        p = Paths(*(np.vstack([getattr(x, f)[:, :months] for x in parts])[rows] for f in ("diesel", "fx", "quota", "logistics", "regime")))
    else:
        p = sample(lab.condition(w.condition), start, c.history, lab.book, lab.plan.namespace, batch, lab.plan.batch)
    drain, onset = np.zeros(p.diesel.shape), np.full(len(p), -1)
    o = lab.overlay(w.overlay)
    if not o.events:
        return p, drain, onset
    out = {k: getattr(p, k).copy() for k in ("diesel", "fx", "quota", "logistics", "regime")}
    turn = np.arange(len(p)) % len(lab.plan.onset_months)
    for j, m in enumerate(lab.plan.onset_months):
        on = turn == j
        q, d = crisis(lab, o, p.take(on), m)
        for k in out:
            out[k][on] = getattr(q, k)
        drain[on], onset[on] = d, m
    return Paths(**out), drain, onset


def flat(lab: Lab, rises: np.ndarray, fx_rises: np.ndarray, months_on: np.ndarray, onset: int) -> tuple[Paths, np.ndarray]:
    """One path per row: nothing moves but one shock. Used to find what size of shock breaks the fund."""
    s, months = lab.geo.risk.plan.start, lab.plan.months + 1
    m = np.arange(months)[None, :]
    on = (m >= onset) & (m < onset + months_on[:, None])
    after = m >= onset  # the exchange rate does not come back
    shape = on.shape
    d = np.round(s.diesel_usd_per_l * (1 + np.where(on, rises[:, None], 0)), 6)
    f = np.round(s.fx_bob_per_usd * (1 + np.where(after, fx_rises[:, None], 0)), 4)
    return Paths(d, f, np.full(shape, np.nan), np.full(shape, s.logistics_usd_per_l), np.full(shape, NO_REGIME)), np.zeros(shape)


def make_frame(geo: Geo, months: int, material_bob: float) -> Frame:
    return replace(exact.frame(geo.world(months)), material_bob=material_bob)


__all__ = ["Lab", "crisis", "flat", "make_frame", "moved", "world_paths"]
