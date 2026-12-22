"""S06 unit and property tests: contracts, caps, reserve rule, bands, phases and the emergency rule."""

import random
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError

from bdpl.policies.stabilize.contracts import (
    CapBand,
    ControllerSpec,
    Corridor,
    EmergencyRule,
    Family,
    HealthBand,
    LaunchPhase,
    ReserveRule,
)
from bdpl.policies.stabilize.controllers import (
    CostDay,
    FundView,
    Information,
    ReserveMode,
    State,
    decide,
    limits,
)
from bdpl.policies.stabilize.engine import FundPlanner

D = Decimal
VAT, CENT = D("0.13"), D("0.01")
ADOPTED = datetime(2026, 11, 20, 15, tzinfo=UTC)
CUT, EFF, TO = date(2027, 1, 25), date(2027, 2, 1), date(2027, 2, 28)
Q = D(7_000_000)


def cap(up="0.60", down=None, **kw):
    return CapBand(up_abs=None if up is None else D(up), down_abs=None if up is None else D(down or up), **kw)


def spec(family=Family.P04_FIXED_CAP, **kw):
    if family is Family.P04_FIXED_CAP:
        kw.setdefault("cap", cap())
    return ControllerSpec(family=family, adopted_at=ADOPTED, **kw)


def info(net_new="15.66", net_now="15.66", epoch=3, **kw):
    """Known costs from the cutoff to month end; ``net_new`` applies from the effective day."""
    days = [CUT + timedelta(days=i) for i in range((TO - CUT).days + 1)]
    ref = lambda d: (D(net_new if d >= EFF else net_now) - D("3.66")) / 12
    f = dict(epoch=epoch, cutoff_date=CUT, cutoff_at=datetime(2027, 1, 25, 16, tzinfo=UTC),
             published_at=datetime(2027, 1, 25, 22, tzinfo=UTC), effective_from=EFF, covers_to=TO, notice_days=7,
             notice_ok=True, days=tuple((CostDay(d, ref(d), D(12), D("3.66")), Q) for d in days),
             latest_available_at=ADOPTED, signal="test")
    return Information(**(f | kw))


def fund(cash="1e10", receivable="0", payable="0", **kw):
    return FundView(CUT - timedelta(days=1), D(cash), D(receivable), D(payable), D(0), **kw)


def run(s, i=None, f=None, state=None):
    return decide(state or State(D("18.00")), i or info(), f or fund(), s, vat_rate=VAT, quantum=CENT)


# --------------------------------------------------------------------------- contracts


@pytest.mark.parametrize("kw", [
    {"family": Family.P04_FIXED_CAP},  # no cap
    {"family": Family.P02_PASS_THROUGH, "cap": cap()},
    {"family": Family.P06_CORRIDOR},
    {"family": Family.P05_ADAPTIVE_CAP},
    {"family": Family.P11_LAUNCH},
    {"family": Family.P04_FIXED_CAP, "cap": cap(), "corridor": Corridor(lower_usd_per_l=D(1), upper_usd_per_l=D(2))},
    {"family": Family.P04_FIXED_CAP, "cap": cap(), "wind_down_from": date(2027, 1, 1)},
])
def test_incoherent_controllers_rejected(kw):
    with pytest.raises(ValidationError):
        ControllerSpec(adopted_at=ADOPTED, **kw)


def test_unlimited_or_permanent_emergency_rejected():
    with pytest.raises(ValidationError, match="unlimited price floor"):
        EmergencyRule(max_consecutive=1, max_uses=1, window_decisions=12, authority="x")
    with pytest.raises(ValidationError, match="permanent"):
        EmergencyRule(up_rel=D("0.1"), max_consecutive=1, max_uses=4, window_decisions=3, authority="x")


def test_cap_needs_both_directions_and_bands_need_order():
    with pytest.raises(ValidationError):
        CapBand(up_abs=D("0.6"))
    r = ReserveRule(target_bob=D(10), levy_min=D(1), levy_max=D(1), recovery_months=1, refund_max=D(1))
    bands = (HealthBand(band_id="BA", min_health=D("0.2"), cap=cap()), HealthBand(band_id="BB", min_health=D("0.5"), cap=cap()),
             HealthBand(band_id="BC", min_health=None, cap=cap()))
    with pytest.raises(ValidationError, match="strongest to weakest"):
        spec(Family.P05_ADAPTIVE_CAP, bands=bands, reserve=r)


# --------------------------------------------------------------------------- E34: caps


def test_limits_round_inward():
    low, high = limits(D("18.37"), CapBand(up_rel=D("0.03"), down_rel=D("0.03")), CENT)
    assert (low, high) == (D("17.82"), D("18.92"))  # ±0.5511: 17.8189 up to 17.82, 18.9211 down to 18.92
    both = CapBand(up_abs=D("0.60"), up_rel=D("0.03"), down_abs=D("0.30"), down_rel=D("0.03"))
    assert limits(D("30.00"), both, CENT) == (D("29.70"), D("30.60"))


