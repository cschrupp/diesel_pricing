"""S06 closed loop: monthly decisions → fund claims → importer cash → cargoes → litres sold → fund claims.

For each arm the loop walks the calendar day by day with a small fund planner, because a decision
needs the fund as it stood before its cutoff. The result is then settled again, independently, by the
accepted S03 ledger, and the importer's cash drives the accepted S04 supply book. Neither engine is
modified; the reports check that planner and S03 agree every day.

Supply feedback: an unpaid claim leaves the importer short, a prepaid cargo then does not ship, and
fewer litres are sold and settled. Sales of a day depend only on earlier days (cargoes take at least
one day), so iterating planner → S04 → planner extends the correct prefix each pass and stops when
litres repeat. A run that does not settle within ``MAX_PASSES`` is an error, never a result.

Cost basis: every eligible litre is compensated at the realized net cost of its day of sale.
"""

from __future__ import annotations

import calendar as cal_mod
import decimal
from collections import deque
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import ROUND_DOWN, ROUND_HALF_EVEN, Decimal

from bdpl.data.contracts import EvidenceClass
from bdpl.ledger import engine as s03
from bdpl.ledger.contracts import CapitalInjection, Entity, EventTape, FxMark, Opening, ReserveClosure, Sale
from bdpl.ledger.supply import engine as s04
from bdpl.ledger.supply.contracts import (
    DemandRate,
    DomesticRate,
    FxRegime,
    OpeningStock,
    Order,
    Origin,
    PaymentTerm,
    SupplyTape,
)
from bdpl.policies.calendar import BusinessCalendar, Epoch, days, epochs
from bdpl.policies.contracts import ReplayTape, ScheduleKind, local_date
from bdpl.policies.engine import run_policy
from bdpl.policies.oracle import realized
from bdpl.policies.stabilize.contracts import Arm, ControlTape, DeclaredPath, FundTerms, SupplyTerms
from bdpl.policies.stabilize.controllers import CostDay, Decision, FundView, Information, State, decide
from bdpl.pricing.contracts import LITRES_PER_US_GALLON, Currency, FxKind, TaxRuleVersion, Unit
from bdpl.pricing.engine import CONTEXT

ZERO = Decimal(0)
ONE_DAY = timedelta(days=1)
MAX_PASSES = 60
CASH_QUANTUM = Decimal("0.00000001")  # importer cash per litre handed to S04; the remainder is carried forward
REFERENCE_QUANTUM = Decimal("0.0000000001")  # USD/L from USD/gal quotes


class ControlError(ValueError):
    pass


# --------------------------------------------------------------------------- environment


@dataclass(frozen=True)
class Environment:
    """Everything the arms share. ``actual`` is for settlement only; ``signals`` is what decisions may use."""

    start: date
    end: date
    initial_price: Decimal
    tax_rule: TaxRuleVersion
    epochs: tuple[Epoch, ...]
    actual: tuple[CostDay, ...]
    demand: tuple[int, ...]
    signals: tuple[tuple[tuple[CostDay, ...], datetime | None, str, tuple[str, ...]], ...]  # per epoch
    evidence_class: EvidenceClass

    @property
    def dates(self) -> list[date]:
        return days(self.start, self.end)

    @property
    def keep(self) -> Decimal:
        return 1 - self.tax_rule.vat_rate


def planned_litres(tape: ControlTape, start: date, end: date) -> tuple[int, ...]:
    d = tape.demand
    if d.litres_per_day is not None:
        return tuple(d.litres_per_day for _ in days(start, end))
    out = []
    for day in days(start, end):
        n = cal_mod.monthrange(day.year, day.month)[1]
        base, rest = divmod(d.litres_per_month, n)
        out.append(base + (1 if day.day <= rest else 0))  # whole litres that sum to the monthly total
    return tuple(out)


def _covers_to(eps: tuple[Epoch, ...], i: int, end: date) -> date:
    return eps[i + 1].effective_from - ONE_DAY if i + 1 < len(eps) else end


