"""S07 unit tests: scores against hand values, models, curve adapter, anchors, bands and contracts."""

import json
from datetime import UTC, date, datetime
from decimal import Decimal
from math import log, sqrt
from pathlib import Path

import pytest
from pydantic import ValidationError

from bdpl.data.contracts import EvidenceClass, VintageMode
from bdpl.forecasts.ablation import AnchoredCostDay
from bdpl.forecasts.anchors import anchor_step
from bdpl.forecasts.bands import band, outcome, tail_means, weighted_quantile
from bdpl.forecasts.contracts import (
    AblationTape,
    AnchorSpec,
    BandMethod,
    BandSpec,
    Basis,
    CurveQuote,
    ForecastSpec,
    ForwardCurve,
    ForwardSpec,
    ModelId,
)
from bdpl.forecasts.curves import forward_term
from bdpl.forecasts.models import ar1, diff_ar1, ew_vol, forecast
from bdpl.forecasts.runner import DEFAULT_PLAN, load_curve, load_plan, observations
from bdpl.forecasts.scoring import crps, exceedance, hac_t, pinball, pit, quantile
from bdpl.forecasts.vintage import VintageError, history, next_month, released
from bdpl.policies.stabilize.contracts import Corridor
from bdpl.policies.stabilize.controllers import CostDay

D = Decimal
ROOT = DEFAULT_PLAN.parent
AT, JAN = datetime(2026, 12, 24, 16, tzinfo=UTC), date(2027, 1, 1)


@pytest.fixture(scope="module")
def plan():
    return load_plan(DEFAULT_PLAN)


@pytest.fixture(scope="module")
def curve():
    return load_curve(ROOT / "curves/synthetic_returns_to_base.json")


# --------------------------------------------------------------------------- E40: hand values


def test_crps_by_hand():
    assert crps([3.0], 5.0) == 2.0  # one member: absolute error
    assert crps([0.0, 1.0], 0.0) == pytest.approx(0.25)  # E|X−y| = ½, ½E|X−X'| = ¼
    assert crps([1.0, 2.0, 4.0], 3.0) == pytest.approx(4 / 3 - 0.5 * 12 / 9)


def test_pinball_quantile_pit_and_exceedance_by_hand():
    assert pinball(10, 12, 0.9) == pytest.approx(1.8) and pinball(10, 8, 0.9) == pytest.approx(0.2)
    x = [1.0, 2.0, 3.0, 4.0, 5.0]
    assert [quantile(x, p) for p in (0, 0.1, 0.5, 0.9, 1)] == pytest.approx([1, 1.4, 3, 4.6, 5])
    assert pit(x, 3.0) == 0.6 and exceedance(x, 3.0) == 0.4


def test_hac_t_by_hand():
    d = [1.0, 3.0]  # mean 2, variance 1 → 2 / sqrt(1/2)
    assert hac_t(d, 0) == pytest.approx(2 * sqrt(2))
    assert hac_t(d, 1) == pytest.approx(2 / sqrt((1 - 2 * 0.5 * 0.5) / 2))
    assert hac_t([1.0, 1.0], 0) is None


# --------------------------------------------------------------------------- models


def test_fits_recover_exact_processes():
    x = [1.0]
    for _ in range(40):
        x.append(0.2 + 0.5 * x[-1])
    assert ar1(x) == pytest.approx((0.2, 0.5))
    assert ar1([0.3] * 40) == pytest.approx((0.3, 0.0))  # flat: the level itself
    assert ar1([float(k) for k in range(40)])[1] == 0.999  # bounded
    assert diff_ar1([0.5**k for k in range(20)]) == pytest.approx(0.5)
    assert ew_vol([0.1] * 30, 0.97) == pytest.approx([0.1] * 19)


@pytest.mark.parametrize("model", list(ModelId))
def test_flat_history_gives_flat_forecast(model):
    f = forecast([0.8] * 60, 12, model, 0.97)
    assert f.centre == pytest.approx(0.8) and f.ensemble == pytest.approx([0.8] * len(f.ensemble))


def test_too_short_history_is_refused():
    with pytest.raises(ValueError, match="too few"):
        forecast([1.0] * 20, 12, ModelId.NO_CHANGE, 0.97)


# --------------------------------------------------------------------------- vintages


