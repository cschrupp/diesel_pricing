"""Builders shared by the S02 pricing tests. Values are SYNTHETIC unless a test says otherwise."""

from datetime import UTC, date, datetime
from decimal import Decimal

from bdpl.data.contracts import Acquisition, EvidenceClass, InstrumentKind, LegalInstrument
from bdpl.pricing.contracts import (
    CostCategory,
    CostComponent,
    CostSheet,
    FxKind,
    FxRate,
    LegalStatus,
    PricingBasis,
    RoundingMode,
    RoundingRule,
    TaxRuleVersion,
    Unit,
)

D = Decimal
SYN = EvidenceClass.SYNTHETIC
IMPORT_COVERS = ("STORAGE", "INSPECTION", "FINANCING", "CUSTOMS", "OTHER_LOCAL")


def tax(**kw) -> TaxRuleVersion:
    base = dict(rule_id="TAX_TEST", legal_status=LegalStatus.ASSUMED, vat_rate=D("0.13"),
                vat_status=LegalStatus.ASSUMED, iehd_bob_per_l=None, iehd_status=LegalStatus.UNAVAILABLE)
    base.update(kw)
    return TaxRuleVersion(**base)


def verified_tax(instrument="DS_TEST", **kw) -> TaxRuleVersion:
    return tax(legal_status=LegalStatus.VERIFIED, instruments=(instrument,), vat_status=LegalStatus.VERIFIED,
               iehd_bob_per_l=D(0), iehd_status=LegalStatus.VERIFIED, iehd_in_vat_base=False,
               rounding=RoundingRule(mode=RoundingMode.HALF_UP, authoritative=True, instrument_id=instrument), **kw)


def instrument(iid="DS_TEST", *, archived=True, effective_from=date(2026, 9, 18), effective_to=None) -> LegalInstrument:
    return LegalInstrument(
        instrument_id=iid, kind=InstrumentKind.DECREE, title="synthetic decree", issuer="tests",
        issued_on=effective_from, effective_from=effective_from, effective_to=effective_to,
        acquisition=Acquisition.ARCHIVED if archived else Acquisition.REFERENCED,
        raw_sha256=("a" * 64) if archived else None, governs=("TAX",))


def comp(cid, category, amount, unit="BOB/L", ev=SYN, includes=(), **kw) -> CostComponent:
    return CostComponent(component_id=cid, category=CostCategory(category), amount=None if amount is None else D(amount),
                         unit=Unit(unit), evidence_class=ev, source_ref="test",
                         includes=tuple(CostCategory(i) for i in includes), **kw)


def fx(rate="10", kind=FxKind.REFERENCE, ev=SYN, **kw) -> FxRate:
    return FxRate(fx_id="FX_TEST", kind=kind, bob_per_usd=D(rate), evidence_class=ev, source_ref="test", **kw)


def sheet(components, *, basis=PricingBasis.IMPORT_PARITY, rate=None, tax_rule=None, sid="SHEET_TEST",
          price_date=None, fx_kw=None) -> CostSheet:
    rate_obj = None
    if rate is not None:
        rate_obj = fx(rate, kind=FxKind.EXECUTABLE if basis is PricingBasis.ACTUAL_LOT else FxKind.REFERENCE,
                      **(fx_kw or {}))
    return CostSheet(sheet_id=sid, title="test sheet", basis=basis, grade="ULSD", delivery_point="test",
                     price_date=price_date, fx=rate_obj, components=tuple(components), tax_rule=tax_rule or tax())


def breakdown(b, p, f, imp, m, ev=EvidenceClass.REPORTED_CLAIM, sid="BREAKDOWN", tax_rule=None) -> CostSheet:
    """A BOB/L breakdown in the shape of R2 §2.3 (government / governor)."""
    return sheet([comp(f"{sid}_B", "BENCHMARK", b, ev=ev), comp(f"{sid}_P", "PREMIUM", p, ev=ev),
                  comp(f"{sid}_F", "FREIGHT", f, ev=ev),
                  comp(f"{sid}_I", "IMPORT_COSTS", imp, ev=ev, includes=IMPORT_COVERS),
                  comp(f"{sid}_M", "MARGIN", m, ev=ev)],
                 basis=PricingBasis.REPORTED_BREAKDOWN, sid=sid, tax_rule=tax_rule)


NOW = datetime(2026, 12, 19, tzinfo=UTC)
