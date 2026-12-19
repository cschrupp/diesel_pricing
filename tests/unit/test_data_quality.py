"""E04 reconciliation and quality checks; reports describe differences and never alter inputs."""

from datetime import date
from decimal import Decimal

import pytest

from bdpl.data.quality import missing_months, reconcile, series_quality
from s01_helpers import obs, series, t

D = [date(2026, m, 1) for m in (1, 2, 3)]


def tape(values, sid="SYN_M"):
    return [obs(p, v, t(3), sid=sid) for p, v in zip(D, values, strict=False)]


def test_blocked_without_machine_reference():
    r = reconcile(tape(["1", "2"]), None, blocked_reason="host not reachable")
    assert (r.status, r.blocked_reason, r.compared) == ("BLOCKED", "host not reachable", 0)


def test_rounding_within_half_last_digit_matches():
    r = reconcile(tape(["2.108", "2.231"]), tape(["2.10840", "2.23060"], sid="REF"))
    assert (r.status, r.matched, r.differences) == ("MATCH", 2, [])


def test_each_difference_listed_and_input_unchanged():
    cand = tape(["2.108", "2.300", "1.000"])
    before = [o.model_copy() for o in cand]
    r = reconcile(cand, tape(["2.108", "2.231"], sid="REF"))
    assert r.status == "DIFFERENCES"
    assert [(d.period, d.reference, d.candidate, d.abs_diff) for d in r.differences] == [
        (D[1], Decimal("2.231"), Decimal("2.300"), Decimal("0.069"))
    ]
    assert r.only_in_candidate == [D[2]]
    assert cand == before


def test_missing_value_on_one_side_is_a_difference():
    r = reconcile(tape(["1", None]), tape(["1", "2"], sid="REF"))
    assert r.differences[0].candidate is None and r.status == "DIFFERENCES"


def test_mixed_units_refused():
    with pytest.raises(ValueError, match="one unit"):
        reconcile(tape(["1"]), [obs(D[0], "1", t(3), sid="REF", unit="USD/L")])


def test_calendar_gaps_reported_not_filled():
    assert missing_months([date(2025, 11, 1), date(2026, 2, 1)]) == [date(2025, 12, 1), date(2026, 1, 1)]
    q = series_quality(series(), [obs(D[0], "1", t(3)), obs(D[2], None, t(3)), obs(D[2], "3", t(9), "V2")])
    assert q.calendar_gaps == [D[1]]
    assert (q.observations, q.missing_values, q.revised_periods) == (3, 1, 1)
