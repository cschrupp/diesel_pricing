"""S11: one fund, its size, and when it breaks. E61 to E65, CHV-08, with an independent day-by-day oracle."""

import json
import os
import random
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

import s11_oracle as oracle
from bdpl.frontier import experiment, kernel, select
from bdpl.frontier.audit import against_s08
from bdpl.frontier.contracts import FrontierPlan
from bdpl.frontier.reports import checks
from bdpl.frontier.runner import DEFAULT_PLAN, FrontierRunError, candidate_digest, identity, lab, load_plan
from bdpl.frontier.worlds import flat, world_paths
from bdpl.scenarios.contracts import Namespace
from bdpl.scenarios.seeds import commitment

EVIDENCE = Path("docs/slices/S11/evidence")
RAW = json.loads(DEFAULT_PLAN.read_text())


def plan(**change):
    return FrontierPlan.model_validate_json(json.dumps(RAW | {"namespace": "TUNING"} | change))


@lru_cache(maxsize=1)
def small():
    return lab(plan(batch=60, paths=60, paths_side=60))[0]


def one(policy, contribution, world=0, variant=None, rows=slice(0, 6), **kw):
    x = small()
    p, drain, _ = world_paths(x, x.plan.worlds[world], 0)
    p, drain = p.take(rows), drain[rows]
    return p, drain, *experiment.run(x, p, drain, x.plan.policy(policy), contribution, variant, trace=True, **kw)


# ------------------------------------------------------------------ engine


@pytest.mark.parametrize(("policy", "contribution", "world", "variant"), [
    ("CAP_060", 1.5e9, 8, None), ("CAP_100_SAFE", 1e9, 8, "HALF_IN_DOLLARS"), ("PASS", 0.0, 8, "CREDIT_NEARLY_FULL"), ("ADAPTIVE", 3e9, 0, "STRONG_RESPONSE"),
    ("CORRIDOR_HALF", 1.5e9, 7, "STOCK_20"), ("CAP_100", 1.5e9, 8, "KEEPS_SHIPPING")])
def test_oracle_agrees_day_by_day(policy, contribution, world, variant):
    x = small()
    p, drain, _, tr = one(policy, contribution, world, variant)
    s, t, r = x.plan.setting_of(variant), x.frame.supply, x.geo.plan.reserves
    n = tr["price"].shape[1]
    for i in range(len(p)):
        got = oracle.run([int(k) for k in x.frame.month[:n]], p.diesel[i].tolist(), p.logistics[i].tolist(), p.fx[i].tolist(),
                         [None if np.isnan(q) else float(q) for q in p.quota[i]], drain[i].tolist(), tr["price"][i].tolist(), need=s.need_l_per_day, home=s.home_l_per_day,
                         elasticity=s.elasticity, seed=contribution, usd_share=s.fund_usd_share, limit=s.credit_limit_usd, used=s.credit_used, term=s.credit_term_days,
                         halt=s.halt_when_overdue, stock_days=s.stock_days, lead=t.lead_time_days, cycle=t.cargo_every_days, lag=7, importer_cash=float(t.opening_cash_bob),
                         comfort=r.maps[0].comfort_musd, floor=r.maps[0].floor_musd, full=r.maps[0].full_quota_usd, opening_musd=r.opening_musd, base_landed=x.base_landed)
        for mine, theirs, tol in (("ask", "ask", 1e-3), ("sold", "sold", 10), ("cash", "fund", 100), ("fund_usd", "fund_usd", 10), ("arrears", "unpaid", 100), ("stock", "stock", 10),
                                  ("money", "money", 100), ("debt", "debt", 10)):
            assert np.abs(tr[mine][i] - np.array(got[theirs])).max() < tol, (mine, i)


def test_agrees_with_the_accepted_simulator_where_every_litre_is_served():
    x = lab(plan(batch=200, paths=200, paths_side=200))[0]
    for policy in ("CAP_060", "ADAPTIVE", "CORRIDOR_MIDDLE"):
        r = against_s08(x, policy)
        assert r["compared"] > 30 and max(r["price_gap"], r["fund_cash_gap_bob"], r["unpaid_gap_bob"], r["position_gap_bob"]) < 0.01


def test_demand_follows_the_price_by_hand():
    _, _, _, tr = one("PASS", 6e9, variant="STRONG_RESPONSE")
    want = 6.5e6 * (tr["price"] / 18.86) ** -0.37 - 0.5e6
    assert np.allclose(tr["ask"], want)
    _, _, _, tr = one("PASS", 6e9, variant="NO_RESPONSE")
    assert (tr["ask"] == 6e6).all()


