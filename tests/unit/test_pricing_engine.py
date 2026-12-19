"""S02 engine: hand oracles E09–E14, double counting, claim labels, legal gate, shocks, mix and comparison."""

import decimal
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from s02_helpers import IMPORT_COVERS, SYN, breakdown, comp, instrument, sheet, tax, verified_tax

from bdpl.data.contracts import EvidenceClass, Observation, ObservationStatus, Series
from bdpl.pricing.contracts import ActualCostBook, DomesticSupply, LegalStatus, Lot, PricingBasis, RoundingRule
from bdpl.pricing.engine import (
    CONTEXT,
    Claim,
    PricingError,
    RoundingStatus,
    calculate_reference,
    check_double_counting,
    compare,
    shock,
    weighted_actual_cost,
)

D = Decimal
Q4 = D("0.0001")


def gov():
    return breakdown("11.67", "1.96", "1.62", "0.36", "0.80", sid="GOV")


def governor(m):
    return breakdown("11.32", "1.67", "1.83", "0.08", m, sid=f"GVN_{m.replace('.', '')}")


# --- E09 / E10 hand oracles --------------------------------------------------------

def test_e09_government_breakdown():
    r = calculate_reference(gov())
    assert r.net_bob_per_l == D("16.41")
    assert r.gross_unrounded.quantize(D("0.0000000001")) == D("18.8620689655")
    assert r.gross_rounded == D("18.86") and r.rounding_status is RoundingStatus.ASSUMED
    assert r.vat_bob_per_l.quantize(D("0.01")) == D("2.45")
    assert r.claim is Claim.SCENARIO and r.input_claim is Claim.REPORTED
    assert any("IEHD UNAVAILABLE" in x for x in r.reasons)


def test_e10_governor_range_and_r2_reconciliation():
    lo, hi = calculate_reference(governor("0.40")), calculate_reference(governor("0.90"))
    assert (lo.net_bob_per_l, hi.net_bob_per_l) == (D("15.30"), D("15.80"))
    assert (lo.gross_unrounded.quantize(Q4), hi.gross_unrounded.quantize(Q4)) == (D("17.5862"), D("18.1609"))
    mid = calculate_reference(governor("0.65"))
    g = calculate_reference(gov())
    # R2 §2.3: midpoint gross difference 0.9885; removing IVA from 15.55/0.87 removes 2.3236.
    assert (g.gross_unrounded - mid.gross_unrounded).quantize(Q4) == D("0.9885")
    assert mid.vat_bob_per_l.quantize(Q4) == D("2.3236")
    # Benchmark shares quoted in R2 §2.3.
    assert (D("11.67") / g.gross_rounded * 100).quantize(D("0.1")) == D("61.9")
    assert (D("11.67") / g.net_bob_per_l * 100).quantize(D("0.1")) == D("71.1")
    assert (D("11.32") / hi.net_bob_per_l * 100).quantize(D("0.1")) == D("71.6")
    assert (D("11.32") / lo.net_bob_per_l * 100).quantize(D("0.1")) == D("74.0")


def test_vat_holiday_reversal_is_1494_percent():
    zero = calculate_reference(breakdown("11.67", "1.96", "1.62", "0.36", "0.80", tax_rule=tax(vat_rate=D(0))))
    full = calculate_reference(gov())
    assert ((full.gross_unrounded / zero.gross_unrounded - 1) * 100).quantize(D("0.01")) == D("14.94")


# --- E11 mixed FX -------------------------------------------------------------------

def test_e11_mixed_units_and_fx():
    comps = [comp("B1", "BENCHMARK", "11.67"), comp("P1", "PREMIUM", "100", unit="USD/m3"),
             comp("F1", "FREIGHT", "100", unit="USD/m3"), comp("I1", "IMPORT_COSTS", "0.36", includes=IMPORT_COVERS),
             comp("M1", "MARGIN", "0.80")]
    r = calculate_reference(sheet(comps, rate="11.75", basis=PricingBasis.REPORTED_BREAKDOWN))
    assert r.net_bob_per_l == D("15.18")
    assert r.gross_rounded == D("17.45")  # R2 §2.3 "gross ≈ 17.45"
    other = calculate_reference(sheet(comps, rate="13", basis=PricingBasis.REPORTED_BREAKDOWN))
    bob = {ln.component_id: ln.bob_per_l for ln in r.lines if ln.fx_applied is None}
    assert bob == {ln.component_id: ln.bob_per_l for ln in other.lines if ln.fx_applied is None}
    assert {ln.component_id for ln in r.lines if ln.fx_applied == D("11.75")} == {"P1", "F1"}


