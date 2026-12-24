"""The fund held in dollars: against the locked simulator, an independent recomputation, and numbers worked by hand."""

from __future__ import annotations

import json
import os
import runpy
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

from bdpl.dollar import experiment as e
from bdpl.dollar.contracts import DollarPlan, Holding
from bdpl.dollar.kernel import Reserve
from bdpl.dollar.runner import DEFAULT_PLAN, bench, code_digests, load_plan
from bdpl.planning import experiment as pe
from bdpl.planning.kernel import Around
from bdpl.risk.kernel import OFF
from bdpl.scenarios.contracts import Namespace

sys.path.insert(0, str(Path(__file__).parent))
from dollar_oracle import run as oracle  # noqa: E402

EVIDENCE = Path("docs/studies/dollar-fund/evidence")
RULES = ("AVERAGE_6M_SAFE", "CAP_100_SAFE")


@lru_cache(1)
def small() -> e.Bench:
    b, _ = bench(load_plan(DEFAULT_PLAN).model_copy(update={"namespace": Namespace.TUNING, "paths": 60}))
    e._start(b)
    return b


def some(b, case="BOTH", n=60, kind="STUDY"):
    p, drain, around = e.world(b, kind, case)
    i = np.linspace(0, len(p) - 1, n).astype(int)
    return p.take(i, None), drain[i], Around(around.need[i], around.neighbour_usd[i], around.lost[i], around.delay_days[i], around.border)


def test_equals_the_locked_simulator_when_the_fund_is_in_bolivianos():
    assert max(e.equals_locked(small(), 60).values()) == 0


@pytest.mark.parametrize("holding", ["HALF_BCB", "USD_NEW", "USD_BCB", "USD_NEW_25M", "USD_NEW_NEVER", "USD_BCB_ALWAYS", "USD_NEW_OWN_USE", "USD_NEW_LEND_ALL"])
def test_equals_an_independent_recomputation(holding):
    b, h = small(), small().plan.holding(holding)
    p, drain, around = some(b, n=4)
    s, terms, r = b.old.plan.setting, b.old.lab.frame.supply, b.old.lab.dollars(drain).rule
    used = 0
    for rule in RULES:
        _, _, tr = e.run(b, p, drain, around, rule, h, 3e9, trace=True)
        days = tr["price"].shape[1]
        for i in range(4):
            quota = [None if np.isnan(x) else float(x) for x in p.quota[i]]
            got = oracle(b.old.lab.frame.month[:days].tolist(), p.diesel[i].tolist(), p.logistics[i].tolist(), p.fx[i].tolist(), quota, drain[i].tolist(), tr["price"][i].tolist(),
                         need=s.need_l_per_day, home=s.home_l_per_day, elasticity=s.elasticity, seed=3e9, share=h.usd_share, change=h.reserves_change, refill_month=h.refill_musd_month,
                         always=h.refill_in_shortage, lends=h.lends_dollars, keeps=h.keeps_musd, limit=s.credit_limit_usd, used=s.credit_used, term=s.credit_term_days, stock_days=s.stock_days,
                         lead=terms.lead_time_days, cycle=terms.cargo_every_days, lag=7, importer_cash=float(terms.opening_cash_bob), comfort=r.comfort_musd, floor=r.floor_musd,
                         full=r.full_quota_usd, opening_musd=b.old.lab.geo.plan.reserves.opening_musd, base_landed=b.old.lab.base_landed)
            for k, tol in (("sold", 1), ("stock", 1), ("fund_usd", 1), ("cash", 20), ("arrears", 20), ("debt", 1), ("refill", 1), ("lent", 1), ("level", 1e-5)):
                assert np.abs(np.array(got[k]) - tr[k][i]).max() < tol, (rule, i, k)
            used += tr["lent"][i].sum() + tr["refill"][i].sum() + tr["paid_out"][i].sum()
    assert used > 0