def test_average_cost_by_hand():
    net = np.array([[10.0, 14.0, 12.0, 20.0]])
    assert np.allclose(net - kernel.shifted_cost(net, 2), [[10, 12, 13, 16]])
    assert (kernel.shifted_cost(net, 1) == 0).all()


def test_no_money_enters_after_the_first_day():
    _, _, _, tr = one("CAP_060", 1.5e9, 8)
    assert np.allclose(1.5e9 + np.cumsum(tr["collected"] - tr["paid_out"], axis=1), tr["cash"], atol=0.01)
    assert (tr["cash"] >= 0).all() and (tr["collected"] >= 0).all()


def test_valve_never_passes_cost_plus_surcharge_nor_opens_a_full_fund():
    x = small()
    p, _, a, tr = one("CAP_100_SAFE", 1.5e9, 8)
    cost = ((p.diesel + p.logistics) * p.fx + 0.8) / 0.87
    month = x.frame.month[:tr["price"].shape[1]]
    highest = np.maximum.accumulate(cost, axis=1)[:, month]
    assert (tr["price"] <= np.maximum(highest + 1.0 + 0.011, 18.86 + 0.26)).all()
    assert (a["valve"] + a["midmonth"]).sum() > 0
    still, drain = flat(x, np.zeros(1), np.zeros(1), np.ones(1), 3)
    b, _ = experiment.run(x, still, drain, x.plan.policy("CAP_100_SAFE"), 3e9, None)
    assert b["valve"][0] == b["midmonth"][0] == 0


def test_a_step_limit_binds():
    _, _, _, tr = one("CAP_100_SAFE_STEP2", 1.5e9, 8, rows=slice(0, 60))
    assert np.diff(tr["price"], axis=1).max() <= 2.0 + 1e-9


def test_half_coverage_moves_the_reference_half_way():
    x = small()
    p, drain = flat(x, np.array([1.0]), np.zeros(1), np.array([33]), 3)  # diesel doubles for good
    price = {k: experiment.run(x, p, drain, x.plan.policy(k), 1.6e10, None)[0]["end_price"][0] for k in ("PASS", "CORRIDOR_WIDE", "CORRIDOR_HALF")}
    assert price["CORRIDOR_HALF"] == pytest.approx((price["PASS"] + price["CORRIDOR_WIDE"]) / 2, abs=0.011)


def test_bottomless_fund_changes_payment_not_the_rule():
    _, _, a, tr = one("PASS", 0.0, 8, rows=slice(0, 60))
    _, _, b, whole = one("PASS", 0.0, 8, rows=slice(0, 60), bottomless=True)
    assert (whole["arrears"] < 0.01).all() and (b["first_break"] < 0).all() and (a["first_break"] >= 0).any()
    assert np.allclose(tr["price"], whole["price"])
    assert a["unserved_l"].mean() >= b["unserved_l"].mean()


# ------------------------------------------------------------------ E61, E62, E64, E65


def test_e61_frontier_matches_a_brute_force_oracle():
    rng = random.Random(7)
    for _ in range(200):
        eps = (0.0, 0.5, 0.0)
        vals = {f"C{i}": tuple(rng.randint(0, 4) for _ in range(3)) for i in range(12)}
        f = select.frontier([select.Candidate(k, tuple(map(float, v))) for k, v in vals.items()], eps)
        first = {}
        for k, v in vals.items():
            first.setdefault(v, k)
        assert f["nondominated"] == oracle.brute_frontier({k: v for v, k in first.items()}, eps)
        assert sum(map(len, f["same_as"].values())) == len(vals) - len(first)


def test_e61_invalid_and_equal_candidates():
    c = [select.Candidate("A", (1, 1)), select.Candidate("TWIN", (1, 1)), select.Candidate("WORSE", (2, 1)), select.Candidate("INVALID", (0, 0), valid=False)]
    f = select.frontier(c, (0, 0))
    assert f["nondominated"] == ["A"] and f["same_as"] == {"A": ["TWIN"]} and f["dominated_by"] == {"WORSE": "A"} and f["invalid"] == ["INVALID"]


def test_e62_no_winner_when_every_rule_breaks_a_limit():
    f = select.frontier([select.Candidate("A", (1, 1), valid=False)], (0, 0))
    assert f["nondominated"] == [] and f["invalid"] == ["A"]


def test_smallest_amount_needs_every_larger_one_to_pass():
    assert select.smallest_passing([1, 2, 3, 4], [False, True, False, True]) == 4
    assert select.smallest_passing([1, 2, 3], [True, True, True]) == 1
    assert select.smallest_passing([1, 2], [True, False]) is None


