"""The S06 decision rule: ``decide(state, information, fund, spec) -> decision``. Pure, one decision epoch.

A controller sees the costs known at its cutoff, the demand plan, and its fund as it stood at the
close of the day before the cutoff. It never sees realized costs of later days.

Order of steps:

1. **Reference.** ``R`` = volume-weighted known net cost over the months the price will cover,
   grossed up for VAT. P06 first clamps the USD reference to its corridor.
2. **Levy or refund** (:class:`ReserveRule`), with hysteresis. Target = reference + levy − refund.
3. **Band.** P04 fixed; P05 by forward-looking reserve health; P11 by launch phase.
4. **Ordinary cap** on the total tariff. The target rounds half-up to the tariff quantum (ASSUMED);
   the band edges round inward, so rounding can never breach the cap.
5. **Funding test.** The fund's position (cash + receivable − payable) is projected to the end of the
   covered months. Below the floor, the emergency band, if any and if its use limits allow, raises
   the price by the least amount that restores the floor, never beyond the band and never beyond
   cost plus the published levy (it restores cost recovery; it does not bill old debts at once).
6. If that is still not enough the decision is ``INFEASIBLE``. It states the extra tariff or the
   appropriation that would be needed. The price is *not* raised further and no money is assumed.
"""

from __future__ import annotations

import decimal
from dataclasses import asdict, dataclass, field, replace
from datetime import date, datetime
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, Decimal
from enum import StrEnum

from bdpl.baseline.custody import canonical_json, sha256_bytes
from bdpl.policies.stabilize.contracts import CapBand, ControllerSpec, Corridor
from bdpl.pricing.engine import CONTEXT

ZERO = Decimal(0)
SETTLEMENT_QUANTUM = Decimal("0.000001")  # compensated net cost per litre (assumption: six decimals)


class Status(StrEnum):
    ORDINARY = "ORDINARY"  # inside the ordinary band and funded on the known costs
    EMERGENCY = "EMERGENCY"  # published emergency band used; funded
    INFEASIBLE = "INFEASIBLE"  # not funded within the permitted price: UNFUNDED, amounts stated
    HELD = "HELD"  # no usable signal or notice too short: price in force kept


class ReserveMode(StrEnum):
    OFF = "OFF"
    COLLECT = "COLLECT"
    REFUND = "REFUND"


@dataclass(frozen=True)
class CostDay:
    on: date
    reference_usd_per_l: Decimal
    fx_bob_per_usd: Decimal
    other_net_bob_per_l: Decimal

    @property
    def net(self) -> Decimal:
        """Compensated net cost, BOB/L."""
        with decimal.localcontext(CONTEXT):
            return (self.reference_usd_per_l * self.fx_bob_per_usd + self.other_net_bob_per_l).quantize(
                SETTLEMENT_QUANTUM, rounding=ROUND_HALF_UP)

    def corridor_transfer(self, c: Corridor | None) -> Decimal:
        """BOB/L the corridor takes off the consumer (+, above the band) or adds (−, below it)."""
        if c is None:
            return ZERO
        x = self.reference_usd_per_l
        with decimal.localcontext(CONTEXT):
            return (x - min(c.upper_usd_per_l, max(c.lower_usd_per_l, x))) * self.fx_bob_per_usd


@dataclass(frozen=True)
class Information:
    """What one decision may use. ``days`` run from the cutoff day to the end of the covered months."""

    epoch: int
    cutoff_date: date
    cutoff_at: datetime
    published_at: datetime
    effective_from: date
    covers_to: date
    notice_days: int
    notice_ok: bool
    days: tuple[tuple[CostDay, Decimal], ...]  # (known cost, planned litres); empty when there is no signal
    latest_available_at: datetime | None
    signal: str  # where the known costs come from
    problems: tuple[str, ...] = ()


@dataclass(frozen=True)
class FundView:
    """The fund at the close of ``as_of`` (the day before the cutoff), plus authorized dated transfers."""

    as_of: date
    cash: Decimal
    receivable: Decimal
    payable: Decimal
    arrears: Decimal
    committed: tuple[tuple[date, Decimal], ...] = ()  # authorized funding after ``as_of``
    floor: Decimal = ZERO  # position the plan must not go below

    @property
    def position(self) -> Decimal:
        return self.cash + self.receivable - self.payable


@dataclass(frozen=True)
class State:
    price: Decimal
    mode: ReserveMode = ReserveMode.OFF
    band: int | None = None  # index into spec.bands or spec.phases
    in_band: int = 0  # decisions taken in the current band
    emergencies: tuple[int, ...] = ()  # epochs that used the emergency band