def test_e34_property_total_tariff_never_leaves_its_band():
    """Random costs, funds, levies, corridors and caps: the total tariff stays in the ordinary or emergency band."""
    rng = random.Random(34)
    seen = set()
    for _ in range(3000):
        price = D(rng.randint(800, 4000)) / 100
        up, down = D(rng.randint(5, 200)) / 100, D(rng.randint(5, 200)) / 100
        rel = D(rng.randint(1, 10)) / 100 if rng.random() < 0.5 else None
        c = CapBand(up_abs=up, down_abs=down, up_rel=rel, down_rel=rel)
        em = EmergencyRule(up_rel=D(rng.randint(1, 15)) / 100, max_consecutive=2, max_uses=3, window_decisions=12,
                           authority="t") if rng.random() < 0.5 else None
        r = ReserveRule(target_bob=D(rng.randint(0, 3 * 10**9)), levy_min=D("0.05"), levy_max=D("0.40"),
                        recovery_months=rng.randint(1, 24), refund_max=D("0.40")) if rng.random() < 0.7 else None
        cor = Corridor(lower_usd_per_l=D("0.8"), upper_usd_per_l=D("1.1")) if rng.random() < 0.3 else None
        s = ControllerSpec(family=Family.P06_CORRIDOR if cor else Family.P04_FIXED_CAP, adopted_at=ADOPTED, cap=c,
                           emergency=em, reserve=r, corridor=cor)
        used = tuple(sorted(rng.sample(range(3), rng.randint(0, 3))))
        d, new = run(s, info(str(D(rng.randint(600, 3500)) / 100), str(D(rng.randint(600, 3500)) / 100)),
                     fund(str(rng.randint(-2 * 10**9, 3 * 10**9))),
                     State(price, mode=rng.choice(list(ReserveMode)) if r else ReserveMode.OFF, emergencies=used))
        after = new.price
        lo_move = min(x for x in (down, rel and price * rel) if x is not None)
        hi_move = min(x for x in (up, rel and price * rel) if x is not None)
        assert after == after.quantize(CENT) and after > 0
        assert after >= price - lo_move
        if d.emergency_used:
            assert after - price <= price * em.up_rel and len(used) < 3 and used[-2:] != (1, 2)
        else:
            assert after - price <= hi_move
        assert (d.status == "INFEASIBLE") == (D(d.projected_position) < 0)
        seen.add((d.status, d.emergency_used))
    assert seen == {("ORDINARY", False), ("INFEASIBLE", False), ("INFEASIBLE", True), ("EMERGENCY", True)}


def test_levy_sits_inside_the_cap():
    r = ReserveRule(target_bob=D(2 * 10**10), levy_min=D("0.25"), levy_max=D("0.25"), recovery_months=1, refund_max=D("0.25"))
    d, _ = run(spec(reserve=r), info("16.095"))  # cost alone asks for 18.50
    assert (d.target, d.price_after) == ("18.75", "18.60")


# --------------------------------------------------------------------------- E35: emergency and infeasibility

EMERGENCY = EmergencyRule(up_rel=D("0.10"), max_consecutive=2, max_uses=3, window_decisions=12, authority="t")


def test_infeasible_states_both_ways_out_and_assumes_neither():
    d, new = run(spec(), info("19.14"), fund("0"))  # +4.00 gross, empty fund
    gap = 28 * Q * (D("19.14") - D("18.60") * D("0.87"))
    assert d.status == "INFEASIBLE" and new.price == D("18.60")
    assert D(d.appropriation_needed_bob) == gap and D(d.extra_tariff_needed) == D("3.40")
    assert any("Neither is assumed" in r for r in d.reasons)


def test_emergency_raises_only_as_much_as_needed():
    d, new = run(spec(emergency=EMERGENCY), info("16.965"), fund("0"))  # +1.50 gross fits under +10%
    assert d.status == "EMERGENCY" and new.price == D("19.50") and new.emergencies == (3,)


def test_emergency_never_bills_old_debts_at_once():
    d, new = run(spec(emergency=EMERGENCY), info("16.965"), fund("0", payable="900000000"))
    assert new.price == D("19.50") and d.status == "INFEASIBLE" and d.emergency_used


@pytest.mark.parametrize(("used", "why"), [((1, 2), "in a row"), ((0, 1, 2), "in a row"), ((-5, -3, 0), "3 times in 12")])
def test_emergency_limits(used, why):
    d, new = run(spec(emergency=EMERGENCY), info("19.14"), fund("0"), State(D("18.00"), emergencies=used))
    assert not d.emergency_used and new.price == D("18.60") and any(why in r for r in d.reasons)


