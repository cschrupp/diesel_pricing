"""Reproducible machine acquisition into the raw store. Network use only here, never in reports.

FRED's CSV endpoint refuses connections from the build environment, so BDPL reads
FRED's published table page (the same page v0.1 was transcribed from). The page
bytes are stored unmodified; a CSV extracted from them by :func:`parse_fred_table`
is stored beside it with ``derived_from`` pointing at the page's digest.
"""

from __future__ import annotations

import csv
import io
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime
from html.parser import HTMLParser

from bdpl.data.catalogue import Catalogue
from bdpl.data.contracts import RawManifest, SnapshotBinding
from bdpl.data.store import RawStore

FRED_TABLE = "https://fred.stlouisfed.org/data/{series}"
# FRED series ID -> (catalogue source, catalogue series, FRED "Units" text)
FRED_SERIES = {
    "MDFUELUSGULF": ("FRED_MDFUELUSGULF", "EIA_GULF_ULSD_M", "Dollars per Gallon"),
    "DDFUELUSGULF": ("FRED_DDFUELUSGULF", "EIA_GULF_ULSD_D", "Dollars per Gallon"),
}

Fetch = Callable[[str], bytes]


class AcquisitionError(RuntimeError):
    """The downloaded page is not the expected series or cannot be read unambiguously."""


def _http_get(url: str) -> bytes:
    # Default urllib User-Agent: FRED's edge drops some custom agent strings.
    with urllib.request.urlopen(url, timeout=60) as resp:  # noqa: S310 - fixed https URL
        return resp.read()


class _TableParser(HTMLParser):
    """Collects ``<tr><th scope=row>label</th><td>value</td></tr>`` pairs, in page order."""

    def __init__(self) -> None:
        super().__init__()
        self.rows: list[tuple[str, str]] = []
        self._cell: str | None = None
        self._label: str | None = None
        self._buf: list[str] = []
        self.extra: list[str] = []  # FRED puts rows past the first 1000 in <div id="extra-rows">
        self._extra_depth = 0

    def handle_starttag(self, tag, attrs):
        if self._extra_depth:
            self._extra_depth += 1
        elif dict(attrs).get("id") == "extra-rows":
            self._extra_depth = 1
        if tag == "tr":
            self._label = None
        elif tag == "th" and dict(attrs).get("scope") == "row":
            self._cell, self._buf = "th", []
        elif tag == "td" and self._label is not None:
            self._cell, self._buf = "td", []

    def handle_data(self, data):
        if self._extra_depth:
            self.extra.append(data)
        if self._cell:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if self._extra_depth:
            self._extra_depth -= 1
        if tag == "th" and self._cell == "th":
            self._label, self._cell = "".join(self._buf).strip(), None
        elif tag == "td" and self._cell == "td":
            self.rows.append((self._label or "", "".join(self._buf).strip()))
            self._label, self._cell = None, None


def parse_fred_table(page: bytes, fred_id: str, units: str) -> tuple[bytes, dict[str, str]]:
    """Return (CSV bytes ``observation_date,<id>``, page metadata). Fails closed on any surprise."""
    p = _TableParser()
    p.feed(page.decode("utf-8"))
    meta: dict[str, str] = {}
    data: list[tuple[str, str]] = []
    for label, value in p.rows:
        if len(label) == 10 and label[4] == "-" and label[7] == "-":
            data.append((label, value))
        elif label and label not in meta:
            meta[label] = value
    if meta.get("Series ID") != fred_id:
        raise AcquisitionError(f"page is for series {meta.get('Series ID')!r}, expected {fred_id!r}")
    if meta.get("Units") != units:
        raise AcquisitionError(f"page units {meta.get('Units')!r}, expected {units!r}")
    for chunk in "".join(p.extra).split("#")[1:]:
        parts = chunk.strip().split("|")
        if len(parts) != 2:
            raise AcquisitionError(f"unreadable extra row {chunk.strip()!r}")
        data.append((parts[0].strip(), parts[1].strip()))
    if not data:
        raise AcquisitionError("no observations found on page")
    first, _, last = meta.get("Date Range", "").partition(" to ")
    if (data[0][0], data[-1][0]) != (first, last):
        raise AcquisitionError(f"page rows {data[0][0]}..{data[-1][0]} do not span Date Range {first}..{last}")
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["observation_date", fred_id])
    w.writerows(data)
    return buf.getvalue().encode(), meta


def acquire_fred(
    fred_id: str,
    *,
    catalogue: Catalogue,
    store: RawStore,
    fetch: Fetch = _http_get,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> RawManifest:
    """Download FRED's table page once, record it and its extracted CSV immutably.

    FRED serves the latest vintage only, so ``available_at`` is the retrieval
    time and the series stays RETROSPECTIVE.
    """
    if fred_id not in FRED_SERIES:
        raise KeyError(f"unknown FRED series {fred_id}; known: {sorted(FRED_SERIES)}")
    source_id, series_id, units = FRED_SERIES[fred_id]
    src = {s.source_id: s for s in catalogue.sources}[source_id]
    ser = {s.series_id: s for s in catalogue.series}[series_id]
    url = FRED_TABLE.format(series=fred_id)
    retrieved = now().replace(microsecond=0)
    page = fetch(url)
    csv_bytes, meta = parse_fred_table(page, fred_id, units)
    last = meta.get("Last Updated", "unknown")
    page_m = store.ingest(page, source_id=source_id, original_name=f"{fred_id}.html", media_type="text/html",
                          retrieved_at=retrieved, retrieved_from=url, access=src.access,
                          note=f"FRED table page; Last Updated {last}")
    binding = SnapshotBinding(
        series_id=series_id,
        date_column="observation_date",
        value_column=fred_id,
        unit=ser.unit,
        available_at=retrieved,
        vintage=f"FRED-{fred_id}-{retrieved:%Y%m%dT%H%M%SZ}",
    )
    return store.ingest(
        csv_bytes,
        source_id=source_id,
        original_name=f"{fred_id}.csv",
        media_type="text/csv",
        retrieved_at=retrieved,
        retrieved_from=url,
        access=src.access,
        binding=binding,
        derived_from=page_m.sha256,
        note=f"Extracted by bdpl.data.acquire.parse_fred_table; FRED Last Updated {last}",
    )
