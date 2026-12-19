"""S05 replay: calendar epochs → information set at each cutoff → decision → daily price in force.

``replay`` runs every implementable policy of a tape over its own calendar, then builds the daily
schedule (the price in force on each Bolivian day, from the latest ``CHANGE`` already effective)
and the P00 oracle bound. The legal gate (E30) comes from the S01 completeness of the policy's
replay target: an ``EXACT`` request whose target is ``BLOCKED`` is refused as a whole
(``BLOCKED_LEGAL``, no decisions, no prices); a proxy run carries the target's proxy label.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal

from bdpl.data.contracts import ReplayTarget
from bdpl.data.legal import TargetCompleteness
from bdpl.policies.calendar import BusinessCalendar, Epoch, days, epochs
from bdpl.policies.contracts import Family, PolicySpec, ReplayTape, RequestedLabel
from bdpl.policies.information import known_at
from bdpl.policies.oracle import OracleDay, realized
from bdpl.policies.rules import Decision, DecisionConfig, PolicyState, Status, decide, version_in_force

DEFAULT_P01_TARGET = "P01_ANH_REPLAY"
COMPARATOR_LABEL = "COMPARATOR"


class ReplayError(ValueError):
    pass


@dataclass(frozen=True)
class Gate:
    """S01 legal completeness of one replay target, with both of its labels."""

    target: ReplayTarget
    completeness: TargetCompleteness

    @property
    def exact(self) -> bool:
        return self.completeness.status == "EXACT_AVAILABLE"

    def gaps(self) -> list[str]:
        return [f"{r.requirement_id}: {g}" for r in self.completeness.requirements for g in r.gaps]


@dataclass(frozen=True)
class PolicyRun:
    policy: PolicySpec
    status: str  # REPLAYED | BLOCKED_LEGAL | ORACLE
    label: str
    gate: Gate | None
    epochs: tuple[Epoch, ...]
    decisions: tuple[Decision, ...]
    daily: tuple[tuple[str, Decimal], ...]  # (day, price in force); empty when blocked or oracle


@dataclass(frozen=True)
class Replay:
    tape: ReplayTape
    runs: tuple[PolicyRun, ...]
    oracle: tuple[OracleDay, ...]


def _target(pol: PolicySpec) -> str | None:
    if pol.exact_target:
        return pol.exact_target
    return DEFAULT_P01_TARGET if pol.family is Family.P01_ANH else None


def daily_schedule(tape: ReplayTape, decisions: tuple[Decision, ...]) -> tuple[tuple[str, Decimal], ...]:
    changes: dict[str, Decimal] = {}
    for d in decisions:
        if d.status == Status.CHANGE.value:
            if d.effective_from in changes:
                raise ReplayError(f"{d.policy_id}: two price changes effective {d.effective_from}")
            changes[d.effective_from] = Decimal(d.price_after)
    cur = tape.initial.price_bob_per_l
    out = []
    for day in days(tape.start, tape.end):
        cur = changes.get(day.isoformat(), cur)
        out.append((day.isoformat(), cur))
    return tuple(out)


def run_policy(tape: ReplayTape, pol: PolicySpec, targets: Mapping[str, Gate]) -> PolicyRun:
    if pol.family is Family.P00_ORACLE:
        return PolicyRun(pol, "ORACLE", "ORACLE", None, (), (), ())
    tid = _target(pol)
    gate = None
    label = COMPARATOR_LABEL
    if tid is not None:
        gate = targets.get(tid)
        if gate is None:
            raise ReplayError(f"{pol.policy_id}: replay target {tid} is not in the S01 catalogue")
        if pol.requested_label is RequestedLabel.EXACT:
            if not gate.exact:
                return PolicyRun(pol, "BLOCKED_LEGAL", gate.target.proxy_label, gate, (), (), ())
            label = gate.target.exact_label
        else:
            label = gate.target.proxy_label
    cal = BusinessCalendar(tape.calendar)
    assert pol.schedule is not None
    eps = tuple(epochs(pol.schedule, cal, tape.start, tape.end))
    state = PolicyState(tape.initial.price_bob_per_l, tape.initial.reference_benchmark_usd_per_gal)
    out: list[Decision] = []
    for ep in eps:
        info = known_at(tape.quotes, ep.cutoff_at, ep.cutoff_date)
        cfg = DecisionConfig(pol, ep, version_in_force(pol, ep.cutoff_date, ep.cutoff_at), tape.template,
                             tape.benchmark, tape.fx, label)
        d, state = decide(state, info, cfg)
        out.append(d)
    decisions = tuple(out)
    return PolicyRun(pol, "REPLAYED", label, gate, eps, decisions, daily_schedule(tape, decisions))


def replay(tape: ReplayTape, targets: Mapping[str, Gate]) -> Replay:
    runs = tuple(run_policy(tape, p, targets) for p in tape.policies)
    return Replay(tape, runs, tuple(realized(tape)))


__all__ = ["COMPARATOR_LABEL", "DEFAULT_P01_TARGET", "Gate", "PolicyRun", "Replay", "ReplayError", "daily_schedule",
           "replay", "run_policy"]