def test_release_and_history(plan):
    obs, series, _ = observations(plan)
    rule = plan.forecast.release
    assert series.vintage_mode is VintageMode.RETROSPECTIVE
    assert released(date(2026, 12, 1), rule) == datetime(2027, 1, 10, 15, tzinfo=UTC) and next_month(date(2026, 1, 1), -2) == date(
        2025, 11, 1)
    just = history(obs, series, released(date(2020, 3, 1), rule))
    before = history(obs, series, released(date(2020, 3, 1), rule).replace(hour=14))
    assert (just.months[-1], before.months[-1]) == (date(2020, 3, 1), date(2020, 2, 1))
    with pytest.raises(VintageError, match="gaps"):
        history([o for o in obs if o.period != date(2015, 5, 1)], series, AT)
    with pytest.raises(VintageError, match="nothing released"):
        history(obs, series, datetime(2006, 1, 1, tzinfo=UTC))


# --------------------------------------------------------------------------- E41: forward curve


def _term(curve, basis, spec, cutoff=AT, effective=JAN):
    return forward_term(curve, basis, spec, cutoff=cutoff, effective_from=effective)


def test_forward_uses_exact_contracts_and_basis(plan, curve):
    t = _term(curve, plan.ablation.basis, plan.forward)
    assert [m for m, _ in t.contracts] == [date(2028, 1, 1), date(2029, 1, 1)]
    assert t.usd_per_l == pytest.approx((D("3.8354") - D("0.05")) / D("3.785411784")) and t.status == "SYNTHETIC"
    assert not t.measured_claim


def test_forward_never_fills_a_gap(plan, curve):
    gap = load_curve(ROOT / "curves/synthetic_missing_maturity.json")
    for t, why in ((_term(gap, plan.ablation.basis, plan.forward), "not interpolated"),
                   (_term(None, None, plan.forward), "no forward curve"),
                   (_term(curve, None, plan.forward), "no declared basis"),
                   (_term(curve, plan.ablation.basis, plan.forward, cutoff=datetime(2026, 12, 15, 21, tzinfo=UTC)), "no settlement"),
                   (_term(curve, plan.ablation.basis.model_copy(update={"available_at": datetime(2027, 1, 5, tzinfo=UTC)}),
                          plan.forward), "not known at the cutoff")):
        assert (t.status, t.usd_per_l) == ("UNAVAILABLE", None) and why in t.reasons[0]


def _measured(basis_class="OBSERVATION"):
    stamp = datetime(2026, 12, 15, 22, tzinfo=UTC)
    q = tuple(CurveQuote(contract_month=m, settled_on=date(2026, 12, 15), available_at=stamp, usd_per_gal=v)
              for m, v in ((date(2028, 1, 1), D("3.60")), (date(2029, 1, 1), D("3.40"))))
    c = ForwardCurve(curve_id="C1", benchmark_id="NYH", evidence_class=EvidenceClass.OBSERVATION, source_ref="test", quotes=q)
    b = Basis(from_benchmark="NYH", to_benchmark="GULF", usd_per_gal=D("0.10"), available_at=stamp,
              evidence_class=EvidenceClass(basis_class), source_ref="test")
    return c, b, ForwardSpec(target_benchmark="GULF", tenor_months=(12, 24), max_age_days=14)


def test_weakest_input_decides_the_curve_label():
    assert _term(*_measured()).status == "MEASURED"
    assert _term(*_measured("PROXY")).status == "PROXY"
    assert _term(*_measured("ASSUMPTION")).status == "SYNTHETIC"
    assert float(_term(*_measured()).usd_per_l) == pytest.approx(3.6 / 3.785411784)


def test_later_settlement_is_invisible(plan, curve):
    late = CurveQuote(contract_month=date(2028, 1, 1), settled_on=date(2026, 12, 23),
                      available_at=datetime(2026, 12, 25, tzinfo=UTC), usd_per_gal=D(9))
    more = curve.model_copy(update={"quotes": (*curve.quotes, late)})
    assert _term(more, plan.ablation.basis, plan.forward) == _term(curve, plan.ablation.basis, plan.forward)


# --------------------------------------------------------------------------- anchors


def _anchor(spec, y, plan, curve=None):
    return anchor_step(spec, y, lam=0.97, curve=curve, basis=plan.ablation.basis, cutoff=AT, effective_from=JAN)


def test_anchor_arithmetic_and_fallback(plan, curve):
    y = [1.0] * 40 + [1.2] * 5
    h = AnchorSpec(blend=D("0.35"), w_history=D(1), history_months=12)
    s = _anchor(h, y, plan)
    assert (s.status, s.anchor, s.priced) == ("ANCHORED", D(1), D("1.13"))
    mix = AnchorSpec(blend=D("0.5"), w_history=D("0.5"), w_forward=D("0.5"), history_months=12, forward=plan.forward,
                     fallback="HISTORY_ONLY")
    assert _anchor(mix, y, plan, curve).status == "ANCHORED"
    lost = _anchor(mix, y, plan)
    assert (lost.status, lost.anchor, lost.priced) == ("HISTORY_FALLBACK", D(1), D("1.1")) and lost.reasons
    bare = AnchorSpec(blend=D("0.5"), w_forward=D(1), forward=plan.forward)
    assert (_anchor(bare, y, plan).status, _anchor(bare, y, plan).priced) == ("NO_ANCHOR", D("1.2"))
    short = _anchor(h, y[-6:], plan)
    assert short.status == "NO_ANCHOR" and "6 months known" in short.reasons[0]


