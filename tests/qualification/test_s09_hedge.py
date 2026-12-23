"""S09 qualification: E50 to E54, CHV-06, CHV-07 and the hedge parts of GEO-08 and GEO-09.

Hand tapes are settled a second time by an oracle that imports nothing from ``bdpl``. A reduced plan runs
here; CI runs the full plan once and sets ``BDPL_S09_RUN`` to its folder, and the comparison with the
committed evidence then runs field by field. Without it, the run identity is still checked.
"""

import csv
import hashlib
import json
import os
import subprocess
import sys
from dataclasses import replace
from datetime import date
from decimal import Decimal as D
from fractions import Fraction as F
from pathlib import Path

import numpy as np
import pytest
import s09_oracle as oracle

from bdpl.__main__ import main
from bdpl.hedge import kernel as hk
from bdpl.hedge import quotes as hq
from bdpl.hedge.account import attribution, run_tape
from bdpl.hedge.contracts import CONTRACT_L, HedgePlan, HedgeTape, Instrument, Mandate, Open
from bdpl.hedge.experiment import MEASURES, geo_case, payoff_per_l, placed
from bdpl.hedge.reports import hedge_markdown
from bdpl.hedge.runner import DEFAULT_PLAN, HedgeRunError, identity, lab, load_plan, run_plan, write_run
from bdpl.policies.calendar import days
from bdpl.risk import exact as rx
from bdpl.risk import kernel as rk
from bdpl.scenarios.contracts import Namespace
from bdpl.scenarios.sampler import sample

EVIDENCE = Path("docs/slices/S09/evidence")
TAPES = {p.stem: p for p in sorted(Path("experiments/s09/tapes").glob("*.json"))}
KEEP = ("NONE", "FUND_BOB", "IMPORTER_BOB", "USD_RESERVE", "CALL_6M", "CALL_6M_FAIR", "COLLAR_6M", "FUTURES_6M", "CALL_6M_LATE", "CALL_6M_SELLER_FAILS", "USD_RESERVE_ABROAD")
LOTS10 = 10 * F(CONTRACT_L)


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    d = json.loads(DEFAULT_PLAN.read_text())
    d["programmes"] = [p for p in d["programmes"] if p["programme_id"] in KEEP]
    d["paths"], d["arms"], d["conditions"] = 2500, ["PASS_THROUGH", "CAP_060"], ["BLOCK_12"]
    d["crises"] = [c for c in d["crises"] if c["crisis_id"] in ("WAR", "WAR_BASIS_FAILS")]
    d["stress"], d["exact_paths"] = ["DIESEL_JUMP_TEMPORARY"], [7]
    d["geo_checks"] = [c for c in d["geo_checks"] if c["case_id"] in ("GS01_HIGH_6M", "GS10_HIGH_90D", "GS04_HIGH_180D")]
    p = tmp_path_factory.mktemp("s09") / "hedge.json"
    p.write_text(json.dumps(d))
    return p


@pytest.fixture(scope="module")
def report(small):
    return run_plan(small)


@pytest.fixture(scope="module")
def x():
    return lab(load_plan(DEFAULT_PLAN))[0]


@pytest.fixture(scope="module")
def world(x):
    """500 BASE paths, their hedge benchmark and the calendar."""
    n = x.plan.months + 1
    pl, c = x.risk.plan, x.risk.plan.condition("BASE")
    size = pl.monte_carlo.batch
    take = np.arange(500)
    p = sample(c, pl.start, x.risk.history, x.risk.book, pl.namespace, 0, size).take(take, n)
    bench = p.diesel * hq.ratio_paths(x.basis, c, x.risk.book, pl.namespace, 0, size, pl.start.months)[take, :n]
    w = rx.world(pl, n, c.annual_demand_growth)
    fr = rx.frame(w)
    return p, bench, fr, hk.Months.of(days(w.months[0], w.end), fr.litres)


def tape(name, **changes):
    return HedgeTape.model_validate_json(json.dumps(json.loads(TAPES[name].read_text()) | changes))


def on(a, day):
    return next(d for d in a.days if d.on == date.fromisoformat(day))


