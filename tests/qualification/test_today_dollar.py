"""The fund in dollars beside today's rule: the simulator joins two earlier ones exactly, a separate program agrees, the committed evidence is this plan's."""

import json
import os
from pathlib import Path

import numpy as np
import pytest
from today_oracle import life

from bdpl.frontier.kernel import LARGEST_ORDER
from bdpl.planning import experiment as planning
from bdpl.today import experiment as today
from bdpl.today_dollar import experiment, runner
from bdpl.today_dollar.contracts import Plan

EVIDENCE = Path("docs/studies/todays-rule-dollar/evidence")
FUNDS = ("CAP_BOB", "CAP_USD", "AVERAGE_BOB", "AVERAGE_USD")


@pytest.fixture(autouse=True)
def own_paths():
    """The planning study keeps its paths by name, not by seed: other tests must not lend theirs, nor borrow ours."""
    planning._paths.cache_clear()
    yield
    planning._paths.cache_clear()


@pytest.fixture(scope="module")
def plan():
    return runner.load_plan(runner.DEFAULT_PLAN)


@pytest.fixture(scope="module")
def own(plan):
    """The same study on other futures than the recorded ones."""
    seeds = runner.today_runner.load_plan(Path(plan.today_plan)).seeds
    b, _ = runner.bench(plan, seeds=seeds.model_copy(update={"root": 7}), paths=20, batch=20)
    experiment._start(b)
    return b


def named(b, rule_id):
    return next(r for r in b.today.plan.rules if r.rule_id == rule_id)


def test_with_monthly_costs_it_equals_the_study_of_the_fund_in_dollars(plan):
    b, _ = runner.bench(plan, paths=100, batch=100)
    gaps = runner.equals_the_dollar_study(b)
    assert set(gaps) == set(FUNDS) and max(gaps.values()) == 0


@pytest.mark.parametrize("rule_id", ["CAP_BOB", "AVERAGE_BOB"])
@pytest.mark.parametrize("case", ["NOW", "BOTH", "CRISES/H08 Sri Lanka FX crisis"])
def test_in_bolivianos_it_equals_the_study_of_todays_rule(own, case, rule_id):
    s = today.scene(case, 0)
    for link in own.today.plan.links:
        a, m, new = experiment.run(own, s, named(own, rule_id), link, trace=True)
        c, n, old = today.run(own.today, s, named(own, rule_id), link, trace=True)
        assert all(np.array_equal(new[k], old[k]) for k in old) and all(np.array_equal(m[k], n[k]) for k in n) and all(np.array_equal(a[k], c[k]) for k in today.KEEP)


@pytest.mark.parametrize("rule_id", FUNDS)
@pytest.mark.parametrize("case", ["ORDINARY", "NOW", "BOTH"])
def test_a_separate_program_agrees(own, case, rule_id):
    t, rule, s = own.today, named(own, rule_id), today.scene(case, 0)
    lab, setting = t.base.lab, t.base.plan.setting
    terms, frame, clock, policy = lab.frame.supply, lab.frame, t.clock, t.base.plan.policy(rule.policy)
    r, held = policy.controller.reserve, own.holdings[rule.holding]
    how = {"kind": "AVERAGE" if policy.average_months == 6 else "CAP", "start_below": float(r.start_below), "refund_above": float(r.refund_above)}
    lent = 0.0
    for link in t.plan.links:
        a, _, got = experiment.run(own, s, rule, link, trace=True)
        lent += a["lent_usd"].sum()
        for i in range(5):
            want = life(s.diesel[i].tolist(), s.paths.fx[i].tolist(), s.paths.logistics[i].tolist(), s.paths.quota[i].tolist(), lab.dollars(s.drain).outflow_musd[i].tolist(), clock.month.tolist(), clock.quote.tolist(),
                        frame.decide, rule=how, quotations=rule.quotations, fund=rule.contribution_bob, target=max(rule.contribution_bob, lab.plan.base_target_bob), link=lambda x, link=link: float(link.limit(np.array(x))), base_landed=lab.base_landed,
                        start_price=float(got["price"][i, 0]), usual_price=float(frame.initial_price), local=float(terms.local_cost_bob_per_l), lead=terms.lead_time_days, cycle=terms.cargo_every_days,
                        start_money=float(terms.opening_cash_bob), term=setting.credit_term_days, big_order=LARGEST_ORDER, in_dollars=held.usd_share == 1, fund_keeps=held.keeps_musd * 1e6)
            assert np.allclose(got["price"][i], want["price"], atol=1e-6)
            for k, name, near in (("sold", "sold", 1), ("ask", "ask", 1), ("bought", "bought", 5), ("debt", "debt", 5), ("position", "position", 50), ("fund_usd", "dollars", 5), ("cash", "bolivianos", 50)):
                assert np.allclose(got[k][i], want[name], atol=near, rtol=1e-9), k
    assert (lent > 0) == (held.usd_share == 1)  # the dollars were really used


def test_a_pair_is_one_price_rule_held_in_two_ways(plan):
    x = json.loads(plan.model_dump_json())
    x["pairs"] = [["CAP_BOB", "AVERAGE_USD"]]
    with pytest.raises(ValueError, match="one price rule"):
        Plan.model_validate_json(json.dumps(x))


def test_the_evidence_is_this_plan_and_this_code(plan):
    runs = sorted(EVIDENCE.glob("*/report.json"))
    assert len(runs) == 1
    rep = json.loads(runs[0].read_text())
    b, digests = runner.bench(plan)
    assert rep["run_id"] == runs[0].parent.name == runner.identity(plan, digests)[0]
    assert rep["status"] == "PASS" and len(rep["rows"]) == 5 * 4 * 22
    gap, same = runner.equals_the_recorded(plan, rep["rows"])
    assert same == 3 * 4 * 22 and gap < 1e-5
    again = today.judge(b.today.plan, rep["rows"])
    assert [{k: v for k, v in x.items() if not isinstance(v, float)} for x in rep["verdicts"]] == [{k: v for k, v in x.items() if not isinstance(v, float)} for x in again]
    assert rep["differences"] == experiment.compare(plan, again)


@pytest.mark.skipif("BDPL_TODAY_DOLLAR_RUN" not in os.environ, reason="needs a fresh run")
def test_a_fresh_run_gives_the_same_numbers():
    fresh = json.loads(next(Path(os.environ["BDPL_TODAY_DOLLAR_RUN"]).glob("*/report.json")).read_text())
    kept = json.loads(next(EVIDENCE.glob("*/report.json")).read_text())

    def same(a, b, where):  # the last digits differ between processors; counts, verdicts and texts may not
        assert type(a) is type(b), where
        if isinstance(a, dict):
            assert a.keys() == b.keys(), where
            for k in a:
                same(a[k], b[k], f"{where}/{k}")
        elif isinstance(a, list):
            assert len(a) == len(b), where
            for i, (x, y) in enumerate(zip(a, b, strict=True)):
                same(x, y, f"{where}/{i}")
        elif isinstance(a, float):
            assert a == pytest.approx(b, rel=1e-6, abs=1e-9), where
        else:
            assert a == b, where

    for k in ("run_id", "rows", "verdicts", "differences"):
        same(fresh[k], kept[k], k)
