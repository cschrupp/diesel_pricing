"""S05 identity checks, dated price notices, decision explanations and comparator summaries.

Checks are recomputed from the recorded decisions, not trusted from the engine:

* ``INFORMATION_BEFORE_CUTOFF`` (E27): every quote a decision used was released by its cutoff
  instant and describes a day on or before the cutoff day.
* ``WINDOW_AS_DECLARED`` (E29): a priced decision used exactly the declared number of quotes,
  inside the lookback, and the newest quotes were within the age limit.
* ``STATISTIC_RECOMPUTES``: the benchmark and FX statistics are the means of the recorded quotes.
* ``CALENDAR_RULE`` (E28): cutoffs are business days, rolled as declared; notice days equal the
  real day count; short notice is blocked.
* ``VERSION_IN_FORCE`` (E31): the version used is the latest one effective on the cutoff day and
  adopted before the cutoff instant; its digest matches the tape.
* ``FALLBACK_BOUNDED`` (E29): consecutive fallbacks never exceed the version's limit.
* ``PRICE_CHAIN``: each decision starts from the previous decision's price; holds and blocks
  never move the price.
* ``SCHEDULE_FROM_NOTICES``: the daily price in force equals the latest announced change already
  effective, one price per day.
* ``EXACT_GATED`` (E30): no ``EXACT`` label unless the S01 target is ``EXACT_AVAILABLE``.
* ``ORACLE_ISOLATED`` (E31): the oracle has no decisions and no notices; no decision carries its label.
"""

from __future__ import annotations

import decimal
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any

from bdpl.policies.calendar import BusinessCalendar, days, local_instant
from bdpl.policies.contracts import Roll, ScheduleKind, StaleRule, Window
from bdpl.policies.engine import PolicyRun, Replay
from bdpl.policies.oracle import ORACLE_LABEL
from bdpl.policies.rules import HOLDS, Status, prior_month, version_digest
from bdpl.pricing.engine import CONTEXT

ALL_CHECKS = ("INFORMATION_BEFORE_CUTOFF", "WINDOW_AS_DECLARED", "STATISTIC_RECOMPUTES", "CALENDAR_RULE",
              "VERSION_IN_FORCE", "FALLBACK_BOUNDED", "PRICE_CHAIN", "SCHEDULE_FROM_NOTICES", "EXACT_GATED",
              "ORACLE_ISOLATED")


def _dt(s: str) -> datetime:
    return datetime.fromisoformat(s)


def _mean(xs: list[Decimal]) -> Decimal:
    with decimal.localcontext(CONTEXT):
        return sum(xs, Decimal(0)) / len(xs)