def test_gallon_benchmark_conversion():
    r = calculate_reference(sheet([comp("B1", "BENCHMARK", "4.208", unit="USD/gal")], rate="11.75"))
    with decimal.localcontext(CONTEXT):
        assert r.lines[0].bob_per_l == D("4.208") / D("3.785411784") * D("11.75")


def test_inverse_mapping_is_disclosed():
    from bdpl.pricing.contracts import CostSheet, FxKind, FxRate
    rate = FxRate.from_quote(D("0.08"), "USD/BOB", map_inverse=True, fx_id="FX", kind=FxKind.REFERENCE,
                             evidence_class=SYN, source_ref="t")
    s = CostSheet(sheet_id="S1", title="t", basis=PricingBasis.IMPORT_PARITY, grade="g", delivery_point="p", fx=rate,
                  components=(comp("B1", "BENCHMARK", "1", unit="USD/L"),), tax_rule=tax())
    r = calculate_reference(s)
    assert r.net_bob_per_l == D("12.5")
    assert any("mapped explicitly from USD/BOB" in x for x in r.reasons)


# --- E12 cost classification ----------------------------------------------------------

def test_e12_aggregate_and_detail_double_count_rejected():
    s = sheet([comp("I1", "IMPORT_COSTS", "0.36", includes=IMPORT_COVERS), comp("S1", "STORAGE", "0.10")])
    assert check_double_counting(s)
    with pytest.raises(PricingError, match="double count: I1 already includes STORAGE"):
        calculate_reference(s)


def test_e12_premium_including_freight_and_fx_spread():
    s = sheet([comp("B1", "BENCHMARK", "1", unit="USD/L"),
               comp("P1", "PREMIUM", "0.2", unit="USD/L", includes=("FREIGHT", "FX_SPREAD")),
               comp("F1", "FREIGHT", "0.1", unit="USD/L"), comp("X1", "FX_SPREAD", "0.05")], rate="10")
    with pytest.raises(PricingError) as exc:
        calculate_reference(s)
    assert len(exc.value.problems) == 2
    ok = sheet([comp("B1", "BENCHMARK", "1", unit="USD/L"),
                comp("P1", "PREMIUM", "0.2", unit="USD/L", includes=("FREIGHT",)),
                comp("F1", "FREIGHT", "0", unit="USD/L", excluded_reason="inside the CFR premium")], rate="10")
    r = calculate_reference(ok)
    assert r.net_bob_per_l == D("12")


def test_e12_executable_fx_spread_not_charged_twice():
    s = sheet([comp("B1", "BENCHMARK", "1", unit="USD/L"), comp("X1", "FX_SPREAD", "0.05")],
              basis=PricingBasis.ACTUAL_LOT, rate="12", fx_kw={"includes_spread": True})
    with pytest.raises(PricingError, match="embeds the spread"):
        calculate_reference(s)


def test_e12_independent_sum():
    r = calculate_reference(gov())
    assert sum(ln.bob_per_l for ln in r.lines) == r.net_bob_per_l == sum(r.by_category().values())
    with decimal.localcontext(CONTEXT):
        assert r.gross_unrounded == r.net_bob_per_l + r.vat_bob_per_l


# --- E13 shocks and mix ------------------------------------------------------------

def _parity():
    return sheet([comp("B1", "BENCHMARK", "1.00", unit="USD/L"), comp("P1", "PREMIUM", "0.15", unit="USD/L"),
                  comp("S1", "STORAGE", "0.36"), comp("M1", "MARGIN", "0.80")], rate="10")


def test_e13_compound_shock_hits_benchmark_56_percent_only():
    base, s = calculate_reference(_parity()), calculate_reference(shock(_parity(), commodity=D("0.30"), fx=D("0.20")))
    b, a = base.by_category(), s.by_category()
    assert a["BENCHMARK"] / b["BENCHMARK"] == D("1.56")
    assert a["PREMIUM"] / b["PREMIUM"] == D("1.2")
    assert a["STORAGE"] == b["STORAGE"] and a["MARGIN"] == b["MARGIN"]
    # Total separately calculated: 1.56×10 + 1.2×1.5 + 0.36 + 0.80 = 18.56, not 1.56 × 12.66.
    assert s.net_bob_per_l == D("18.56") and base.net_bob_per_l == D("12.66")
    assert _parity().components[0].amount == D("1.00")  # original untouched


def test_e13_bob_benchmark_cannot_be_shocked():
    with pytest.raises(PricingError, match="needs a USD benchmark"):
        shock(gov(), commodity=D("0.3"))
    with pytest.raises(PricingError, match="without FX"):
        shock(gov(), fx=D("0.2"))


