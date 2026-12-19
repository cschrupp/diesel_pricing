"""E06: as-of query excludes future releases and preserves revisions."""

from datetime import date
from decimal import Decimal

import pytest

from bdpl.data.asof import RetrospectiveDataError, as_of, revisions
from bdpl.data.contracts import VintageMode
from s01_helpers import obs, series, t

JAN, FEB = date(2026, 1, 1), date(2026, 2, 1)
TAPE = [
    obs(JAN, "2.00", t(2), "V1"),  # first release of January
    obs(JAN, "2.10", t(10), "V2"),  # revision released later
    obs(FEB, "3.00", t(10), "V2"),  # February first published with the revision
    obs(JAN, "9.99", t(1), "OTHER", sid="SYN_OTHER"),  # other series never leaks in
]


def test_publication_after_decision_is_invisible():
    assert as_of(TAPE, t(1), series=series()) == []
    got = as_of(TAPE, t(5), series=series())
    assert [(o.period, o.value, o.vintage) for o in got] == [(JAN, Decimal("2.00"), "V1")]


def test_revision_used_only_after_its_release():
    got = as_of(TAPE, t(10), series=series())
    assert [(o.period, o.value) for o in got] == [(JAN, Decimal("2.10")), (FEB, Decimal("3.00"))]


def test_boundary_is_inclusive_at_release_instant():
    assert len(as_of(TAPE, t(2), series=series())) == 1
    assert len(as_of(TAPE, t(1, 23), series=series())) == 0


def test_future_tape_perturbation_cannot_change_earlier_answer():
    perturbed = [*TAPE, obs(JAN, "50.00", t(20), "V3"), obs(date(2026, 3, 1), "7", t(20), "V3")]
    assert as_of(perturbed, t(10), series=series()) == as_of(TAPE, t(10), series=series())


def test_revisions_preserved_in_release_order():
    rev = revisions([o for o in TAPE if o.series_id == "SYN_M"])
    assert [o.vintage for o in rev[JAN]] == ["V1", "V2"]
    assert [o.value for o in rev[JAN]] == [Decimal("2.00"), Decimal("2.10")]


def test_retrospective_series_requires_explicit_opt_in():
    retro = series(mode=VintageMode.RETROSPECTIVE)
    with pytest.raises(RetrospectiveDataError, match="RETROSPECTIVE"):
        as_of(TAPE, t(10), series=retro)
    assert len(as_of(TAPE, t(10), series=retro, allow_retrospective=True)) == 2


def test_naive_decision_time_rejected():
    with pytest.raises(ValueError, match="UTC"):
        as_of(TAPE, t(10).replace(tzinfo=None), series=series())