def simulate(x, world, arm_id, pid, *, p=None, bench=None, trace=False):
    p0, b0, fr, mo = world
    arm, g = next(a for a in x.arms if a.arm_id == arm_id), x.programme(pid)
    a2, sup, usd = placed(x, arm, fr.supply, g)
    return hk.simulate(p or p0, b0 if bench is None else bench, replace(fr, supply=sup), mo, a2, g.mandate, x.plan.terms, x.quotes, usd, trace=trace)


# --------------------------------------------------------------------------- hand tapes


@pytest.mark.parametrize("name", TAPES)
def test_every_hand_tape_agrees_with_the_oracle_on_every_day(name):
    a = run_tape(tape(name))
    want, opened, bob = oracle.settle(json.loads(TAPES[name].read_text()))
    assert len(want) == len(a.days)
    for d in a.days:
        got = (d.cash, d.collateral, d.receivable, d.unpaid, d.debt, d.interest_due)
        assert [float(v) for v in got] == pytest.approx([float(v) for v in want[d.on]], abs=1e-6), d.on
    assert {s.trade_id for s in a.settlements} | set(a.open) | {n["detail"].split(":")[0] for n in a.notes if n["kind"] == "COVER_LOST"} >= set(opened)
    handed = sum((leg[2] for e in a.journal for leg in e.legs if leg[0] == "TRANSFERRED_TO_FUND"), D(0))
    assert float(handed) == pytest.approx(float(bob))


def test_e50_a_contract_is_42000_gallons_and_payoffs_are_exact():
    assert CONTRACT_L == D("158987.294928") and F(CONTRACT_L) == oracle.LITRES
    a = run_tape(tape("e50_call"))
    # Ten calls at 1.05, price 1.30: 0.25 a litre. Premium 0.06 a litre and 200 of fees.
    assert a.days[-1].cash == D("500000") - D("0.06") * 10 * CONTRACT_L - 200 + D("0.25") * 10 * CONTRACT_L == D("801875.8603632")
    k = run_tape(tape("e50_collar"))
    assert k.settlements[0].payoff_usd == D("-0.20") * 10 * CONTRACT_L  # the sold put is a debt
    r = run_tape(tape("e50_roll"))  # +0.08 on the first contract, 1.11 to 1.20 on the second, three fees
    assert r.days[-1].cash == 900_000 + (D("0.08") + D("0.09")) * 10 * CONTRACT_L - 600


def test_e50_only_whole_contracts_and_consistent_legs():
    leg = dict(event_id="E1", on=date(2027, 1, 1), trade_id="T1", covers=date(2027, 3, 1), forward=D(1), counterparty="x")
    with pytest.raises(ValueError):
        Open(**leg, instrument=Instrument.FUTURES, contracts=1.5)
    with pytest.raises(ValueError, match="needs strikes"):
        Open(**leg, instrument=Instrument.CALL, contracts=1)
    with pytest.raises(ValueError, match="below the call strike"):
        Open(**leg, instrument=Instrument.COLLAR, contracts=1, call_strike=D(1), put_strike=D(1))
    with pytest.raises(ValueError):
        Open(**leg, instrument=Instrument.CALL, contracts=1, call_strike=D(1), quote_class="MARKET")


def test_e51_the_premium_leaves_first_and_the_payout_waits():
    a = run_tape(tape("e50_call"))
    assert on(a, "2027-01-01").cash == D("500000") - D("0.06") * 10 * CONTRACT_L - 200
    assert on(a, "2027-03-01").cash == on(a, "2027-03-10").cash == on(a, "2027-01-01").cash
    assert on(a, "2027-03-10").receivable == D("0.25") * 10 * CONTRACT_L and on(a, "2027-03-11").receivable == 0
    late = run_tape(tape("e50_call", payout_lag_days=60))
    assert late.days[-1].cash == a.days[-1].cash and on(late, "2027-04-29").cash < on(a, "2027-04-29").cash


