"""Today's price rule beside the fund: the copy equals the accepted simulator, a separate program agrees, the committed evidence is this plan's."""

import json
import os
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest
from today_oracle import life

from bdpl.frontier.kernel import LARGEST_ORDER
from bdpl.planning import experiment as planning
from bdpl.today import experiment, runner
from bdpl.today.link import Link, score
from bdpl.today.paths import Clock, trailing

EVIDENCE = Path("docs/studies/todays-rule/evidence")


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
    small = plan.model_copy(update={"seeds": plan.seeds.model_copy(update={"root": 7}), "paths": 20, "batch": 20})
    b, _ = runner.bench(small)
    experiment._start(b)
    return b


def test_equals_the_accepted_simulator(plan):
    b, _ = runner.bench(plan.model_copy(update={"paths": 100, "batch": 100}))
    assert max(runner.equals_accepted(b).values()) < 1e-6


@pytest.mark.parametrize("rule_id", ["TODAY", "TODAY_4", "CAP_100_3", "AVERAGE_6M_3", "CAP_100_1"])
@pytest.mark.parametrize("case", ["ORDINARY", "BOTH"])
def test_a_separate_program_agrees(own, case, rule_id):
    rule = next(r for r in own.plan.rules if r.rule_id == rule_id)
    s, lab, setting = experiment.scene(case, 0), own.base.lab, own.base.plan.setting
    terms, frame, clock = lab.frame.supply, lab.frame, own.clock
    how = "TODAY"
    if rule.policy:
        policy = own.base.plan.policy(rule.policy)
        r = policy.controller.reserve
        how = {"kind": "AVERAGE" if policy.average_months == 6 else "CAP", "start_below": float(r.start_below), "refund_above": float(r.refund_above)}
    for link in own.plan.links[:3]:
        _, _, got = experiment.run(own, s, rule, link, trace=True)
        for i in range(5):
            want = life(s.diesel[i].tolist(), s.paths.fx[i].tolist(), s.paths.logistics[i].tolist(), s.paths.quota[i].tolist(), lab.dollars(s.drain).outflow_musd[i].tolist(), clock.month.tolist(), clock.quote.tolist(),
                        frame.decide, rule=how, quotations=rule.quotations, fund=rule.contribution_bob, target=max(rule.contribution_bob, lab.plan.base_target_bob), link=lambda x, link=link: float(link.limit(np.array(x))), base_landed=lab.base_landed,
                        start_price=float(got["price"][i, 0]), usual_price=float(frame.initial_price), local=float(terms.local_cost_bob_per_l), lead=terms.lead_time_days, cycle=terms.cargo_every_days,
                        start_money=float(terms.opening_cash_bob), term=setting.credit_term_days, big_order=LARGEST_ORDER)
            assert np.allclose(got["price"][i], want["price"], atol=1e-6)
            for k, near in (("sold", 1), ("ask", 1), ("bought", 5), ("debt", 5), ("position", 50)):
                assert np.allclose(got[k][i], want[k], atol=near, rtol=1e-9), k


def test_the_rule_repeats_december_2026():
    """The dates of the three prices of December 2026 follow from seven quotations and a 5% band, not from four."""
    prices = {date.fromisoformat(x.split(",")[0]): float(x.split(",")[1]) for x in Path("experiments/today/data/gulf_ulsd_daily.csv").read_text().splitlines()[1:]}

    def changes(n, since=date(2026, 11, 25)):
        days = sorted(d for d in prices if d >= date(2026, 11, 2))
        mean = {d: sum(prices[x] for x in days[i - n + 1:i + 1]) / n for i, d in enumerate(days) if i >= n - 1}
        base, out = mean[since], []
        for d in (d for d in mean if d > since):
            if abs(mean[d] / base - 1) >= 0.05:
                base = mean[d]
                out.append(d)
        return out

    assert changes(7)[:3] == [date(2026, 12, 3), date(2026, 12, 9), date(2026, 12, 14)]
    assert changes(4)[:3] != changes(7)[:3]


def test_daily_prices_keep_the_monthly_path(own):
    s = experiment.scene("ORDINARY", 0)
    mean = np.stack([s.diesel[:, own.clock.month == m].mean(axis=1) for m in range(37)], axis=1)
    assert np.abs(mean / s.paths.diesel - 1).max() < 0.25
    assert np.abs(np.median(mean / s.paths.diesel) - 1) < 0.01


def test_mean_of_the_last_quotations():
    clock = Clock.of(date(2026, 11, 20), np.zeros(14, dtype=int))
    x = np.arange(14, dtype=float)[None]
    days = [i for i in range(14) if (date(2026, 11, 20) + timedelta(days=i)).weekday() < 5]
    assert trailing(x, clock.quote, 3)[0, 13] == np.mean(days[-3:])


def test_the_fitted_limit_is_the_best_on_its_own_years(plan):
    past = json.loads(Path(plan.past_dollars).read_text())["periods"]
    loss = lambda least: sum(x["error"] ** 2 for x in score(Link(link_id="TRY", title="-", least_usd=least), past, 6e6) if x["used_to_fit"])
    best = min((loss(k * 1e5), k * 1e5) for k in range(80))[1]
    assert best == next(x for x in plan.links if x.link_id == plan.main_link).least_usd


def test_the_evidence_is_this_plan_and_this_code(plan):
    runs = sorted(EVIDENCE.glob("*/report.json"))
    assert len(runs) == 1
    rep = json.loads(runs[0].read_text())
    assert rep["run_id"] == runs[0].parent.name == runner.identity(plan, runner.bench(plan)[1])[0]
    assert rep["status"] == "PASS" and len(rep["rows"]) == len(plan.rules) * len(plan.links) * 22
    for kept, again in zip(rep["verdicts"], experiment.judge(plan, rep["rows"]), strict=True):
        assert {k: v for k, v in kept.items() if not isinstance(v, float)} == {k: v for k, v in again.items() if not isinstance(v, float)}
        assert all(again[k] == pytest.approx(v, abs=1e-6) for k, v in kept.items() if isinstance(v, float))


@pytest.mark.skipif("BDPL_TODAY_RUN" not in os.environ, reason="needs a fresh run")
def test_a_fresh_run_gives_the_same_numbers():
    fresh = json.loads(next(Path(os.environ["BDPL_TODAY_RUN"]).glob("*/report.json")).read_text())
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

    for k in ("run_id", "rows", "verdicts", "past", "checks"):
        same(fresh[k], kept[k], k)
