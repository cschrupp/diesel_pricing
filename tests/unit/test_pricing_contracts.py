"""S02 contract validation: units, FX direction, components, tax rules, sheets and books (E11, E12, E14)."""

from decimal import Decimal

import pytest
from pydantic import ValidationError

from bdpl.pricing.contracts import (
    ActualCostBook,
    CostComponent,
    CostSheet,
    DomesticSupply,
    FxKind,
    FxRate,
    LegalStatus,
    Lot,
    PricingBasis,
    RoundingRule,
    Unit,
)
from bdpl.pricing.engine import PricingError, convert_volume_price, to_bob_per_l
from s02_helpers import SYN, comp, fx, sheet, tax

D = Decimal


# --- E11 units and FX -------------------------------------------------------------

def test_e11_gallon_and_cubic_metre_are_exact():
    assert convert_volume_price(D("3.785411784"), Unit.USD_PER_GAL, Unit.USD_PER_L) == 1
    assert convert_volume_price(D(100), Unit.USD_PER_M3, Unit.USD_PER_L) == D("0.1")
    assert convert_volume_price(D(1), Unit.USD_PER_L, Unit.USD_PER_GAL) == D("3.785411784")
    assert convert_volume_price(D(1), Unit.BOB_PER_L, Unit.BOB_PER_M3) == 1000


def test_e11_cross_currency_needs_explicit_fx():
    with pytest.raises(PricingError, match="changes currency"):
        convert_volume_price(D(1), Unit.USD_PER_L, Unit.BOB_PER_L)
    with pytest.raises(PricingError, match="needs an FX rate"):
        to_bob_per_l(D(1), Unit.USD_PER_L, None)


def test_e11_fx_touches_usd_lines_only():
    bob, applied = to_bob_per_l(D("1.25"), Unit.BOB_PER_L, fx("11.75"))
    assert (bob, applied) == (D("1.25"), None)
    bob, applied = to_bob_per_l(D(100), Unit.USD_PER_M3, fx("11.75"))
    assert (bob, applied) == (D("1.175"), D("11.75"))


def test_e11_inverse_fx_rejected_unless_mapped():
    with pytest.raises(ValueError, match="USD/BOB quote rejected"):
        FxRate.from_quote(D("0.1"), "USD/BOB", fx_id="FX", kind=FxKind.REFERENCE, evidence_class=SYN, source_ref="t")
    r = FxRate.from_quote(D("0.08"), "USD/BOB", map_inverse=True, fx_id="FX", kind=FxKind.REFERENCE,
                          evidence_class=SYN, source_ref="t")
    assert r.bob_per_usd == D("12.5") and r.inverted_from == D("0.08")
    with pytest.raises(ValueError, match="unsupported FX quote"):
        FxRate.from_quote(D(12), "EUR/USD", fx_id="FX", kind=FxKind.REFERENCE, evidence_class=SYN, source_ref="t")


@pytest.mark.parametrize("rate", ["0.0851", "0", "-11.75"])
def test_e11_inverted_or_nonpositive_rate_rejected(rate):
    with pytest.raises(ValidationError):
        fx(rate)


def test_reference_rate_cannot_embed_spread():
    with pytest.raises(ValidationError, match="reference rate cannot embed"):
        fx("11.75", includes_spread=True)


def test_unknown_unit_rejected():
    with pytest.raises(ValidationError):
        CostComponent.model_validate_json(
            '{"component_id":"X1","category":"BENCHMARK","amount":"80","unit":"USD/bbl",'
            '"evidence_class":"SYNTHETIC","source_ref":"t"}')


def test_decimal_strings_from_json_are_exact():
    c = CostComponent.model_validate_json(
        '{"component_id":"X1","category":"BENCHMARK","amount":"11.67","unit":"BOB/L",'
        '"evidence_class":"REPORTED_CLAIM","source_ref":"t"}')
    assert c.amount == D("11.67") and isinstance(c.amount, Decimal)


# --- components (E12) --------------------------------------------------------------