def test_committed_money_counts_but_only_when_authorized():
    short = fund("0")
    helped = fund("0", committed=((date(2027, 2, 1), D("600000000")),))
    assert run(spec(), info("19.14"), short)[0].status == "INFEASIBLE"
    assert run(spec(), info("19.14"), helped)[0].status == "ORDINARY"


def test_no_signal_short_notice_or_no_volume_holds():
    for i in (info(days=(), problems=("no cost known",)), info(notice_ok=False),
              info(days=tuple((c, D(0)) for c, _ in info().days))):
        d, new = run(spec(), i)
        assert d.status == "HELD" and new.price == D("18.00") and d.projected_position is None


# --------------------------------------------------------------------------- E36: reserve rule


def reserve(target="1000000000", **kw):
    f = dict(target_bob=D(target), levy_min=D("0.10"), levy_max=D("0.25"), recovery_months=12, refund_max=D("0.25"))
    return ReserveRule(**(f | kw))


@pytest.mark.parametrize(("cash", "mode", "expect"), [
    ("950000000", ReserveMode.OFF, "OFF"),  # inside the dead band: no new collection
    ("950000000", ReserveMode.COLLECT, "COLLECT"),  # but a collection under way continues to target
    ("1050000000", ReserveMode.OFF, "OFF"),
    ("1050000000", ReserveMode.REFUND, "REFUND"),
    ("1050000000", ReserveMode.COLLECT, "OFF"),
    ("950000000", ReserveMode.REFUND, "OFF"),
    ("850000000", ReserveMode.OFF, "COLLECT"),
    ("1200000000", ReserveMode.OFF, "REFUND"),
])
def test_reserve_hysteresis(cash, mode, expect):
    d, _ = run(spec(reserve=reserve()), f=fund(cash), state=State(D("18.00"), mode=mode))
    assert d.reserve_mode == expect


def test_levy_never_overshoots_the_target():
    d, _ = run(spec(reserve=reserve(levy_min=D("0.25"))), f=fund("999000000"), state=State(D("18.00"), ReserveMode.COLLECT))
    assert D(d.levy) * D("0.87") * 28 * Q == pytest.approx(D("1000000"))


# --------------------------------------------------------------------------- P05, P06, P11


BANDS = (HealthBand(band_id="STRONG", min_health=D("0.8"), cap=cap("0.60")),
         HealthBand(band_id="WEAK", min_health=None, cap=cap("1.50")))


def test_adaptive_band_looks_forward_and_has_hysteresis():
    s = spec(Family.P05_ADAPTIVE_CAP, bands=BANDS, reserve=reserve())
    band = lambda cash, i, b: run(s, i, fund(cash), State(D("18.00"), band=b))[0].band
    assert band("850000000", info(), 0) == "STRONG"
    assert band("850000000", info(), 1) == "WEAK"  # tightening needs 0.8 + 0.1
    assert band("950000000", info(), 1) == "STRONG"
    assert band("950000000", info("19.14"), 0) == "WEAK"  # same cash, but a known loss ahead


def test_launch_phase_needs_reserve_and_time_and_falls_back():
    phases = (LaunchPhase(phase_id="P1", enter_at_bob=D(0), leave_below_bob=D(0), cap=cap("2.00")),
              LaunchPhase(phase_id="P2", enter_at_bob=D(400), leave_below_bob=D(200), min_decisions_before=3, cap=cap("0.60")))
    s = spec(Family.P11_LAUNCH, phases=phases)
    phase = lambda cash, b, n: run(s, f=fund(cash), state=State(D("18.00"), band=b, in_band=n))[0].band
    assert phase("399", 0, 9) == "P1" and phase("400", 0, 2) == "P1" and phase("400", 0, 3) == "P2"
    assert phase("200", 1, 1) == "P2" and phase("199", 1, 9) == "P1"


@pytest.mark.parametrize(("ref", "expect"), [("1.274", "0"), ("0.581", "0"), ("1.374", "1.2"), ("0.481", "-1.2")])
def test_corridor_transfer_zero_at_bounds(ref, expect):
    c = Corridor(lower_usd_per_l=D("0.581"), upper_usd_per_l=D("1.274"))
    assert CostDay(EFF, D(ref), D(12), D(0)).corridor_transfer(c) == D(expect)


# --------------------------------------------------------------------------- fund planner


def test_planner_pays_oldest_first_and_never_overdraws():
    f = FundPlanner(lag=2)
    d0 = date(2027, 1, 1)
    f.accrue(d0, D(-100))
    f.accrue(d0 + timedelta(days=1), D(-50))
    f.accrue(d0 + timedelta(days=1), D(120))
    assert f.clear(d0 + timedelta(days=2)) == (0, 0) and f.arrears(d0 + timedelta(days=2)) == 100
    assert f.clear(d0 + timedelta(days=3)) == (120, 120)
    assert f.cash == 0 and f.arrears(d0 + timedelta(days=3)) == 30