@dataclass(frozen=True)
class Decision:
    epoch: int
    status: str
    cutoff_date: str
    cutoff_at: str
    published_at: str
    effective_from: str
    covers_to: str
    notice_days: int
    price_before: str
    price_after: str
    reference_gross: str | None
    levy: str
    refund: str
    target: str | None
    band: str | None
    ordinary_low: str | None
    ordinary_high: str | None
    emergency_high: str | None
    emergency_used: bool
    reserve_mode: str
    reserve_target_bob: str | None
    health: str | None
    fund_as_of: str
    fund_cash: str
    fund_position: str
    fund_arrears: str
    projected_position: str | None  # at the end of the covered months, on known costs
    extra_tariff_needed: str | None  # BOB/L on top of price_after
    appropriation_needed_bob: str | None
    latest_available_at: str | None
    signal: str
    outlook: tuple[tuple[int, str, str], ...]  # (months ahead, low, high) the ordinary rule can reach
    reasons: tuple[str, ...]
    decision_id: str = field(default="")

    def to_dict(self) -> dict:
        return asdict(self)


# --------------------------------------------------------------------------- arithmetic


def limits(price: Decimal, cap: CapBand, quantum: Decimal) -> tuple[Decimal, Decimal]:
    """Lowest and highest total tariff the ordinary band allows, rounded inward to the quantum."""
    with decimal.localcontext(CONTEXT):
        up = min(x for x in (cap.up_abs, None if cap.up_rel is None else price * cap.up_rel) if x is not None)
        down = min(x for x in (cap.down_abs, None if cap.down_rel is None else price * cap.down_rel) if x is not None)
        low = (price - down).quantize(quantum, rounding=ROUND_CEILING)
        high = (price + up).quantize(quantum, rounding=ROUND_FLOOR)
        return max(low, quantum), high


def clip(target: Decimal, low: Decimal, high: Decimal) -> Decimal:
    return min(max(target, low), high)


def _emergency_high(price: Decimal, spec: ControllerSpec, quantum: Decimal) -> Decimal | None:
    e = spec.emergency
    if e is None:
        return None
    with decimal.localcontext(CONTEXT):
        up = min(x for x in (e.up_abs, None if e.up_rel is None else price * e.up_rel) if x is not None)
        return (price + up).quantize(quantum, rounding=ROUND_FLOOR)


def _emergency_blocked(state: State, spec: ControllerSpec, epoch: int) -> str | None:
    e = spec.emergency
    if e is None:
        return "no emergency band in this controller"
    used = set(state.emergencies)
    run = 0
    while epoch - 1 - run in used:
        run += 1
    if run >= e.max_consecutive:
        return f"emergency band already used {run} decisions in a row (limit {e.max_consecutive})"
    recent = sum(1 for k in used if k > epoch - e.window_decisions)
    if recent >= e.max_uses:
        return f"emergency band used {recent} times in {e.window_decisions} decisions (limit {e.max_uses})"
    return None


def _health(position: Decimal, price: Decimal, gross: Decimal, litres: Decimal, net: Decimal, keep: Decimal,
            cap: CapBand, months: int, target: Decimal, quantum: Decimal) -> Decimal:
    """(position − worst cumulative loss while the price walks to cost under ``cap``) / target."""
    run = worst = ZERO
    for _ in range(months):
        price = clip(gross, *limits(price, cap, quantum))
        run += litres * (price * keep - net)
        worst = min(worst, run)
    return (position + worst) / target


def _levy(spec: ControllerSpec, mode: ReserveMode, target: Decimal, position: Decimal, litres: Decimal,
          keep: Decimal) -> tuple[ReserveMode, Decimal, Decimal]:
    r = spec.reserve
    assert r is not None
    if mode is ReserveMode.COLLECT and position >= target or mode is ReserveMode.REFUND and position <= target:
        mode = ReserveMode.OFF
    if mode is ReserveMode.OFF:
        if position < r.start_below * target or (target == 0 and position < 0):
            mode = ReserveMode.COLLECT
        elif position > r.refund_above * target:
            mode = ReserveMode.REFUND
    if mode is ReserveMode.OFF:
        return mode, ZERO, ZERO
    per_litre = abs(target - position) / keep / litres  # gross BOB/L that would close the gap in one period
    if mode is ReserveMode.REFUND:
        return mode, ZERO, min(r.refund_max, per_litre)
    paced = max(r.levy_min, per_litre * spec.every_n_months / r.recovery_months)
    return mode, min(r.levy_max, per_litre, paced), ZERO


