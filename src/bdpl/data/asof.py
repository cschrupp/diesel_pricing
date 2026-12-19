"""E06: point-in-time view. What was known at a decision time, revisions preserved."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime

from bdpl.data.contracts import Observation, Series, VintageMode, _utc


class RetrospectiveDataError(RuntimeError):
    """The series has no real release times, so an as-of answer would leak hindsight."""


def as_of(
    observations: Iterable[Observation],
    decision_time: datetime,
    *,
    series: Series,
    allow_retrospective: bool = False,
) -> list[Observation]:
    """Latest vintage of each period whose ``available_at`` is at or before ``decision_time``.

    Later releases and later revisions are excluded; nothing is forward-filled.
    For RETROSPECTIVE series the caller must opt in, and the result is then a
    revised-series view, not an out-of-sample one.
    """
    _utc(decision_time)
    if series.vintage_mode is VintageMode.RETROSPECTIVE and not allow_retrospective:
        raise RetrospectiveDataError(
            f"{series.series_id} has no point-in-time release times; pass allow_retrospective=True "
            "and label results RETROSPECTIVE"
        )
    best: dict[object, Observation] = {}
    for o in observations:
        if o.series_id != series.series_id or o.available_at > decision_time:
            continue
        cur = best.get(o.period)
        if cur is None or (o.available_at, o.vintage) > (cur.available_at, cur.vintage):
            best[o.period] = o
    return [best[p] for p in sorted(best)]


def revisions(observations: Iterable[Observation]) -> dict[object, list[Observation]]:
    """Every vintage of every period, oldest release first. Nothing is discarded."""
    out: dict[object, list[Observation]] = {}
    for o in observations:
        out.setdefault(o.period, []).append(o)
    for v in out.values():
        v.sort(key=lambda o: (o.available_at, o.vintage))
    return out
