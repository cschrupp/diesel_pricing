"""E07: no restricted raw value leaves through an export without explicit permission."""

from datetime import date

import pytest

from bdpl.data.contracts import Access
from bdpl.data.export import REDACTED, ExportError, export_csv
from s01_helpers import obs, series, source, t

SECRET = "1.234567"  # a distinctive synthetic "licensed" quote


def setup(access: Access):
    src = source("LIC_SRC", access=access)
    ser = series("LIC_D", source_id="LIC_SRC")
    rows = [obs(date(2026, 1, 1), SECRET, t(2), sid="LIC_D")]
    return rows, {"LIC_D": ser}, {"LIC_SRC": src}


@pytest.mark.parametrize("access", [Access.RESTRICTED, Access.UNKNOWN, Access.PUBLIC_NO_REDISTRIBUTION])
def test_restricted_value_never_in_output_bytes(access):
    rows, ser, src = setup(access)
    out = export_csv(rows, series=ser, sources=src)
    assert SECRET not in out
    assert REDACTED in out and access.value in out  # metadata kept, value withheld


@pytest.mark.parametrize("access", [Access.RESTRICTED, Access.UNKNOWN])
def test_strict_export_refuses(access):
    rows, ser, src = setup(access)
    with pytest.raises(ExportError, match="LIC_SRC"):
        export_csv(rows, series=ser, sources=src, redact=False)


def test_explicit_permission_releases_value():
    rows, ser, src = setup(Access.RESTRICTED)
    assert SECRET in export_csv(rows, series=ser, sources=src, permissions=frozenset({"LIC_SRC"}))


def test_redistributable_value_exported():
    rows, ser, src = setup(Access.PUBLIC_REDISTRIBUTABLE)
    assert SECRET in export_csv(rows, series=ser, sources=src)
