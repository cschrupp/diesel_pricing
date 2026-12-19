"""Reproducible machine acquisition into the raw store. Network use only here, never in reports."""

from __future__ import annotations

import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime

from bdpl.data.catalogue import Catalogue
from bdpl.data.contracts import RawManifest, SnapshotBinding
from bdpl.data.store import RawStore

FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}"
# FRED series ID -> (catalogue source, catalogue series)
FRED_SERIES = {
    "MDFUELUSGULF": ("FRED_MDFUELUSGULF", "EIA_GULF_ULSD_M"),
    "DDFUELUSGULF": ("FRED_DDFUELUSGULF", "EIA_GULF_ULSD_D"),
}

Fetch = Callable[[str], bytes]


def _http_get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "bdpl-data-acquire/0"})
    with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310 - fixed https URL
        return resp.read()


def acquire_fred(
    fred_id: str,
    *,
    catalogue: Catalogue,
    store: RawStore,
    fetch: Fetch = _http_get,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> RawManifest:
    """Download the current FRED CSV once and record it immutably.

    FRED's default CSV is the latest vintage only, so ``available_at`` is the
    retrieval time and the series stays RETROSPECTIVE.
    """
    if fred_id not in FRED_SERIES:
        raise KeyError(f"unknown FRED series {fred_id}; known: {sorted(FRED_SERIES)}")
    source_id, series_id = FRED_SERIES[fred_id]
    src = {s.source_id: s for s in catalogue.sources}[source_id]
    ser = {s.series_id: s for s in catalogue.series}[series_id]
    url = FRED_CSV.format(series=fred_id)
    retrieved = now().replace(microsecond=0)
    data = fetch(url)
    binding = SnapshotBinding(
        series_id=series_id,
        date_column="observation_date",
        value_column=fred_id,
        unit=ser.unit,
        available_at=retrieved,
        vintage=f"FRED-{fred_id}-{retrieved:%Y%m%dT%H%M%SZ}",
    )
    return store.ingest(
        data,
        source_id=source_id,
        original_name=f"{fred_id}.csv",
        media_type="text/csv",
        retrieved_at=retrieved,
        retrieved_from=url,
        access=src.access,
        binding=binding,
    )