def _book(losses="0", domestic=True):
    lots = (Lot(lot_id="LA", volume_l=D(600), sheet=sheet([comp("A1", "BENCHMARK", "1", unit="USD/L")],
                                                            basis=PricingBasis.ACTUAL_LOT, rate="12", sid="LA")),
            Lot(lot_id="LB", volume_l=D(300), sheet=sheet([comp("B2", "BENCHMARK", "1", unit="USD/L")],
                                                            basis=PricingBasis.ACTUAL_LOT, rate="13", sid="LB")))
    dom = DomesticSupply(volume_l=D(100), cost_bob_per_l=D(9), evidence_class=SYN, source_ref="t") if domestic else None
    received = D(1000) if domestic else D(900)
    return ActualCostBook(book_id="BK", title="t", lots=lots, domestic=dom, losses_l=D(losses),
                          delivered_l=received - D(losses), inventory_method="wavg")


def test_e13_weighted_mix_conserved():
    m = weighted_actual_cost(_book())
    assert m.total_cost_bob == 600 * 12 + 300 * 13 + 100 * 9
    assert m.mix_net_bob_per_l == D("12.0")
    assert m.mix_net_bob_per_l * m.delivered_l == m.total_cost_bob
    lossy = weighted_actual_cost(_book(losses="50"))
    assert lossy.total_cost_bob == m.total_cost_bob and lossy.mix_net_bob_per_l > m.mix_net_bob_per_l
    with decimal.localcontext(CONTEXT):
        assert weighted_actual_cost(_book(domestic=False)).mix_net_bob_per_l == D(600 * 12 + 300 * 13) / 900


# --- E14 rounding, IEHD and legal gate ------------------------------------------------

def _net(value, **kw):
    return sheet([comp("N1", "BENCHMARK", value)], **kw)


def test_e14_tie_blocks_rounded_claim():
    r = calculate_reference(_net("16.41255"))  # gross exactly 18.865
    assert r.gross_unrounded == D("18.865")
    assert r.rounding_status is RoundingStatus.BLOCKED_TIE and r.gross_rounded is None
    assert r.rounding_candidates["HALF_UP"] == D("18.87") and r.rounding_candidates["HALF_EVEN"] == D("18.86")


def test_e14_authoritative_rounding_needs_archived_instrument():
    s = _net("16.41255", tax_rule=verified_tax(), price_date=date(2026, 11, 30))
    with pytest.raises(PricingError, match="not in the S01 legal registry"):
        calculate_reference(s)
    with pytest.raises(PricingError, match="REFERENCED, not ARCHIVED"):
        calculate_reference(s, instruments={"DS_TEST": instrument(archived=False)})
    with pytest.raises(PricingError, match="not in force"):
        calculate_reference(s, instruments={"DS_TEST": instrument(effective_from=date(2026, 12, 1))})
    r = calculate_reference(s, instruments={"DS_TEST": instrument()})
    assert r.rounding_status is RoundingStatus.AUTHORITATIVE and r.gross_rounded == D("18.87")


def test_e14_authoritative_rounding_on_assumed_tax_still_scenario():
    rule = tax(rounding=RoundingRule(authoritative=True, instrument_id="DS_TEST"))
    r = calculate_reference(_net("16.41", tax_rule=rule), instruments={"DS_TEST": instrument()})
    # Rounding rule authoritative, tax interpretation not: never stronger than SCENARIO (SYNTHETIC inputs here).
    assert r.rounding_status is RoundingStatus.AUTHORITATIVE and r.claim is Claim.SYNTHETIC
    assert any("tax interpretation unverified" in x for x in r.reasons)


def test_e14_real_registry_blocks_ds5716_rounding():
    from bdpl.data.catalogue import load_catalogue
    cat = load_catalogue()
    rule = tax(rounding=RoundingRule(authoritative=True, instrument_id="DS_5716"))
    with pytest.raises(PricingError, match="DS_5716 is REFERENCED"):
        calculate_reference(_net("16.41", tax_rule=rule), instruments={i.instrument_id: i for i in cat.instruments})


def test_e14_iehd_position_in_vat_base():
    inside = tax(iehd_bob_per_l=D(1), iehd_status=LegalStatus.ASSUMED, iehd_in_vat_base=True)
    outside = tax(iehd_bob_per_l=D(1), iehd_status=LegalStatus.ASSUMED, iehd_in_vat_base=False)
    a = calculate_reference(_net("10", tax_rule=inside))
    b = calculate_reference(_net("10", tax_rule=outside))
    with decimal.localcontext(CONTEXT):
        assert a.gross_unrounded == D(11) / D("0.87") and b.gross_unrounded == D(10) / D("0.87") + 1
        assert (a.vat_bob_per_l - a.gross_unrounded * D("0.13")).copy_abs() < D("1e-45")
    assert not any("IEHD UNAVAILABLE" in x for x in a.reasons)


