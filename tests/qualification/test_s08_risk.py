"""S08 qualification: E44-E49 and CHV-05 on a reduced copy of the committed plan, and custody of the full evidence.

The full plan takes minutes. CI runs it once and sets ``BDPL_S08_RUN`` to its folder; the comparison
with the committed evidence then runs field by field. Without it, the run identity is still checked.
"""

import csv
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import s08_oracle as oracle

from bdpl.__main__ import main
from bdpl.risk import exact, experiment, metrics
from bdpl.risk.kernel import simulate
from bdpl.risk.reports import risk_markdown
from bdpl.risk.runner import DEFAULT_PLAN, RiskRunError, context, identity, load_plan, run_plan, write_run
from bdpl.scenarios.contracts import Namespace
from bdpl.scenarios.sampler import sample

EVIDENCE = Path("docs/slices/S08/evidence")
KEEP = ("BASE", "FAT_TAILS", "FX_SEVERE", "DEMAND_UP")


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    d = json.loads(DEFAULT_PLAN.read_text())
    d["conditions"] = [c for c in d["conditions"] if c["condition_id"] in KEEP]
    d["monte_carlo"].update(paths=400, batch=200, horizons_months=[36, 48], bootstrap=100)
    d["exact"].update(conditions=["FX_SEVERE"], random_paths=[3], worst_per_arm=1)
    d["fixture"].update(paths=5000)
    d["stress"] = [t for t in d["stress"] if t["tape_id"] == "JOINT_CRISIS"]
    p = tmp_path_factory.mktemp("s08") / "risk.json"
    p.write_text(json.dumps(d))
    return p


@pytest.fixture(scope="module")
def report(small):
    return run_plan(small)


@pytest.fixture(scope="module")
def ctx(small):
    return context(load_plan(small))[0]


@pytest.fixture(scope="module")
def base(ctx):
    """200 paths of the base condition for 37 months, and every arm on them with daily traces."""
    c = ctx.plan.condition("BASE")
    p = sample(c, ctx.plan.start, ctx.history, ctx.book, Namespace.DESIGN, 0, 200).take(np.arange(200), 37)
    fr = ctx.frame(37)
    return p, fr, {a.arm_id: simulate(p, fr, a, [36], trace=True) for a in ctx.plan.arms}


def test_reduced_run_passes_every_check(report):
    assert report["status"] == "PASS", [c for c in report["checks"] if not c["passed"]]
    assert len(report["checks"]) == 8


# --------------------------------------------------------------------------- E44


def test_e44_streams_follow_the_documented_recipe(ctx):
    want = oracle.uniforms(ctx.plan.seeds.root, "DESIGN", 0, 1, (3, 4))
    from bdpl.scenarios.seeds import Channel
    assert np.array_equal(ctx.book.stream(Namespace.DESIGN, Channel.DIESEL, 1).random((3, 4)), want)


def test_e44_repeat_and_permute(report, small, ctx):
    assert report["order"]["passed"]
    again = run_plan(small)
    assert {k: v for k, v in again.items()} == report


def test_e44_a_path_is_regenerated_from_its_number(ctx):
    c = ctx.plan.condition("BASE")
    whole = sample(c, ctx.plan.start, ctx.history, ctx.book, Namespace.DESIGN, 1, 200)
    one = experiment.path_of(ctx, c, 217)
    assert np.array_equal(one.diesel[0], whole.diesel[17]) and np.array_equal(one.fx[0], whole.fx[17])


def test_e44_arms_share_the_same_outside_world(report):
    d = {c["condition_id"]: c for c in report["conditions"]}
    assert d["BASE"]["diesel_digests"] == d["FX_SEVERE"]["diesel_digests"] == d["DEMAND_UP"]["diesel_digests"]
    assert d["BASE"]["scenario_digests"] == d["DEMAND_UP"]["scenario_digests"] != d["FX_SEVERE"]["scenario_digests"]


# --------------------------------------------------------------------------- E45


def test_e45_known_distributions(report):
    f = report["fixtures"]
    assert f["passed"] and len(f["tests"]) == 22 and f["quota_follows_regime"]


def test_e45_a_wrong_sampler_fails(ctx, monkeypatch):
    """The test has power: dropping the diesel link from the exchange rate must be caught."""
    from bdpl.scenarios import fixtures
    real = fixtures.fx_paths
    monkeypatch.setattr(fixtures, "fx_paths", lambda m, s, u, z, k: real(m, s, u, z * 0, k))
    f = fixtures.run(ctx.plan, ctx.history, ctx.book)
    assert not f["passed"] and not next(t for t in f["tests"] if t["test"] == "normal pair: correlation")["passed"]