def _band(spec: ControllerSpec, state: State, position: Decimal, target: Decimal | None, price: Decimal, gross: Decimal,
          monthly_litres: Decimal, net: Decimal, keep: Decimal, quantum: Decimal
          ) -> tuple[int | None, str | None, CapBand | None, Decimal | None, list[str]]:
    """Which ordinary band applies now: index, name, cap, health and the reasons for any switch."""
    if spec.bands:
        # Health is scaled by the published target even while a wind-down sets the working target to zero.
        scale = target if target else spec.reserve.target_bob
        cur = state.band if state.band is not None else len(spec.bands) - 1
        health = _health(position, price, gross, monthly_litres, net, keep, spec.bands[cur].cap, spec.outlook_months,
                         scale, quantum)
        new = cur
        while spec.bands[new].min_health is not None and health < spec.bands[new].min_health:
            new += 1  # weaker reserve: widen at once
        if new == cur:
            while new > 0 and health >= spec.bands[new - 1].min_health + spec.band_margin:
                new -= 1  # stronger reserve: tighten only past the margin
        b = spec.bands[new]
        why = [] if new == cur else [f"reserve health {health:.3f}: band {spec.bands[cur].band_id} → {b.band_id}"]
        return new, b.band_id, b.cap, health, why
    if spec.phases:
        cur = state.band or 0
        new, why = cur, []
        if cur and position < spec.phases[cur].leave_below_bob:
            new = cur - 1
            why = [f"fund position {position:.2f} below {spec.phases[cur].leave_below_bob}: back to phase "
                   f"{spec.phases[new].phase_id}"]
        elif cur + 1 < len(spec.phases):
            nxt = spec.phases[cur + 1]
            if position >= nxt.enter_at_bob and state.in_band >= nxt.min_decisions_before:
                new = cur + 1
                why = [f"fund position {position:.2f} reaches {nxt.enter_at_bob} after {state.in_band} decisions: "
                       f"phase {nxt.phase_id}"]
        return new, spec.phases[new].phase_id, spec.phases[new].cap, None, why
    return None, None, spec.cap, None, []


def _outlook(price: Decimal, spec: ControllerSpec, quantum: Decimal) -> tuple[tuple[int, str, str], ...]:
    """Tariff range reachable in about 30, 90 and 180 days under the widest ordinary band. Emergencies excluded."""
    caps = [spec.cap] if spec.cap else [b.cap for b in (*spec.bands, *spec.phases)]
    if not caps:
        return ()
    out, low, high = [], price, price
    for month in range(1, 7):
        if month % spec.every_n_months == 0:
            low = min(limits(low, c, quantum)[0] for c in caps)
            high = max(limits(high, c, quantum)[1] for c in caps)
        if month in (1, 3, 6):
            out.append((month, str(low), str(high)))
    return tuple(out)


# --------------------------------------------------------------------------- decision


def _finish(d: Decision) -> Decision:
    body = d.to_dict()
    body.pop("decision_id")
    return replace(d, decision_id=sha256_bytes(canonical_json(body))[:16])


def decide(state: State, info: Information, fund: FundView, spec: ControllerSpec, *, vat_rate: Decimal,
           quantum: Decimal) -> tuple[Decision, State]:
    with decimal.localcontext(CONTEXT):
        return _decide(state, info, fund, spec, vat_rate, quantum)