@pytest.mark.parametrize("kw,match", [
    ({"amount": None}, "exactly one of amount or observation"),
    ({"amount": "-0.1"}, "greater than or equal"),
    ({"amount": "0.1", "excluded_reason": "inside premium"}, "excluded component must have amount 0"),
    ({"category": "FREIGHT", "includes": ("FREIGHT",)}, "cannot include its own category"),
    ({"category": "IMPORT_COSTS"}, "must declare the categories it covers"),
    ({"includes": ("STORAGE", "STORAGE")}, "duplicate category"),
])
def test_component_validation(kw, match):
    args = {"cid": "C1", "category": kw.pop("category", "PREMIUM"), "amount": kw.pop("amount", "1")}
    with pytest.raises(ValidationError, match=match):
        comp(args["cid"], args["category"], args["amount"], **kw)


# --- tax rules (E14) --------------------------------------------------------------

def test_tax_rule_consistency():
    with pytest.raises(ValidationError, match="exactly when iehd_status is UNAVAILABLE"):
        tax(iehd_bob_per_l=D("0.5"))
    with pytest.raises(ValidationError, match="iehd_in_vat_base"):
        tax(iehd_bob_per_l=D("0.5"), iehd_status=LegalStatus.ASSUMED)
    with pytest.raises(ValidationError, match="VERIFIED tax rule needs"):
        tax(legal_status=LegalStatus.VERIFIED, instruments=("DS_5716",))
    with pytest.raises(ValidationError, match="must name its instrument"):
        RoundingRule(authoritative=True)
    with pytest.raises(ValidationError):
        tax(vat_rate=D(1))


# --- sheets and books ------------------------------------------------------------

def test_sheet_fx_rules():
    usd = [comp("B1", "BENCHMARK", "1", unit="USD/L")]
    with pytest.raises(ValidationError, match="USD components need an FX rate"):
        sheet(usd)
    with pytest.raises(ValidationError, match="import parity uses reference FX"):
        CostSheet(sheet_id="S1", title="t", basis=PricingBasis.IMPORT_PARITY, grade="g", delivery_point="p",
                  fx=fx("12", kind=FxKind.EXECUTABLE), components=tuple(usd), tax_rule=tax())
    with pytest.raises(ValidationError, match="actual lot is converted at executable FX"):
        CostSheet(sheet_id="S1", title="t", basis=PricingBasis.ACTUAL_LOT, grade="g", delivery_point="p",
                  fx=fx("12"), components=tuple(usd), tax_rule=tax())
    with pytest.raises(ValidationError, match="duplicate component_id"):
        sheet([comp("B1", "BENCHMARK", "1"), comp("B1", "PREMIUM", "1")])


def _lot(lid, vol, margin=False, rule=None):
    comps = [comp(f"{lid}_B", "BENCHMARK", "1", unit="USD/L")]
    if margin:
        comps.append(comp(f"{lid}_M", "MARGIN", "0.8"))
    return Lot(lot_id=lid, volume_l=D(vol), sheet=sheet(comps, basis=PricingBasis.ACTUAL_LOT, rate="12",
                                                       sid=f"S_{lid}", tax_rule=rule))


def test_book_conserves_volume_and_rejects_margins():
    dom = DomesticSupply(volume_l=D(10), cost_bob_per_l=D(9), evidence_class=SYN, source_ref="t")
    ActualCostBook(book_id="B1", title="t", lots=(_lot("L1", 100),), domestic=dom, losses_l=D(5), delivered_l=D(105),
                   inventory_method="wavg")
    with pytest.raises(ValidationError, match="volume not conserved"):
        ActualCostBook(book_id="B1", title="t", lots=(_lot("L1", 100),), domestic=dom, delivered_l=D(105),
                       inventory_method="wavg")
    with pytest.raises(ValidationError, match="commercial margins are not part"):
        _lot("L2", 1, margin=True)
    with pytest.raises(ValidationError, match="same tax rule"):
        ActualCostBook(book_id="B1", title="t", lots=(_lot("L1", 1), _lot("L2", 1, rule=tax(rule_id="OTHER"))),
                       delivered_l=D(2), inventory_method="wavg")
    with pytest.raises(ValidationError, match="duplicate lot_id"):
        ActualCostBook(book_id="B1", title="t", lots=(_lot("L1", 1), _lot("L1", 1)), delivered_l=D(2),
                       inventory_method="wavg")