def test_e45_prices_positive(base):
    p = base[0]
    assert (p.diesel > 0).all() and (p.fx >= 1).all() and (p.logistics > 0).all()


# --------------------------------------------------------------------------- E46


def test_e46_freeze_reaches_supply_under_every_arm(report):
    rows = [r for r in report["stress_full"] if r["name"] == "JOINT_CRISIS"]
    assert len(rows) == 8 and all(r["metrics"]["usd_blocked_days"] > 0 and r["metrics"]["stockout_days"] > 0 for r in rows)


def test_e46_extremes_are_kept_and_reported(report):
    for c in report["conditions"]:
        assert c["paths"] == 400
        assert c["levels"]["48"]["diesel_end"]["max"] >= c["levels"]["48"]["diesel_end"]["p99"]
        assert 0 < c["levels"]["48"]["share_above_history_max"] <= 1


def test_e46_simulator_equals_accepted_engines(report):
    assert len(report["exact"]) == 8 * 3
    for r in report["exact"]:
        x = r["exact"]
        assert (x["price_gap"], x["litres_gap"], x["stock_gap"], x["passes"], x["failed_checks"]) == (0, 0, 0, 1, []), r["name"]
        assert x["money_gap_bob"] < 1


def test_e46_disagreement_would_be_seen(ctx):
    """The comparison has power: a simulator that is one centavo off is reported."""
    arm = ctx.plan.arms[1]
    c = ctx.plan.condition("BASE")
    w = exact.world(ctx.plan, 13)
    p = experiment.path_of(ctx, c, 5, 13)
    _, tr = simulate(p, exact.frame(w), arm, [12], trace=True)
    tr["price"][0, 200] += 0.01
    got = exact.compare(w, exact.tape(w, p, 0, [arm], "XX", "x"), arm, p.quota[0], tr, 0)
    assert got["price_gap"] == pytest.approx(0.01)


def test_e46_independent_fixed_cap_fund(ctx, base):
    p, fr, runs = base
    arm = next(a for a in ctx.plan.arms if a.arm_id == "CAP_060")
    out, tr = runs["CAP_060"]
    m = out[36]
    served = np.flatnonzero(m["stockout_days"] == 0)
    assert len(served) > 20
    from datetime import timedelta
    start = ctx.plan.start.start
    cut = [start + timedelta(days=d) for d in sorted(fr.decide)]
    hit = 0
    for i in served:
        prices, worst, days = oracle.fixed_cap_fund(p.diesel[i], p.fx[i], p.logistics[i], local=0.8, litres=7_000_000, seed=1.5e9,
                                                    lag=arm.fund.settlement_lag_days, cap=0.6, start=start, cutoffs=cut)
        firsts = [int(np.flatnonzero(fr.month == k)[0]) for k in range(37)]
        assert tr["price"][i, firsts] == pytest.approx(prices, abs=1e-9)
        assert m["max_arrears"][i] == pytest.approx(worst, abs=1.0) and (m["max_arrears"][i] > 0) == (days > 0)
        hit += days > 0
    assert hit  # the sample includes funds that ran out


# --------------------------------------------------------------------------- E47


@pytest.mark.parametrize("k, n", [(0, 40), (1, 40), (13, 40), (39, 40), (40, 40), (7, 333)])
def test_e47_interval_has_exact_tails(k, n):
    lo, hi = metrics.binomial_interval(k, n)
    if k:
        assert oracle.binomial_tail_at_least(k, n, lo) == pytest.approx(0.025, abs=1e-9)
    if k < n:
        assert oracle.binomial_tail_at_most(k, n, hi) == pytest.approx(0.025, abs=1e-9)


@pytest.mark.parametrize("alpha", [0.5, 0.9, 0.95, 0.99])
def test_e47_tail_matches_the_minimization_formula(alpha, base):
    x = base[2]["CAP_060"][0][36]["max_arrears"]
    v, c = metrics.tail(np.sort(x), alpha)
    assert v == oracle.var(x.tolist(), alpha) and c == pytest.approx(oracle.cvar(x, alpha), rel=1e-9)


def test_e47_denominator_is_paths(report):
    for c in report["conditions"]:
        for h in c["horizons"].values():
            for a in h["arms"].values():
                for s in a["failures"].values():
                    assert s["paths"] == 400 and s["share"] == pytest.approx(s["failed"] / 400) and s["low"] <= s["share"] <= s["high"]


def test_e47_longer_horizon_never_fails_less(report):
    for c in report["conditions"]:
        for a, x in c["horizons"]["36"]["arms"].items():
            y = c["horizons"]["48"]["arms"][a]
            for k in ("fund_arrears", "stockout", "usd_blocked", "infeasible_decision"):
                assert y["failures"][k]["failed"] >= x["failures"][k]["failed"]


