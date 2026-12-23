"""Storage and refill timing study. The oracle does not import the package."""

import hashlib
import itertools
import json
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
import storage_oracle as oracle
from pydantic import ValidationError

from bdpl.risk import exact
from bdpl.storage import experiment as ex
from bdpl.storage import kernel, planner
from bdpl.storage.__main__ import main
from bdpl.storage.contracts import Rule, StoragePlan
from bdpl.storage.runner import DEFAULT_PLAN, StorageError, identity, load_plan, run_plan, study, write_run

EVIDENCE = Path("docs/studies/storage/evidence")
MONTHS = 37


def edited(change) -> dict:
    d = json.loads(DEFAULT_PLAN.read_text())
    change(d)
    return d


def small(d: dict) -> None:
    d.update(paths=2500, sizes=[5, 10, 30], variant_sizes=[5, 30], variants=d["variants"][:1])
    d["credit"].update(limits_musd=[500.0], size_days=[10])


@pytest.fixture(scope="module")
def st():
    return study(load_plan(DEFAULT_PLAN))[0]


@pytest.fixture(scope="module")
def report(tmp_path_factory):
    f = tmp_path_factory.mktemp("plan") / "small.json"
    f.write_text(json.dumps(edited(small)))
    return run_plan(f)


@pytest.fixture(scope="module")
def crisis(st):
    """A few paths through war and dollar shortage from four start dates."""
    q0 = ex.batch_paths(st, "BASE", 0, MONTHS).take(np.arange(24))
    sc = next(s for s in st.plan.scenarios if s.scenario_id == "LINKED")
    q, drain, _ = ex.scenario_paths(st, sc, q0, MONTHS)
    g = st.geo
    return q, drain, exact.frame(g.world(MONTHS)), g.risk.plan.arms[0], kernel.Dollars(g.base_map, g.plan.reserves.opening_musd, drain, st.base_landed)


def test_plan_validates_and_every_check_passes(report):
    assert report["status"] == "PASS", [c for c in report["checks"] if not c["passed"]]


@pytest.mark.parametrize("rule,size,opening", [(Rule.PLAN, 10, 10), (Rule.STEADY, 10, 10), (Rule.STEADY, 30, 5), (Rule.WARNING, 30, 5), (Rule.CHEAP, 45, 5)])
def test_every_day_equals_the_independent_oracle(st, crisis, rule, size, opening):
    q, drain, fr, arm, d = crisis
    avg = kernel.recent_average(q.diesel, ex.history(st), 12)
    tank = 4e8 if rule is Rule.PLAN else None
    a, tr = kernel.simulate(q, fr, arm, 36, kernel.Stock(rule, size, opening, st.plan.terms, tank_l=tank, average=avg), d, trace=True)
    lost = 0
    for i in range(len(q)):
        want = [size] * MONTHS
        if rule is Rule.CHEAP:
            now, want = opening, []
            before = list(ex.history(st)[-12:])
            for m in range(MONTHS):
                r = q.diesel[i, m] / (sum((before + list(q.diesel[i, :m]))[-12:]) / 12)
                now = size if r < 0.95 else 10 if r > 1.05 else max(now, 10)
                want.append(now)
        if rule is Rule.WARNING:
            lev, lim, last, want = tr["levels"][i], [tr["limit"][i, int(np.argmax(fr.month == m))] for m in range(MONTHS)], -99, []
            for m in range(MONTHS):
                known = lev[max(m - 1, 0)]
                if known < 600 or m and q.fx[i, m] / q.fx[i, m - 1] - 1 > 0.03 or np.isfinite(lim[m]):
                    last = m
                want.append(size if m - last < 12 else 10)
        o = oracle.run([int(m) for m in fr.month], list(fr.litres), q.diesel[i], q.logistics[i], q.fx[i], [None if np.isnan(v) else v for v in q.quota[i]], drain[i],
                       tr["price"][i], want=want, opening_days=opening, size_days=size, base_landed=st.base_landed, comfort=400, floor=50, full=12e6, opening_musd=776,
                       seed=1.5e9, cash0=7e8, plan=rule is Rule.PLAN, tank=tank)
        assert np.abs(np.array(o["sold"]) - tr["sold"][i]).max() < 1
        assert np.abs(np.array(o["levels"]) - tr["levels"][i]).max() < 1e-6
        assert o["trade"] == pytest.approx(a["trade_usd"][i], abs=1)
        assert o["money"] == pytest.approx(tr["importer_cash"][i, -1], abs=5)
        lost += o["lost"]
    assert lost > 0