def _checks(rep: Replay) -> list[dict[str, Any]]:
    tape = rep.tape
    cal = BusinessCalendar(tape.calendar)
    problems: dict[str, list[str]] = {c: [] for c in ALL_CHECKS}
    for run in rep.runs:
        pol = run.policy
        if run.status != "REPLAYED":
            if run.decisions or run.daily:
                problems["ORACLE_ISOLATED" if run.status == "ORACLE" else "EXACT_GATED"].append(
                    f"{pol.policy_id}: {run.status} run has decisions or prices")
            continue
        if run.label.endswith("EXACT") and not (run.gate and run.gate.exact):
            problems["EXACT_GATED"].append(f"{pol.policy_id}: EXACT label without an EXACT_AVAILABLE target")
        prev_price = tape.initial.price_bob_per_l
        versions = {v.version_id: v for v in pol.versions}
        sched = pol.schedule
        for d in run.decisions:
            tag = f"{pol.policy_id} epoch {d.epoch}"
            if d.label == ORACLE_LABEL:
                problems["ORACLE_ISOLATED"].append(f"{tag}: carries the oracle label")
            cut_at, cut_day = _dt(d.cutoff_at), date.fromisoformat(d.cutoff_date)
            used = [*d.benchmark_window, *d.fx_window]
            for q in used:
                if _dt(q.available_at) > cut_at or date.fromisoformat(q.period) > cut_day:
                    problems["INFORMATION_BEFORE_CUTOFF"].append(f"{tag}: used {q.period} released {q.available_at}")
            if d.latest_available_at and _dt(d.latest_available_at) > cut_at:
                problems["INFORMATION_BEFORE_CUTOFF"].append(f"{tag}: information set newer than cutoff")
            # calendar
            eff = date.fromisoformat(d.effective_from)
            if not cal.is_business_day(cut_day):
                problems["CALENDAR_RULE"].append(f"{tag}: cutoff {cut_day} is not a business day")
            if d.notice_days != (eff - cut_day).days:
                problems["CALENDAR_RULE"].append(f"{tag}: notice days {d.notice_days} != {(eff - cut_day).days}")
            if cut_at != local_instant(cut_day, sched.cutoff_local_time) or \
                    _dt(d.published_at) != local_instant(cut_day, sched.publication_local_time):
                problems["CALENDAR_RULE"].append(f"{tag}: cutoff or publication time differs from the schedule")
            if sched.kind is ScheduleKind.MONTHLY:
                nominal = eff - timedelta(days=sched.cutoff_days_before_effective)
                exp = nominal
                step = timedelta(days=-1 if sched.roll is Roll.PRECEDING else 1)
                while not cal.is_business_day(exp):
                    exp += step
                if eff.day != 1 or cut_day != exp or d.nominal_cutoff != nominal.isoformat():
                    problems["CALENDAR_RULE"].append(f"{tag}: cutoff {cut_day} != rolled {exp}")
                short = d.notice_days < sched.min_notice_days or cut_day >= eff
                if short != (d.status == Status.BLOCKED_NOTICE.value):
                    problems["CALENDAR_RULE"].append(f"{tag}: short notice {short} but status {d.status}")
            elif (eff - cut_day).days != sched.effective_lag_days:
                problems["CALENDAR_RULE"].append(f"{tag}: trigger lag differs")
            # version
            live = [v for v in pol.versions if v.effective_from <= cut_day and v.adopted_at <= cut_at]
            want = live[-1].version_id if live else None
            if d.status != Status.BLOCKED_NOTICE.value and d.version_id != want:
                problems["VERSION_IN_FORCE"].append(f"{tag}: used {d.version_id}, in force {want}")
            v = versions.get(d.version_id) if d.version_id else None
            if v is not None and d.version_digest != version_digest(v):
                problems["VERSION_IN_FORCE"].append(f"{tag}: version digest mismatch")
            # window and statistic
            if d.benchmark_stat_usd_per_gal is not None and v is not None:
                bvals = [Decimal(q.value) for q in d.benchmark_window]
                fvals = [Decimal(q.value) for q in d.fx_window]
                floor = cut_day - timedelta(days=v.max_lookback_days)
                age_floor = cut_day - timedelta(days=v.max_quote_age_days)
                periods = [date.fromisoformat(q.period) for q in d.benchmark_window]
                if v.window is Window.LAST_N_QUOTES and len(bvals) != v.n_quotes:
                    problems["WINDOW_AS_DECLARED"].append(f"{tag}: {len(bvals)} quotes, declared {v.n_quotes}")
                if v.window is Window.PRIOR_CALENDAR_MONTH:
                    lo, hi = prior_month(cut_day)
                    if len(bvals) < v.min_quotes or any(not lo <= p <= hi for p in periods):
                        problems["WINDOW_AS_DECLARED"].append(f"{tag}: prior-month window wrong")
                if len(fvals) != v.fx_quotes or any(p < floor for p in periods) or len(set(periods)) != len(periods):
                    problems["WINDOW_AS_DECLARED"].append(f"{tag}: window outside lookback, duplicated or FX count")
                newest = [date.fromisoformat(x) for x in (d.newest_benchmark_period, d.newest_fx_period) if x]
                if len(newest) != 2 or min(newest) < age_floor or max(periods) > newest[0] or \
                        date.fromisoformat(d.fx_window[-1].period) != newest[1]:
                    problems["WINDOW_AS_DECLARED"].append(f"{tag}: priced on stale quotes")
                if _mean(bvals) != Decimal(d.benchmark_stat_usd_per_gal) or \
                        _mean(fvals) != Decimal(d.fx_stat_bob_per_usd):
                    problems["STATISTIC_RECOMPUTES"].append(f"{tag}: statistic differs from recorded quotes")
            # price chain
            if Decimal(d.price_before) != prev_price:
                problems["PRICE_CHAIN"].append(f"{tag}: starts at {d.price_before}, previous {prev_price}")
            if d.status in {s.value for s in HOLDS} | {Status.NO_CHANGE.value} and d.price_after != d.price_before:
                problems["PRICE_CHAIN"].append(f"{tag}: {d.status} moved the price")
            if d.status == Status.CHANGE.value and d.price_after == d.price_before:
                problems["PRICE_CHAIN"].append(f"{tag}: CHANGE without a change")
            prev_price = Decimal(d.price_after)
        # fallbacks
        run_len = 0
        for d in run.decisions:
            v = versions.get(d.version_id) if d.version_id else None
            if d.status == Status.FALLBACK_HOLD.value:
                run_len += 1
                if v is None or v.stale_rule is not StaleRule.HOLD_PRIOR or run_len > v.max_fallback_epochs:
                    problems["FALLBACK_BOUNDED"].append(f"{pol.policy_id} epoch {d.epoch}: fallback {run_len}")
            elif d.status != Status.BLOCKED_DATA.value:
                run_len = 0
        # schedule
        changes = {d.effective_from: Decimal(d.price_after) for d in run.decisions if d.status == Status.CHANGE.value}
        cur = tape.initial.price_bob_per_l
        want_days = [x.isoformat() for x in days(tape.start, tape.end)]
        if [x for x, _ in run.daily] != want_days:
            problems["SCHEDULE_FROM_NOTICES"].append(f"{pol.policy_id}: schedule days differ from the calendar")
        for day, p in run.daily:
            cur = changes.get(day, cur)
            if p != cur:
                problems["SCHEDULE_FROM_NOTICES"].append(f"{pol.policy_id} {day}: {p} != {cur}")
    if [o.on for o in rep.oracle] != [x.isoformat() for x in days(tape.start, tape.end)] or \
            any(o.label != ORACLE_LABEL for o in rep.oracle):
        problems["ORACLE_ISOLATED"].append("oracle days or labels wrong")
    details = {
        "INFORMATION_BEFORE_CUTOFF": "every used quote released by the cutoff and dated on or before it",
        "WINDOW_AS_DECLARED": "declared quote count, inside the lookback, newest quotes within the age limit",
        "STATISTIC_RECOMPUTES": "benchmark and FX statistics equal the mean of the recorded quotes",
        "CALENDAR_RULE": "business-day cutoff rolled as declared, real day counts, short notice blocked",
        "VERSION_IN_FORCE": "latest version effective and adopted by the cutoff; digests match",
        "FALLBACK_BOUNDED": "consecutive stale-data fallbacks within each version's limit",
        "PRICE_CHAIN": "each decision starts from the previous price; holds never move it",
        "SCHEDULE_FROM_NOTICES": "daily price equals the latest effective announced change",
        "EXACT_GATED": "no EXACT label without an EXACT_AVAILABLE S01 target",
        "ORACLE_ISOLATED": "oracle has no decisions or notices; no decision carries its label",
    }
    return [{"id": c, "passed": not problems[c], "detail": "; ".join(problems[c][:5]) or details[c]}
            for c in ALL_CHECKS]


