"""S08 follow-up: exchange-rate conditions fitted to observed USDT/BOB. The fit, the plan and the committed evidence agree.

CI runs the plan once and sets ``BDPL_S08_FX_RUN`` to its folder for the field-by-field comparison.
"""

import csv
import importlib.util
import json
import math
import os
import statistics as st
from pathlib import Path

import pytest
from test_s08_risk import _same

from bdpl.risk.runner import identity, load_plan

HERE = Path("experiments/s08/fx_history")
PLAN = HERE / "risk.json"
EVIDENCE = Path("docs/slices/S08/fx_history/evidence")
S08 = Path("docs/slices/S08/evidence/607308893d6bc770/conditions.csv")
FIT = json.loads((HERE / "fx_fit.json").read_text())


def _conditions(path):
    return {(r["condition_id"], r["arm_id"]): r for r in csv.DictReader(path.open()) if r["months"] == "36"}


def test_fit_follows_from_the_monthly_averages():
    levels = list(FIT["monthly_mean_bob_per_usdt"].values())
    r = [math.log(b / a) for a, b in zip(levels, levels[1:])]
    assert len(r) == FIT["monthly_log_change"]["count"] == 28
    assert st.stdev(r) == pytest.approx(FIT["monthly_log_change"]["sd"], abs=1e-6)
    names = ["RISE" if x > 0.05 else "FALL" if x < -0.05 else "CALM" for x in r]
    assert names == list(FIT["monthly_state"].values())
    for s, row in FIT["states"].items():
        got = [x for x, n in zip(r, names) if n == s]
        assert (len(got), st.fmean(got), st.stdev(got)) == (row["months"], pytest.approx(row["mean"], abs=1e-6), pytest.approx(row["sd"], abs=1e-6))
    for a, row in FIT["transition_counts"].items():
        assert row == {b: sum(p == a and q == b for p, q in zip(names, names[1:])) for b in row}


def test_plan_is_the_generated_one():
    spec = importlib.util.spec_from_file_location("s08_fx_make_plan", HERE / "make_plan.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert json.loads(PLAN.read_text()) == json.loads(json.dumps(mod.plan()))


def test_observed_regimes_have_no_long_run_trend():
    fx = load_plan(PLAN).condition("OBS_REGIMES").fx
    n, share = len(fx.regimes), [1.0, 0.0, 0.0]
    for _ in range(500):
        share = [sum(share[i] * fx.transition[i][j] for i in range(n)) for j in range(n)]
    assert sum(p * r.monthly_drift for p, r in zip(share, fx.regimes)) == pytest.approx(0, abs=2e-6)


def test_committed_evidence_matches():
    run_id = identity(PLAN)[0]
    kept = EVIDENCE / run_id
    assert kept.is_dir(), f"no committed evidence for run {run_id}"
    rep = json.loads((kept / "report.json").read_text())
    assert rep["status"] == "PASS" and rep["run_id"] == run_id
    new, old = _conditions(kept / "conditions.csv"), _conditions(S08)
    assert len(new) == 7 * 8
    repeated = new.keys() & old.keys()
    assert len(repeated) == 3 * 8
    for k in repeated:  # other draws of the same models: two shares of 10,000 paths differ by under 0.03 (over four standard errors)
        for f in ("fund_arrears_share", "stockout_share", "usd_blocked_share"):
            assert abs(float(new[k][f]) - float(old[k][f])) < 0.03, (k, f)
    fresh = os.environ.get("BDPL_S08_FX_RUN")
    if fresh:
        got = json.loads((Path(fresh) / run_id / "report.json").read_text())
        _same({k: v for k, v in rep.items() if k != "generated_at"}, {k: v for k, v in got.items() if k != "generated_at"})