def test_dollars_and_bolivianos_add_up():
    b = small()
    p, drain, around = some(b, "EVERYTHING")
    a, _, tr = e.run(b, p, drain, around, "CAP_100_SAFE", b.plan.holding("USD_NEW"), 3e9, trace=True)
    start = np.floor(3e9 / p.fx[:, 0] * 100) / 100
    assert np.abs(start + a["refilled_usd"] - a["lent_usd"] - a["paid_in_usd"] - tr["fund_usd"][:, -1]).max() < 1
    assert tr["fund_usd"].min() >= -1e-3 and tr["cash"].min() >= -1e-2
    assert a["lent_usd"].max() > 0 and a["paid_in_usd"].max() > 0


def test_the_bank_changes_nothing_in_a_shortage_and_never_more_than_it_may():
    b = small()
    p, drain, around = some(b)
    month = b.old.lab.frame.month
    _, _, stop = e.run(b, p, drain, around, "CAP_100_SAFE", b.plan.holding("USD_NEW"), 3e9, trace=True)
    assert (stop["refill"][np.isfinite(stop["limit"])] == 0).all()
    _, _, always = e.run(b, p, drain, around, "CAP_100_SAFE", b.plan.holding("USD_NEW_ALWAYS"), 3e9, trace=True)
    assert always["refill"][np.isfinite(always["limit"])].sum() > 0
    _, _, slow = e.run(b, p, drain, around, "CAP_100_SAFE", b.plan.holding("USD_NEW_10M"), 3e9, trace=True)
    days = slow["refill"].shape[1]
    assert max(slow["refill"][:, month[:days] == k].sum(axis=1).max() for k in range(36)) <= 10e6 + 1e-3
    _, _, never = e.run(b, p, drain, around, "CAP_100_SAFE", b.plan.holding("USD_NEW_NEVER"), 3e9, trace=True)
    assert never["refill"].sum() == 0


def test_lending_stops_at_what_the_fund_keeps_for_itself():
    b = small()
    p, drain, around = some(b)
    _, _, tr = e.run(b, p, drain, around, "CAP_100_SAFE", b.plan.holding("USD_NEW"), 3e9, trace=True)
    lending = tr["lent"] > 0
    assert lending.any() and tr["fund_usd"][lending].min() >= 106e6 - 1
    _, _, own = e.run(b, p, drain, around, "CAP_100_SAFE", b.plan.holding("USD_NEW_OWN_USE"), 3e9, trace=True)
    assert own["lent"].sum() == 0


def test_where_the_dollars_come_from_moves_the_banks_first_day():
    b = small()
    p, drain, around = some(b, "ORDINARY")
    first = {h: float(e.run(b, p, drain, around, "CAP_100_SAFE", b.plan.holding(h), 3e9, trace=True)[2]["level"][0, 0]) for h in ("BOB", "BOB_NEW", "USD_NEW", "USD_BCB", "HALF_BCB")}
    fund = 3e9 / 11.75 / 1e6
    assert first == pytest.approx({"BOB": 776, "BOB_NEW": 776 + fund, "USD_NEW": 776, "USD_BCB": 776 - fund, "HALF_BCB": 776 - fund / 2}, abs=0.01)


def test_target_and_floor_by_hand():
    rule = small().old.plan.policy("CAP_100_SAFE").controller.reserve
    one = lambda start, aim: float(Reserve(rule).charge(np.array([start]), np.array([aim]), np.array([180e6]), 0.87, np.array([OFF]))[0][0])
    assert one(3e9, 3e9) == 0
    assert one(3e9, 6e9) == pytest.approx(0.25)  # the dollar doubled: the same bolivianos are half of the target
    assert one(2.6e9, 3e9) == pytest.approx(0.4e9 / 0.87 / 180e6 / 12)


def test_a_lasting_rise_of_the_dollar_leaves_a_fund_in_dollars_whole():
    """Diesel constant, dollar +50%: the fund in dollars keeps its target and collects no more than before."""
    from bdpl.frontier.worlds import flat
    b = small()
    p, drain = flat(b.old.lab, np.array([0.0]), np.array([0.5]), np.array([37]), 6)
    start = {h: e.run(b, p, drain, Around.usual(p.diesel.shape), "AVERAGE_6M_SAFE", b.plan.holding(h), 3e9, trace=True)[2] for h in ("BOB", "USD_NEW")}
    day = b.old.lab.frame.month.tolist().index(6)
    jump = {h: x["position"][0, day] / x["position"][0, day - 1] for h, x in start.items()}
    assert jump["USD_NEW"] > 1.4 and jump["BOB"] < 1.01


