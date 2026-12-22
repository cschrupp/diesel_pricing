"""S07 qualification on the committed plan: E38–E43 and CHV-04 against the independent oracle."""

import inspect
import json
import subprocess
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import numpy as np
import pytest
import s07_oracle as oracle

from bdpl.__main__ import main
from bdpl.forecasts import ablation, anchors, backtest, bands
from bdpl.forecasts.contracts import AnchorArm, AnchorSpec, ModelId, ModelTerm
from bdpl.forecasts.runner import DEFAULT_PLAN, ForecastRunError, load_plan, load_tape, observations, run_plan, stored
from bdpl.forecasts.vintage import released
from bdpl.policies.stabilize.engine import run_arm

D = Decimal
ROOT = DEFAULT_PLAN.parent
EVIDENCE = Path("docs/slices/S07/evidence")
CUT = 150  # last month left untouched by the perturbations


@pytest.fixture(scope="module")
def plan():
    return load_plan(DEFAULT_PLAN)


@pytest.fixture(scope="module")
def data(plan):
    obs, series, _ = observations(plan)
    return sorted(obs, key=lambda o: o.period), series


@pytest.fixture(scope="module")
def report():
    return run_plan(DEFAULT_PLAN)


@pytest.fixture(scope="module")
def perturbed(plan, data):
    """Every month after CUT tripled, and a different value for an early month released only after CUT's cutoff."""
    obs, _ = data
    late = released(obs[CUT].period, plan.forecast.release) + timedelta(hours=1)
    changed = [o if i <= CUT else o.model_copy(update={"value": o.value * 3}) for i, o in enumerate(obs)]
    revision = obs[100].model_copy(update={"value": obs[100].value * 2, "available_at": late, "vintage": "REVISED"})
    return [*changed, revision]


# --------------------------------------------------------------------------- E38: known set and origins


def test_e38_known_origins_and_legacy_scores(report):
    b = report["backtest"]
    assert (b["months"], b["scores"]["NO_CHANGE"]["1"]["n"], b["origins"]) == (243, 183, 183)
    known = {"NO_CHANGE": (0.040392, 0.060305), "LOG_AR1": (0.040168, 0.060408), "MEAN_12": (0.091443, 0.131140)}
    for m, (mae, rmse) in known.items():
        assert round(b["scores"][m]["1"]["mae"], 6) == mae and round(b["scores"][m]["1"]["rmse"], 6) == rmse
    assert b["out_of_sample_claim"] is False and b["vintage_mode"] == "RETROSPECTIVE"


def test_run_checks_pass(report):
    assert report["status"] == "PASS" and all(c["passed"] for c in report["checks"]) and len(report["checks"]) == 8


# --------------------------------------------------------------------------- E40: independent models and scores


@pytest.mark.parametrize("name", ["NO_CHANGE", "MEAN_12", "SEASONAL_NAIVE", "LOG_AR1", "DIFF_AR1", "EW_VOL"])
def test_e40_every_forecast_matches_the_oracle(report, name):
    months, y = oracle.series()
    at = {m.isoformat(): i for i, m in enumerate(months)}
    rows = [r for r in report["backtest"]["rows"] if r["model"] == name]
    errors = {}
    for r in rows:
        i, h = at[r["origin"]], r["horizon"]
        centre, e = oracle.model(y[: i + 1], h, name)
        real = y[i + h]
        want = [centre, *np.quantile(e, [0.05, 0.1, 0.5, 0.9, 0.95]), real, oracle.crps(e, real), len(e), np.mean(e <= real)]
        got = [r[k] for k in ("centre", "q05", "q10", "q50", "q90", "q95", "actual", "crps", "members", "pit")]
        assert got == pytest.approx(want, abs=2e-9), (r["origin"], h)
        errors.setdefault(h, []).append((centre - real, want[7], want[2] <= real <= want[4]))
    for h, v in errors.items():
        s, a = report["backtest"]["scores"][name][str(h)], np.array(v, dtype=float)
        assert [s["mae"], s["rmse"], s["crps"], s["coverage_80"]] == pytest.approx(
            [np.abs(a[:, 0]).mean(), np.sqrt((a[:, 0] ** 2).mean()), a[:, 1].mean(), a[:, 2].mean()], abs=2e-9)


# --------------------------------------------------------------------------- E39: leakage


def test_e39_future_and_revisions_leave_earlier_forecasts_unchanged(plan, data, perturbed):
    obs, series = data
    base, _ = backtest.rolling(obs, series, plan.forecast)
    moved, _ = backtest.rolling(perturbed, series, plan.forecast)
    last = obs[CUT].period
    early = [f for f in base if f.origin <= last]
    assert len(early) > 3000 and early == [f for f in moved if f.origin <= last]
    later = [(a, b) for a, b in zip(base, moved, strict=True) if a.origin > last]
    assert later and all(a.centre != b.centre or a.ensemble != b.ensemble for a, b in later)


