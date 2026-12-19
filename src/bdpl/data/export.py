"""E07: license gate for any export. Values leave only if their source is redistributable."""

from __future__ import annotations

import csv
import io
from collections.abc import Mapping, Sequence

from bdpl.data.contracts import Access, Observation, Series, Source

REDACTED = "REDACTED_RESTRICTED"


class ExportError(RuntimeError):
    """An export would publish a value its license does not allow."""


def export_csv(
    observations: Sequence[Observation],
    *,
    series: Mapping[str, Series],
    sources: Mapping[str, Source],
    permissions: frozenset[str] = frozenset(),
    redact: bool = True,
) -> str:
    """Render observations as public CSV.

    A value is written only when its source is PUBLIC_REDISTRIBUTABLE or its
    source ID is in ``permissions`` (an explicit, recorded grant). Otherwise the
    row keeps metadata and the value is replaced by ``REDACTED_RESTRICTED``; with
    ``redact=False`` the export fails instead. UNKNOWN access is restricted.
    """
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["series_id", "period", "value", "unit", "status", "vintage", "evidence_class", "access", "raw_sha256"])
    for o in observations:
        s = series[o.series_id]
        src = sources[s.source_id]
        allowed = src.access is Access.PUBLIC_REDISTRIBUTABLE or src.source_id in permissions
        if allowed:
            value = "" if o.value is None else str(o.value)
        elif redact:
            value = REDACTED
        else:
            raise ExportError(f"{o.series_id} {o.period}: source {src.source_id} is {src.access.value}")
        w.writerow(
            [o.series_id, o.period.isoformat(), value, o.unit, o.status.value, o.vintage,
             s.evidence_class.value, src.access.value, o.raw_sha256]
        )
    return buf.getvalue()
