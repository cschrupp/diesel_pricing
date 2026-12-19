"""Turn a benchmark statistic and an FX rate into an S02 cost sheet and price it.

Every comparator (and the oracle) prices through the accepted S02 service
(:func:`bdpl.pricing.engine.calculate_reference`) with the tape's common template, so policies
differ only in which benchmark and FX they are allowed to know (R2 §6: identical assumptions).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from bdpl.policies.contracts import PriceTemplate, SeriesSpec
from bdpl.pricing.contracts import CostCategory, CostComponent, CostSheet, FxKind, FxRate, PricingBasis, Unit
from bdpl.pricing.engine import PriceResult, calculate_reference


def sheet_for(template: PriceTemplate, *, sheet_id: str, title: str, on: date, benchmark_usd_per_gal: Decimal,
              benchmark: SeriesSpec, benchmark_note: str, fx_bob_per_usd: Decimal, fx: SeriesSpec,
              fx_note: str) -> CostSheet:
    bench = CostComponent(component_id="BENCHMARK", category=CostCategory.BENCHMARK, amount=benchmark_usd_per_gal,
                          unit=Unit.USD_PER_GAL, evidence_class=benchmark.evidence_class,
                          source_ref=f"{benchmark.series_id}: {benchmark_note}")
    rate = FxRate(fx_id="FX_REFERENCE", kind=FxKind.REFERENCE, bob_per_usd=fx_bob_per_usd, as_of=on,
                  evidence_class=fx.evidence_class, source_ref=f"{fx.series_id}: {fx_note}")
    return CostSheet(sheet_id=sheet_id, title=title, basis=PricingBasis.IMPORT_PARITY, grade=template.grade,
                     delivery_point=template.delivery_point, price_date=on, fx=rate,
                     components=(bench, *template.components), tax_rule=template.tax_rule,
                     source_note=template.source_note)


def price(sheet: CostSheet) -> PriceResult:
    return calculate_reference(sheet)


__all__ = ["price", "sheet_for"]
