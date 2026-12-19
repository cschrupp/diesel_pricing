"""P00 oracle: same-period realized economic price. An infeasible bound, never a decision.

For each day it prices the final vintage (latest release in the whole tape) of the most recent
benchmark and FX period on or before that day. That uses information nobody had when the price
had to be announced (later revisions and the day's own quote), so it is labelled ``ORACLE`` and is
kept out of the decision path: it never produces a notice and no implementable rule receives it
(E31). It exists only to measure how far each implementable price sits from realized cost.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from bdpl.policies.calendar import days
from bdpl.policies.contracts import Quote, ReplayTape, Role
from bdpl.policies.costing import price, sheet_for

ORACLE_LABEL = "ORACLE"


@dataclass(frozen=True)
class OracleDay:
    on: str
    benchmark_period: str
    benchmark_usd_per_gal: str
    fx_period: str
    fx_bob_per_usd: str
    gross_unrounded: str
    claim: str
    label: str = ORACLE_LABEL


def _final(quotes: tuple[Quote, ...], role: Role) -> list[Quote]:
    best: dict[date, Quote] = {}
    for q in quotes:
        if q.role is role and (q.period not in best or q.available_at > best[q.period].available_at):
            best[q.period] = q
    return [best[p] for p in sorted(best)]


def realized(tape: ReplayTape) -> list[OracleDay]:
    bench, fx = _final(tape.quotes, Role.BENCHMARK), _final(tape.quotes, Role.FX)
    out: list[OracleDay] = []
    bi = fi = -1
    for d in days(tape.start, tape.end):
        while bi + 1 < len(bench) and bench[bi + 1].period <= d:
            bi += 1
        while fi + 1 < len(fx) and fx[fi + 1].period <= d:
            fi += 1
        if bi < 0 or fi < 0:
            raise ValueError(f"oracle: no realized benchmark or FX on or before {d}")
        b, f = bench[bi], fx[fi]
        res = price(sheet_for(tape.template, sheet_id=f"P00.{d:%Y%m%d}", title="P00 oracle", on=d,
                              benchmark_usd_per_gal=b.value, benchmark=tape.benchmark,
                              benchmark_note=f"realized {b.period} final vintage {b.vintage}",
                              fx_bob_per_usd=f.value, fx=tape.fx, fx_note=f"realized {f.period} final vintage"))
        out.append(OracleDay(d.isoformat(), b.period.isoformat(), str(b.value), f.period.isoformat(), str(f.value),
                             str(res.gross_unrounded), res.claim.value))
    return out


__all__ = ["ORACLE_LABEL", "OracleDay", "realized"]
