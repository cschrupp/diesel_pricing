"""S11 follow-up: planning ahead, a recession, the borders, and the form for unseen crises."""

from __future__ import annotations

import csv
import json
import os
import runpy
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

from bdpl.planning import experiment as e
from bdpl.planning.contracts import Border, Case, Contraction
from bdpl.planning.kernel import Around
from bdpl.planning.runner import DEFAULT_PLAN, bench, code_digests, equals_s11, load_plan
from bdpl.planning.unseen import COLUMNS, FormError, apply, read_form, run_unseen
from bdpl.scenarios.contracts import Namespace

FORM = Path("experiments/planning/crisis_form")
EVIDENCE = Path("docs/studies/planning/evidence")


@lru_cache(1)
def small() -> e.Bench:
    p = load_plan(DEFAULT_PLAN)
    keep = {"PASS", "CAP_060", "CAP_100_SAFE", "AVERAGE_12M_SAFE"}
    p = p.model_copy(update={"namespace": Namespace.TUNING, "paths": 60, "policies": tuple(x for x in p.policies if x.policy_id in keep), "contributions_bob": (1.5e9, 3e9)})
    p = type(p).model_validate_json(p.model_dump_json())
    b, _ = bench(p)
    e._start(b)
    e._paths.cache_clear()
    return b


def ordinary(b: e.Bench):
    p, drain, _ = e._paths("BASE", "ORDINARY", False)
    return p, drain


def test_equals_s11_when_nothing_surrounds_the_fund():
    assert max(equals_s11(small(), 60).values()) == 0


def test_litres_and_debt_add_up_with_lost_and_late_cargoes():
    b = small()
    p, drain = ordinary(b)
    a = Around.usual(p.diesel.shape)
    a.lost[:, 4:7], a.delay_days[:, 5:9], a.need[:, 3:] = 0.4, 25, 0.9
    r, m, tr = e.run(b, p, drain, a, "CAP_100_SAFE", 3e9, trace=True)
    s, terms = b.plan.setting, b.lab.frame.supply
    opening = (s.need_l_per_day - s.home_l_per_day) * (s.stock_days + terms.lead_time_days)
    left = opening + np.cumsum(tr["order"], axis=1) - np.cumsum(tr["sold"], axis=1) - tr["stock"] - tr["sea"]
    assert np.abs(left).max() < 0.01
    assert tr["stock"].min() >= 0 and (tr["debt"] - s.credit_limit_usd).max() < 0.01
    paid = 3e9 + np.cumsum(tr["collected"] - tr["paid_out"], axis=1)
    assert np.abs(paid - tr["cash"]).max() < 0.01


def test_a_late_cargo_arrives_late_and_a_lost_one_never():
    b = small()
    p, drain = ordinary(b)
    first, lead = b.lab.frame.month.tolist().index(2), b.lab.frame.supply.lead_time_days
    base = e.run(b, p, drain, Around.usual(p.diesel.shape), "PASS", 3e9, trace=True)[2]
    late, lost = Around.usual(p.diesel.shape), Around.usual(p.diesel.shape)
    late.delay_days[:, 2], lost.lost[:, 2] = 20, 1.0
    held = lambda tr: tr["stock"] + tr["sea"]
    x, y = (e.run(b, p, drain, k, "PASS", 3e9, trace=True)[2] for k in (late, lost))
    assert np.array_equal(x["stock"][:, :first + lead], base["stock"][:, :first + lead])  # nothing can change before the first cargo is due
    day = first + lead + 10
    assert (x["stock"][:, day] < base["stock"][:, day]).all() and (x["sea"][:, day] > base["sea"][:, day]).all()
    assert (y["order"][:, b.lab.frame.month[:y["order"].shape[1]] == 2] == 0).all() and (held(y)[:, day] < held(base)[:, day]).all()