def test_e39_outcome_is_not_part_of_an_issued_forecast():
    assert "actual" not in inspect.signature(backtest.Issued).parameters
    assert list(inspect.signature(backtest.issue).parameters) == ["hist", "spec", "cutoff", "horizons"]


def test_e39_chv04_bands_and_anchor_terms_ignore_the_future(plan, data, perturbed):
    obs, series = data
    last = obs[CUT].period.isoformat()
    f = lambda o: bands.report(o, series, plan.forecast, plan.bands, plan.late_origins)["rows"]
    pick = lambda rows: [(r["band_id"], r["origin"], r["lower"], r["upper"]) for r in rows if r["origin"] <= last]
    assert pick(f(obs)) == pick(f(perturbed)) and len(pick(f(obs))) == 6 * (CUT - 58)
    g = lambda o: [{k: v for k, v in r.items() if not k.startswith("next_")} for r in anchors.decomposition(
        o, series, plan.forecast, months=(6, 12, 24), model=plan.anchor_model, targets=(12,))["rows"] if r["origin"] <= last]
    assert g(obs) == g(perturbed)


def test_e39_decisions_ignore_the_future(plan, data, perturbed):
    obs, series = data
    tape = load_tape(ROOT / "tapes/observed_3.json")  # June 2017 to May 2020; CUT is December 2018
    small = plan.ablation.model_copy(update={"chassis": plan.ablation.chassis[1:]})
    arm = next(a for a in plan.ablation.arms if a.arm_id == "MODEL_24")
    one = lambda o: ablation.run_one(tape, small, arm, plan.forecast.release, o, series, None, 0.97)[0]["prices"]
    a, b = one(obs), one(perturbed)
    # The price for month m rests on m − 2, but the levy also sees the fund, which has met actual costs up to the cutoff.
    cut = obs[CUT].period.isoformat()
    assert [p for p in a if p[0] <= "2019-01-01"] == [p for p in b if p[0] <= "2019-01-01"] and cut == "2018-12-01"
    assert a != b


# --------------------------------------------------------------------------- E41: curve claims


def test_e41_adapter_cases(report, plan):
    f = report["forward"]
    status = {c["check_id"]: c["status"] for c in f["checks"]}
    assert status.pop("SYNTHETIC_COMPLETE") == "SYNTHETIC" and set(status.values()) == {"UNAVAILABLE"} and len(status) == 5
    assert f["measured_curve"] == "NOT_HELD" and not f["measured_claim_enabled"]
    blocked = {(b["tape_id"], a["arm_id"]) for b in report["ablation"]["books"] for a in b["arms"] if a["status"] == "BLOCKED"}
    assert blocked == {(f"OBSERVED_{y}_06", "FORWARD_MIX") for y in (2011, 2014, 2017, 2020, 2023)}
    assert next(b for b in report["bands"]["bands"] if b["band_id"] == "FORWARD_ANCHORED")["status"] == "BLOCKED"


def test_e41_plan_cannot_claim_a_measured_curve(tmp_path):
    import shutil

    shutil.copytree(ROOT, tmp_path / "s07")
    c = tmp_path / "s07/curves/synthetic_returns_to_base.json"
    c.write_text(c.read_text().replace('"SYNTHETIC"', '"OBSERVATION"', 1))
    with pytest.raises(ForecastRunError, match="none is archived"):
        run_plan(tmp_path / "s07/forecast.json")


# --------------------------------------------------------------------------- E42: verdicts follow the rule


def test_e42_retention_follows_from_the_scores(report, plan):
    b = report["backtest"]
    rows = {}
    for r in b["rows"]:
        rows.setdefault((r["model"], r["horizon"]), []).append(r)
    for v in b["retention"]:
        for h, change in v["crps_change"].items():
            mine, base = (np.array([r["crps"] for r in rows[(m, int(h))]]) for m in (v["model"], "NO_CHANGE"))
            assert change == pytest.approx(mine.mean() / base.mean() - 1, abs=1e-8)
        assert v["decides"] == (v["model"] in ("DIFF_AR1", "EW_VOL"))
        assert v["verdict"] == ({True: "RETAINED", False: "NOT_RETAINED"} if v["decides"] else
                                {True: "WOULD_PASS", False: "WOULD_NOT_PASS"})[all(v["checks"].values())]
    # A baseline is never promoted by a comparison that was added after the results were seen.
    assert b["champion"] == "NO_CHANGE"


# --------------------------------------------------------------------------- E43: paired ablation


