"""E05: invalid units, missing dates, duplicated rows and NaN are rejected or flagged; nothing is fabricated."""

from decimal import Decimal

import pytest
from pydantic import ValidationError

from bdpl.data.contracts import Frequency, Observation, ObservationStatus
from bdpl.data.normalize import LITRES_PER_US_GALLON, CsvLayout, NormalizationError, convert, normalize_csv
from s01_helpers import SHA, obs, series, t

LAYOUT = CsvLayout("date", "v", "USD/gal")


def run(text: str, layout=LAYOUT, ser=None):
    return normalize_csv(text.encode(), series=ser or series(), layout=layout, raw_sha256=SHA,
                         available_at=t(3), vintage="V1")


def problems(text: str, **kw) -> list[str]:
    with pytest.raises(NormalizationError) as exc:
        run(text, **kw)
    return exc.value.problems


def test_valid_rows_keep_exact_decimal_and_provenance():
    res = run("date,v\n2026-01-01,2.111\n2026-02-01,2.302\n")
    assert [o.value for o in res.observations] == [Decimal("2.111"), Decimal("2.302")]
    assert {o.raw_sha256 for o in res.observations} == {SHA}
    assert [o.raw_row for o in res.observations] == [2, 3]
    assert res.flags == []


@pytest.mark.parametrize("unit", ["USD/bbl", "usd/gal", ""])
def test_unknown_unit_rejected(unit):
    assert any("unknown unit" in p for p in problems("date,v\n2026-01-01,1\n", layout=CsvLayout("date", "v", unit)))


def test_unit_mismatch_with_series_rejected():
    assert any("does not match" in p for p in problems("date,v\n2026-01-01,1\n", layout=CsvLayout("date", "v", "USD/L")))


def test_missing_column_rejected():
    assert any("missing column 'v'" in p for p in problems("date,value\n2026-01-01,1\n"))


def test_missing_and_malformed_dates_rejected_all_reported():
    ps = problems("date,v\n,1\n2026-13-01,1\n01/02/2026,1\n2026-03-15,1\n")
    assert len(ps) == 4
    assert "line 2: missing date" in ps[0]
    assert "malformed date" in ps[1] and "malformed date" in ps[2]
    assert "not the first of the month" in ps[3]


def test_daily_series_accepts_any_day():
    res = run("date,v\n2026-03-15,1\n", ser=series(freq=Frequency.DAILY))
    assert len(res.observations) == 1


def test_duplicate_period_rejected_even_if_identical():
    ps = problems("date,v\n2026-01-01,1\n2026-01-01,1\n")
    assert ps == ["line 3: duplicate period 2026-01-01 (first at line 2)"]


@pytest.mark.parametrize("token", ["", "NA", "NaN", "."])
def test_missing_value_flagged_never_filled(token):
    res = run(f"date,v\n2026-01-01,1\n2026-02-01,{token}\n2026-03-01,3\n")
    assert [o.status for o in res.observations] == [ObservationStatus.OK, ObservationStatus.MISSING, ObservationStatus.OK]
    assert res.observations[1].value is None
    assert len(res.flags) == 1 and "kept as MISSING" in res.flags[0]


@pytest.mark.parametrize("bad", ["abc", "inf", "-Infinity", "1,5"])
def test_non_numeric_or_non_finite_rejected(bad):
    text = f'date,v\n2026-01-01,"{bad}"\n'
    assert len(problems(text)) == 1


def test_observation_contract_refuses_fabrication():
    base = obs(t(1).date(), None, t(1)).model_dump()
    with pytest.raises(ValidationError, match="MISSING"):
        Observation(**{**base, "status": ObservationStatus.OK})  # a missing value cannot claim OK
    with pytest.raises(ValidationError, match="UTC"):
        obs(t(1).date(), "1", t(1).replace(tzinfo=None))


def test_gallon_conversion_is_exact():
    assert LITRES_PER_US_GALLON == Decimal("3.785411784")
    assert convert(LITRES_PER_US_GALLON, "USD/gal", "USD/L") == Decimal(1)
    assert convert(Decimal("4.208"), "USD/gal", "USD/gal") == Decimal("4.208")
    with pytest.raises(NormalizationError):
        convert(Decimal(1), "USD/L", "BOB/L")


def test_non_utf8_rejected():
    with pytest.raises(NormalizationError, match="UTF-8"):
        normalize_csv(b"\xff\xfe", series=series(), layout=LAYOUT, raw_sha256=SHA, available_at=t(3), vintage="V1")
