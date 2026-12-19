"""Data quality and E04 source reconciliation. Reports describe; they never modify inputs."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from bdpl.data.contracts import Frequency, Observation, ObservationStatus, Series


class _Report(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def _next_month(d: date) -> date:
    return date(d.year + (d.month == 12), d.month % 12 + 1, 1)


def missing_months(periods: Sequence[date]) -> list[date]:
    if not periods:
        return []
    have = set(periods)
    out, cur = [], min(have)
    while cur < max(have):
        cur = _next_month(cur)
        if cur not in have:
            out.append(cur)
    return out


class SeriesQuality(_Report):
    series_id: str
    evidence_class: str
    vintage_mode: str
    proxy_for: str | None
    unit: str
    observations: int
    missing_values: int
    first_period: date | None
    last_period: date | None
    calendar_gaps: list[date]
    vintages: list[str]
    revised_periods: int
    raw_sha256: list[str]


def series_quality(series: Series, observations: Sequence[Observation]) -> SeriesQuality:
    obs = [o for o in observations if o.series_id == series.series_id]
    periods = sorted({o.period for o in obs})
    per_period: dict[date, set[str]] = {}
    for o in obs:
        per_period.setdefault(o.period, set()).add(o.vintage)
    gaps = missing_months(periods) if series.frequency is Frequency.MONTHLY else []
    return SeriesQuality(
        series_id=series.series_id,
        evidence_class=series.evidence_class.value,
        vintage_mode=series.vintage_mode.value,
        proxy_for=series.proxy_for,
        unit=series.unit,
        observations=len(obs),
        missing_values=sum(o.status is ObservationStatus.MISSING for o in obs),
        first_period=periods[0] if periods else None,
        last_period=periods[-1] if periods else None,
        calendar_gaps=gaps,
        vintages=sorted({o.vintage for o in obs}),
        revised_periods=sum(len(v) > 1 for v in per_period.values()),
        raw_sha256=sorted({o.raw_sha256 for o in obs}),
    )


class Difference(_Report):
    period: date
    reference: Decimal | None
    candidate: Decimal | None
    abs_diff: Decimal | None


class Reconciliation(_Report):
    """E04: candidate (e.g. a manual transcription) versus a machine-acquired reference."""

    status: str  # MATCH | DIFFERENCES | BLOCKED
    candidate_series: str
    reference_series: str | None
    tolerance: Decimal
    compared: int
    matched: int
    differences: list[Difference]
    only_in_candidate: list[date]
    only_in_reference: list[date]
    blocked_reason: str | None = None


def reconcile(
    candidate: Sequence[Observation],
    reference: Sequence[Observation] | None,
    *,
    tolerance: Decimal = Decimal("0.0005"),
    blocked_reason: str | None = None,
) -> Reconciliation:
    """Compare period by period in the same unit. Each difference is listed; none is corrected.

    The default tolerance is half a unit of the transcription's last printed digit
    (three decimals in USD/gal), so rounding alone never counts as a difference.
    """
    cand_id = candidate[0].series_id if candidate else "?"
    if reference is None:
        return Reconciliation(
            status="BLOCKED",
            candidate_series=cand_id,
            reference_series=None,
            tolerance=tolerance,
            compared=0,
            matched=0,
            differences=[],
            only_in_candidate=[],
            only_in_reference=[],
            blocked_reason=blocked_reason or "no machine-acquired reference snapshot",
        )
    units = {o.unit for o in candidate} | {o.unit for o in reference}
    if len(units) > 1:
        raise ValueError(f"reconcile needs one unit, got {sorted(units)}")
    c = {o.period: o.value for o in candidate}
    r = {o.period: o.value for o in reference}
    diffs, matched = [], 0
    for p in sorted(c.keys() & r.keys()):
        a, b = r[p], c[p]
        if a is None or b is None:
            if a is not b:
                diffs.append(Difference(period=p, reference=a, candidate=b, abs_diff=None))
            else:
                matched += 1
            continue
        d = abs(a - b)
        if d <= tolerance:
            matched += 1
        else:
            diffs.append(Difference(period=p, reference=a, candidate=b, abs_diff=d))
    only_c = sorted(c.keys() - r.keys())
    only_r = sorted(r.keys() - c.keys())
    return Reconciliation(
        status="MATCH" if not diffs and not only_c else "DIFFERENCES",
        candidate_series=cand_id,
        reference_series=reference[0].series_id if reference else None,
        tolerance=tolerance,
        compared=len(c.keys() & r.keys()),
        matched=matched,
        differences=diffs,
        only_in_candidate=only_c,
        only_in_reference=only_r,
    )
