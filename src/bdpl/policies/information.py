"""E27: the information set a decision may see, and nothing else.

``known_at`` keeps, for each period, the latest vintage whose ``available_at`` is at or before the
cutoff instant, and only periods on or before the cutoff day. Later releases and later revisions
are invisible; nothing is forward-filled. Implementable policies receive an
:class:`InformationSet` only: they never hold the tape. The oracle (P00) is built elsewhere
(:mod:`bdpl.policies.oracle`) from realized values and is never given to a decision rule.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime

from bdpl.policies.contracts import Quote, Role


@dataclass(frozen=True)
class InformationSet:
    cutoff_at: datetime
    cutoff_date: date
    benchmark: tuple[Quote, ...]  # one per period, oldest first
    fx: tuple[Quote, ...]

    def latest_available_at(self) -> datetime | None:
        times = [q.available_at for q in (*self.benchmark, *self.fx)]
        return max(times, default=None)


def _latest(quotes: Iterable[Quote], role: Role, cutoff_at: datetime, cutoff_date: date) -> tuple[Quote, ...]:
    best: dict[date, Quote] = {}
    for q in quotes:
        if q.role is not role or q.available_at > cutoff_at or q.period > cutoff_date:
            continue
        cur = best.get(q.period)
        if cur is None or q.available_at > cur.available_at:
            best[q.period] = q
    return tuple(best[p] for p in sorted(best))


def known_at(quotes: Iterable[Quote], cutoff_at: datetime, cutoff_date: date) -> InformationSet:
    qs = tuple(quotes)
    return InformationSet(cutoff_at, cutoff_date, _latest(qs, Role.BENCHMARK, cutoff_at, cutoff_date),
                          _latest(qs, Role.FX, cutoff_at, cutoff_date))


__all__ = ["InformationSet", "known_at"]