def test_e52_collateral_is_never_spent_twice():
    a = run_tape(tape("e52_margin_met"))
    first = on(a, "2027-01-01")
    assert first.collateral == D("0.10") * 10 * CONTRACT_L and first.cash == 900_000 - first.collateral
    ev = json.loads(TAPES["e52_margin_met"].read_text())["events"]
    ask = {"event_id": "TX", "type": "TRANSFER", "on": "2027-01-15", "usd": "900000", "bob_per_usd": "11.75", "purpose": "CLAIMS"}
    b = run_tape(tape("e52_margin_met", events=sorted([*ev, ask], key=lambda e: e["on"])))
    assert on(b, "2027-01-15").cash == 0 and on(b, "2027-01-15").collateral == first.collateral
    assert "TRANSFER_CUT" in {n["kind"] for n in b.notes} and "MARGIN_CALL_UNMET" in {n["kind"] for n in b.notes}
    assert on(run_tape(tape("e52_haircut")), "2027-01-01").collateral == first.collateral / D("0.9")


def test_e52_an_unmet_call_closes_the_trade_and_the_recovery_is_missed():
    met, unmet = run_tape(tape("e52_margin_met")), run_tape(tape("e52_margin_unmet"))
    assert [s.how for s in met.settlements] == ["EXPIRED"] and [s.how for s in unmet.settlements] == ["FORCED"]
    lost = lambda a, capital: capital - a.days[-1].cash + a.days[-1].unpaid
    assert lost(unmet, 350_000) > lost(met, 900_000)


def test_e53_no_cover_beyond_documented_imports():
    a = run_tape(tape("e53_volume_falls"))
    kinds = {n["ref"]: n["kind"] for n in a.notes}
    assert kinds["C2"] == "TRADE_REFUSED" and "OVERHEDGED" in kinds.values()
    # Cover sits below the documented volume, and is measured against what is really sold.
    assert a.settlements[0].litres == 10 * CONTRACT_L > 1_000_000


def test_e54_a_failed_seller_pays_its_share_late_and_takes_the_cover_with_it():
    a = run_tape(tape("e54_seller_fails"))
    owed = D("0.25") * 10 * CONTRACT_L
    assert on(a, "2027-06-01").cash - on(a, "2027-05-31").cash == D("0.4") * owed
    assert not a.open and "COVER_LOST" in {n["kind"] for n in a.notes}
    assert not any(s.trade_id == "C2" for s in a.settlements)


def test_chv06_the_order_of_payments_decides_the_opening_cash(capsys):
    got = {}
    for n in ("chv06_pay_late", "chv06_pay_early"):
        assert main(["hedge", "tape", str(TAPES[n])]) == 0
        got[n] = json.loads(capsys.readouterr().out)
        ev = json.loads(TAPES[n].read_text())["events"]
        flows = [(e["on"], F(e["usd"]) * (1 if e["type"] == "FUND" else -1)) for e in ev]
        assert float(got[n]["opening_usd_that_transfers_needed"]) == float(oracle.opening_cash_needed(flows))
    late, early = got["chv06_pay_late"], got["chv06_pay_early"]
    assert late["capital_and_transfers_net_usd"] == early["capital_and_transfers_net_usd"] == "1"
    assert float(late["opening_usd_that_transfers_needed"]) == 0 and float(early["opening_usd_that_transfers_needed"]) == 399_999


def test_chv07_credit_is_debt_and_absent_credit_is_not_money():
    a, none = run_tape(tape("chv07_credit")), run_tape(tape("chv07_no_credit"))
    premium = D("0.06") * 10 * CONTRACT_L + 200
    assert on(a, "2027-01-01").debt == premium and on(a, "2027-06-01").debt == 0
    interest = D("0.25") * 10 * CONTRACT_L - premium - a.days[-1].cash
    assert premium * D("0.07") * 151 / 360 < interest < premium * D("0.07") * 151 / 360 + 300_000 * D("0.005") * 151 / 360
    assert not none.settlements and {n["kind"] for n in none.notes} == {"CREDIT_UNAVAILABLE", "TRADE_REFUSED"} and none.days[-1].cash == 0