def _declared(tape: ControlTape, p: DeclaredPath) -> Environment:
    eps = tuple(epochs(p.schedule, BusinessCalendar(p.calendar), p.start, p.end))

    def cost_on(day: date, known: list) -> CostDay:
        pt = [k for k in known if k.effective_on <= day][-1]
        return CostDay(day, pt.reference_usd_per_l, pt.fx_bob_per_usd, pt.other_net_bob_per_l)

    signals = []
    for ep in eps:
        known = [k for k in p.points if k.available_at <= ep.cutoff_at]
        if not known or known[0].effective_on > ep.cutoff_date:
            signals.append(((), None, "declared cost path", ("no cost known at the cutoff",)))
            continue
        signals.append((tuple(cost_on(d, known) for d in days(ep.cutoff_date, p.end)),
                        max(k.available_at for k in known), f"declared cost path, {len(known)} of {len(p.points)} points "
                        "known", ()))
    return Environment(p.start, p.end, p.initial_price_bob_per_l, p.tax_rule, eps,
                       tuple(cost_on(d, list(p.points)) for d in days(p.start, p.end)),
                       planned_litres(tape, p.start, p.end), tuple(signals), p.evidence_class)


def _replayed(tape: ControlTape, replay: ReplayTape) -> Environment:
    pol = next((p for p in replay.policies if p.policy_id == tape.path.signal_policy), None)
    if pol is None or pol.schedule is None or pol.schedule.kind is not ScheduleKind.MONTHLY:
        raise ControlError(f"{tape.tape_id}: signal policy {tape.path.signal_policy} is not a monthly policy of "
                           f"{replay.tape_id}")
    if any(c.unit is not Unit.BOB_PER_L for c in replay.template.components):
        raise ControlError(f"{replay.tape_id}: template lines must be BOB/L to separate the USD reference")
    if replay.template.tax_rule.iehd_bob_per_l:
        raise ControlError(f"{replay.tape_id}: a non-zero IEHD is not supported")
    run = run_policy(replay, pol, {})
    with decimal.localcontext(CONTEXT):
        other = sum((c.amount for c in replay.template.components), ZERO)
        ref = lambda usd_gal: (Decimal(usd_gal) / LITRES_PER_US_GALLON).quantize(REFERENCE_QUANTUM)
        actual = tuple(CostDay(date.fromisoformat(o.on), ref(o.benchmark_usd_per_gal), Decimal(o.fx_bob_per_usd), other)
                       for o in realized(replay))
        signals = []
        for d in run.decisions:
            src = f"S05 {pol.policy_id} decision {d.decision_id}"
            if d.benchmark_stat_usd_per_gal is None:
                signals.append(((), None, src, (f"S05 {d.status}: {'; '.join(d.reasons)}",)))
                continue
            x, fx = ref(d.benchmark_stat_usd_per_gal), Decimal(d.fx_stat_bob_per_usd).quantize(REFERENCE_QUANTUM)
            known = tuple(CostDay(day, x, fx, other)
                          for day in days(date.fromisoformat(d.cutoff_date), replay.end))
            signals.append((known, datetime.fromisoformat(d.latest_available_at), src, ()))
    return Environment(replay.start, replay.end, replay.initial.price_bob_per_l, replay.template.tax_rule, run.epochs,
                       actual, planned_litres(tape, replay.start, replay.end), tuple(signals),
                       replay.benchmark.evidence_class)


def environment(tape: ControlTape, replay: ReplayTape | None = None) -> Environment:
    if isinstance(tape.path, DeclaredPath):
        return _declared(tape, tape.path)
    if replay is None:
        raise ControlError(f"{tape.tape_id}: needs its S05 replay tape")
    return _replayed(tape, replay)


# --------------------------------------------------------------------------- fund planner