def test_e43_no_anchor_is_exactly_the_s06_controller(plan, data):
    obs, series = data
    ab, tape = plan.ablation, load_tape(ROOT / "tapes/observed_5.json").model_copy(update={"end": date(2024, 5, 31)})
    mkt = ablation.market(tape, ab, plan.forecast.release, obs, series)
    for c in ab.chassis:
        frame, env, plain = ablation.run_pair(tape, ab, mkt, c, ab.arms[0], [])
        assert plain == run_arm(frame, env, frame.arms[0])
        # An anchor equal to the known price changes nothing either.
        arm = AnchorArm(arm_id="SAME", title="t", anchor=AnchorSpec(
            blend=D(1), w_model=D(1), model=ModelTerm(model=ModelId.NO_CHANGE, horizon=1)))
        same = ablation.run_pair(tape, ab, mkt, c, arm, ablation.steps_for(arm, mkt, ab, None, 0.97))[2]
        assert [d.price_after for d in same.decisions] == [d.price_after for d in plain.decisions] and same.rows == plain.rows


def test_e43_cap_prices_and_fund_need_match_the_oracle(report):
    plan = oracle.load(DEFAULT_PLAN)["ablation"]
    n = 0
    for rel in plan["tapes"]:
        tape = oracle.load(ROOT / rel)
        curve = oracle.load(ROOT / tape["curve"]) if tape.get("curve") else None
        book = next(b for b in report["ablation"]["books"] if b["tape_id"] == tape["tape_id"])
        for arm in plan["arms"]:
            got = next(a for a in book["arms"] if (a["chassis_id"], a["arm_id"]) == ("CAP_060", arm["arm_id"]))
            if got["status"] == "BLOCKED":
                continue
            prices, need = oracle.replay_cap(tape, arm, plan, curve)
            assert [D(p) for _, p, _ in got["prices"]] == prices, (tape["tape_id"], arm["arm_id"])
            assert D(got["metrics"]["prefunding_needed_bob"]) == need.quantize(D("0.01")), (tape["tape_id"], arm["arm_id"])
            n += 1
    assert n == 37


def test_e43_verdicts_follow_from_the_metrics(report):
    ab = report["ablation"]
    m = {(b["tape_id"], a["chassis_id"], a["arm_id"]): a.get("metrics") for b in ab["books"] for a in b["arms"]}
    seen = [b["tape_id"] for b in ab["books"] if b["reference"] == "OBSERVED_PROXY"]
    for v in ab["verdicts"]:
        pair = lambda t: (m[(t, v["chassis_id"], v["arm_id"])], m[(t, v["chassis_id"], "NO_ANCHOR")])
        cheap = lambda t: D(pair(t)[0]["prefunding_needed_bob"]) <= D("1.1") * D(pair(t)[1]["prefunding_needed_bob"])
        if v["arm_id"] == "FORWARD_MIX":
            assert v["verdict"] == "BLOCKED"
            continue
        steady = sum(D(a["mean_abs_change"]) < D(b["mean_abs_change"]) for a, b in map(pair, seen))
        ok = steady >= 4 and sum(map(cheap, seen)) >= 4 and cheap("SYNTHETIC_PERSISTENT")
        assert v["verdict"] == ("RETAINED" if ok else "REJECTED")


# --------------------------------------------------------------------------- custody and CLI


def test_committed_evidence_matches(report):
    committed = json.loads((EVIDENCE / report["run_id"] / "report.json").read_text())
    committed.pop("generated_at")

    def same(a, b, where=""):
        if isinstance(a, dict):
            assert a.keys() == b.keys(), where
            for k in a:
                same(a[k], b[k], f"{where}/{k}")
        elif isinstance(a, list):
            assert len(a) == len(b), where
            for i, (x, y) in enumerate(zip(a, b)):
                same(x, y, f"{where}/{i}")
        elif isinstance(a, float) and isinstance(b, float):
            assert a == pytest.approx(b, abs=1e-8), where
        else:
            assert a == b, where

    same(committed, json.loads(json.dumps(stored(report))))


def test_inputs_are_generated(tmp_path):
    before = {p: p.read_bytes() for p in ROOT.rglob("*.json")}
    subprocess.run([sys.executable, str(ROOT / "make_inputs.py")], check=True)
    assert before == {p: p.read_bytes() for p in ROOT.rglob("*.json")}


def test_cli(capsys, tmp_path):
    assert main(["forecast", "curve"]) == 0 and '"NOT_HELD"' in capsys.readouterr().out
    assert main(["forecast", "scores"]) == 0
    assert json.loads(capsys.readouterr().out)["champion"] == "NO_CHANGE"
    assert main(["forecast", "run", str(tmp_path / "none.json")]) == 2
    assert "input missing" in capsys.readouterr().err