def test_contraction_by_hand():
    c = Case(case_id="REC", title="-", contraction=Contraction(drop=0.2, months=3, recovery_months=1))
    assert np.allclose(e.contraction(c, np.array([2]), 8), [[1, 1, 0.8, 0.8, 0.8, 0.9, 1, 1]])


def test_border_by_hand_and_against_the_reported_past():
    one = np.array([[1.56]])
    leak = lambda border, bob: float(Around(one, one, one, one, border).leak(np.array([bob]), np.array([11.75]), 0)[0])
    steep = Border(neighbour_usd_per_l=1.56, follows=1, threshold=0.1, slope=1.5, most=0.3)
    neighbours = 1.56 * 11.75
    assert leak(steep, neighbours * 0.91) == 0 and leak(steep, neighbours * 1.2) == 0
    assert leak(steep, neighbours * 0.80) == pytest.approx(0.15)
    assert leak(steep, neighbours * 0.5) == 0.3
    gradual = next(c.border for c in small().plan.cases if c.case_id == "BORDER_GRADUAL")
    assert leak(gradual, 3.72) == pytest.approx(0.30, abs=0.02)  # the old subsidized price; the regulator spoke of about 30%


def test_diesel_leaves_only_when_the_price_lags():
    b = small()
    p, drain = ordinary(b)
    case = next(c for c in b.plan.cases if c.case_id == "BORDER_10")
    around = e.surroundings(case, p, np.zeros(len(p), dtype=int))
    capped, open_ = (e.run(b, p, drain, around, k, 3e9)[0]["leaked_l"].mean() for k in ("CAP_060", "PASS"))
    assert capped > 2 * open_ >= 0


def test_planning_error_by_hand():
    months = 37
    price = np.tile(10 * 1.02 ** np.arange(months), (2, 1))
    m = {"price": price, "average": price, "cost": price, "position": np.full(price.shape, 3e9)}
    y = e.outcomes(m, np.ones(price.shape), 3)
    assert np.allclose(y["on_the_day"], 1.02 ** 3) and np.allclose(y["average"], (1.02 + 1.02 ** 2 + 1.02 ** 3) / 3)
    got = e.errors(y["on_the_day"] - 1)
    assert got["p10"] == pytest.approx(0.061208) and got["range_80"] == pytest.approx(0) and got["over_10"] == 0
    assert np.allclose(e.outcomes(m, 1.02 ** np.arange(months)[None, :].repeat(2, 0), 6)["in_dollars"], 1)


def test_forecast_reads_only_what_is_known_that_day():
    m = {k: np.random.default_rng(1).uniform(1, 2, (3, 37)) for k in ("price", "cost", "position", "average")}
    x = e.signals(m, 1.0).reshape(3, e.LAST_ORIGIN + 1, 5)
    later = {k: v.copy() for k, v in m.items()}
    for v in later.values():
        v[:, 11:] *= 3
    assert np.array_equal(x[:, :11], e.signals(later, 1.0).reshape(3, e.LAST_ORIGIN + 1, 5)[:, :11])


def test_the_fit_never_sees_the_paths_it_is_judged_on():
    b, _ = bench(load_plan(DEFAULT_PLAN))
    assert b.tuning.plan.namespace.value == "TUNING" and b.lab.plan.namespace.value == "DESIGN"
    assert b.lab.plan.seeds.root != 20261223  # new paths: those of S11 had been seen


def test_no_order_of_criteria_is_hidden_and_a_failing_rule_is_never_left():
    b = small()
    rows = e.run_all(b, 1)
    for x in rows["choice"]:
        assert set(x["left"]) == set(b.plan.orders)
        for left in x["left"].values():
            assert set(left) <= set(x["pass_every_case"])
        assert not set(x["fails"]) & set(x["pass_every_case"])


# ------------------------------------------------------------------ the form


def write(path: Path, *rows: dict[str, str]) -> Path:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLUMNS, restval="")
        w.writeheader()
        w.writerows(rows)
    return path