def test_exact_claim_only_with_observations_and_verified_law():
    s = sheet([comp("B1", "BENCHMARK", "1", unit="USD/L", ev=EvidenceClass.OBSERVATION)], rate="10",
              tax_rule=verified_tax(), price_date=date(2026, 11, 30), fx_kw={"ev": EvidenceClass.OBSERVATION})
    r = calculate_reference(s, instruments={"DS_TEST": instrument()})
    assert r.claim is Claim.EXACT and r.rounding_status is RoundingStatus.AUTHORITATIVE


# --- observations from S01 -----------------------------------------------------------

def _ser(ev=EvidenceClass.PROXY):
    from bdpl.data.contracts import Frequency, VintageMode
    return Series(series_id="SER_M", source_id="SRC", description="t", frequency=Frequency.MONTHLY, unit="USD/gal",
                  evidence_class=ev, vintage_mode=VintageMode.RETROSPECTIVE, proxy_for="x" if ev is EvidenceClass.PROXY else None)


def _obs(value=D("4.208"), unit="USD/gal"):
    status = ObservationStatus.OK if value is not None else ObservationStatus.MISSING
    return Observation(series_id="SER_M", period=date(2026, 8, 1), value=value, unit=unit, status=status,
                       available_at=datetime(2026, 12, 3, tzinfo=UTC), vintage="v", raw_sha256="b" * 64, raw_row=2)


def _obs_sheet(ev=EvidenceClass.PROXY):
    from bdpl.pricing.contracts import ObservationRef
    return sheet([comp("B1", "BENCHMARK", None, unit="USD/gal", ev=ev,
                       observation=ObservationRef(series_id="SER_M", period=date(2026, 8, 1)))], rate="11.75",
                 fx_kw={"ev": EvidenceClass.REPORTED_CLAIM})


def test_observation_resolved_with_provenance():
    key = ("SER_M", date(2026, 8, 1))
    r = calculate_reference(_obs_sheet(), observations={key: _obs()}, series={"SER_M": _ser()})
    assert r.lines[0].amount_in == D("4.208") and "raw bbbbbbbbbbbb row 2" in r.lines[0].observation
    assert r.claim is Claim.SCENARIO and r.input_claim is Claim.REPORTED


@pytest.mark.parametrize("obs,ser_ev,ev,match", [
    (None, EvidenceClass.PROXY, EvidenceClass.PROXY, "not found"),
    (_obs(None), EvidenceClass.PROXY, EvidenceClass.PROXY, "MISSING; not filled"),
    (_obs(unit="USD/L"), EvidenceClass.PROXY, EvidenceClass.PROXY, "unit"),
    (_obs(), EvidenceClass.PROXY, EvidenceClass.OBSERVATION, "never upgraded"),
])
def test_observation_problems(obs, ser_ev, ev, match):
    observations = {} if obs is None else {("SER_M", date(2026, 8, 1)): obs}
    with pytest.raises(PricingError, match=match):
        calculate_reference(_obs_sheet(ev), observations=observations, series={"SER_M": _ser(ser_ev)})


# --- standardized comparison ---------------------------------------------------------

def test_comparison_needs_identical_assumptions():
    g, lo = gov(), governor("0.40")
    c = compare([calculate_reference(g), calculate_reference(lo)], [g, lo])
    assert c.delta_vs_baseline["NET"][lo.sheet_id] == D("-1.11")
    assert c.table["IMPORT_COSTS"][g.sheet_id] == D("0.36")
    other = breakdown("11.32", "1.67", "1.83", "0.08", "0.40", sid="OTHER", tax_rule=tax(rule_id="TAX_OTHER"))
    with pytest.raises(PricingError, match="different tax rules"):
        compare([calculate_reference(g), calculate_reference(other)], [g, other])
    a, b = sheet([comp("B1", "BENCHMARK", "1", unit="USD/L")], rate="10", sid="A1"), \
        sheet([comp("B1", "BENCHMARK", "1", unit="USD/L")], rate="11", sid="B2")
    with pytest.raises(PricingError, match="different FX"):
        compare([calculate_reference(a), calculate_reference(b)], [a, b])
    with pytest.raises(PricingError, match="at least two"):
        compare([calculate_reference(a)], [a])
