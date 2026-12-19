"""Implementable comparators P01–P03 behind one ``decide(state, information, config)`` contract.

A rule sees only the :class:`~bdpl.policies.information.InformationSet` frozen at its cutoff, its
current :class:`PolicyState` and a :class:`DecisionConfig` (calendar epoch, the rule version in
force, the common price template). It never receives the tape, realized values or the oracle.

Order of checks for one epoch:

1. Notice: an epoch whose actual notice is shorter than the minimum is ``BLOCKED_NOTICE``.
2. Rule: no version in force at the cutoff → ``BLOCKED_RULE``.
3. Data (E29): the window must be complete inside ``max_lookback_days`` and the newest benchmark
   and FX quotes no older than ``max_quote_age_days``. Otherwise ``HOLD_PRIOR`` keeps the price in
   force (``FALLBACK_HOLD``, logged) for at most ``max_fallback_epochs`` consecutive epochs, and
   then, or under ``BLOCK``, the epoch is ``BLOCKED_DATA``. The window is never widened.
4. Price: the S02 service prices the window statistic; a rounding tie under an assumed rule is
   ``BLOCKED_ROUNDING``.
5. P01 only: the price changes when the moving average moves by the trigger against the benchmark
   behind the price in force (``trigger_inclusive`` decides the exact-threshold case). P02 and P03
   change whenever the rounded price differs.

A blocked or held epoch never changes the price; the price in force stays and the notice says why.
"""

from __future__ import annotations

import decimal
from dataclasses import asdict, dataclass, field, replace
from datetime import date, datetime, timedelta
from decimal import Decimal
from enum import StrEnum

from bdpl.baseline.custody import canonical_json, sha256_bytes
from bdpl.policies.calendar import Epoch
from bdpl.policies.contracts import Family, PolicySpec, PriceTemplate, Quote, RuleVersion, SeriesSpec, StaleRule, Window
from bdpl.policies.costing import price, sheet_for
from bdpl.policies.information import InformationSet
from bdpl.pricing.engine import CONTEXT, PricingError, RoundingStatus


class Status(StrEnum):
    CHANGE = "CHANGE"
    NO_CHANGE = "NO_CHANGE"
    FALLBACK_HOLD = "FALLBACK_HOLD"
    BLOCKED_DATA = "BLOCKED_DATA"
    BLOCKED_NOTICE = "BLOCKED_NOTICE"
    BLOCKED_RULE = "BLOCKED_RULE"
    BLOCKED_ROUNDING = "BLOCKED_ROUNDING"


HOLDS = {Status.FALLBACK_HOLD, Status.BLOCKED_DATA, Status.BLOCKED_NOTICE, Status.BLOCKED_RULE,
         Status.BLOCKED_ROUNDING}


@dataclass(frozen=True)
class PolicyState:
    price_bob_per_l: Decimal
    reference_benchmark_usd_per_gal: Decimal
    consecutive_fallbacks: int = 0


@dataclass(frozen=True)
class DecisionConfig:
    policy: PolicySpec
    epoch: Epoch
    version: RuleVersion | None
    template: PriceTemplate
    benchmark: SeriesSpec
    fx: SeriesSpec
    label: str


@dataclass(frozen=True)
class UsedQuote:
    period: str
    value: str
    vintage: str
    available_at: str


@dataclass(frozen=True)
class Decision:
    policy_id: str
    family: str
    label: str
    epoch: int
    version_id: str | None
    version_digest: str | None
    nominal_cutoff: str
    cutoff_date: str
    cutoff_at: str
    published_at: str
    effective_from: str
    notice_days: int
    rolled_because: str | None
    status: str
    price_before: str
    price_after: str
    candidate_unrounded: str | None
    candidate_rounded: str | None
    rounding_status: str | None
    claim: str | None
    benchmark_stat_usd_per_gal: str | None
    fx_stat_bob_per_usd: str | None
    reference_before_usd_per_gal: str
    reference_after_usd_per_gal: str
    trigger_change: str | None
    benchmark_window: tuple[UsedQuote, ...]
    fx_window: tuple[UsedQuote, ...]
    latest_available_at: str | None
    newest_benchmark_period: str | None
    newest_fx_period: str | None
    reasons: tuple[str, ...]
    decision_id: str = field(default="")

    def to_dict(self) -> dict:
        return asdict(self)


def version_digest(v: RuleVersion) -> str:
    return sha256_bytes(canonical_json(v.model_dump(mode="json")))[:16]


def version_in_force(policy: PolicySpec, cutoff_date: date, cutoff_at: datetime) -> RuleVersion | None:
    """The latest version effective on the cutoff day and adopted before the cutoff instant."""
    live = [v for v in policy.versions if v.effective_from <= cutoff_date and v.adopted_at <= cutoff_at]
    return live[-1] if live else None


