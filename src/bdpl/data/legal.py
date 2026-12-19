"""E08 / CHV-01: legal and source completeness. An exact label needs archived evidence for every input."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date

from pydantic import BaseModel, ConfigDict

from bdpl.data.contracts import (
    Acquisition,
    EvidenceClass,
    LegalInstrument,
    ReplayTarget,
    Requirement,
    Series,
    Source,
)


class _Report(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RequirementStatus(_Report):
    requirement_id: str
    met: bool
    gaps: list[str]


class TargetCompleteness(_Report):
    target_id: str
    status: str  # EXACT_AVAILABLE | BLOCKED
    label: str  # the only label results for this target may carry
    evaluation_ids: list[str]
    requirements: list[RequirementStatus]


def _requirement(
    req: Requirement,
    instruments: Mapping[str, LegalInstrument],
    series: Mapping[str, Series],
    sources: Mapping[str, Source],
) -> RequirementStatus:
    gaps: list[str] = []
    for iid in req.needs_instruments:
        inst = instruments.get(iid)
        if inst is None:
            gaps.append(f"instrument {iid}: not in registry")
        elif inst.acquisition is not Acquisition.ARCHIVED:
            gaps.append(f"instrument {iid}: {inst.acquisition.value}")
        elif inst.effective_from is None:
            gaps.append(f"instrument {iid}: effective date not verified")
    for sid in req.needs_sources:
        src = sources.get(sid)
        if src is None:
            gaps.append(f"source {sid}: not in registry")
        elif src.acquisition is not Acquisition.ARCHIVED:
            gaps.append(f"source {sid}: {src.acquisition.value}")
    for ser_id in req.needs_series:
        ser = series.get(ser_id)
        if ser is None:
            gaps.append(f"series {ser_id}: not in registry")
            continue
        if ser.evidence_class is not EvidenceClass.OBSERVATION:
            gaps.append(f"series {ser_id}: {ser.evidence_class.value}, not an exact observation")
        src = sources.get(ser.source_id)
        if src is None or src.acquisition is not Acquisition.ARCHIVED:
            state = "not in registry" if src is None else src.acquisition.value
            gaps.append(f"series {ser_id}: source {ser.source_id} {state}")
    return RequirementStatus(requirement_id=req.requirement_id, met=not gaps, gaps=gaps)


def completeness(
    target: ReplayTarget,
    *,
    instruments: Mapping[str, LegalInstrument],
    series: Mapping[str, Series],
    sources: Mapping[str, Source],
) -> TargetCompleteness:
    reqs = [_requirement(r, instruments, series, sources) for r in target.requirements]
    exact = all(r.met for r in reqs)
    return TargetCompleteness(
        target_id=target.target_id,
        status="EXACT_AVAILABLE" if exact else "BLOCKED",
        label=target.exact_label if exact else target.proxy_label,
        evaluation_ids=list(target.evaluation_ids),
        requirements=reqs,
    )


def in_force(instruments: Mapping[str, LegalInstrument], on: date, governs: str) -> list[LegalInstrument]:
    """Instruments with a verified effective window covering ``on`` for a topic.

    Instruments whose effective dates are unverified are never returned: an
    unknown window cannot be asserted to apply.
    """
    out = []
    for inst in instruments.values():
        if governs not in inst.governs or inst.effective_from is None:
            continue
        if inst.effective_from <= on and (inst.effective_to is None or on <= inst.effective_to):
            out.append(inst)
    return sorted(out, key=lambda i: (i.effective_from, i.instrument_id))
