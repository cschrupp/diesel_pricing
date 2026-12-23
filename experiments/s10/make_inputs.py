"""Write the S10 plan. Deterministic: rerunning gives a byte-identical file.

    uv run python experiments/s10/make_inputs.py

Offers, delivery rates and group shares are invented and were fixed here before the first full run.
They exist to test the accounting and to show what the answer depends on. Replace them with contract,
customs, budget and survey records before drawing any conclusion about Bolivia.
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).parent
SHEETS = "experiments/s02/sheets/"
MONTHS = ["2027-01-01", "2027-02-01", "2027-03-01"]


def rng(low: str, mid: str, high: str) -> dict:
    return {"low": low, "mid": mid, "high": high}


def offer(name: str, usd: str, tenths: int) -> dict:
    return {"name": name, "usd_per_l": usd, "max_tenths": tenths}


# Today's shares (0.4/0.4/0.2 and 0.5/0.3/0.2, from S08-GEO) must cost exactly the accepted 1.96 and 1.62 BOB/L.
PURCHASING = {
    "suppliers": [offer("SUPPLIER_A", "0.150", 7), offer("SUPPLIER_B", "0.170", 6), offer("SUPPLIER_C", "0.194045", 4)],
    "routes": [offer("ROUTE_A", "0.120", 8), offer("ROUTE_B", "0.145", 5), offer("ROUTE_C", "0.17186", 4)],
    "stresses": [
        {"stress_id": "NONE", "title": "All offers available"},
        {"stress_id": "SUPPLIER_A_HALF", "title": "Supplier A can deliver half as much", "supplier_tenths": {"SUPPLIER_A": 3}},
        {"stress_id": "SUPPLIER_A_LOST", "title": "Supplier A is gone", "supplier_tenths": {"SUPPLIER_A": 0}},
        {"stress_id": "ROUTE_A_LOST", "title": "Route A is closed", "route_tenths": {"ROUTE_A": 0}},
        {"stress_id": "A_AND_A_LOST", "title": "Supplier A and route A are both gone", "supplier_tenths": {"SUPPLIER_A": 0}, "route_tenths": {"ROUTE_A": 0}},
    ],
    "limits_tenths": [10, 6, 5, 4],
    "stock_costs": [{"level": "LOW", "finance_rate": 0.06, "storage_usd_per_m3_month": 3.0}, {"level": "MID", "finance_rate": 0.10, "storage_usd_per_m3_month": 5.0},
                    {"level": "HIGH", "finance_rate": 0.15, "storage_usd_per_m3_month": 8.0}],
    "options": [
        {"option_id": "TODAY", "title": "Today's programme", "kind": "OFFERS", "note": "Costs reported on 30 Nov 2026; invented supplier and route shares from S08-GEO"},
        {"option_id": "CHEAPEST", "title": "Cheapest mix, no concentration limit", "kind": "OFFERS", "limit_tenths": 10, "note": "Buys as much as possible from the cheapest supplier and route"},
        {"option_id": "SPREAD", "title": "At most 40% per supplier and per route", "kind": "OFFERS", "limit_tenths": 4, "note": "Moves cargoes off the largest route"},
        {"option_id": "TODAY_STOCK_30", "title": "Today's programme with 30 days of stock, not 10", "kind": "OFFERS", "extra_stock_days": 20, "note": "The stock is bought before month 0; its yearly cost is in the price"},
        {"option_id": "SPREAD_STOCK_30", "title": "Both: 40% limit and 30 days of stock", "kind": "OFFERS", "limit_tenths": 4, "extra_stock_days": 20, "note": "As above"},
        {"option_id": "GOVERNOR_LOW", "title": "Governor's stated costs, margins 0.40", "kind": "REPORTED", "sheet": SHEETS + "governor_low.json", "note": "Reported, not shown attainable; today's benchmark kept"},
        {"option_id": "GOVERNOR_HIGH", "title": "Governor's stated costs, margins 0.90", "kind": "REPORTED", "sheet": SHEETS + "governor_high.json", "note": "As above"},
    ],
    "rules": ["PASS_THROUGH", "CAP_060", "ADAPTIVE"],
    "overlays": ["ORDINARY", "WAR_ONLY", "SHORTAGE_ONLY", "LINKED"],
    "physical_rules": ["PASS_THROUGH"],
    "physical_families": ["GS03", "GS04", "GS08"],
    "physical_start_shifts_days": list(range(0, 50, 5)),
    "evidence_class": "SYNTHETIC",
    "source_ref": "Invented offers. Weighted by the S08-GEO shares they give the reported premium and freight. No contract, tender or capacity record is held",
}

TAX = {
    "credits": [
        {"case_id": "REFUNDED", "title": "Zero rate: VAT paid on purchases is returned", "rule": "REFUNDED", "taxed_input_share": "0"},
        {"case_id": "HALF_LOST", "title": "Exempt sale, VAT already paid on half the cost", "rule": "LOST", "taxed_input_share": "0.5"},
        {"case_id": "IMPORT_VAT_LOST", "title": "Exempt sale, VAT paid at the border on all but the margin", "rule": "LOST", "taxed_input_share": "0.95"},
    ],
    "capture": ["0", "0.5", "1"],
    "scopes": [
        {"scope_id": "EVERYONE", "title": "Every seller exempt", "share": "1", "share_after": "1"},
        {"scope_id": "PRIVATE_ONLY", "title": "Private importers only: 20% of sales, 60% once buyers follow the price", "share": "0.2", "share_after": "0.6"},
        {"scope_id": "PUBLIC_ONLY", "title": "State company only: 80% of sales, 95% once buyers follow the price", "share": "0.8", "share_after": "0.95"},
    ],
    "plans": [
        {"plan_id": "NO_HOLIDAY", "title": "VAT stays at 13%"},
        {"plan_id": "CLIFF", "title": "No VAT for 12 months, then 13% at once", "zero_from": 1, "zero_months": 12},
        {"plan_id": "GRADUAL", "title": "No VAT for 12 months, then back in 12 equal steps", "zero_from": 1, "zero_months": 12, "return_months": 12},
    ],
    "cap_bob_per_l": 0.60,
    "fund_seed_bob": 1.5e9,
    "note": "13% inside the price is ASSUMED (S02). IEHD is not known and is left out. Whether purchase VAT is refunded in a holiday is a question for the tax reviewer",
}


def programme(pid: str, money: str, admin: str, **kw) -> dict:
    return {"programme_id": pid, "appropriation_bob": money, "administration_bob": admin, "benefit_bob_per_l": "2.0000", "eligible_categories": ["SMALL_FARM", "TRANSIT"],
            "fully_reserved": False, "rule": "FIRST_COME", "reimbursement_lag_days": 30} | kw


def rights(n: int, months: list[str], category: str = "TRANSIT", litres: str = "100") -> list[dict]:
    return [{"voucher_id": f"V{h}_{m[5:7]}", "holder": f"H{h}", "category": category, "month": m, "max_litres": litres} for m in months for h in range(1, n + 1)]


def claims(rows: list[tuple]) -> list[dict]:
    """(voucher, date, litres[, extras])"""
    return [{"claim_id": f"C{i}", "voucher_id": r[0], "on": r[1], "litres": r[2], "provider": "STATION_1", "receipt": f"R{i}"} | (r[3] if len(r) > 3 else {})
            for i, r in enumerate(rows, 1)]


CLOSE = "2027-03-31"
MIXED = claims([
    ("V1_01", "2027-01-05", "60"), ("V1_01", "2027-01-05", "60", {"receipt": "R1"}),  # the same sale sent twice
    ("V1_01", "2027-01-20", "70"),  # 30 over the limit
    ("V1_01", "2027-01-25", "10"),  # nothing left
    ("V2_01", "2027-02-02", "50"),  # last month's voucher
    ("V2_02", "2027-02-03", "100", {"audited_ineligible": True}), ("V9_02", "2027-02-04", "40"),  # leakage; unknown voucher
    ("V3_03", "2027-03-10", "99.99"), ("F1_03", "2027-03-11", "80"),  # rounding; category not eligible
])
PROGRAMMES = [
    {"case_id": "ORDINARY", "title": "Enough money", "programme": programme("P_ORD", "2000.00", "160.00"), "entitlements": rights(3, MONTHS),
     "claims": claims([(f"V{h}_{m[5:7]}", f"{m[:8]}{10 + h}", "80") for m in MONTHS for h in (1, 2, 3)]), "closes_on": CLOSE},
    {"case_id": "MISUSE", "title": "Repeated, late, over-limit and ineligible claims", "programme": programme("P_MIS", "2000.00", "160.00"),
     "entitlements": rights(3, MONTHS) + [{"voucher_id": "F1_03", "holder": "F1", "category": "FREIGHT", "month": MONTHS[2], "max_litres": "100"}],
     "claims": MIXED, "closes_on": CLOSE},
    {"case_id": "OVERSUBSCRIBED_QUEUE", "title": "Twice as many claims as money, first come first served", "programme": programme("P_FCFS", "1000.00", "100.00"),
     "entitlements": rights(3, MONTHS), "claims": claims([(f"V{h}_{m[5:7]}", f"{m[:8]}{10 + h}", "100") for m in MONTHS for h in (1, 2, 3)]), "closes_on": CLOSE},
    {"case_id": "OVERSUBSCRIBED_SHARED", "title": "The same claims, every claim of a month cut alike",
     "programme": programme("P_PRO", "1000.00", "100.00", rule="PRO_RATA", monthly_ceiling_bob="300.00"),
     "entitlements": rights(3, MONTHS), "claims": claims([(f"V{h}_{m[5:7]}", f"{m[:8]}{10 + h}", "100") for m in MONTHS for h in (1, 2, 3)]), "closes_on": CLOSE},
    {"case_id": "FULLY_RESERVED", "title": "No voucher without money set aside; the rest wait", "programme": programme("P_RES", "1000.00", "100.00", fully_reserved=True),
     "entitlements": rights(3, MONTHS), "claims": claims([(f"V{h}_{m[5:7]}", f"{m[:8]}{10 + h}", "100") for m in MONTHS for h in (1, 2, 3)]), "closes_on": CLOSE},
]

NONE, ALL = rng("0", "0", "0"), rng("1", "1", "1")
INCIDENCE = {
    "groups": [
        {"group_id": "RURAL_HOMES", "title": "Rural households buying diesel", "litres_share": "0.04", "vulnerable_users": rng("0.40", "0.60", "0.80"), "passed_on": NONE, "vulnerable_customers": NONE},
        {"group_id": "SMALL_FARMS", "title": "Small farms", "litres_share": "0.10", "vulnerable_users": rng("0.30", "0.50", "0.70"), "passed_on": rng("0", "0.25", "0.50"), "vulnerable_customers": rng("0.15", "0.25", "0.35")},
        {"group_id": "TRANSIT", "title": "Public transport", "litres_share": "0.20", "vulnerable_users": rng("0.05", "0.15", "0.30"), "passed_on": rng("0", "0.50", "1"), "vulnerable_customers": rng("0.30", "0.45", "0.60")},
        {"group_id": "FREIGHT", "title": "Commercial freight", "litres_share": "0.36", "vulnerable_users": rng("0", "0.05", "0.10"), "passed_on": rng("0", "0.50", "1"), "vulnerable_customers": rng("0.10", "0.20", "0.30")},
        {"group_id": "LARGE_FIRMS", "title": "Large farms, industry, mining and others", "litres_share": "0.30", "vulnerable_users": rng("0", "0", "0.02"), "passed_on": rng("0", "0.25", "0.50"), "vulnerable_customers": rng("0.05", "0.15", "0.25")},
    ],
    "instruments": [
        {"kind": "VAT_CUT", "title": "Lower VAT on all diesel", "administration": NONE, "uptake": ALL, "leakage": NONE, "reaches_price": rng("0", "1", "1"), "capped": False},
        {"kind": "CASH", "title": "Cash to vulnerable people", "administration": rng("0.04", "0.08", "0.15"), "uptake": rng("0.50", "0.80", "0.95"), "leakage": rng("0.10", "0.20", "0.40"), "reaches_price": ALL, "capped": True},
        {"kind": "VOUCHER", "title": "Capped litres for small farms, rural homes and transport", "administration": rng("0.06", "0.12", "0.20"), "uptake": rng("0.40", "0.70", "0.90"), "leakage": rng("0.05", "0.15", "0.35"), "reaches_price": ALL, "groups": ["RURAL_HOMES", "SMALL_FARMS", "TRANSIT"], "capped": True},
        {"kind": "TRANSIT", "title": "Payment to public transport for lower fares", "administration": rng("0.03", "0.05", "0.10"), "uptake": rng("0.70", "0.90", "1"), "leakage": rng("0", "0.10", "0.25"), "reaches_price": rng("0.30", "0.70", "1"), "groups": ["TRANSIT"], "capped": True},
    ],
    "annual_budgets_bob": ["250000000", "500000000", "1000000000"],
    "demand_overrun": "0.10",
    "crisis_overlay": "WAR_ONLY",
    "evidence_class": "SYNTHETIC",
    "source_ref": "Invented groups and delivery rates. No household, transport or sector survey is held",
}

PLAN = {
    "plan_id": "S10_MEASURES", "title": "S10 purchasing, tax and support measures (E55 to E60)", "geo_plan": "experiments/s08_geo/geo.json", "paths": 10000, "months": 36,
    "bridge": {"base_sheet": SHEETS + "gov_2026_11_30.json", "other_sheets": [SHEETS + "governor_low.json", SHEETS + "governor_high.json"], "fx_bob_per_usd": "11.75",
               "note": "The governor's table gives no date, grade certificate or exchange rate for its benchmark"},
    "tax": TAX, "purchasing": PURCHASING, "programmes": PROGRAMMES, "incidence": INCIDENCE,
}

if __name__ == "__main__":
    (HERE / "measures.json").write_text(json.dumps(PLAN, indent=1) + "\n")