def _q2(x: Decimal) -> str:
    return str(x.quantize(Decimal("0.000001")))


def _summary(run: PolicyRun, oracle: dict[str, Decimal]) -> dict[str, Any]:
    by_status: dict[str, int] = {}
    for d in run.decisions:
        by_status[d.status] = by_status.get(d.status, 0) + 1
    changes = [Decimal(d.price_after) - Decimal(d.price_before) for d in run.decisions if d.status == "CHANGE"]
    gaps = [p - oracle[day] for day, p in run.daily]
    with decimal.localcontext(CONTEXT):
        mean_gap = sum(gaps, Decimal(0)) / len(gaps) if gaps else None
        mean_abs = sum((abs(g) for g in gaps), Decimal(0)) / len(gaps) if gaps else None
    return {
        "decisions": len(run.decisions), "by_status": dict(sorted(by_status.items())),
        "price_changes": len(changes),
        "largest_rise_bob_per_l": str(max(changes)) if changes and max(changes) > 0 else "0",
        "largest_fall_bob_per_l": str(min(changes)) if changes and min(changes) < 0 else "0",
        "first_price": str(run.daily[0][1]) if run.daily else None,
        "last_price": str(run.daily[-1][1]) if run.daily else None,
        "gap_vs_oracle": None if not gaps else {
            "note": "price in force minus P00 oracle gross (BOB/L); oracle is infeasible information",
            "mean": _q2(mean_gap), "mean_abs": _q2(mean_abs), "min": _q2(min(gaps)), "max": _q2(max(gaps)),
            "days_below_oracle": sum(g < 0 for g in gaps), "days": len(gaps)},
    }


def notice_text(d) -> str:
    head = {"CHANGE": "PRICE CHANGE", "NO_CHANGE": "PRICE UNCHANGED", "FALLBACK_HOLD": "PRICE HELD (stale-data fallback)",
            "BLOCKED_DATA": "NO DECISION (data)", "BLOCKED_NOTICE": "NO DECISION (notice)",
            "BLOCKED_RULE": "NO DECISION (no rule in force)", "BLOCKED_ROUNDING": "NO DECISION (rounding)"}[d.status]
    return (f"{head}: {d.price_after} BOB/L in force from {d.effective_from} (was {d.price_before}); "
            f"published {d.published_at}, information frozen {d.cutoff_at}, notice {d.notice_days} days")