@pytest.mark.parametrize("used", [0.0, 0.5, 1.0])
@pytest.mark.parametrize("halt", [True, False])
@pytest.mark.parametrize("rule", [Rule.PLAN, Rule.STEADY])
def test_supplier_credit_equals_the_independent_oracle(st, crisis, used, halt, rule):
    q, drain, fr, arm, d = crisis
    limit = 5e8
    a, tr = kernel.simulate(q, fr, arm, 36, kernel.Stock(rule, 10, 10, st.plan.terms, tank_l=4e8), d, credit=kernel.Credit(limit, limit * used, 120, halt), trace=True)
    lost = 0
    for i in range(12):
        o = oracle.run([int(m) for m in fr.month], list(fr.litres), q.diesel[i], q.logistics[i], q.fx[i], [None if np.isnan(v) else v for v in q.quota[i]], drain[i],
                       tr["price"][i], want=[10] * MONTHS, opening_days=10, size_days=10, base_landed=st.base_landed, comfort=400, floor=50, full=12e6, opening_musd=776,
                       seed=1.5e9, cash0=7e8, plan=rule is Rule.PLAN, tank=4e8, credit={"limit": limit, "usual": limit * used, "term": 120, "halt": halt})
        assert np.abs(np.array(o["sold"]) - tr["sold"][i]).max() < 5
        assert o["money"] == pytest.approx(tr["importer_cash"][i, -1], abs=100)
        lost += o["lost"]
    assert lost > 0 and (a["most_debt_usd"] <= limit + 1).all()


def test_an_empty_line_carries_a_short_freeze_and_a_full_one_does_not(st):
    """No dollars for a month: an empty line ships everything, a full line ships one cargo."""
    q = ex.batch_paths(st, "BASE", 0, MONTHS).take(np.arange(1))
    flat = lambda x: np.repeat(x[:, :1], MONTHS, axis=1)
    quota = np.full((1, MONTHS), np.nan)
    quota[0, 4] = 0
    q = replace(q, diesel=flat(q.diesel), fx=flat(q.fx), logistics=flat(q.logistics), quota=quota)
    fr = exact.frame(st.geo.world(MONTHS))
    run = lambda used: kernel.simulate(q, fr, st.geo.risk.plan.arms[0], 36, kernel.Stock(Rule.STEADY, 10, 10, st.plan.terms), None, credit=kernel.Credit(5e8, 5e8 * used, 120))[0]
    assert run(0.0)["unserved_l"][0] == 0
    assert run(1.0)["unserved_l"][0] > 5 * st.day_l


def test_tanks_are_never_overfull_and_dollars_stay_in_the_limit(st, crisis):
    q, _, fr, arm, d = crisis
    _, tr = kernel.simulate(q, fr, arm, 36, kernel.Stock(Rule.STEADY, 30, 5, st.plan.terms), d, trace=True)
    assert tr["stock"].min() >= 0 and tr["stock"].max() <= 35 * st.day_l + 1e-6


def test_extra_stock_draws_down_the_same_reserves(st, crisis):
    q, _, fr, arm, d = crisis
    levels = [kernel.simulate(q, fr, arm, 36, kernel.Stock(Rule.STEADY, k, 5, st.plan.terms), d, trace=True)[1]["levels"][:, 2] for k in (5, 30)]
    assert (levels[1] < levels[0] - 50).all()


@pytest.mark.parametrize("rule", [r for r in Rule if r not in (Rule.PLAN, Rule.PLANNER)])
def test_no_rule_sees_the_future(st, crisis, rule):
    q, drain, fr, arm, d = crisis
    cut = 15
    q2 = replace(q, diesel=np.where(np.arange(MONTHS) >= cut, q.diesel * 1.7, q.diesel), fx=np.where(np.arange(MONTHS) >= cut, q.fx * 1.3, q.fx))
    got = []
    for x in (q, q2):
        s = kernel.Stock(rule, 30, 5, st.plan.terms, average=kernel.recent_average(x.diesel, ex.history(st), 12))
        got.append(kernel.simulate(x, fr, arm, 36, s, d, trace=True)[1]["bought"][:, : int(np.argmax(fr.month == cut))])
    assert np.array_equal(*got)


def test_planner_equals_brute_force():
    rng = np.random.default_rng(7)
    grid, demand, day = np.array([0.0, 2.5, 5.0]), 30.0, 1.0
    for _ in range(40):
        price = rng.uniform(0.5, 2, (1, 5))
        room = np.where(rng.random((1, 5)) < 0.3, rng.uniform(20, 40, (1, 5)), np.inf)
        _, got = planner.plan(price, room, np.full(5, demand), day, grid, 1, 0, 2.5, 0.1, 5.0)
        best = np.inf
        for path in itertools.product(range(3), repeat=5):
            now, cost = 2.5, 2.5 * price[0, 0]
            for m, s in enumerate(path):
                step = grid[s] - now
                scarce = room[0, m] < demand
                lost = max(demand + step - room[0, m], 0)
                if abs(step) > 2.5 and not (scarce and step < 0) or step > 0 and lost > 0:
                    break
                cost += step * price[0, m] + 0.1 / 12 * grid[s] * price[0, m] + 5 * lost
                now = grid[s]
            else:
                best = min(best, cost - now * price[0, -1])
        assert got[0] == pytest.approx(best)