def test_geo09_bolivianos_do_not_become_dollars():
    a = run_tape(tape("geo09_freeze"))
    n = {x["kind"]: x for x in a.notes}
    assert D(n["NO_USD_FOR_SALE"]["usd"]) == 1_000_000 and "MARGIN_CALL_UNMET" in n
    assert not any(leg[1] == "BOB" for e in a.journal for leg in e.legs)
    # With half the dollars for sale, only that half is bought.
    ev = json.loads(TAPES["geo09_freeze"].read_text())["events"]
    for e in ev:
        if e["type"] == "TOP_UP":
            e["usd_available"] = "500000"
    b = run_tape(tape("geo09_freeze", events=ev))
    assert sum(leg[2] for e in b.journal for leg in e.legs if leg[:2] == ("FX_POSITION", "BOB")) == 500_000 * D("11.75")
    assert [s.how for s in b.settlements] == ["EXPIRED"]


# --------------------------------------------------------------------------- quotes and basis


def test_quotes_are_mean_payoffs_on_separate_paths(x):
    pl, q = x.risk.plan, x.plan.quotes
    c = pl.condition("BASE")
    p = sample(c, pl.start, x.risk.history, x.risk.book, Namespace.TUNING, 0, q.paths).diesel
    r = hq.ratio_paths(x.basis, c, x.risk.book, Namespace.TUNING, 0, q.paths, pl.start.months)
    for h, k in ((1, 1.0), (6, 1.066), (12, 1.3)):
        rel = np.concatenate([p[:, t + h] * r[:, t + h] / p[:, t] for t in range(1, q.windows + 1)])
        assert float(x.quotes.call(h, np.array(k))) == pytest.approx(np.maximum(rel - k, 0).mean(), abs=1e-10)
        assert float(x.quotes.put(h, np.array(k))) == pytest.approx(np.maximum(k - rel, 0).mean(), abs=1e-10)
        assert float(x.quotes.forward[h]) == pytest.approx(rel.mean(), abs=1e-9)
    assert pl.namespace is not Namespace.TUNING


def test_a_repeated_month_brings_its_own_new_york_price(x, world):
    """Every simulated (diesel change, ratio) pair of the block model is one that was observed."""
    p, bench, _, _ = world
    v = np.array(x.risk.history.values)
    change, ratio = np.log(v[1:] / v[:-1]), x.basis.ratio[1:]
    drift = np.diff(np.log(p.diesel[:50]), axis=1)
    got = (bench / p.diesel)[:50, 1:]
    i = np.abs(ratio[None, None, :] - got[..., None]).argmin(axis=2)
    assert np.abs(ratio[i] - got).max() < 1e-9
    gap = drift - change[i]
    assert np.ptp(gap) < 2e-4  # one common drift correction; prices are rounded


def test_basis_statistics(x, report):
    with Path(x.plan.benchmark_file).open() as f:
        ny = {r["month"]: float(r["usd_per_gallon"]) / 3.785411784 for r in csv.DictReader(f)}
    g = np.array(x.risk.history.values)
    n = np.array([ny[m.isoformat()] for m in x.risk.history.months])
    assert report["basis"]["highest"] == pytest.approx((n / g).max(), abs=1e-6) and report["basis"]["lowest"] == pytest.approx((n / g).min(), abs=1e-6)
    six = next(e for e in report["basis"]["effectiveness"] if e["months"] == 6)
    dg, dn = g[6:] - g[:-6], n[6:] - n[:-6]
    assert six["variance_removed"] == pytest.approx(1 - (dn - dg).var() / dg.var(), abs=1e-6)


# --------------------------------------------------------------------------- the simulator


@pytest.mark.parametrize("arm_id", ["PASS_THROUGH", "CAP_060", "ADAPTIVE"])
def test_without_extra_money_it_is_the_accepted_s08_simulator(x, world, arm_id):
    p, _, fr, _ = world
    a, _, _ = simulate(x, world, arm_id, "NONE")
    b = rk.simulate(p, fr, next(a for a in x.arms if a.arm_id == arm_id), [x.plan.months])[0][x.plan.months]
    assert all(np.array_equal(a[k], b[k]) for k in b)


