"""E38/E39: what a monthly series showed at a cutoff.

The tracked series has no real release times (S01: ``RETROSPECTIVE``). A release rule assigns each
monthly average an *assumed* release, so that a forecast origin sees only earlier months. This stops
look-ahead across months; it cannot recover the values as first published. Results stay labelled
``RETROSPECTIVE``. A real vintage (``POINT_IN_TIME``) keeps its own timestamps.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime

from bdpl.data.asof import as_of
from bdpl.data.contracts import Observation, Series, VintageMode
from bdpl.data.normalize import LITRES_PER_US_GALLON
from bdpl.forecasts.contracts import ReleaseRule


class VintageError(ValueError):
    pass


def next_month(d: date, k: int = 1) -> date:
    y, m = divmod(d.year * 12 + d.month - 1 + k, 12)
    return date(y, m + 1, 1)


def released(period: date, rule: ReleaseRule) -> datetime:
    n = next_month(period)
    return datetime(n.year, n.month, rule.day_of_next_month, rule.hour_utc, tzinfo=UTC)


def with_assumed_release(observations: Iterable[Observation], series: Series, rule: ReleaseRule) -> list[Observation]:
    """Retrospective rows with the assumed release time; point-in-time rows unchanged."""
    if series.vintage_mode is VintageMode.POINT_IN_TIME:
        return list(observations)
    return [o.model_copy(update={"available_at": released(o.period, rule)}) for o in observations]


@dataclass(frozen=True)
class History:
    """Consecutive months known at a cutoff, in USD per litre."""

    months: tuple[date, ...]
    values: tuple[float, ...]
    latest_available_at: datetime


def history(observations: Sequence[Observation], series: Series, cutoff: datetime) -> History:
    """The latest vintage of each month released by ``cutoff``. A gap or missing month is an error, never filled."""
    rows = as_of(observations, cutoff, series=series, allow_retrospective=True)
    if not rows:
        raise VintageError(f"{series.series_id}: nothing released by {cutoff.isoformat()}")
    if series.unit != "USD/gal":
        raise VintageError(f"{series.series_id}: expected USD/gal, got {series.unit}")
    months = [o.period for o in rows]
    missing = [o.period.isoformat() for o in rows if o.value is None]
    gaps = [a.isoformat() for a, b in zip(months, months[1:]) if next_month(a) != b]
    if missing or gaps:
        raise VintageError(f"{series.series_id}: missing months {missing}, gaps after {gaps}")
    return History(tuple(months), tuple(float(o.value) / float(LITRES_PER_US_GALLON) for o in rows),
                   max(o.available_at for o in rows))