def is_notice(run: PolicyRun, d) -> bool:
    """Monthly epochs always publish a notice; a daily trigger publishes only changes and problems."""
    if run.policy.schedule.kind is ScheduleKind.MONTHLY:
        return True
    return d.status != Status.NO_CHANGE.value


def report(rep: Replay) -> dict[str, Any]:
    tape = rep.tape
    checks = _checks(rep)
    oracle = {o.on: Decimal(o.gross_unrounded) for o in rep.oracle}
    policies = []
    for run in rep.runs:
        pol = run.policy
        entry: dict[str, Any] = {
            "policy_id": pol.policy_id, "family": pol.family.value, "title": pol.title, "status": run.status,
            "label": run.label, "requested_label": pol.requested_label.value,
            "schedule": pol.schedule.model_dump(mode="json") if pol.schedule else None,
            "versions": [v.model_dump(mode="json") | {"digest": version_digest(v)} for v in pol.versions],
        }
        if run.gate is not None:
            entry["legal_gate"] = {"target_id": run.gate.target.target_id, "status": run.gate.completeness.status,
                                   "gaps": run.gate.gaps()}
        if run.status == "REPLAYED":
            entry["summary"] = _summary(run, oracle)
            entry["decisions"] = [d.to_dict() for d in run.decisions]
            entry["notices"] = [{"decision_id": d.decision_id, "epoch": d.epoch, "status": d.status,
                                 "effective_from": d.effective_from, "price_bob_per_l": d.price_after,
                                 "text": notice_text(d)} for d in run.decisions if is_notice(run, d)]
            entry["daily"] = [{"on": day, "price_bob_per_l": str(p)} for day, p in run.daily]
        elif run.status == "BLOCKED_LEGAL":
            entry["note"] = (f"EXACT replay requested but {run.gate.target.target_id} is "
                             f"{run.gate.completeness.status}: no decision and no price is produced")
        else:
            entry["note"] = "infeasible same-period information; economic bound only; see oracle"
        policies.append(entry)
    return {
        "tape_id": tape.tape_id, "title": tape.title, "start": tape.start.isoformat(), "end": tape.end.isoformat(),
        "status": "PASS" if all(c["passed"] for c in checks) else "FAIL",
        "calendar": {"calendar_id": tape.calendar.calendar_id, "timezone": tape.calendar.timezone,
                     "holidays": [h.model_dump(mode="json") for h in tape.calendar.holidays],
                     "holidays_evidence": tape.calendar.holidays_evidence.value,
                     "holidays_source": tape.calendar.holidays_source},
        "inputs": {"benchmark": tape.benchmark.model_dump(mode="json"), "fx": tape.fx.model_dump(mode="json"),
                   "quotes": len(tape.quotes), "template_id": tape.template.template_id,
                   "tax_rule": tape.template.tax_rule.rule_id,
                   "initial": tape.initial.model_dump(mode="json")},
        "checks": checks, "policies": policies,
        "oracle": {"label": ORACLE_LABEL, "note": "P00: final-vintage same-day benchmark and FX through the same "
                   "S02 template; infeasible, never a notice",
                   "days": [o.__dict__ for o in rep.oracle]},
        "source_note": tape.source_note,
    }


def retroactive_changes(old: dict[str, Any], new: dict[str, Any], published_by: datetime) -> list[str]:
    """E31 audit: decisions published by ``published_by`` that a re-run would now announce differently.

    A rule change may only govern decisions after it was adopted. Comparing a recorded report with
    a re-run lists every earlier notice whose content changed; an empty list means the change was
    prospective.
    """
    if published_by.tzinfo is None:
        raise ValueError("published_by must be timezone-aware")
    cut = published_by.astimezone(UTC)
    out = []
    olds = {p["policy_id"]: p for p in old["policies"]}
    for p in new["policies"]:
        o = olds.get(p["policy_id"])
        if o is None:
            continue
        before = {d["epoch"]: d for d in o.get("decisions", []) if _dt(d["published_at"]) <= cut}
        now = {d["epoch"]: d for d in p.get("decisions", []) if d["epoch"] in before}
        for e, d in before.items():
            n = now.get(e)
            if n is None or n["decision_id"] != d["decision_id"]:
                out.append(f"{p['policy_id']} epoch {e} published {d['published_at']}: "
                           f"{d['price_after']} -> {n['price_after'] if n else 'missing'}")
    return out


__all__ = ["ALL_CHECKS", "is_notice", "notice_text", "report", "retroactive_changes"]