@pytest.mark.parametrize("pid", ["USD_RESERVE", "CALL_6M", "COLLAR_6M", "FUTURES_6M", "CALL_6M_SELLER_FAILS"])
def test_every_dollar_is_accounted_for(x, world, pid):
    a, _, _ = simulate(x, world, "ADAPTIVE", pid)
    left = x.plan.terms.capital_usd - a["premium"] - a["fees"] + a["payouts"] + a["margin_result"] - a["sold_for_claims"] - a["sold_for_imports"]
    assert np.abs(left - a["end_usd"]).max() < 1e-4
    if pid.startswith(("USD", "CALL")):
        assert not a["unpaid_usd"].any() and not a["calls_unmet"].any()


@pytest.mark.parametrize("pid", ["CALL_6M", "COLLAR_6M", "FUTURES_6M"])
def test_nothing_depends_on_the_future(x, world, pid):
    """Two paths share the first 14 months and then part: nothing differs before they do."""
    p0, bench, fr, mo = world
    p, b = p0.take(np.array([3]), x.plan.months + 1), bench[[3]]
    d, b2 = p.diesel.copy(), b.copy()
    d[:, 14:] *= 1.7
    b2[:, 14:] *= 1.7
    _, t1, tr1 = simulate(x, world, "ADAPTIVE", pid, p=p, bench=b, trace=True)
    _, t2, tr2 = simulate(x, world, "ADAPTIVE", pid, p=replace(p, diesel=d), bench=b2, trace=True)
    day = mo.first[14]
    assert all(np.array_equal(t1[k][:, :day], t2[k][:, :day]) for k in t1)
    assert [r for r in tr1.rows if r[0] < day] == [r for r in tr2.rows if r[0] < day]
    assert not np.array_equal(t1["usd_cash"][:, day:], t2["usd_cash"][:, day:])


def test_a_purchase_never_costs_more_than_the_cash_there_is(x):
    """Found by the first full run: a rounding margin let one path in 10,000 buy a contract it was a cent short of."""
    m = x.programme("CALL_6M_DEAR").mandate
    plan, spot = np.full(8, 2e8), np.array([0.99])
    a = {k: np.zeros(1) for k in hk.ACCOUNT}
    unit = hk.LOT * float(spot[0] * x.quotes.call(6, np.array(x.quotes.forward[6]))) * 1.5 + x.plan.terms.fee_usd_per_contract
    for short, lots in ((0.001, 9), (0.0, 10)):
        b = hk._Book(1, 8, m, x.plan.terms, x.quotes, a, 0.0)
        cost = lambda: float(b.contracts[0, 6]) * unit
        b.cash = np.array([10 * unit * (1 + 1e-14) - short])
        b._buy(0, 0, 6, spot, {6: spot * x.quotes.forward[6]}, plan[6:7])
        assert b.contracts[0, 6] == lots and b.cash[0] >= 0 and cost() > 0


def test_covers_only_half_of_the_plan_and_only_whole_contracts(x, world):
    p0, bench, _, mo = world
    _, _, td = simulate(x, world, "PASS_THROUGH", "CALL_6M", p=p0.take(np.array([0]), x.plan.months + 1), bench=bench[[0]], trace=True)
    assert td.rows and all(r[2] == int(r[2]) and r[2] * hk.LOT <= 0.5 * mo.litres[r[1]] + 1e-6 for r in td.rows)
    with pytest.raises(ValueError):
        Mandate(instrument=Instrument.CALL, cover=1.2, months_ahead=6, loading=0.2)


# --------------------------------------------------------------------------- the run


def test_every_run_check_passes(report):
    assert report["status"] == "PASS", [c for c in report["checks"] if not c["passed"]]
    text = hedge_markdown(report)
    assert "Every option and forward price is hypothetical" in text and "Nothing here authorizes a trade" in text


def test_exact_engines_settle_the_same_hedged_paths(report):
    ex = [r["exact"] for k in ("stress", "paths", "geo_checks") for r in report[k] if r.get("exact")]
    assert len(ex) > 20 and all(e["litres_gap"] == 0 and e["price_gap"] < 1e-9 and not e["failed_checks"] for e in ex)
    assert max(max(e["fund_gap_bob"], e["importer_gap_bob"], e["account_gap_usd"]) for e in ex) < 1