def test_blank_form_matches_the_reader(tmp_path):
    with (FORM / "crises.csv").open(newline="", encoding="utf-8-sig") as f:
        assert tuple(next(csv.reader(f))) == COLUMNS
    with pytest.raises(FormError, match="empty"):
        read_form(FORM / "crises.csv")


def test_form_reports_every_problem(tmp_path):
    with pytest.raises(FormError) as exc:
        read_form(write(tmp_path / "f.csv", {"Crisis name": "X", "Starts in month": "2", "Lasts (months)": "many", "Diesel price %": "10"},
                        {"Crisis name": "", "Starts in month": "2", "Lasts (months)": "3", "Diesel price %": "999", "World prices afterwards": "maybe"},
                        {"Crisis name": "Z", "Starts in month": "2", "Lasts (months)": "3"}))
    for words in ("line 2, Lasts", "line 3: the crisis has no name", "line 3, Diesel", "line 3, World", "line 4: nothing changes"):
        assert words in str(exc.value)


def test_form_becomes_the_right_months(tmp_path):
    b = small()
    p, _ = ordinary(b)
    f = write(tmp_path / "f.csv", {"Crisis name": "TEST", "Starts in month": "2", "Lasts (months)": "2", "Diesel price %": "10%", "Dollar rate %": "20", "Dollars leaving (USD million a month)": "50",
                                   "World prices afterwards": "Half stays", "Dollar rate afterwards": "All stays"},
              {"Crisis name": "TEST", "Starts in month": "3", "Lasts (months)": "1", "Fuel need %": "-10", "Cargoes lost %": "25", "Cargo delay (days)": "12"})
    q, outflow, around = apply(b, read_form(f)["TEST"], p)
    assert np.allclose((q.diesel / p.diesel)[:, :6], [1, 1, 1.1, 1.1, 1.05, 1.05], atol=1e-5)
    assert np.allclose((q.fx / p.fx)[:, :6], [1, 1, 1.2, 1.2, 1.2, 1.2], atol=1e-4)
    assert outflow[0, :6].tolist() == [0, 0, 50, 50, 0, 0]
    assert np.allclose(around.need[0, :6], [1, 1, 1, 0.9, 1, 1]) and np.allclose(around.lost[0, :6], [0, 0, 0, 0.25, 0, 0])
    assert around.delay_days[0, :6].tolist() == [0, 0, 0, 12, 0, 0]
    got = run_unseen(b, f)
    assert got["crises"] == 1 and got["events"] == 2 and len(got["rows"]) == len(b.plan.policies) * len(b.plan.contributions_bob)


# ------------------------------------------------------------------ plan and evidence


def test_plan_file_is_what_the_script_writes(monkeypatch):
    seen = {}
    monkeypatch.setattr(Path, "write_text", lambda self, text, *a, **k: seen.update({self.name: text}))
    runpy.run_path("experiments/planning/make_inputs.py")
    monkeypatch.undo()
    assert seen["planning.json"] == DEFAULT_PLAN.read_text()


def evidence() -> list[Path]:
    return sorted(EVIDENCE.glob("*/report.json"))


@pytest.mark.skipif(not evidence(), reason="no evidence committed yet")
def test_evidence_matches_the_code():
    rep = json.loads(evidence()[-1].read_text())
    assert rep["status"] == "PASS" and rep["code"] == code_digests() and rep["plan"] == load_plan(DEFAULT_PLAN).model_dump(mode="json")


@pytest.mark.skipif("BDPL_PLANNING_RUN" not in os.environ, reason="set BDPL_PLANNING_RUN to a fresh run")
def test_fresh_run_equals_the_evidence():
    old = json.loads(evidence()[-1].read_text())
    new = json.loads(next(Path(os.environ["BDPL_PLANNING_RUN"]).glob("*/report.json")).read_text())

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
