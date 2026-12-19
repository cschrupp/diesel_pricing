"""S01 typed contracts: sources, series, raw manifests, observations and legal instruments.

Every number that enters BDPL is one of four evidence classes (R2 §S01 story):
a dated ``OBSERVATION``, a ``REPORTED_CLAIM``, a ``PROXY`` for a different
definition, or an ``ASSUMPTION``. ``SYNTHETIC`` marks test fixtures. The class
travels with the value; nothing downstream may upgrade it.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, model_validator

Sha256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
Ident = Annotated[str, StringConstraints(pattern=r"^[A-Z0-9][A-Z0-9_.-]{1,63}$")]


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None or value.utcoffset().total_seconds() != 0:
        raise ValueError("timestamp must be timezone-aware UTC")
    return value


UtcDatetime = Annotated[datetime, AfterValidator(_utc)]


class _Frozen(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class EvidenceClass(StrEnum):
    OBSERVATION = "OBSERVATION"
    REPORTED_CLAIM = "REPORTED_CLAIM"
    PROXY = "PROXY"
    ASSUMPTION = "ASSUMPTION"
    SYNTHETIC = "SYNTHETIC"


class Access(StrEnum):
    """Redistribution class. Anything not explicitly redistributable is treated as restricted."""

    PUBLIC_REDISTRIBUTABLE = "PUBLIC_REDISTRIBUTABLE"
    PUBLIC_NO_REDISTRIBUTION = "PUBLIC_NO_REDISTRIBUTION"
    RESTRICTED = "RESTRICTED"
    UNKNOWN = "UNKNOWN"

    @property
    def redistributable(self) -> bool:
        return self is Access.PUBLIC_REDISTRIBUTABLE


class Acquisition(StrEnum):
    """How far a source or instrument has been obtained."""

    ARCHIVED = "ARCHIVED"  # bytes held under a hash-verified raw manifest
    REFERENCED = "REFERENCED"  # primary location checked, bytes not archived here
    REPORTED_ONLY = "REPORTED_ONLY"  # known only through secondary reports
    MISSING = "MISSING"  # needed and not located


class Frequency(StrEnum):
    DAILY = "DAILY"
    MONTHLY = "MONTHLY"


class VintageMode(StrEnum):
    """Whether release times are real (point-in-time) or only an upper bound."""

    POINT_IN_TIME = "POINT_IN_TIME"
    RETROSPECTIVE = "RETROSPECTIVE"


class Source(_Frozen):
    source_id: Ident
    title: str = Field(min_length=1)
    publisher: str = Field(min_length=1)
    uri: str | None = None
    reference_ids: tuple[str, ...] = ()
    access: Access
    license_note: str = Field(min_length=1)
    acquisition: Acquisition
    note: str = ""


class Series(_Frozen):
    series_id: Ident
    source_id: Ident
    description: str = Field(min_length=1)
    frequency: Frequency
    unit: str
    evidence_class: EvidenceClass
    vintage_mode: VintageMode
    proxy_for: str | None = None
    note: str = ""

    @model_validator(mode="after")
    def _proxy_names_target(self) -> Series:
        if self.evidence_class is EvidenceClass.PROXY and not self.proxy_for:
            raise ValueError("a PROXY series must name what it stands in for (proxy_for)")
        return self


class SnapshotBinding(_Frozen):
    """How a raw CSV becomes observations of one series, and when it was knowable."""

    series_id: Ident
    date_column: str
    value_column: str
    unit: str
    date_format: str = "%Y-%m-%d"
    available_at: UtcDatetime
    vintage: str = Field(min_length=1)


class RawManifest(_Frozen):
    """Identity of one immutable raw blob. Normalized rows cite ``sha256``."""

    schema_version: int = 1
    sha256: Sha256
    bytes: int = Field(ge=0)
    source_id: Ident
    original_name: str
    media_type: str
    retrieved_at: UtcDatetime
    retrieved_from: str
    access: Access
    ingest_code_version: str
    binding: SnapshotBinding | None = None
    derived_from: Sha256 | None = None  # raw blob this one was deterministically extracted from
    note: str = ""


class ObservationStatus(StrEnum):
    OK = "OK"
    MISSING = "MISSING"  # source row present, value absent; never filled


class Observation(_Frozen):
    series_id: Ident
    period: date
    value: Decimal | None
    unit: str
    status: ObservationStatus
    available_at: UtcDatetime
    vintage: str = Field(min_length=1)
    raw_sha256: Sha256
    raw_row: int = Field(ge=1)

    @model_validator(mode="after")
    def _status_matches_value(self) -> Observation:
        if (self.value is None) != (self.status is ObservationStatus.MISSING):
            raise ValueError("value must be None exactly when status is MISSING")
        if self.value is not None and not self.value.is_finite():
            raise ValueError("value must be finite")
        return self


class InstrumentKind(StrEnum):
    DECREE = "DECREE"  # Decreto Supremo
    MINISTERIAL_RESOLUTION = "MINISTERIAL_RESOLUTION"
    REGULATOR_RESOLUTION = "REGULATOR_RESOLUTION"  # ANH RAN
    ANNOUNCEMENT = "ANNOUNCEMENT"


class LegalInstrument(_Frozen):
    """One entry of the effective-dated regulatory version registry.

    Dates are ``None`` when not verified from the instrument itself; they are
    never inferred from news reports.
    """

    instrument_id: Ident
    kind: InstrumentKind
    title: str
    issuer: str
    issued_on: date | None
    effective_from: date | None
    effective_to: date | None = None
    supersedes: tuple[Ident, ...] = ()
    acquisition: Acquisition
    raw_sha256: Sha256 | None = None
    reference_ids: tuple[str, ...] = ()
    governs: tuple[str, ...] = Field(min_length=1)
    note: str = ""

    @model_validator(mode="after")
    def _consistent(self) -> LegalInstrument:
        if (self.acquisition is Acquisition.ARCHIVED) != (self.raw_sha256 is not None):
            raise ValueError("raw_sha256 is required exactly when the instrument is ARCHIVED")
        if self.effective_from and self.effective_to and self.effective_to < self.effective_from:
            raise ValueError("effective_to precedes effective_from")
        return self


class Requirement(_Frozen):
    """An input that an exact replay needs; met only when its evidence is archived."""

    requirement_id: Ident
    description: str
    needs_instruments: tuple[Ident, ...] = ()
    needs_series: tuple[Ident, ...] = ()
    needs_sources: tuple[Ident, ...] = ()
    reference_ids: tuple[str, ...] = ()


class ReplayTarget(_Frozen):
    target_id: Ident
    exact_label: Ident
    proxy_label: Ident
    evaluation_ids: tuple[str, ...]
    requirements: tuple[Requirement, ...] = Field(min_length=1)
