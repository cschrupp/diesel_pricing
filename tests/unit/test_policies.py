"""S05 unit tests: contracts, calendar, information set, version selection and decide()."""

import json
from datetime import UTC, date, datetime, time
from decimal import Decimal
from pathlib import Path

import pytest

from bdpl.data.contracts import EvidenceClass, ReplayTarget, Requirement
from bdpl.data.legal import RequirementStatus, TargetCompleteness
from bdpl.policies.calendar import BusinessCalendar, epochs, first_days, local_instant
from bdpl.policies.contracts import (
    CalendarSpec,
    Holiday,
    Quote,
    ReplayTape,
    Role,
    Roll,
    RuleVersion,
    ScheduleKind,
    ScheduleSpec,
)
from bdpl.policies.engine import Gate, replay
from bdpl.policies.information import known_at
from bdpl.policies.reports import report
from bdpl.policies.rules import version_in_force

D = Decimal
TRIGGER = Path("experiments/s05/tapes/e30_trigger.json")


def _raw():
    return json.loads(TRIGGER.read_text())


def _tape(raw) -> ReplayTape:
    return ReplayTape.model_validate_json(json.dumps(raw))


def _version(**kw):
    base = {"version_id": "X.V1", "adopted_at": "2026-11-20T15:00:00Z", "effective_from": "2026-12-01",
            "legal_status": "ASSUMED", "window": "LAST_N_QUOTES", "n_quotes": 7, "max_lookback_days": 21,
            "max_quote_age_days": 5, "stale_rule": "HOLD_PRIOR", "max_fallback_epochs": 1}
    return RuleVersion.model_validate_json(json.dumps(base | kw))


