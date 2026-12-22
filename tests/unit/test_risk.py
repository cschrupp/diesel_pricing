"""S08 unit tests: metrics by hand, samplers, seeds, contracts and simulator guards."""

import json
import math
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import numpy as np
import pytest
from pydantic import ValidationError

from bdpl.policies.stabilize.contracts import CapBand
from bdpl.risk import kernel, metrics
from bdpl.risk.runner import DEFAULT_PLAN, load_plan
from bdpl.scenarios import fixtures, sampler
from bdpl.scenarios.contracts import DieselKind, DieselModel, FxModel, Namespace, RiskPlan, Seeds, StressTape
from bdpl.scenarios.seeds import Channel, HoldoutError, HoldoutRelease, SeedBook, commitment


@pytest.fixture(scope="module")
def plan():
    return load_plan(DEFAULT_PLAN)


@pytest.fixture(scope="module")
def raw():
    return json.loads(Path(DEFAULT_PLAN).read_text())


HIST = sampler.DieselHistory.fit([date(2020, m, 1) for m in range(1, 13)], [1, 1.1, 1.0, 0.9, 1.2, 1.3, 1.1, 1.0, 0.8, 0.9, 1.0, 1.05])


# ---- metrics by hand


def test_tail_by_hand():
    x = np.arange(1.0, 11.0)  # 1..10
    assert metrics.tail(x, 0.8) == (8.0, pytest.approx(9.5))  # worst two: 9 and 10
    v, c = metrics.tail(x, 0.85)  # worst 1.5 paths: all of 10 and half of 9
    assert v == 9.0 and c == pytest.approx((10 + 0.5 * 9) / 1.5)


def test_tail_includes_zeros():
    x = np.array([0.0] * 99 + [100.0])
    assert metrics.tail(x, 0.95) == (0.0, pytest.approx(20.0))  # 1% mass of 100 over a 5% tail


def test_interval_edges_and_rule_of_three():
    lo, hi = metrics.binomial_interval(0, 1000)
    assert lo == 0 and hi == pytest.approx(1 - 0.025 ** (1 / 1000), rel=1e-9)
    assert metrics.binomial_interval(1000, 1000)[1] == 1
    s = metrics.share(np.zeros(1000, bool))
    assert "not zero risk" in s["note"] and "0.003" in s["note"]
    with pytest.raises(ValueError):
        metrics.binomial_interval(5, 4)


def test_paired_difference_by_hand():
    a = np.array([1, 1, 0, 0, 1], bool)
    b = np.array([1, 0, 0, 1, 0], bool)
    p = metrics.paired(a, b)
    assert (p["only_this"], p["only_other"], p["difference"]) == (2, 1, pytest.approx(0.2))
    assert p["standard_error"] == pytest.approx(math.sqrt((0.6 - 0.04) / 5))


def test_bootstrap_interval_contains_estimate_for_known_sample():
    rng = np.random.default_rng(1)
    x = rng.exponential(size=4000)
    draws = np.sort(rng.integers(0, 4000, (300, 4000)), axis=1)
    r = metrics.losses(x, (0.95,), 0.95, draws)
    assert r["cvar_95_low"] < r["cvar_95"] < r["cvar_95_high"]
    assert r["cvar_95"] == pytest.approx(math.log(20) + 1, rel=0.08)  # exact CVaR of Exp(1)


# ---- samplers


def test_blocks_are_consecutive_and_in_range():
    u = np.random.default_rng(0).random((50, 20))
    i = sampler._block_index(u, 6, 30)
    assert i.min() >= 0 and i.max() < 30
    inside = [t for t in range(1, 20) if t % 6]
    assert (np.diff(i, axis=1)[:, [t - 1 for t in inside]] == 1).all()


def test_trend_is_removed_unless_kept():
    u = np.random.default_rng(0).random((4000, 24, 9))
    end = lambda keep: np.log(sampler.diesel_paths(DieselModel(kind=DieselKind.BLOCK, block_months=3, keep_trend=keep), HIST, 1.0, u)[0])[:, -1]
    assert end(True) - end(False) == pytest.approx(np.full(4000, 24 * HIST.mean))


def test_fixed_fx_and_regime_start(plan):
    p = sampler.sample(plan.condition("FX_FIXED"), plan.start, HIST, SeedBook(plan.seeds), Namespace.DESIGN, 0, 10)
    assert (p.fx == 11.75).all() and np.isnan(p.quota).all()
    q = sampler.sample(plan.condition("BASE"), plan.start, HIST, SeedBook(plan.seeds), Namespace.DESIGN, 0, 10)
    assert (q.regime[:, 0] == 0).all() and (q.diesel[:, 0] == plan.start.diesel_usd_per_l).all()


def test_no_quota_counterfactual_changes_only_the_quota(plan):
    draw = lambda c: sampler.sample(plan.condition(c), plan.start, HIST, SeedBook(plan.seeds), Namespace.DESIGN, 0, 200)
    a, b = draw("BASE"), draw("FX_NO_QUOTA")
    assert np.array_equal(a.fx, b.fx) and np.array_equal(a.diesel, b.diesel) and np.isnan(b.quota).all() and not np.isnan(a.quota).all()