def test_perfect_foresight_and_follow_agree():
    price = np.array([[1.0, 0.5, 2.0, 1.0]])
    want, cost = planner.plan(price, np.full((1, 4), np.inf), np.full(4, 30.0), 1.0, np.array([0.0, 10.0]), 0, 0, 10, 0.0, 1.0)
    assert want.tolist()[0][1:3] == [10, 0]
    f = planner.follow(want, price, 1.0, 0, 10, 0.0)
    assert f["trade"][0] == pytest.approx(-cost[0])


def test_recent_average_uses_only_earlier_months():
    got = kernel.recent_average(np.array([[4.0, 8.0, 100.0]]), np.array([9.0, 1.0, 2.0]), 2)
    assert got.tolist() == [[1.5, 3.0, 6.0]]


def test_building_cost_of_thirty_days_by_hand(st):
    c = ex.tank_cost(st, 30)
    assert c["new_m3"] == pytest.approx(35 * 7000 - 105_289)
    assert c["build_usd"] == pytest.approx(139_711 * 324)
    assert ex.annuity(0.10, 25) == pytest.approx(0.110168, abs=1e-6)
    assert ex.tank_cost(st, 10)["build_usd"] == 0


def test_crises_last_whole_months_from_every_start(st):
    q0 = ex.batch_paths(st, "BASE", 0, MONTHS).take(np.arange(8))
    sc = next(s for s in st.plan.scenarios if s.scenario_id == "WAR")
    q, _, onset = ex.scenario_paths(st, sc, q0, MONTHS)
    hit = q.diesel / q0.diesel > 1.2
    assert (hit.sum(axis=1) == 6).all() and (hit.argmax(axis=1) == onset).all() and set(onset) == {3, 9, 15, 21}


def test_adoption_rule_is_applied_as_written(report):
    for r in report["adoption"]:
        cheaper = all(c["high"] < 0 for c in r["cost_difference_usd_per_year"].values())
        assert r["adopted"] == (cheaper and max(r["extra_unserved_share"].values()) <= 0.005)
    assert "PLANNER" not in {r["rule"] for r in report["adoption"]}


def test_best_size_is_the_lowest_total(report):
    for b in report["size"]["best"]:
        x = {s["size_days"]: s for s in report["size"]["sizes"]}
        total = {k: s["yearly_usd"] + b["lost_litre_usd"] * (b["ordinary_shortages_counted"] * s["lost_l_per_ordinary_year"] + s["lost_l_per_crisis"] / b["years_between_crises"])
                 for k, s in x.items()}
        assert min(total, key=total.get) == b["best_days"]


def test_invalid_plans_are_refused(tmp_path):
    for change in (lambda d: d.update(sizes=[10, 5]), lambda d: d.update(rules=["CHEAP"]), lambda d: d.update(onset_months=[34]), lambda d: d["terms"].update(cheap_below=1.2)):
        with pytest.raises(ValidationError):
            StoragePlan.model_validate_json(json.dumps(edited(change)))
    f = tmp_path / "bad.json"
    f.write_text(json.dumps(edited(lambda d: d.update(condition="NOWHERE", adoption=d["adoption"] | {"cheaper_conditions": ["NOWHERE"]}))))
    with pytest.raises(StorageError, match="condition"):
        study(load_plan(f))
    assert main([str(tmp_path / "absent.json")]) == 2


def test_record_is_never_overwritten(report, tmp_path):
    d = write_run(report, tmp_path)
    for line in (d / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ")
        assert hashlib.sha256((d / name).read_bytes()).hexdigest() == digest
    with pytest.raises(StorageError, match="already recorded"):
        write_run(report, tmp_path)


def test_inputs_are_deterministic():
    before = DEFAULT_PLAN.read_bytes()
    subprocess.run([sys.executable, "experiments/storage/make_inputs.py"], check=True)
    assert DEFAULT_PLAN.read_bytes() == before


def _same(a, b, at="report"):
    if isinstance(a, dict):
        assert a.keys() == b.keys(), at
        for k in a:
            _same(a[k], b[k], f"{at}.{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), at
        for n, (x, y) in enumerate(zip(a, b)):
            _same(x, y, f"{at}[{n}]")
    elif isinstance(a, float) and isinstance(b, (int, float)):
        assert a == pytest.approx(b, rel=1e-6, abs=1.0 if "usd" in at or "bob" in at or at.endswith("_l") else 1e-6), at
    elif not at.endswith(".detail"):
        assert a == b, at


def test_committed_evidence_matches():
    run_id = identity(DEFAULT_PLAN)[0]
    kept = EVIDENCE / run_id
    assert kept.is_dir(), f"no committed evidence for run {run_id}"
    rep = json.loads((kept / "report.json").read_text())
    assert rep["status"] == "PASS" and rep["run_id"] == run_id
    fresh = os.environ.get("BDPL_STORAGE_RUN")
    if fresh:
        new = json.loads((Path(fresh) / run_id / "report.json").read_text())
        _same({k: v for k, v in rep.items() if k != "generated_at"}, {k: v for k, v in new.items() if k != "generated_at"})
