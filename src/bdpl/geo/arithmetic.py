"""GEO-02 and GEO-03: the hand fixture and driver-mode equivalence, through the S02 price engine."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

from bdpl.geo.contracts import Baseline, Channel, DriverMode, Effect, ExposureMap, GeoEventSpec
from bdpl.geo.shocks import Case, ShockError, compose, costs
from bdpl.pricing.contracts import CostSheet, TaxRuleVersion
from bdpl.pricing.engine import calculate_reference
from bdpl.pricing.worksheet import load_sheet

SHEET = "experiments/s02/sheets/gov_2026_11_30.json"
SHOCK = {"BENCHMARK": Decimal("1.30"), "PREMIUM": Decimal("1.25"), "FREIGHT": Decimal("1.50")}
FX_UP = Decimal("1.20")
LITRES, START, STEP = Decimal(210_000_000), Decimal("18.86"), Decimal("0.60")
EXPECTED = {"net": Decimal("25.29320"), "gross_floor": Decimal("29.0726436781609"), "gap": Decimal("4939830000")}


def compound(sheet: CostSheet, tax: TaxRuleVersion) -> dict[str, Any]:
    """+30% diesel, +25% premium, +50% freight, then +20% exchange rate once on every USD line."""
    parts = [c.model_copy(update={"amount": c.amount * SHOCK.get(c.category.value, Decimal(1)) * (1 if c.category.value == "MARGIN" else FX_UP)})
             for c in sheet.components]
    res = calculate_reference(sheet.model_copy(update={"sheet_id": "GEO_02", "components": tuple(parts)}))
    net, keep = res.net_bob_per_l, 1 - tax.vat_rate
    tariffs = [START + STEP * k for k in (1, 2, 3)]
    gaps = [net - keep * p for p in tariffs]
    out = {"net_bob_per_l": str(net), "gross_bob_per_l": str(net / keep), "tariffs": [str(p) for p in tariffs], "net_gaps_bob_per_l": [str(x) for x in gaps],
           "fund_gap_bob": str(sum(gaps) * LITRES)}
    return out | {"passed": net == EXPECTED["net"] and str(net / keep).startswith(str(EXPECTED["gross_floor"])) and sum(gaps) * LITRES == EXPECTED["gap"]}


def equivalence(b: Baseline, exposure: ExposureMap, dates: list, fx: float) -> dict[str, Any]:
    """Crude flat and margin +0.25 USD/L must cost the same as the equal direct change; both at once is refused."""

    def ev(*effects: Effect) -> GeoEventSpec:
        return GeoEventSpec(event_id="EQUIVALENCE", title="fixture", geography="none", exposure="fixture", evidence_ids=("GEO-03",),
                            evidence_class=b.evidence_class, onset=dates[40], durations_days=(60,), effects=effects)

    crack = Effect(channel=Channel.CRACK, driver="REFINERY", magnitudes=(0.25,))
    direct = Effect(channel=Channel.DIESEL, driver="REFINERY", magnitudes=(0.25 / (b.crude + b.crack),))
    run = lambda mode, e: costs(compose(Case("GEO_03", mode, (e,), 0, 0), exposure, dates), b, exposure, fx).landed
    gap = float(abs(run(DriverMode.DECOMPOSED, ev(crack)) - run(DriverMode.DIRECT, ev(direct))).max())
    refused = []
    for what, fn in (("one event with both", lambda: ev(crack, direct)), ("a margin change on a direct tape", lambda: run(DriverMode.DIRECT, ev(crack))),
                     ("a direct change on a decomposed tape", lambda: run(DriverMode.DECOMPOSED, ev(direct)))):
        try:
            fn()
        except (ValueError, ShockError):
            refused.append(what)
    return {"largest_gap_usd_per_l": gap, "refused": refused, "passed": gap < 1e-12 and len(refused) == 3}


def run(b: Baseline, exposure: ExposureMap, dates: list, fx: float) -> dict[str, Any]:
    sheet = load_sheet(Path(SHEET))
    return {"GEO-02": compound(sheet, sheet.tax_rule), "GEO-03": equivalence(b, exposure, dates, fx)}


__all__ = ["compound", "equivalence", "run"]