@dataclass
class FundPlanner:
    """Cash, claims and arrears of the fund. No facility, no overdraft, no write-off."""

    lag: int
    cash: Decimal = ZERO
    receivable: deque = field(default_factory=deque)  # [due, amount]
    payable: deque = field(default_factory=deque)

    def accrue(self, on: date, claim: Decimal) -> None:
        if claim:
            (self.receivable if claim > 0 else self.payable).append([on + timedelta(days=self.lag), abs(claim)])

    def clear(self, on: date) -> tuple[Decimal, Decimal]:
        """Collect what is due, then pay what is due, oldest first. Returns (collected, paid)."""
        collected = paid = ZERO
        while self.receivable and self.receivable[0][0] <= on:
            collected += self.receivable.popleft()[1]
        self.cash += collected
        while self.payable and self.payable[0][0] <= on and self.cash > 0:
            amount = min(self.cash, self.payable[0][1])
            self.cash -= amount
            paid += amount
            self.payable[0][1] -= amount
            if not self.payable[0][1]:
                self.payable.popleft()
        return collected, paid

    def owed(self, book: deque) -> Decimal:
        return sum((a for _, a in book), ZERO)

    def arrears(self, on: date) -> Decimal:
        return sum((a for due, a in self.payable if due <= on), ZERO)


@dataclass(frozen=True)
class DayRow:
    on: date
    price: Decimal
    cost: Decimal  # realized net, BOB/L
    requested: int
    sold: Decimal
    claim: Decimal  # q × (P − T − C): + owed to the fund
    corridor_part: Decimal  # share of the claim that comes from the USD corridor (reporting split)
    funding: Decimal
    collected: Decimal
    paid: Decimal
    cash: Decimal
    position: Decimal
    arrears: Decimal


@dataclass(frozen=True)
class ArmRun:
    arm: Arm
    decisions: tuple[Decision, ...]
    rows: tuple[DayRow, ...]
    book: s03.Book
    supply: s04.SupplyBook | None
    passes: int
    importer_carry: Decimal  # importer cash not yet handed to S04 (rounding, or no litres sold to carry it)


def _walk(env: Environment, arm: Arm, sold: tuple[Decimal, ...]) -> tuple[list[Decision], list[DayRow]]:
    fund, spec, keep = FundPlanner(arm.fund.settlement_lag_days), arm.controller, env.keep
    quantum = env.tax_rule.rounding.final_quantum
    if local_date(spec.adopted_at) >= env.start:
        raise ControlError(f"{arm.arm_id}: rule adopted {spec.adopted_at.isoformat()}, not before the start {env.start}")
    funding: dict[date, Decimal] = {}
    for f in arm.fund.funding:
        if not env.start <= f.on <= env.end:
            raise ControlError(f"{arm.arm_id}: funding dated {f.on} is outside the tape")
        funding[f.on] = funding.get(f.on, ZERO) + f.amount_bob
    # Every n-th epoch decides; the price holds in between.
    chosen = [i for i in range(len(env.epochs)) if i % spec.every_n_months == 0]
    eps = tuple(env.epochs[i] for i in chosen)
    at_cutoff = {ep.cutoff_date: k for k, ep in enumerate(eps)}
    if len(at_cutoff) != len(eps) or any(ep.cutoff_date <= env.start for ep in eps):
        raise ControlError(f"{arm.arm_id}: every decision needs its own cutoff day after the start")
    state = State(env.initial_price)
    price, pending = env.initial_price, {}
    decisions: list[Decision] = []
    rows: list[DayRow] = []
    dates = env.dates
    for i, day in enumerate(dates):
        if day in at_cutoff:
            k = at_cutoff[day]
            ep, (known, latest, source, problems) = eps[k], env.signals[chosen[k]]
            to = _covers_to(eps, k, env.end)
            plan = tuple((c, Decimal(env.demand[i + j])) for j, c in enumerate(known) if c.on <= to)
            info = Information(k, ep.cutoff_date, ep.cutoff_at, ep.published_at, ep.effective_from, to, ep.notice_days,
                               ep.notice_ok, plan, latest, source, problems)
            last = dates[i - 1]
            view = FundView(last, fund.cash, fund.owed(fund.receivable), fund.owed(fund.payable), fund.arrears(last),
                            tuple(sorted((on, a) for on, a in funding.items() if on >= day)), arm.fund.floor_bob)
            d, state = decide(state, info, view, spec, vat_rate=env.tax_rule.vat_rate, quantum=quantum)
            decisions.append(d)
            pending[ep.effective_from] = Decimal(d.price_after)
        price = pending.pop(day, price)
        cost, q = env.actual[i], sold[i]
        claim = q * (price * keep - cost.net)
        corridor = -q * cost.corridor_transfer(spec.corridor)
        got = funding.get(day, ZERO)
        fund.cash += got
        fund.accrue(day, claim)
        collected, paid = fund.clear(day)
        rows.append(DayRow(day, price, cost.net, env.demand[i], q, claim, corridor, got, collected, paid, fund.cash,
                           fund.cash + fund.owed(fund.receivable) - fund.owed(fund.payable), fund.arrears(day)))
    return decisions, rows