def test_e47_rounding_on_an_empty_fund_is_not_a_missed_payment(ctx, base):
    """The launch arm starts empty and the first price rounds down 0.2 centavos: owed at once, but not material."""
    m = base[2]["LAUNCH_EMPTY"][0][36]
    assert (m["max_arrears"] > 0).all() and 0 < (m["arrears_days"] > 0).mean() < 1
    big = m["max_arrears"] > ctx.plan.monte_carlo.material_arrears_bob
    assert np.array_equal(big, m["arrears_days"] > 0)


# --------------------------------------------------------------------------- E48


def test_e48_rehearsal(report):
    h = report["holdout"]
    assert h["passed"] and {r["result"] for r in h["attempts"]} == {"REFUSED", "ALLOWED", "VALID", "INVALIDATED"}
    assert report["seeds"]["challenge"]["status"] == "NOT_SET"


def test_e48_challenge_plan_needs_the_reviewer(small, tmp_path):
    d = json.loads(small.read_text())
    d["namespace"] = "CHALLENGE"
    p = tmp_path / "c.json"
    p.write_text(json.dumps(d))
    with pytest.raises(RiskRunError, match="reviewer's secret"):
        run_plan(p)
    assert main(["risk", "run", str(p)]) == 2


# --------------------------------------------------------------------------- E49 and CHV-05


def test_e49_report_is_conditional_and_shows_the_spread(report):
    text = risk_markdown(report)
    assert "not a probability for Bolivia" in text and "How much the answer depends on the model" in text and "No arm is ranked" in text


def test_e49_committed_plan_varies_every_required_factor():
    c = {x.condition_id: x for x in load_plan(DEFAULT_PLAN).conditions}
    assert {x.diesel.block_months for x in c.values()} >= {3, 6, 12}
    assert len({x.diesel.kind for x in c.values()}) == 4 and len({x.fx.kind for x in c.values()}) == 3
    assert {x.annual_demand_growth for x in c.values()} == {-0.03, 0.0, 0.03}
    assert len({x.fx.transition for x in c.values()}) == 3


def test_chv05_long_horizon_and_recovery(report):
    plan = load_plan(DEFAULT_PLAN)
    assert plan.monte_carlo.horizons_months == (36, 120) and sum(t.months == 121 for t in plan.stress) == 2
    r = report["conditions"][0]["horizons"]["48"]["arms"]["ADAPTIVE"]["recovery"]
    assert 0 <= r["cleared_by_end"] <= r["paths_with_arrears"]


# --------------------------------------------------------------------------- custody and evidence


def test_record_is_never_overwritten(report, tmp_path):
    d = write_run(report, tmp_path)
    for line in (d / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ")
        assert hashlib.sha256((d / name).read_bytes()).hexdigest() == digest
    with pytest.raises(RiskRunError, match="already recorded"):
        write_run(report, tmp_path)


def test_path_command(small, capsys):
    assert main(["risk", "path", "BASE", "3", "--arm", "ADAPTIVE", "--plan", str(small)]) == 0
    assert len(json.loads(capsys.readouterr().out)["monthly"]) == 121
    assert main(["risk", "path", "BASE", "400", "--arm", "ADAPTIVE", "--plan", str(small)]) == 2


def test_inputs_are_deterministic():
    before = DEFAULT_PLAN.read_bytes()
    subprocess.run([sys.executable, "experiments/s08/make_inputs.py"], check=True)
    assert DEFAULT_PLAN.read_bytes() == before


def _same(a, b, at="report"):
    if isinstance(a, dict):
        assert a.keys() == b.keys(), at
        for k in a:
            _same(a[k], b[k], f"{at}.{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), at
        for i, (x, y) in enumerate(zip(a, b)):
            _same(x, y, f"{at}[{i}]")
    elif isinstance(a, float) and isinstance(b, (int, float)):
        assert a == pytest.approx(b, rel=1e-7, abs=1e-3 if "bob" in at or "metrics" in at else 1e-9), at
    else:
        assert a == b, at


def test_committed_evidence_matches():
    run_id = identity(DEFAULT_PLAN)[0]
    kept = EVIDENCE / run_id
    assert kept.is_dir(), f"no committed evidence for run {run_id}"
    rep = json.loads((kept / "report.json").read_text())
    assert rep["status"] == "PASS" and rep["run_id"] == run_id
    rows = list(csv.DictReader((kept / "conditions.csv").open()))
    assert len(rows) == 15 * 8 * 2
    fresh = os.environ.get("BDPL_S08_RUN")
    if fresh:
        new = json.loads((Path(fresh) / run_id / "report.json").read_text())
        _same({k: v for k, v in rep.items() if k != "generated_at"}, {k: v for k, v in new.items() if k != "generated_at"})
