"""E05: parse raw CSV into validated observations. Invalid input is rejected or flagged, never repaired."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from bdpl.data.contracts import Frequency, Observation, ObservationStatus, Series

# Exact by definition (US customary gallon = 231 in^3).
LITRES_PER_US_GALLON = Decimal("3.785411784")

UNITS = {"USD/gal", "USD/L", "BOB/USD", "BOB/L", "L/day"}
_TO_CANONICAL: dict[tuple[str, str], Decimal] = {
    ("USD/gal", "USD/L"): 1 / LITRES_PER_US_GALLON,
}
MISSING_TOKENS = {"", ".", "NA", "N/A", "NaN", "nan", "null"}


class NormalizationError(ValueError):
    """Input that cannot become an observation. Carries every problem found, not just the first."""

    def __init__(self, problems: list[str]) -> None:
        self.problems = problems
        super().__init__(f"{len(problems)} problem(s): " + "; ".join(problems[:10]))


def convert(value: Decimal, from_unit: str, to_unit: str) -> Decimal:
    if from_unit == to_unit:
        return value
    try:
        return value * _TO_CANONICAL[(from_unit, to_unit)]
    except KeyError:
        raise NormalizationError([f"no conversion {from_unit} -> {to_unit}"]) from None


@dataclass(frozen=True)
class CsvLayout:
    date_column: str
    value_column: str
    unit: str
    date_format: str = "%Y-%m-%d"


@dataclass
class NormalizeResult:
    observations: list[Observation]
    flags: list[str] = field(default_factory=list)


def normalize_csv(
    data: bytes,
    *,
    series: Series,
    layout: CsvLayout,
    raw_sha256: str,
    available_at: datetime,
    vintage: str,
) -> NormalizeResult:
    """Validate every row; raise with all problems, or return observations plus flags.

    Rejected: unknown or mismatched unit, missing or malformed date, off-calendar
    monthly date, non-numeric or non-finite value, duplicate period.
    Flagged (kept as MISSING, never filled): empty or NA value.
    """
    problems: list[str] = []
    if layout.unit not in UNITS:
        problems.append(f"unknown unit {layout.unit!r}")
    elif layout.unit != series.unit:
        problems.append(f"unit {layout.unit!r} does not match series unit {series.unit!r}")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise NormalizationError(["raw bytes are not UTF-8"]) from None
    reader = csv.DictReader(io.StringIO(text, newline=""))
    cols = set(reader.fieldnames or ())
    for col in (layout.date_column, layout.value_column):
        if col not in cols:
            problems.append(f"missing column {col!r}")
    if problems:
        raise NormalizationError(problems)

    seen: dict[date, int] = {}
    obs: list[Observation] = []
    flags: list[str] = []
    for row_no, row in enumerate(reader, start=2):  # header is line 1
        raw_date = (row.get(layout.date_column) or "").strip()
        raw_val = (row.get(layout.value_column) or "").strip()
        if not raw_date:
            problems.append(f"line {row_no}: missing date")
            continue
        try:
            period = datetime.strptime(raw_date, layout.date_format).date()
        except ValueError:
            problems.append(f"line {row_no}: malformed date {raw_date!r}")
            continue
        if series.frequency is Frequency.MONTHLY and period.day != 1:
            problems.append(f"line {row_no}: monthly period {period} is not the first of the month")
            continue
        if period in seen:
            problems.append(f"line {row_no}: duplicate period {period} (first at line {seen[period]})")
            continue
        seen[period] = row_no
        if raw_val in MISSING_TOKENS:
            value, status = None, ObservationStatus.MISSING
            flags.append(f"line {row_no}: {period} value missing ({raw_val!r}); kept as MISSING")
        else:
            try:
                value = Decimal(raw_val)
            except InvalidOperation:
                problems.append(f"line {row_no}: non-numeric value {raw_val!r}")
                continue
            if not value.is_finite():
                problems.append(f"line {row_no}: non-finite value {raw_val!r}")
                continue
            status = ObservationStatus.OK
        obs.append(
            Observation(
                series_id=series.series_id,
                period=period,
                value=value,
                unit=layout.unit,
                status=status,
                available_at=available_at,
                vintage=vintage,
                raw_sha256=raw_sha256,
                raw_row=row_no,
            )
        )
    if problems:
        raise NormalizationError(problems)
    obs.sort(key=lambda o: o.period)
    return NormalizeResult(obs, flags)