def test_e64_order_of_criteria_changes_the_survivor():
    c = [select.Candidate("FEW_SHORTAGES", (0.0, 5.0)), select.Candidate("FEW_JUMPS", (1.0, 0.0))]
    assert select.order_by(c, (0, 1), (0, 0)) == ["FEW_SHORTAGES"] and select.order_by(c, (1, 0), (0, 0)) == ["FEW_JUMPS"]


def test_e65_zero_failures_in_few_paths_do_not_pass():
    x = small()
    p, drain, _, _ = one("CAP_100_SAFE", 1.2e10, rows=slice(0, 60))
    r, _ = experiment.run(x, p, drain, x.plan.policy("CAP_100_SAFE"), 1.2e10, None)
    row = experiment.summarize(x.plan, r, 1.2e10)
    assert row["broken"]["failed"] == 0 and row["broken"]["high"] > 0.01  # 60 paths prove nothing about 1%


def test_break_study_by_hand():
    """Diesel doubles for good in month 3; a fixed cap falls behind and the fund empties."""
    x = small()
    p, drain = flat(x, np.array([1.0, 0.0]), np.zeros(2), np.array([33, 1]), 3)
    pol = x.plan.policy("CAP_060")
    r, tr = experiment.run(x, p, drain, pol, 1.5e9, None, trace=True)
    w, _ = experiment.run(x, p, drain, pol, 1.5e9, None, bottomless=True)
    b = experiment.break_study(x.plan, p, np.array([-1, -1]), r, w)
    day = int(r["first_break"][0])
    assert r["first_break"][1] == -1 and b["broken"] == 1
    assert tr["arrears"][0, day] > 1e7 >= tr["arrears"][0, day - 1]
    assert b["month_p50"] == pytest.approx(day / 30.4375) and b["fx_change_p50"] == 0 and b["mostly_fuel"] == 1
    cost = ((p.diesel[0, 5] + p.logistics[0, 5]) * 11.75 + 0.8) / 0.87
    assert b["price_below_cost_p50"] == pytest.approx(cost - tr["price"][0, day], abs=1e-4)


# ------------------------------------------------------------------ E63 custody


def test_e63_the_final_plan_does_not_use_the_tuning_paths():
    final, tuning = load_plan(DEFAULT_PLAN), plan()
    assert final.namespace is Namespace.DESIGN and tuning.namespace is Namespace.TUNING
    a, b = (lab(q.model_copy(update={"batch": 50, "paths": 50, "paths_side": 50}))[0] for q in (final, tuning))
    assert world_paths(a, final.worlds[0], 0)[0].digest() != world_paths(b, final.worlds[0], 0)[0].digest()


def test_e63_the_challenge_stays_locked_without_the_reviewer():
    locked = plan(namespace="CHALLENGE", seeds={"root": 1, "challenge_commitment": commitment("reviewer")})
    with pytest.raises(FrontierRunError, match="secret and release"):
        lab(locked)


def test_e63_the_candidate_digest_covers_rules_and_limits_not_seeds():
    a = candidate_digest(plan(), {})
    assert a == candidate_digest(plan(seeds={"root": 5}), {})
    assert a != candidate_digest(plan(limits=RAW["limits"] | {"broken_share_max": 0.05}), {})


@pytest.mark.parametrize("change", [
    {"comparator": "NOT_THERE"}, {"contributions_bob": [2e9, 1e9]}, {"contributions_break_bob": [1.23e9]}, {"paths": 10001},
    {"policies": [RAW["policies"][0], RAW["policies"][0]]}, {"onset_months": [35]}, {"setting": RAW["setting"] | {"credit_used": 1.5}}])
def test_invalid_plans_are_refused(change):
    with pytest.raises(ValueError):
        plan(**change)


# ------------------------------------------------------------------ evidence


def evidence():
    return sorted(EVIDENCE.glob("*/report.json"))


def test_plan_file_is_what_the_script_writes():
    import runpy

    assert runpy.run_path("experiments/s11/make_inputs.py")["PLAN"] == RAW


@pytest.mark.skipif(not evidence(), reason="no evidence committed yet")
def test_evidence_passes_its_own_checks_and_matches_the_code():
    rep = json.loads(evidence()[-1].read_text())
    assert rep["run_id"] == identity(DEFAULT_PLAN)[0]
    assert rep["status"] == "PASS"
    again = checks(rep | {"rows": rep["rows"]})
    assert [c["passed"] for c in again] == [True] * len(again)


@pytest.mark.skipif("BDPL_S11_RUN" not in os.environ, reason="set BDPL_S11_RUN to a fresh run")
def test_fresh_run_equals_the_evidence():
    new = json.loads(next(Path(os.environ["BDPL_S11_RUN"]).glob("*/report.json")).read_text())
    old = json.loads(evidence()[-1].read_text())

    def same(a, b, where=""):
        assert type(a) is type(b), where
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