def test_invalid_rate_is_an_error_not_a_redraw(plan):
    c = plan.condition("FX_V01")
    c = c.model_copy(update={"fx": c.fx.model_copy(update={"annual_drift": -3.0})})
    with pytest.raises(sampler.ScenarioError, match="exchange rate"):
        sampler.sample(c, plan.start, HIST, SeedBook(plan.seeds), Namespace.DESIGN, 0, 10)


def test_worse_regime_row_still_sums_to_one(plan):
    for row in sampler._tense(plan.condition("TAIL_COUPLED").fx):
        assert sum(row) == pytest.approx(1)


def test_closed_form_tails():
    assert fixtures.t4_cdf(2.1318467863) == pytest.approx(0.95, abs=1e-9)
    assert fixtures.t5_cdf(2.0150483733) == pytest.approx(0.95, abs=1e-9)
    assert fixtures.joint_tail(0.95, 0.0, heavy=False) == pytest.approx(0.0025, rel=1e-6)
    assert fixtures.joint_tail(0.99, 0.6, heavy=True) > 1.5 * fixtures.joint_tail(0.99, 0.6, heavy=False)


# ---- seeds and custody


def test_more_paths_do_not_change_earlier_batches(plan):
    a, b = SeedBook(plan.seeds), SeedBook(plan.seeds)
    b.stream(Namespace.DESIGN, Channel.DIESEL, 7).random(1000)
    assert np.array_equal(a.stream(Namespace.DESIGN, Channel.DIESEL, 3).random(5), b.stream(Namespace.DESIGN, Channel.DIESEL, 3).random(5))


def test_challenge_secret_never_reaches_the_manifest():
    book = SeedBook(Seeds(root=1, challenge_commitment=commitment("top secret")))
    now = datetime(2027, 1, 1, tzinfo=UTC)
    book.open_challenge("top secret", HoldoutRelease(release_id="REL", candidate_digest="c" * 64, frozen_at=now, released_at=now, released_by="x"), "c" * 64)
    assert "top secret" not in json.dumps([book.manifest(), book.log]) and book.manifest()["challenge"]["status"] == "OPENED"
    assert str(book.entropy(Namespace.CHALLENGE)) not in json.dumps(book.manifest())


def test_challenge_without_commitment_is_refused():
    with pytest.raises(HoldoutError, match="locked"):
        SeedBook(Seeds(root=1)).stream(Namespace.CHALLENGE, Channel.FX, 0)


# ---- contracts


@pytest.mark.parametrize("change, message", [
    ({"transition": [[0.9, 0.2]] * 2}, "sum to 1"),
    ({"transition": [[1.0]]}, "square"),
    ({"worsening_multiplier": 20}, "exceed 1"),
])
def test_bad_regime_models_rejected(change, message):
    good = {"kind": "REGIME", "regimes": [{"name": n, "monthly_drift": 0, "monthly_vol": 0.01} for n in ("CALM", "BAD")],
            "transition": [[0.9, 0.1], [0.5, 0.5]]}
    FxModel.model_validate_json(json.dumps(good))
    with pytest.raises(ValidationError, match=message):
        FxModel.model_validate_json(json.dumps(good | change))


def test_stress_tape_cannot_carry_a_probability():
    t = {"tape_id": "XX", "title": "x", "months": 12, "note": "n", "steps": [{"from_month": 2, "diesel": 1.2}]}
    StressTape.model_validate_json(json.dumps(t))
    with pytest.raises(ValidationError):
        StressTape.model_validate_json(json.dumps(t | {"probability": 0.1}))
    with pytest.raises(ValidationError, match="needs a shock"):
        StressTape.model_validate_json(json.dumps(t | {"steps": []}))


@pytest.mark.parametrize("path, value, message", [
    (("monte_carlo", "paths"), 9_999, "multiple of batch"),
    (("monte_carlo", "horizons_months"), [36, 121], "longer than"),
    (("base_condition",), "NOPE", "base_condition"),
    (("paired_with",), "NOPE", "paired_with"),
])
def test_inconsistent_plans_rejected(raw, path, value, message):
    d = json.loads(json.dumps(raw))
    node = d
    for k in path[:-1]:
        node = node[k]
    node[path[-1]] = value
    with pytest.raises(ValidationError, match=message):
        RiskPlan.model_validate_json(json.dumps(d))


# ---- simulator


def test_relative_and_absolute_band_edges_round_inward():
    c = kernel.Caps([CapBand(up_abs=Decimal("0.60"), up_rel=Decimal("0.03"), down_abs=Decimal("0.60"))])
    lo, hi = c.limits(np.array([18.86]), np.array([0]))
    assert (lo[0], hi[0]) == (pytest.approx(18.26), pytest.approx(19.42))  # 3% of 18.86 = 0.5658


def test_unsupported_controller_is_refused(plan):
    a = plan.arms[1]
    with pytest.raises(kernel.KernelError, match="schedule"):
        kernel.supported(a.model_copy(update={"controller": a.controller.model_copy(update={"every_n_months": 2})}))