def test_contradictions_are_refused():
    with pytest.raises(ValueError, match="no dollars to refill"):
        Holding(holding_id="XX", title="-", usd_share=0, refill_in_shortage=True, lends_dollars=False)
    with pytest.raises(ValueError, match="own daily limit"):
        Holding(holding_id="XX", title="-", usd_share=1, refill_in_shortage=True)
    raw = json.loads(DEFAULT_PLAN.read_text())
    with pytest.raises(ValueError, match="reference"):
        DollarPlan.model_validate_json(json.dumps(raw | {"reference": "USD_NEW"}))
    with pytest.raises(ValueError, match="unknown holding"):
        DollarPlan.model_validate_json(json.dumps(raw | {"reverse_holdings": ["GOLD"]}))


def test_the_study_uses_new_paths_and_the_locked_rules():
    b, _ = bench(load_plan(DEFAULT_PLAN))
    assert b.plan.seeds.root not in (20261223, 20261224) and b.old.tuning.plan.namespace.value == "TUNING"
    locked = pe.PlanningPlan.model_validate_json(Path(b.plan.planning_plan).read_bytes())
    assert b.old.plan.policies == locked.policies and b.old.plan.limits == locked.limits and b.old.plan.setting == locked.setting


def test_plan_file_is_what_the_script_writes(monkeypatch):
    seen = {}
    monkeypatch.setattr(Path, "write_text", lambda self, text, *a, **k: seen.update({self.name: text}))
    runpy.run_path("experiments/dollar/make_inputs.py")
    monkeypatch.undo()
    assert seen["dollar.json"] == DEFAULT_PLAN.read_text()


def evidence() -> list[Path]:
    return sorted(EVIDENCE.glob("*/report.json"))


@pytest.mark.skipif(not evidence(), reason="no evidence committed yet")
def test_evidence_matches_the_code():
    rep = json.loads(evidence()[-1].read_text())
    assert rep["status"] == "PASS" and rep["code"] == code_digests() and rep["plan"] == load_plan(DEFAULT_PLAN).model_dump(mode="json")


def test_the_check_of_the_dollar_limit_belongs_to_the_recorded_run():
    check = json.loads((EVIDENCE / "dollar_limit_check.json").read_text())
    script = runpy.run_path("experiments/dollar/dollar_limit_check.py")
    assert Path("src/bdpl/dollar/kernel.py").read_text().count(script["LINE"]) == 1
    assert check["run_id"] == evidence()[-1].parent.name and check["largest_gap_to_the_recorded_run"] == 0
    cases = {r["case"] for r in check["rows"]}
    for reading in ("FITTED", "STEADY", "FREE"):
        for holding in ("BOB", "USD_BCB"):
            assert {(r["case"], r["policy"]) for r in check["rows"] if r["reading"] == reading and r["holding"] == holding} >= {(c, p) for c in cases for p in RULES}
    assert len(cases) == 37


@pytest.mark.skipif("BDPL_DOLLAR_RUN" not in os.environ, reason="set BDPL_DOLLAR_RUN to a fresh run")
def test_fresh_run_equals_the_evidence():
    old = json.loads(evidence()[-1].read_text())
    new = json.loads(next(Path(os.environ["BDPL_DOLLAR_RUN"]).glob("*/report.json")).read_text())

    def same(a, b, where=""):
        if isinstance(a, dict):
            assert a.keys() == b.keys(), where
            for k in a:
                if k != "generated_at":
                    same(a[k], b[k], f"{where}/{k}")
        elif isinstance(a, list):
            assert len(a) == len(b), where
            for i, (x, y) in enumerate(zip(a, b)):
                same(x, y, f"{where}/{i}")
        elif isinstance(a, float):
            assert a == pytest.approx(b, rel=1e-6, abs=1e-3), where
        else:
            assert a == b, where

    same(new, old)