def _decide(state: State, info: Information, fund: FundView, spec: ControllerSpec, vat_rate: Decimal,
            quantum: Decimal) -> tuple[Decision, State]:
    before = state.price
    base = dict(epoch=info.epoch, cutoff_date=info.cutoff_date.isoformat(), cutoff_at=info.cutoff_at.isoformat(),
                published_at=info.published_at.isoformat(), effective_from=info.effective_from.isoformat(),
                covers_to=info.covers_to.isoformat(), notice_days=info.notice_days, price_before=str(before),
                fund_as_of=fund.as_of.isoformat(), fund_cash=str(fund.cash), fund_position=str(fund.position),
                fund_arrears=str(fund.arrears), signal=info.signal,
                latest_available_at=info.latest_available_at and info.latest_available_at.isoformat())
    covered = [(c, q) for c, q in info.days if c.on >= info.effective_from]
    litres = sum((q for _, q in covered), ZERO)
    problems = list(info.problems)
    if not info.notice_ok:
        problems.append(f"notice of {info.notice_days} days is below the minimum")
    if not problems and litres == 0:
        problems.append("no planned eligible litres in the covered months: a price per litre is undefined")
    if problems:
        d = Decision(**base, status=Status.HELD.value, price_after=str(before), reference_gross=None, levy="0",
                     refund="0", target=None, band=None, ordinary_low=None, ordinary_high=None, emergency_high=None,
                     emergency_used=False, reserve_mode=state.mode.value, reserve_target_bob=None, health=None,
                     projected_position=None, extra_tariff_needed=None, appropriation_needed_bob=None,
                     outlook=_outlook(before, spec, quantum),
                     reasons=(*problems, f"price in force {before} held; funding not assessed"))
        return _finish(d), replace(state, in_band=state.in_band + 1)

    keep = 1 - vat_rate  # net of inclusive VAT; the levy is inside the VAT base (ASSUMED)
    reasons: list[str] = []
    cost = sum((q * c.net for c, q in covered), ZERO)
    shielded = sum((q * c.corridor_transfer(spec.corridor) for c, q in covered), ZERO)
    reference = (cost - shielded) / litres / keep
    economic = cost / litres / keep
    if shielded:
        reasons.append(f"corridor {'absorbs' if shielded > 0 else 'collects'} {abs(shielded / litres):.6f} BOB/L net")

    # Fund position when the new price starts, on known costs and authorized transfers only.
    start = fund.position + sum((q * (before * keep - c.net) for c, q in info.days if c.on < info.effective_from), ZERO)
    start += sum((a for on, a in fund.committed if on < info.effective_from), ZERO)
    during = sum((a for on, a in fund.committed if info.effective_from <= on <= info.covers_to), ZERO)

    mode, levy, refund, target_bob = state.mode, ZERO, ZERO, None
    if spec.reserve is not None:
        winding = spec.wind_down_from is not None and info.effective_from >= spec.wind_down_from
        target_bob = ZERO if winding else spec.reserve.target_bob
        mode, levy, refund = _levy(spec, mode, target_bob, start, litres, keep)
        if winding:
            reasons.append(f"wind-down: reserve target 0, surplus to {spec.wind_down_surplus.lower()}")
            if spec.wind_down_surplus == "TREASURY" and mode is ReserveMode.REFUND:
                mode, refund = ReserveMode.OFF, ZERO  # stays in the fund and is returned at closure
        if levy or refund:
            reasons.append(f"{mode.value.lower()} {levy or refund:.6f} BOB/L: position {start:.2f} against target "
                           f"{target_bob}")
    target = max((reference + levy - refund).quantize(quantum, rounding=ROUND_HALF_UP), quantum)

    band, name, cap, health, why = _band(spec, state, start, target_bob, before, economic,
                                         litres / spec.every_n_months, cost / litres, keep, quantum)
    reasons += why
    low = high = None
    price = target
    if cap is not None:
        low, high = limits(before, cap, quantum)
        price = clip(target, low, high)
        if price != target:
            reasons.append(f"ordinary cap binds: target {target}, band {low} to {high}")

    def projected(p: Decimal) -> Decimal:
        return start + during + litres * p * keep - cost

    status, used, extra, approp = Status.ORDINARY, False, None, None
    e_high = _emergency_high(before, spec, quantum)
    floor = fund.floor
    if projected(price) < floor:
        needed = ((floor - start - during + cost) / (litres * keep)).quantize(quantum, rounding=ROUND_CEILING)
        blocked = _emergency_blocked(state, spec, info.epoch)
        # Up to cost plus the published levy: the emergency restores cost recovery, it does not bill old debts at once.
        recovery = max(target, economic.quantize(quantum, rounding=ROUND_CEILING))
        if blocked is None and e_high is not None and min(e_high, recovery) > price:
            price, used, status = min(needed, e_high, recovery), True, Status.EMERGENCY
            reasons.append(f"emergency band used under {spec.emergency.authority}: {price}, limit {e_high}, for one "
                           "decision; the next one starts from this price under the ordinary band")
        elif spec.emergency is not None:
            reasons.append(blocked or "emergency band not used: the ordinary price already recovers cost and levy")
        gap = floor - projected(price)
        if gap > 0:
            status, extra, approp = Status.INFEASIBLE, needed - price, gap
            reasons.append(f"UNFUNDED: on known costs the fund ends {info.covers_to} short by {gap:.2f} BOB; it needs "
                           f"{extra} BOB/L more tariff or that appropriation. Neither is assumed")

    new = State(price=price, mode=mode, band=band,
                in_band=state.in_band + 1 if band == (state.band or 0) else 1,
                emergencies=(*state.emergencies, info.epoch) if used else state.emergencies)
    d = Decision(**base, status=status.value, price_after=str(price), reference_gross=str(economic), levy=str(levy),
                 refund=str(refund), target=str(target), band=name, ordinary_low=None if low is None else str(low),
                 ordinary_high=None if high is None else str(high), emergency_high=None if e_high is None else str(e_high),
                 emergency_used=used, reserve_mode=mode.value,
                 reserve_target_bob=None if target_bob is None else str(target_bob),
                 health=None if health is None else str(health), projected_position=str(projected(price)),
                 extra_tariff_needed=None if extra is None else str(extra),
                 appropriation_needed_bob=None if approp is None else str(approp),
                 outlook=_outlook(price, spec, quantum), reasons=tuple(reasons))
    return _finish(d), new


__all__ = ["CostDay", "Decision", "FundView", "Information", "ReserveMode", "State", "Status", "clip",
           "decide", "limits"]
