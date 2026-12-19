"""E28: the decision calendar. Cutoff, publication and effective date for every decision epoch.

MONTHLY (D04 candidate): the price for month M takes effect on day 1 of M at 00:00 Bolivian time.
The nominal cutoff day is ``cutoff_days_before_effective`` calendar days earlier, counted on real
dates (so February of a leap year has 29 days). A cutoff on a weekend or declared holiday rolls to
the preceding (default) or following business day. Information is frozen at the cutoff time; the
notice is published the same day at the publication time. ``notice_days`` is the actual number of
calendar days from the publication day to the effective day. If it falls below
``min_notice_days`` the epoch is flagged and the decision is blocked (no short-notice price).

TRIGGER_DAILY: every business day is an evaluation epoch; a change publishes that day and takes
effect ``effective_lag_days`` later.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from bdpl.policies.contracts import LA_PAZ, CalendarSpec, Roll, ScheduleKind, ScheduleSpec

ONE_DAY = timedelta(days=1)


class BusinessCalendar:
    def __init__(self, spec: CalendarSpec) -> None:
        self.spec = spec
        self._holidays = {h.on: h.name for h in spec.holidays}

    def holiday(self, d: date) -> str | None:
        return self._holidays.get(d)

    def is_business_day(self, d: date) -> bool:
        return d.weekday() < 5 and d not in self._holidays

    def roll(self, d: date, rule: Roll) -> date:
        step = -ONE_DAY if rule is Roll.PRECEDING else ONE_DAY
        while not self.is_business_day(d):
            d += step
        return d

    def why_not_business(self, d: date) -> str | None:
        if d.weekday() >= 5:
            return "weekend"
        return f"holiday ({self._holidays[d]})" if d in self._holidays else None


def local_instant(d: date, t) -> datetime:
    """A Bolivian wall-clock time as a UTC instant (Bolivia keeps UTC-4 all year)."""
    return datetime.combine(d, t, tzinfo=LA_PAZ).astimezone(UTC)


@dataclass(frozen=True)
class Epoch:
    index: int
    effective_from: date
    nominal_cutoff: date
    cutoff_date: date
    cutoff_at: datetime  # UTC
    published_at: datetime  # UTC
    notice_days: int
    rolled_because: str | None
    notice_ok: bool


def first_days(start: date, end: date) -> list[date]:
    """First days of months strictly after ``start`` and up to ``end``."""
    out = []
    y, m = start.year, start.month
    while True:
        m += 1
        if m == 13:
            y, m = y + 1, 1
        d = date(y, m, 1)
        if d > end:
            return out
        out.append(d)


def epochs(schedule: ScheduleSpec, cal: BusinessCalendar, start: date, end: date) -> list[Epoch]:
    out: list[Epoch] = []
    if schedule.kind is ScheduleKind.MONTHLY:
        for eff in first_days(start, end):
            nominal = eff - timedelta(days=schedule.cutoff_days_before_effective)
            why = cal.why_not_business(nominal)
            cut = cal.roll(nominal, schedule.roll)
            notice = (eff - cut).days
            out.append(Epoch(len(out), eff, nominal, cut, local_instant(cut, schedule.cutoff_local_time),
                             local_instant(cut, schedule.publication_local_time), notice, why,
                             notice >= schedule.min_notice_days and cut < eff))
        return out
    lag = timedelta(days=schedule.effective_lag_days)
    d = start
    while d + lag <= end:
        if cal.is_business_day(d):
            out.append(Epoch(len(out), d + lag, d, d, local_instant(d, schedule.cutoff_local_time),
                             local_instant(d, schedule.publication_local_time), lag.days, None, True))
        d += ONE_DAY
    return out


def days(start: date, end: date) -> list[date]:
    n = (end - start).days
    return [start + timedelta(days=i) for i in range(n + 1)]


__all__ = ["BusinessCalendar", "Epoch", "days", "epochs", "first_days", "local_instant"]