def _used(qs) -> tuple[UsedQuote, ...]:
    return tuple(UsedQuote(q.period.isoformat(), str(q.value), q.vintage, q.available_at.isoformat()) for q in qs)


def _mean(values: list[Decimal]) -> Decimal:
    with decimal.localcontext(CONTEXT):
        return sum(values, Decimal(0)) / len(values)


def prior_month(d: date) -> tuple[date, date]:
    first = d.replace(day=1)
    last = first - timedelta(days=1)
    return last.replace(day=1), last


def benchmark_window(v: RuleVersion, info: InformationSet) -> tuple[tuple[Quote, ...], list[str]]:
    problems: list[str] = []
    floor = info.cutoff_date - timedelta(days=v.max_lookback_days)
    if v.window is Window.LAST_N_QUOTES:
        assert v.n_quotes is not None
        win = tuple(q for q in info.benchmark[-v.n_quotes:] if q.period >= floor)
        if len(win) < v.n_quotes:
            problems.append(f"only {len(win)} of {v.n_quotes} benchmark quotes known in the {v.max_lookback_days} "
                            f"days to {info.cutoff_date}; the window is not widened")
        return win, problems
    assert v.min_quotes is not None
    lo, hi = prior_month(info.cutoff_date)
    win = tuple(q for q in info.benchmark if lo <= q.period <= hi)
    if hi < floor:
        problems.append(f"prior month {lo:%Y-%m} ends before the {v.max_lookback_days}-day lookback")
    if len(win) < v.min_quotes:
        problems.append(f"only {len(win)} benchmark quotes known for {lo:%Y-%m}; {v.min_quotes} required")
    return win, problems


def fx_window(v: RuleVersion, info: InformationSet) -> tuple[tuple[Quote, ...], list[str]]:
    floor = info.cutoff_date - timedelta(days=v.max_lookback_days)
    win = tuple(q for q in info.fx[-v.fx_quotes:] if q.period >= floor)
    if len(win) < v.fx_quotes:
        return win, [f"only {len(win)} of {v.fx_quotes} FX quotes known in the lookback"]
    return win, []


def staleness(v: RuleVersion, info: InformationSet) -> list[str]:
    problems = []
    limit = info.cutoff_date - timedelta(days=v.max_quote_age_days)
    for name, qs in (("benchmark", info.benchmark), ("FX", info.fx)):
        if not qs:
            problems.append(f"no {name} quote known at the cutoff")
        elif qs[-1].period < limit:
            age = (info.cutoff_date - qs[-1].period).days
            problems.append(f"newest {name} quote {qs[-1].period} is {age} days old at the cutoff "
                            f"(limit {v.max_quote_age_days})")
    return problems


def _finish(d: Decision) -> Decision:
    body = d.to_dict()
    body.pop("decision_id")
    return replace(d, decision_id=sha256_bytes(canonical_json(body))[:16])


