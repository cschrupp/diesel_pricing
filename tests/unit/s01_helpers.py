"""Synthetic S01 builders shared by the data tests. Values are invented and labelled SYNTHETIC."""

from datetime import UTC, date, datetime
from decimal import Decimal

from bdpl.data.contracts import (
    Access,
    Acquisition,
    EvidenceClass,
    Frequency,
    Observation,
    ObservationStatus,
    Series,
    Source,
    VintageMode,
)

SHA = "0" * 64


def t(day: int, hour: int = 0) -> datetime:
    return datetime(2026, 12, day, hour, tzinfo=UTC)


def source(sid="SYN_SRC", access=Access.PUBLIC_REDISTRIBUTABLE, acquisition=Acquisition.ARCHIVED) -> Source:
    return Source(source_id=sid, title="synthetic", publisher="tests", access=access,
                  license_note="synthetic", acquisition=acquisition)


def series(sid="SYN_M", source_id="SYN_SRC", mode=VintageMode.POINT_IN_TIME, freq=Frequency.MONTHLY,
           evidence=EvidenceClass.SYNTHETIC, unit="USD/gal") -> Series:
    return Series(series_id=sid, source_id=source_id, description="synthetic", frequency=freq, unit=unit,
                  evidence_class=evidence, vintage_mode=mode,
                  proxy_for="SYN_EXACT_SERIES" if evidence is EvidenceClass.PROXY else None)


def obs(period: date, value: str | None, available_at: datetime, vintage="V1", sid="SYN_M", unit="USD/gal") -> Observation:
    return Observation(series_id=sid, period=period, value=None if value is None else Decimal(value), unit=unit,
                       status=ObservationStatus.MISSING if value is None else ObservationStatus.OK,
                       available_at=available_at, vintage=vintage, raw_sha256=SHA, raw_row=2)