def _utc(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


# --- contracts ----------------------------------------------------------------------------


@pytest.mark.parametrize("kw,needle", [
    ({"adopted_at": "2026-12-01T03:00:00Z"}, "retroactive"),  # 30 Nov 23:00 La Paz is fine ...
    ({"adopted_at": "2026-12-01T04:00:00Z"}, "retroactive"),  # ... 1 Dec 00:00 La Paz is not
    ({"window": "PRIOR_CALENDAR_MONTH"}, "n_quotes is required exactly"),
    ({"stale_rule": "BLOCK"}, "BLOCK allows no fallback"),
    ({"trigger_pct": "0.05"}, "go together"),
    ({"legal_status": "VERIFIED"}, "must name its instruments"),
])
def test_rule_version_rejections(kw, needle):
    if kw.get("adopted_at") == "2026-12-01T03:00:00Z":
        assert _version(**kw).version_id == "X.V1"
        return
    with pytest.raises(ValueError, match=needle):
        _version(**kw)


def test_quote_cannot_be_released_before_its_day():
    with pytest.raises(ValueError, match="available before its own day"):
        Quote(role=Role.FX, period=date(2027, 1, 5), value=D("11.75"), available_at=_utc("2027-01-05T03:59:00Z"))
    Quote(role=Role.FX, period=date(2027, 1, 5), value=D("11.75"), available_at=_utc("2027-01-05T04:00:00Z"))


def test_timestamps_must_be_utc():
    with pytest.raises(ValueError):
        Quote.model_validate_json('{"role":"FX","period":"2027-01-05","value":"11.75",'
                                  '"available_at":"2027-01-05T18:00:00-04:00"}')


@pytest.mark.parametrize("mutate,needle", [
    (lambda r: r["quotes"].append(dict(r["quotes"][0])), "duplicate quote"),
    (lambda r: r["quotes"].append(dict(r["quotes"][0], vintage="v2")), "share one release time"),
    (lambda r: r["policies"].append(dict(r["policies"][0])), "duplicate policy_id"),
    (lambda r: r["template"]["components"].append(dict(r["template"]["components"][0], component_id="BENCH2",
                                                       category="BENCHMARK")), "benchmark line"),
    (lambda r: r["policies"][0]["versions"].append(dict(r["policies"][0]["versions"][0], version_id="ZZ.V2")),
     "duplicate version id or effective date"),
    (lambda r: r["policies"][0].update(requested_label="EXACT", exact_target=None), "must name the S01"),
    (lambda r: r["policies"].append({"policy_id": "P00", "family": "P00_ORACLE", "title": "o",
                                     "requested_label": "EXACT"}), "never be exact"),
    (lambda r: r["calendar"]["holidays"].append(r["calendar"]["holidays"][0]), "duplicate holiday"),
])
def test_tape_rejections(mutate, needle):
    raw = _raw()
    mutate(raw)
    with pytest.raises(ValueError, match=needle):
        _tape(raw)


def test_p03_only_fixed_windows_and_monthly():
    raw = _raw()
    raw["policies"] = [{"policy_id": "P03", "family": "P03_MOVING_AVERAGE", "title": "t",
                        "schedule": {"kind": "TRIGGER_DAILY"},
                        "versions": [dict(raw["policies"][0]["versions"][0], trigger_pct=None, trigger_inclusive=None,
                                          trigger_status=None)]}]
    with pytest.raises(ValueError, match="decide monthly"):
        _tape(raw)


def test_schedule_publication_not_before_cutoff():
    with pytest.raises(ValueError, match="before the information cutoff"):
        ScheduleSpec(kind=ScheduleKind.MONTHLY, cutoff_local_time=time(18), publication_local_time=time(12))


# --- calendar -------------------------------------------------------------------------------


CAL = BusinessCalendar(CalendarSpec(calendar_id="TEST_CAL", holidays=(Holiday(on=date(2028, 2, 28), name="Carnaval"),
                                                               Holiday(on=date(2028, 2, 29), name="Carnaval")),
                                    holidays_evidence=EvidenceClass.ASSUMPTION, holidays_source="test"))


def test_roll_and_business_days():
    assert CAL.roll(date(2028, 2, 28), Roll.PRECEDING) == date(2028, 2, 25)
    assert CAL.roll(date(2028, 2, 28), Roll.FOLLOWING) == date(2028, 3, 1)
    assert CAL.why_not_business(date(2028, 2, 26)) == "weekend"
    assert CAL.why_not_business(date(2028, 2, 29)) == "holiday (Carnaval)"
    assert CAL.is_business_day(date(2028, 3, 1))


def test_first_days_and_local_instant():
    assert first_days(date(2027, 12, 1), date(2028, 3, 1)) == [date(2028, 1, 1), date(2028, 2, 1), date(2028, 3, 1)]
    assert first_days(date(2027, 12, 15), date(2027, 12, 31)) == []
    assert local_instant(date(2028, 2, 29), time(12)) == datetime(2028, 2, 29, 16, tzinfo=UTC)


def test_monthly_epoch_counts_leap_days():
    sch = ScheduleSpec(kind=ScheduleKind.MONTHLY, cutoff_days_before_effective=7)
    eps = epochs(sch, CAL, date(2028, 2, 1), date(2028, 3, 31))
    assert [(e.effective_from, e.cutoff_date, e.notice_days) for e in eps] == [(date(2028, 3, 1), date(2028, 2, 23), 7)]
    sch2 = ScheduleSpec(kind=ScheduleKind.MONTHLY, cutoff_days_before_effective=7)
    eps2 = epochs(sch2, CAL, date(2027, 2, 1), date(2027, 3, 31))
    assert eps2[0].cutoff_date == date(2027, 2, 22)  # 28-day February


def test_trigger_epochs_skip_non_business_days():
    sch = ScheduleSpec(kind=ScheduleKind.TRIGGER_DAILY, effective_lag_days=1)
    eps = epochs(sch, CAL, date(2028, 2, 25), date(2028, 3, 3))
    assert [e.cutoff_date for e in eps] == [date(2028, 2, 25), date(2028, 3, 1), date(2028, 3, 2)]
    assert all(e.effective_from == e.cutoff_date.replace(day=e.cutoff_date.day + 1) for e in eps)


# --- information set and versions ----------------------------------------------------------


def _q(period, value, released, vintage="v1"):
    return Quote(role=Role.BENCHMARK, period=date.fromisoformat(period), value=D(value), available_at=_utc(released),
                 vintage=vintage)


def test_known_at_takes_latest_released_vintage_only():
    qs = [_q("2027-01-04", "1", "2027-01-05T12:00:00Z"), _q("2027-01-04", "2", "2027-01-20T12:00:00Z", "v2"),
          _q("2027-01-05", "3", "2027-01-06T12:00:00Z"), _q("2027-01-06", "4", "2027-01-07T12:00:00Z")]
    info = known_at(qs, _utc("2027-01-06T16:00:00Z"), date(2027, 1, 6))
    assert [(str(q.period), q.vintage) for q in info.benchmark] == [("2027-01-04", "v1"), ("2027-01-05", "v1")]
    later = known_at(qs, _utc("2027-01-21T16:00:00Z"), date(2027, 1, 21))
    assert [q.vintage for q in later.benchmark] == ["v2", "v1", "v1"]
    # a quote dated after the cutoff day is never used, even if (wrongly) released early
    assert known_at(qs, _utc("2027-01-30T16:00:00Z"), date(2027, 1, 5)).benchmark[-1].period == date(2027, 1, 5)


def test_version_in_force_needs_adoption_and_effective_date():
    tape = _tape(_raw())
    pol = tape.policies[0]
    assert version_in_force(pol, date(2026, 11, 30), _utc("2026-11-30T16:00:00Z")) is None
    assert version_in_force(pol, date(2026, 12, 1), _utc("2026-12-01T16:00:00Z")).version_id.endswith(".V1")


# --- legal gate ------------------------------------------------------------------------------


def _gate(exact: bool) -> Gate:
    t = ReplayTarget(target_id="P01_ANH_REPLAY", exact_label="ANH_EXACT", proxy_label="ANH_PROXY",
                     evaluation_ids=("E08",), requirements=(Requirement(requirement_id="REQ", description="r"),))
    c = TargetCompleteness(target_id=t.target_id, status="EXACT_AVAILABLE" if exact else "BLOCKED",
                           label="ANH_EXACT" if exact else "ANH_PROXY", evaluation_ids=["E08"],
                           requirements=[RequirementStatus(requirement_id="REQ", met=exact,
                                                           gaps=[] if exact else ["missing"])])
    return Gate(t, c)


def test_exact_label_only_when_target_complete():
    tape = _tape(_raw())
    blocked = report(replay(tape, {"P01_ANH_REPLAY": _gate(False)}))
    exact = report(replay(tape, {"P01_ANH_REPLAY": _gate(True)}))
    by = {p["policy_id"]: p for p in blocked["policies"]}
    assert by["P01_EXACT_REQUEST"]["status"] == "BLOCKED_LEGAL"
    ex = {p["policy_id"]: p for p in exact["policies"]}
    assert ex["P01_EXACT_REQUEST"]["status"] == "REPLAYED" and ex["P01_EXACT_REQUEST"]["label"] == "ANH_EXACT"
    assert ex["P01_TRIGGER_INCLUSIVE"]["label"] == "ANH_PROXY"  # a proxy request stays proxy
    assert blocked["status"] == exact["status"] == "PASS"


def test_missing_target_is_an_error():
    from bdpl.policies.engine import ReplayError

    with pytest.raises(ReplayError, match="not in the S01 catalogue"):
        replay(_tape(_raw()), {})