# --------------------------------------------------------------------------- accepted engines


def ledger_tape(env: Environment, tape_id: str, arm: Arm, rows: list[DayRow]) -> EventTape:
    """The arm as S03 events: explicit funding, one sale per day at the posted price, optional closure."""
    fund: FundTerms = arm.fund
    tail = env.end + timedelta(days=fund.settlement_lag_days + 1)
    events: list = []
    total = sum((f.amount_bob for f in fund.funding), ZERO)
    if total:
        events.append(Opening(event_id="TREASURY_BUDGET", on=env.start, entity=Entity.TREASURY, currency=Currency.BOB,
                              amount=total, note="Exactly the authorized transfers; nothing else is available"))
    transfers = sorted(fund.funding, key=lambda f: f.on)
    n = 0
    for r in rows:
        while n < len(transfers) and transfers[n].on == r.on:
            n += 1
            events.append(CapitalInjection(event_id=f"FUNDING_{n:02d}", on=r.on, currency=Currency.BOB,
                                           amount=transfers[n - 1].amount_bob,
                                           authorization=transfers[n - 1].authorization))
        if r.sold:
            events.append(Sale(event_id=f"SALE_{r.on:%Y%m%d}", on=r.on, litres=r.sold, pump_price_bob_per_l=r.price,
                               compensated_cost_bob_per_l=r.cost, vat_rate=env.tax_rule.vat_rate,
                               cost_evidence=env.evidence_class, settlement_lag_days=fund.settlement_lag_days))
    if fund.close_at_end:
        events.append(ReserveClosure(event_id="CLOSURE", on=tail, authorization="S06 wind-down at tape end"))
    mark = FxMark(event_id="MARK", on=env.start, bob_per_usd=env.actual[0].fx_bob_per_usd, kind=FxKind.REFERENCE,
                  evidence_class=env.evidence_class, source_ref="S06 cost path; the fund holds no USD")
    return EventTape(tape_id=f"{tape_id}.{arm.arm_id}"[:64], title=arm.title, evidence_class=env.evidence_class,
                     start=env.start, end=tail, mark=mark, events=tuple(events))