def test_anchored_day_moves_the_reference_not_the_cost():
    plain = CostDay(JAN, D("1.2"), D(12), D("3.66"))
    day = AnchoredCostDay(JAN, D("1.2"), D(12), D("3.66"), D("1.1"))
    assert day.net == plain.net and day.corridor_transfer(None) == D("1.2")
    same = AnchoredCostDay(JAN, D("1.2"), D(12), D("3.66"), D("1.2"))
    c = Corridor(lower_usd_per_l=D("0.7"), upper_usd_per_l=D("1.0"))
    assert same.corridor_transfer(None) == 0 and same.corridor_transfer(c) == plain.corridor_transfer(c)
    assert day.corridor_transfer(c) == plain.corridor_transfer(c)  # both end at the corridor's edge


# --------------------------------------------------------------------------- CHV-04 bands


def test_band_estimators_by_hand():
    y = [float(k) for k in range(1, 23)]
    assert tail_means(y, 6 / 22) == (3.5, 19.5)  # R40's six of 22 per tail
    assert weighted_quantile([1, 2, 3, 4], [1, 1, 1, 1], 0.5) == 2 and weighted_quantile([1, 2], [1, 9], 0.2) == 2
    b = BandSpec(band_id="Q3", method=BandMethod.QUANTILE, tail=0.1, window_months=12)
    assert band(y, b, 0.97) == pytest.approx((12.1, 20.9))
    v = BandSpec(band_id="VA", method=BandMethod.VOL_ADJUSTED, z=1.0)
    lo, up = band([2.0] * 30, v, 0.97)
    assert (lo, up) == (2.0, 2.0)
    assert log(2.0) == pytest.approx(log(lo))


def test_band_flows_by_hand():
    o = outcome([(1.0, 2.0, 2.5), (1.0, 2.0, 1.5), (1.0, 2.0, 0.2)], 0.5)
    assert o == pytest.approx({"payment": 0.25, "collection": 0.4, "net_cost": -0.15, "peak_outlay": 0.25})


# --------------------------------------------------------------------------- contracts


@pytest.mark.parametrize("kw, why", [
    (dict(blend=D("0.3"), w_history=D("0.5"), history_months=12), "sum to one"),
    (dict(blend=D("0.3"), w_history=D("-1"), w_model=D(2)), "greater than or equal"),
    (dict(blend=D("0.3"), w_forward=D(1)), "forward spec"),
    (dict(blend=D("0.3"), w_model=D(1)), "needs a model"),
    (dict(blend=D("0.3"), w_history=D(1)), "history_months"),
    (dict(blend=D(0), w_history=D(1), history_months=12), "greater than 0"),
])
def test_bad_anchor_rejected(kw, why):
    with pytest.raises(ValidationError, match=why):
        AnchorSpec(**kw)


def test_bad_curve_and_tape_rejected():
    stamp = datetime(2026, 12, 15, 22, tzinfo=UTC)
    with pytest.raises(ValidationError, match="already in delivery"):
        CurveQuote(contract_month=date(2026, 12, 1), settled_on=date(2026, 12, 15), available_at=stamp, usd_per_gal=D(3))
    with pytest.raises(ValidationError, match="before its own day"):
        CurveQuote(contract_month=date(2027, 6, 1), settled_on=date(2026, 12, 20), available_at=stamp, usd_per_gal=D(3))
    with pytest.raises(ValidationError, match="cannot be attached to observed prices"):
        AblationTape(tape_id="T1", title="t", start=date(2015, 1, 1), end=date(2016, 1, 31), curve="x.json")


@pytest.mark.parametrize("change, why", [
    ({"min_train": 36}, "too few past errors"),
    ({"horizons": [2, 1]}, "in order"),
    ({"challengers": ["NO_CHANGE"]}, "listed twice"),
    ({"horizons": [1, 3, 6, 12]}, "evaluated horizons"),
])
def test_bad_forecast_spec_rejected(change, why):
    raw = json.loads(Path(DEFAULT_PLAN).read_text())["forecast"] | change
    with pytest.raises(ValidationError, match=why):
        ForecastSpec.model_validate_json(json.dumps(raw))