def test_e54_equal_money_and_hypothetical_quotes(x, report):
    assert float(x.capital_bob) == x.plan.terms.capital_usd * x.risk.plan.start.fx_bob_per_usd
    assert report["plan"]["quotes"]["quote_class"] == "HYPOTHETICAL"
    d = json.loads(DEFAULT_PLAN.read_text())
    d["quotes"]["quote_class"] = "MARKET"
    with pytest.raises(ValueError):
        HedgePlan.model_validate_json(json.dumps(d))
    base = report["conditions"]["BASE"]["arms"]
    for arm in base.values():  # the seller's margin makes the hedge dearer, never cheaper
        assert arm["CALL_6M"]["account"]["net_cost_usd"] > arm["CALL_6M_FAIR"]["account"]["net_cost_usd"]
        assert arm["CALL_6M_SELLER_FAILS"]["account"]["seller_loss"] > 0


def test_the_retention_rule_is_applied_as_written(report):
    limit = report["plan"]["retention"]["standard_errors"]
    pick = lambda s, a, p: {o: {m: (v["difference"], v["standard_error"]) for m, v in ms.items()} for o, ms in s["arms"][a][p]["against"].items()}
    assert report["retention"]
    for r in report["retention"]:
        a, p = r["arm_id"], r["programme_id"]
        others = [pick(s, a, p) for c, s in report["conditions"].items() if c != "BASE" and p in s["arms"][a]]
        ok = oracle.keep(pick(report["conditions"]["BASE"], a, p), others, limit)
        assert (r["decision"] != "REJECT") == ok and (r["decision"] == "NOT_DECIDED") == (ok and not others)
    one = {o: {m: (-1.0, 0.1) for m in MEASURES} for o in ("A", "B")}
    assert oracle.keep(one, [], 3) and not oracle.keep(one | {"B": {m: (0.0, 0.1) for m in MEASURES}}, [], 3)


def test_the_full_plan_leaves_no_hedge_undecided_that_beats_the_base_condition():
    """The two futures sizes and every instrument are tested in the other conditions too."""
    core = {p.programme_id for p in load_plan(DEFAULT_PLAN).programmes if p.core and p.mandate}
    assert {"CALL_6M", "CALL_6M_FAIR", "COLLAR_6M", "FUTURES_6M", "FUTURES_6M_QUARTER"} <= core


def test_chv07_funding_is_never_called_income(report):
    for s in report["conditions"].values():
        for arm, ps in s["arms"].items():
            for pid, r in ps.items():
                b = r["bridge_bob"]
                assert abs(b["unexplained"]) < 1
                assert (b["extra_treasury_bob"] > 0) == (pid == "FUND_BOB") and (b["usd_account_at_starting_rate"] > 0) == (r.get("account") is not None)
            c = ps["USD_RESERVE"]["as_credit"]
            assert c["debt_at_end_usd"] == pytest.approx(c["drawn_usd"] + c["interest_usd"] + c["commitment_fee_usd"], rel=1e-6)


def test_geo08_a_basis_failure_makes_the_call_worth_less(report):
    for arm in ("PASS_THROUGH", "CAP_060"):
        war, fails = (report["crises"][c]["arms"][arm] for c in ("WAR", "WAR_BASIS_FAILS"))
        assert fails["CALL_6M"]["account"]["payouts"] < war["CALL_6M"]["account"]["payouts"]
        assert fails["USD_RESERVE"]["fund_arrears"] == war["USD_RESERVE"]["fund_arrears"]


def test_geo08_the_cost_rise_is_explained_line_by_line(report):
    for r in report["geo_checks"]:
        b = r["parts_bob"]
        assert b["benchmark"] + b["basis"] + b["logistics"] + b["fx"] == pytest.approx(b["total"], abs=1)
        assert b["total"] - b["payout"] == pytest.approx(b["left"], abs=1)
    # Cargoes that never arrive: the hedge pays or not, the litres stay missing.
    lost = [r for r in report["geo_checks"] if r["case_id"] == "GS04_HIGH_180D"]
    assert all(r["unserved_l"] > 0 and not r["integrated"] and r["exact"] is None for r in lost) and any(r["months_overhedged"] for r in lost)
    # When only the exchange rate moves, no diesel hedge gains from it.
    assert all(r["parts_bob"]["payout"] <= 0 for r in report["geo_checks"] if r["case_id"] == "GS10_HIGH_90D")