def supply_tape(env: Environment, tape_id: str, arm: Arm, terms: SupplyTerms,
                rows: list[DayRow]) -> tuple[SupplyTape, Decimal]:
    """The arm as S04 events. Importer cash per litre is what it keeps after VAT, claims cleared and local costs."""
    ev, dates = terms.evidence_class, env.dates
    lead, step = terms.lead_time_days, terms.cargo_every_days
    demand, fx_events, orders = [], [], []
    carry, per_litre = ZERO, CASH_QUANTUM
    for r in rows:
        inflow = r.sold * (r.price * env.keep - terms.local_cost_bob_per_l) + r.paid - r.collected + carry
        carry = inflow
        if r.sold:
            per_litre = max((inflow / r.sold).quantize(CASH_QUANTUM, rounding=ROUND_DOWN), CASH_QUANTUM)
            carry = inflow - per_litre * r.sold
        demand.append((r.on, r.requested, per_litre))
    dem = [DemandRate(event_id=f"DEMAND_{d:%Y%m%d}", on=d, litres_per_day=Decimal(q), eligible_share=Decimal(1),
                      cash_bob_per_l=c, evidence_class=ev)
           for i, (d, q, c) in enumerate(demand) if i == 0 or (q, c) != demand[i - 1][1:]]
    for i, c in enumerate(env.actual):
        if i == 0 or c.fx_bob_per_usd != env.actual[i - 1].fx_bob_per_usd:
            fx_events.append(FxRegime(event_id=f"FX_{c.on:%Y%m%d}", on=c.on, bob_per_usd=c.fx_bob_per_usd,
                                      daily_quota_usd=terms.daily_usd_quota, provider="executable FX (scenario)",
                                      evidence_class=ev))

    def usd(c: CostDay) -> Decimal:
        v = ((c.net - terms.local_cost_bob_per_l) / c.fx_bob_per_usd).quantize(Decimal("0.000001"),
                                                                               rounding=ROUND_HALF_EVEN)
        if v <= 0:
            raise ControlError(f"{tape_id}: local cost leaves nothing to buy the cargo with on {c.on}")
        return v

    for n, i in enumerate(range(0, len(dates) - lead, step), start=1):
        litres = sum(env.demand[i + lead:i + lead + step])
        if litres:
            orders.append(Order(event_id=f"ORDER_{n:03d}", on=dates[i], lot_id=f"LOT_{n:03d}", supplier="SUPPLIER",
                                route="ROUTE", litres=Decimal(litres), usd_per_l=usd(env.actual[i]),
                                term=PaymentTerm.PREPAY, lead_time_days=lead, evidence_class=ev))
    opening = Decimal(sum(env.demand[:lead]) + terms.buffer_days * env.demand[0])
    stock = (OpeningStock(layer_id="OPENING", litres=opening, origin=Origin.IMPORTED, cost_currency=Currency.USD,
                          cost_per_l=usd(env.actual[0]), evidence_class=ev),) if opening else ()
    none = DomesticRate(event_id="DOMESTIC", on=env.start, litres_per_day=ZERO, cost_bob_per_l=Decimal(1),
                        producer="none: every litre is imported in this scenario", evidence_class=ev)
    events = sorted([*fx_events[1:], *dem[1:], *orders], key=lambda e: e.on)  # stable: FX, demand, orders
    return SupplyTape(tape_id=f"{tape_id}.{arm.arm_id}"[:64], title=arm.title, evidence_class=ev, start=env.start,
                      end=env.end, storage_capacity_l=Decimal(terms.storage_capacity_l), opening_stock=stock,
                      opening_cash_bob=terms.opening_cash_bob, routes=("ROUTE",), fx=fx_events[0], demand=dem[0],
                      domestic=none, events=tuple(events)), carry


# --------------------------------------------------------------------------- driver


def run_arm(tape: ControlTape, env: Environment, arm: Arm) -> ArmRun:
    with decimal.localcontext(CONTEXT):
        sold = tuple(Decimal(q) for q in env.demand)
        if tape.supply is None:
            decisions, rows = _walk(env, arm, sold)
            book = s03.settle(ledger_tape(env, tape.tape_id, arm, rows))
            return ArmRun(arm, tuple(decisions), tuple(rows), book, None, 1, ZERO)
        for n in range(1, MAX_PASSES + 1):
            decisions, rows = _walk(env, arm, sold)
            st, carry = supply_tape(env, tape.tape_id, arm, tape.supply, rows)
            supply = s04.simulate(st)
            served = tuple(d.sold_l for d in supply.days)
            if served == sold:
                book = s03.settle(ledger_tape(env, tape.tape_id, arm, rows))
                return ArmRun(arm, tuple(decisions), tuple(rows), book, supply, n, carry)
            sold = served
        raise ControlError(f"{tape.tape_id}/{arm.arm_id}: sales and settlement did not agree in {MAX_PASSES} passes")


__all__ = ["ArmRun", "ControlError", "DayRow", "Environment", "FundPlanner", "MAX_PASSES", "environment",
           "ledger_tape", "planned_litres", "run_arm", "supply_tape"]
