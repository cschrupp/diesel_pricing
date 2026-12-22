"""E41: the forward term of the anchor. Exact contract months, declared basis, or nothing.

A missing maturity, a stale settlement or an undeclared basis makes the term ``UNAVAILABLE``.
Nothing is interpolated, extrapolated or carried from a nearby contract. A futures price also holds
a risk premium [R18]: it is a dated market price, not an unbiased forecast.
"""

from __future__ import annotations

import decimal
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from bdpl.data.contracts import EvidenceClass
from bdpl.data.normalize import LITRES_PER_US_GALLON
from bdpl.forecasts.contracts import Basis, ForwardCurve, ForwardSpec
from bdpl.forecasts.vintage import next_month
from bdpl.policies.contracts import local_date
from bdpl.pricing.engine import CONTEXT


@dataclass(frozen=True)
class ForwardTerm:
    status: str  # MEASURED | PROXY | SYNTHETIC | UNAVAILABLE
    usd_per_l: Decimal | None
    settled_on: date | None
    latest_available_at: datetime | None
    contracts: tuple[tuple[date, Decimal], ...]  # as quoted, USD/gal
    basis_usd_per_gal: Decimal | None
    reasons: tuple[str, ...]

    @property
    def measured_claim(self) -> bool:
        return self.status == "MEASURED"


def _missing(*reasons: str) -> ForwardTerm:
    return ForwardTerm("UNAVAILABLE", None, None, None, (), None, reasons)


def forward_term(curve: ForwardCurve | None, basis: Basis | None, spec: ForwardSpec, *, cutoff: datetime,
                 effective_from: date) -> ForwardTerm:
    """Mean of the contracts exactly ``tenor_months`` after the effective month, in the target benchmark, USD/L."""
    if curve is None:
        return _missing("no forward curve is held")
    known = [q for q in curve.quotes if q.available_at <= cutoff]
    if not known:
        return _missing(f"{curve.curve_id}: no settlement available at the cutoff")
    day = max(q.settled_on for q in known)
    age = local_date(cutoff) - day
    if age > timedelta(days=spec.max_age_days):
        return _missing(f"{curve.curve_id}: latest settlement {day} is {age.days} days old (limit {spec.max_age_days})")
    board = {q.contract_month: q for q in known if q.settled_on == day}
    wanted = [next_month(effective_from.replace(day=1), k) for k in spec.tenor_months]
    absent = [m for m in wanted if m not in board]
    if absent:
        return _missing(*(f"{curve.curve_id}: no {m:%Y-%m} contract settled on {day}; not interpolated" for m in absent))
    grades = {curve.evidence_class}
    shift = Decimal(0)
    stamps = [board[m].available_at for m in wanted]
    if curve.benchmark_id != spec.target_benchmark:
        if basis is None or (basis.from_benchmark, basis.to_benchmark) != (curve.benchmark_id, spec.target_benchmark):
            return _missing(f"no declared basis from {curve.benchmark_id} to {spec.target_benchmark}")
        if basis.available_at > cutoff:
            return _missing(f"basis {curve.benchmark_id} to {spec.target_benchmark} not known at the cutoff")
        shift = basis.usd_per_gal
        grades.add(basis.evidence_class)
        stamps.append(basis.available_at)
    with decimal.localcontext(CONTEXT):
        value = (sum((board[m].usd_per_gal for m in wanted), Decimal(0)) / len(wanted) + shift) / LITRES_PER_US_GALLON
    if value <= 0:
        return _missing(f"{curve.curve_id}: basis makes the forward price non-positive")
    # The weakest input decides the label.
    status = "MEASURED" if grades == {EvidenceClass.OBSERVATION} else \
        "SYNTHETIC" if grades & {EvidenceClass.SYNTHETIC, EvidenceClass.ASSUMPTION} else "PROXY"
    return ForwardTerm(status, value, day, max(stamps), tuple((m, board[m].usd_per_gal) for m in wanted),
                       shift if curve.benchmark_id != spec.target_benchmark else None, ())