def decide(state: PolicyState, info: InformationSet, cfg: DecisionConfig) -> tuple[Decision, PolicyState]:
    """One decision epoch. Pure: the result depends only on the arguments."""
    ep, pol, v = cfg.epoch, cfg.policy, cfg.version
    before = state.price_bob_per_l
    base = dict(policy_id=pol.policy_id, family=pol.family.value, label=cfg.label, epoch=ep.index,
                version_id=v.version_id if v else None, version_digest=version_digest(v) if v else None,
                nominal_cutoff=ep.nominal_cutoff.isoformat(), cutoff_date=ep.cutoff_date.isoformat(),
                cutoff_at=ep.cutoff_at.isoformat(), published_at=ep.published_at.isoformat(),
                effective_from=ep.effective_from.isoformat(), notice_days=ep.notice_days,
                rolled_because=ep.rolled_because, price_before=str(before),
                reference_before_usd_per_gal=str(state.reference_benchmark_usd_per_gal),
                latest_available_at=(info.latest_available_at().isoformat() if info.latest_available_at() else None),
                newest_benchmark_period=info.benchmark[-1].period.isoformat() if info.benchmark else None,
                newest_fx_period=info.fx[-1].period.isoformat() if info.fx else None)
    empty = dict(candidate_unrounded=None, candidate_rounded=None, rounding_status=None, claim=None,
                 benchmark_stat_usd_per_gal=None, fx_stat_bob_per_usd=None, trigger_change=None,
                 benchmark_window=(), fx_window=())

    def hold(status: Status, reasons: list[str], new_state: PolicyState, **extra) -> tuple[Decision, PolicyState]:
        fields = base | empty | extra
        d = Decision(**fields, status=status.value, price_after=str(before),
                     reference_after_usd_per_gal=str(state.reference_benchmark_usd_per_gal), reasons=tuple(reasons))
        return _finish(d), new_state

    if not ep.notice_ok:
        return hold(Status.BLOCKED_NOTICE, [f"actual notice {ep.notice_days} days is below the minimum "
                                            f"{pol.schedule.min_notice_days}; no short-notice ordinary price"], state)
    if v is None:
        return hold(Status.BLOCKED_RULE, [f"no rule version of {pol.policy_id} in force at {ep.cutoff_at.isoformat()}"],
                    state)
    bwin, problems = benchmark_window(v, info)
    fwin, fx_problems = fx_window(v, info)
    problems += fx_problems + staleness(v, info)
    if problems:
        seen = dict(benchmark_window=_used(bwin), fx_window=_used(fwin))
        if v.stale_rule is StaleRule.HOLD_PRIOR and state.consecutive_fallbacks < v.max_fallback_epochs:
            n = state.consecutive_fallbacks + 1
            return hold(Status.FALLBACK_HOLD, [*problems, f"stale-data fallback {n} of {v.max_fallback_epochs}: "
                                               f"price in force {before} held"],
                        replace(state, consecutive_fallbacks=n), **seen)
        why = ("fallback limit reached" if v.stale_rule is StaleRule.HOLD_PRIOR
               else "stale rule BLOCK: no fallback")
        return hold(Status.BLOCKED_DATA, [*problems, f"{why}; no decision, price in force {before} unchanged"],
                    state, **seen)

    stat = _mean([q.value for q in bwin])
    fx_rate = _mean([q.value for q in fwin])
    desc = f"mean of {len(bwin)} quotes {bwin[0].period}..{bwin[-1].period} known at {ep.cutoff_at.isoformat()}"
    fx_desc = f"mean of {len(fwin)} quotes {fwin[0].period}..{fwin[-1].period}"
    try:
        res = price(sheet_for(cfg.template, sheet_id=f"{pol.policy_id}.E{ep.index}", title=pol.title,
                              on=ep.cutoff_date, benchmark_usd_per_gal=stat, benchmark=cfg.benchmark,
                              benchmark_note=desc, fx_bob_per_usd=fx_rate, fx=cfg.fx, fx_note=fx_desc))
    except PricingError as exc:  # pragma: no cover - template validated on load
        return hold(Status.BLOCKED_RULE, [f"S02 pricing refused: {exc}"], state)
    priced = dict(candidate_unrounded=str(res.gross_unrounded),
                  candidate_rounded=None if res.gross_rounded is None else str(res.gross_rounded),
                  rounding_status=res.rounding_status.value, claim=res.claim.value,
                  benchmark_stat_usd_per_gal=str(stat), fx_stat_bob_per_usd=str(fx_rate),
                  benchmark_window=_used(bwin), fx_window=_used(fwin))
    reasons = [f"S02 gross {res.gross_unrounded:.6f} BOB/L, claim {res.claim.value}", *res.reasons]
    if res.rounding_status is RoundingStatus.BLOCKED_TIE or res.gross_rounded is None:
        fields = base | priced | {"trigger_change": None}
        d = Decision(**fields, status=Status.BLOCKED_ROUNDING.value, price_after=str(before),
                     reference_after_usd_per_gal=str(state.reference_benchmark_usd_per_gal),
                     reasons=(*reasons, "rounding tie under an assumed rule: price withheld"))
        return _finish(d), replace(state, consecutive_fallbacks=0)

    new_price, new_ref, trigger = res.gross_rounded, stat, None
    if pol.family is Family.P01_ANH:
        assert v.trigger_pct is not None
        with decimal.localcontext(CONTEXT):
            change = (stat - state.reference_benchmark_usd_per_gal) / state.reference_benchmark_usd_per_gal
        trigger = str(change)
        fired = abs(change) > v.trigger_pct or (v.trigger_inclusive and abs(change) == v.trigger_pct)
        op = ">=" if v.trigger_inclusive else ">"
        reasons.append(f"trigger: benchmark moved {change * 100:.4f}% vs {state.reference_benchmark_usd_per_gal} "
                       f"(fires when |change| {op} {v.trigger_pct * 100}%, {v.trigger_status.value})")
        if not fired:
            new_price, new_ref = before, state.reference_benchmark_usd_per_gal
    status = Status.CHANGE if new_price != before else Status.NO_CHANGE
    if status is Status.CHANGE:
        reasons.append(f"price {before} -> {new_price} BOB/L effective {ep.effective_from}")
    else:
        reasons.append(f"price {before} BOB/L unchanged")
        if pol.family is not Family.P01_ANH:
            new_ref = stat
    fields = base | priced | {"trigger_change": trigger}
    d = Decision(**fields, status=status.value, price_after=str(new_price),
                 reference_after_usd_per_gal=str(new_ref), reasons=tuple(reasons))
    return _finish(d), PolicyState(new_price, new_ref, 0)


__all__ = ["HOLDS", "Decision", "DecisionConfig", "PolicyState", "Status", "UsedQuote", "benchmark_window",
           "decide", "fx_window", "prior_month", "staleness", "version_digest", "version_in_force"]