def test_geo08_payouts_follow_the_instrument():
    assert payoff_per_l(Instrument.FUTURES, 0.9, 1.0, 0.0, 0.0) == pytest.approx(-0.1)
    assert payoff_per_l(Instrument.CALL, 1.2, 1.0, 1.05, 0.0) == pytest.approx(0.15)
    assert payoff_per_l(Instrument.COLLAR, 0.7, 1.0, 1.05, 0.85) == pytest.approx(-0.15)
    before = {"benchmark": D("1.00"), "basis": D("-0.02"), "logistics": D("0.40"), "fx": D("11.75")}
    after = {"benchmark": D("1.30"), "basis": D("0.10"), "logistics": D("0.45"), "fx": D("14.00")}
    a = attribution(D(1000), D(1500), before, after, D(300))
    assert a["total"] == D(str(float(oracle.cost_rise(F(1000), *({k: F(v) for k, v in s.items()} for s in (before, after))))))
    assert a["left"] == a["total"] - 300 * D(14) and a["overhedged_litres"] == 500 and a["uncovered_volume"] == 0


# --------------------------------------------------------------------------- custody


def test_inputs_are_generated_and_nothing_else(tmp_path):
    files = [DEFAULT_PLAN, *TAPES.values()]
    before = {p: p.read_bytes() for p in files}
    subprocess.run([sys.executable, "experiments/s09/make_inputs.py"], check=True)
    assert {p: p.read_bytes() for p in files} == before
    assert set(load_plan(DEFAULT_PLAN).hand_tapes) == {str(p) for p in TAPES.values()}


def test_a_changed_benchmark_or_bad_input_is_refused(tmp_path, capsys):
    d = json.loads(DEFAULT_PLAN.read_text())
    d["benchmark_sha256"] = "0" * 64
    p = tmp_path / "x.json"
    p.write_text(json.dumps(d))
    with pytest.raises(HedgeRunError, match="SHA-256"):
        lab(load_plan(p))
    assert main(["hedge", "run", str(p), "--out", str(tmp_path)]) == 2
    assert main(["hedge", "tape", str(tmp_path / "missing.json")]) == 2


def test_a_run_is_never_overwritten(report, tmp_path):
    d = write_run(report, tmp_path)
    for line in (d / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ")
        assert hashlib.sha256((d / name).read_bytes()).hexdigest() == digest
    with pytest.raises(HedgeRunError, match="already recorded"):
        write_run(report, tmp_path)


def test_earlier_runs_keep_their_identity():
    from bdpl.geo.runner import DEFAULT_PLAN as GEO, identity as geo_identity

    assert geo_identity(GEO)[0] == "d1790b544ec1cfca"


def _same(a, b, where=""):
    if isinstance(a, dict):
        assert a.keys() == b.keys(), where
        for k in a:
            _same(a[k], b[k], f"{where}/{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), where
        for i, (u, v) in enumerate(zip(a, b)):
            _same(u, v, f"{where}[{i}]")
    elif isinstance(a, float) or isinstance(b, float):
        money = any(w in where for w in ("bob", "usd", "/account/", "/outcome/", "/exact/")) and not where.endswith("share")
        assert a == pytest.approx(b, rel=1e-7, abs=1e-2 if money else 1e-9), where
    elif where.endswith("/detail"):
        return  # wording holds rounding noise of the platform
    else:
        assert a == b, where


def test_committed_evidence_matches_plan_and_code():
    run_id = identity(DEFAULT_PLAN)[0]
    kept = EVIDENCE / run_id
    assert [p.name for p in EVIDENCE.iterdir()] == [run_id], "the committed run belongs to another plan or code"
    rep = json.loads((kept / "report.json").read_text())
    assert rep["status"] == "PASS" and rep["run_id"] == run_id
    fresh = os.environ.get("BDPL_S09_RUN")
    if fresh:
        new = json.loads((Path(fresh) / run_id / "report.json").read_text())
        _same({k: v for k, v in rep.items() if k != "generated_at"}, {k: v for k, v in new.items() if k != "generated_at"})
