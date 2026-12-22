"""Write the S08-GEO plan. Deterministic: rerunning gives a byte-identical file.

    uv run python experiments/s08_geo/make_inputs.py

Severities, durations, the exposure map, the reserves link, pass rules and grids were fixed here
before the first full run. Magnitudes start from GEO_SCENARIO_CATALOG.md and are illustrative.
No event has a probability. Supplier and route names are placeholders: the real import mix is unknown.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).parent
CRUDE = "experiments/s08_geo/data/brent_monthly.csv"
FX = 11.75
DIESEL = round(11.67 / FX, 6)  # the S08 starting cost
BRENT_NOV_2026 = 95.66 / 158.987294928  # USD/L, monthly average
ONSET = "2027-03-01"
SYN = "Illustrative envelope from GEO_SCENARIO_CATALOG.md"
WORLD = "Reaches Bolivia through world prices. No direct route through the affected area is assumed."


def fx(channel: str, driver: str, *magnitudes: float, **kw) -> dict:
    return {"channel": channel, "driver": driver, "magnitudes": list(magnitudes)} | kw


def event(eid: str, title: str, geography: str, exposure: str, refs: list[str], durations: list, effects: list[dict], **kw) -> dict:
    return {"event_id": eid, "title": title, "geography": geography, "exposure": exposure, "evidence_ids": refs, "evidence_class": "ASSUMPTION",
            "onset": ONSET, "durations_days": durations, "effects": effects} | kw


def family(fid: str, title: str, mode: str, sev: list[str], dur: list[str], *events: dict, **kw) -> dict:
    return {"family": fid, "title": title, "mode": mode, "severity_labels": sev, "duration_labels": dur, "events": list(events)} | kw


S3 = ["LOW", "MID", "HIGH"]
D4, L4 = [30, 91, 183, 365], ["1M", "3M", "6M", "12M"]
MAPPED = "Hypothetical: it assumes ROUTE_A or the named supplier is exposed. Shipment records are needed to know."

FAMILIES = [
    family("GS01", "Crude supply shock, Gulf conflict", "DECOMPOSED", S3, L4,
           event("GULF_CONFLICT", "Crude jumps and refining margins widen", "Middle East Gulf", WORLD, ["R25", "R26", "R31", "R38"], D4,
                 [fx("CRUDE", "GULF", 0.10, 0.30, 0.60), fx("CRACK", "GULF", 0.0, 0.05, 0.10)])),
    family("GS02", "Major transit chokepoint disrupted", "DECOMPOSED", S3, ["14D", "30D", "90D"],
           event("CHOKEPOINT", "A transit chokepoint loses 20, 50 or 100% of its traffic", "Hormuz or equivalent", MAPPED, ["R28", "R29", "R39"],
                 [14, 30, 90],
                 [fx("CRUDE", "TRANSIT", 0.10, 0.25, 0.50), fx("FREIGHT", "TRANSIT", 0.10, 0.25, 0.50),
                  fx("INSURANCE", "TRANSIT", 0.005, 0.010, 0.020), fx("ROUTE_CAPACITY", "TRANSIT", 0.2, 0.5, 1.0, scope="ROUTE_A"),
                  fx("LEAD_TIME", "TRANSIT", 7, 14, 30, scope="ROUTE_A")], recovery_days=28)),
    family("GS03", "Shipping disruption, diversion", "DECOMPOSED", S3, ["1M", "3M", "6M"],
           event("DIVERSION", "One route is longer and dearer", "Red Sea or other", MAPPED, ["R28", "R29"], [30, 91, 183],
                 [fx("FREIGHT", "SHIPPING", 0.25, 0.50, 1.00, scope="ROUTE_A"), fx("LEAD_TIME", "SHIPPING", 7, 14, 30, scope="ROUTE_A")])),
    family("GS04", "Sanctions or trade restrictions", "DECOMPOSED", S3, ["30D", "90D", "180D"],
           event("SANCTIONS", "10, 30 or 60% of cargoes lose their legal supplier; no substitute", "Any supplier country", MAPPED, ["R34", "R31"],
                 [30, 90, 180], [fx("SUPPLIER_CAPACITY", "SANCTIONS", 0.1, 0.3, 0.6), fx("PREMIUM", "SANCTIONS", 0.05, 0.10, 0.25)],
                 default_in_transit=True)),
    family("GS05", "Refinery shock: diesel dearer, crude unchanged", "DECOMPOSED", S3, ["1M", "3M", "6M"],
           event("REFINERY", "The diesel margin jumps", "US Gulf Coast or world", WORLD, ["R27", "R30", "R31", "R38"], [30, 91, 183],
                 [fx("CRACK", "REFINING", 0.10, 0.25, 0.50), fx("BASIS", "REFINING", 0.02, 0.05, 0.10)])),
    family("GS06", "Coordinated production restraint", "DECOMPOSED", S3, ["6M", "12M", "TO_END"],
           event("RESTRAINT", "Crude rises over three months; half of it stays", "Producer group", WORLD, ["R26", "R33"], [183, 365, None],
                 [fx("CRUDE", "PRODUCERS", 0.10, 0.20, 0.40, residual=0.5)], ramp_days=91, recovery_days=182)),
    family("GS07", "Regional export restrictions", "DECOMPOSED", S3, ["15D", "60D", "180D"],
           event("EXPORT_BAN", "A supplier withholds 20, 50 or 100%; half can be replaced", "Neighbouring exporter", MAPPED,
                 ["R30", "R31", "LOCAL_PENDING"], [15, 60, 180], [fx("SUPPLIER_CAPACITY", "EXPORT_BAN", 0.2, 0.5, 1.0, scope="SUPPLIER_B")]),
           substitutes=[{"supplier": "SUPPLIER_C", "replaces": "SUPPLIER_B", "max_share": 0.5, "premium": 0.10, "extra_days": 10}]),
    family("GS08", "Import corridor or supplier failure", "DECOMPOSED", S3, ["7D", "30D", "90D"],
           event("CORRIDOR", "The main corridor loses 25, 50 or 100%; a supplier defaults on cargoes at sea", "Land or river corridor to Bolivia",
                 MAPPED, ["LOCAL_PENDING"], [7, 30, 90],
                 [fx("ROUTE_CAPACITY", "CORRIDOR", 0.25, 0.5, 1.0, scope="ROUTE_A"),
                  fx("SUPPLIER_CAPACITY", "CORRIDOR", 0.25, 0.5, 1.0, scope="SUPPLIER_C")], default_in_transit=True),
           substitutes=[{"supplier": "SUPPLIER_A", "replaces": "SUPPLIER_C", "max_share": 0.5, "premium": 0.10, "extra_days": 10}]),
    family("GS09", "World recession: diesel and demand fall, then rebound", "DIRECT", S3, L4,
           event("RECESSION", "Diesel 20, 40 or 60% cheaper; less fuel asked", "World", WORLD, ["R26", "R30", "R31"], D4,
                 [fx("DIESEL", "RECESSION", -0.20, -0.40, -0.60), fx("DEMAND", "RECESSION", -0.03, -0.06, -0.12)], recovery_days=91)),
    family("GS10", "Financial shock: devaluation and rationed dollars", "DIRECT", S3, ["7D", "30D", "90D"],
           event("FX_SHOCK", "The rate jumps for good and banks sell fewer dollars", "World finance, Bolivia", "Direct: every cargo is paid in USD.",
                 ["R20", "R35", "RIN_HISTORY"], [7, 30, 90],
                 [fx("FX", "DOLLARS", 0.10, 0.20, 0.50, residual=1.0), fx("USD_QUOTA", "DOLLARS", 0.25, 0.50, 1.0),
                  fx("USD_OUTFLOW", "DOLLARS", 75, 150, 300)])),
    family("GS11", "Compound crisis: war, shipping and dollars together", "DIRECT", S3, ["3M", "6M", "12M"],
           event("WAR", "Diesel, supplier premium and freight rise", "Oil-producing region", WORLD, ["R25", "R26", "R31", "R38"], [91, 183, 365],
                 [fx("DIESEL", "WAR", 0.15, 0.30, 0.60), fx("PREMIUM", "WAR", 0.125, 0.25, 0.50),
                  fx("FREIGHT", "WAR", 0.25, 0.50, 1.00, overlap="SHARED")]),
           event("SHIPPING", "Two months later the same war disrupts shipping", "Sea routes", MAPPED, ["R28", "R29"], [91, 183, 365],
                 [fx("FREIGHT", "WAR", 0.40, 0.75, 1.50, scope="ROUTE_A", overlap="SHARED"), fx("LEAD_TIME", "WAR", 7, 14, 30, scope="ROUTE_A")],
                 onset="2027-05-01"),
           event("DOLLAR_SHORTAGE", "Dollars leave the reserves and the rate jumps", "Bolivia", "Direct: every cargo is paid in USD.",
                 ["R20", "R35", "RIN_HISTORY"], [91, 183, 365],
                 [fx("FX", "DOLLARS", 0.10, 0.20, 0.50, residual=1.0), fx("USD_OUTFLOW", "DOLLARS", 75, 150, 300)])),
    family("GS12", "Recovery, then a second crisis", "DIRECT", ["BACK_FULLY", "BACK_HALF", "NOT_BACK"], ["GAP_1M", "GAP_3M", "GAP_6M"],
           event("FIRST", "Diesel +30% for three months, then full, half or no recovery", "World", WORLD, ["R26", "R31", "LOCAL_PENDING"], [92, 92, 92],
                 [fx("DIESEL", "FIRST", 0.30, 0.30, 0.30, residuals=[0.0, 0.5, 1.0], overlap="COMPOUND")]),
           event("SECOND", "A separate +30% shock one, three or six months after the first ends", "World", WORLD, ["R26", "R31", "LOCAL_PENDING"],
                 [91, 91, 91], [fx("DIESEL", "SECOND", 0.30, 0.30, 0.30, overlap="COMPOUND")], onset_step_days=[122, 184, 275])),
]


def variant(vid: str, title: str, **kw) -> dict:
    e = event("SHOCK", "Diesel +30%", "World", WORLD, ["GEO-06"], [92], [fx("DIESEL", "SHOCK", 0.30, residual=kw.pop("residual", 0.0))])
    return {"variant_id": vid, "title": title, "event": e | kw}


VARIANTS = [
    variant("TEMPORARY", "Back to normal after three months"),
    variant("SLOW_RECOVERY", "Fades over six months after the third", recovery_days=182),
    variant("PERMANENT", "Never comes back", durations_days=[None]),
    variant("ESCALATION", "Doubles after three months and stays", durations_days=[None], escalation=[[92, 2.0]]),
]

# --------------------------------------------------------------------------- overlays on the ordinary S08 paths

SIX = [184]


def war(k: float = 1.0) -> dict:
    return event("WAR", "Diesel +30%, premium +25%, freight +50% for six months", "Oil-producing region", WORLD, ["GEO-02"], SIX,
                 [fx("DIESEL", "WAR", 0.30 * k), fx("PREMIUM", "WAR", 0.25 * k), fx("FREIGHT", "WAR", 0.50 * k)])


def shortage(k: float = 1.0) -> dict:
    return event("DOLLAR_SHORTAGE", "USD 150M a month leaves the reserves for six months; the rate jumps 20% for good", "Bolivia",
                 "Direct: every cargo is paid in USD.", ["RIN_HISTORY"], SIX,
                 [fx("USD_OUTFLOW", "DOLLARS", 150.0 * k), fx("FX", "DOLLARS", 0.20 * k, residual=1.0)])


def overlay(oid: str, title: str, *events: dict, **kw) -> dict:
    return {"overlay_id": oid, "title": title, "events": list(events)} | kw


OVERLAYS = [
    overlay("S08_AS_ACCEPTED", "Ordinary S08 paths, no reserves model", link=False),
    overlay("ORDINARY", "Ordinary paths with the reserves link"),
    overlay("WAR_ONLY", "War, reserves link on", war()),
    overlay("WAR_UNLINKED", "The same war if it did not touch the reserves", war(), link=False),
    overlay("SHORTAGE_ONLY", "Dollar shortage without a war", shortage()),
    overlay("LINKED", "War and dollar shortage together", war(), shortage()),
    overlay("LINKED_HALF_SIZE", "Together, both half as strong", war(0.5), shortage(0.5)),
    overlay("LINKED_EASY_MAP", "Together; dollars ration later (from USD 250M)", war(), shortage(), reserve_map="LATE"),
    overlay("LINKED_HARD_MAP", "Together; dollars ration earlier (from USD 700M)", war(), shortage(), reserve_map="EARLY"),
    overlay("LINKED_HALF_BILL", "Together; reserves pay half of the dearer fuel", war(), shortage(), reserve_map="HALF_BILL"),
    overlay("LINKED_MORE_RESERVES", "Together; reserves start at USD 1,232M", war(), shortage(), opening_musd=1232.0),
    overlay("LINKED_STOCK_20", "Together; 20 days of stock instead of 10", war(), shortage(), buffer_days=20),
    overlay("LINKED_STOCK_30", "Together; 30 days of stock instead of 10", war(), shortage(), buffer_days=30),
]

LEVELS = [round(0.05 * k, 2) for k in range(21)]
SPANS = [1, 2, 3, 6, 9, 12, 21]
REVERSE = [
    {"grid_id": "DIESEL_RISE", "title": "How large a diesel rise, for how long", "vary": "DIESEL", "levels": LEVELS, "months": SPANS},
    {"grid_id": "DIESEL_RISE_AND_OUTFLOW", "title": "The same, while USD 150M a month leaves the reserves", "vary": "DIESEL", "levels": LEVELS,
     "months": SPANS, "fixed_outflow_musd": 150.0},
    {"grid_id": "OUTFLOW", "title": "How large a drain of dollars, with diesel unchanged", "vary": "USD_OUTFLOW",
     "levels": [25.0 * k for k in range(21)], "months": SPANS},
]

FIXED = "Official rate fixed at 6.96 BOB/USD (sell) from Nov 2011 to Jun 2026"
WINDOWS = [
    ("W2008", "Commodity peak and financial crisis", "2007-07-01", "2010-06-01", "Managed rate, 8.08 to 6.97 falling; not joined month by month",
     "Demand boom, then world recession"),
    ("W2014", "Shale and OPEC price war", "2014-06-01", "2017-06-01", FIXED, "Supply growth, weaker demand growth, strong dollar"),
    ("W2020", "Pandemic", "2019-12-01", "2021-06-01", FIXED, "Demand collapse and OPEC+ price war in the same weeks"),
    ("W2022", "War in Ukraine", "2021-12-01", "2023-12-01", FIXED + "; dollars scarce in Bolivia from early 2023",
     "Post-pandemic recovery, low stocks, sanctions, refinery closures"),
    ("W2026", "2026", "2025-12-01", "2026-08-01", FIXED + ", floating since; USDT/BOB 9.00 to 16.68 since Aug 2024 (not joined here)",
     "The diesel file ends in August 2026"),
]


def plan() -> dict:
    premium, freight, imports = round(1.96 / FX, 6), round(1.62 / FX, 6), round((1.96 + 1.62 + 0.36) / FX, 6)
    return {
        "schema_version": 1, "plan_id": "S08_GEO", "title": "S08-GEO external geopolitical stress laboratory (GEO-01 to GEO-12)",
        "base_plan": "experiments/s08/risk.json", "crude_file": CRUDE, "crude_sha256": hashlib.sha256(Path(CRUDE).read_bytes()).hexdigest(),
        "months": 25,
        "baseline": {"crude": round(BRENT_NOV_2026, 6), "crack": round(DIESEL - round(BRENT_NOV_2026, 6), 6), "premium": premium, "freight": freight,
                     "import_costs": round(imports - premium - freight, 6), "evidence_class": "ASSUMPTION",
                     "source_ref": "30 Nov 2026 cost breakdown at 11.75 (S08 start). Crude: Brent average of November 2026; the rest of the diesel "
                                   "price is the margin, about 0.39 USD/L"},
        "exposure": {"routes": [{"name": "ROUTE_A", "share": 0.5}, {"name": "ROUTE_B", "share": 0.3}, {"name": "ROUTE_C", "share": 0.2}],
                     "suppliers": [{"name": "SUPPLIER_A", "share": 0.4}, {"name": "SUPPLIER_B", "share": 0.4}, {"name": "SUPPLIER_C", "share": 0.2}],
                     "evidence_class": "ASSUMPTION", "source_ref": "Invented shares. No shipment or contract record of the Bolivian importer is held"},
        "reserves": {
            "opening_musd": 776.0,
            "maps": [{"map_id": "BASE", "comfort_musd": 400.0, "floor_musd": 50.0, "full_quota_usd": 12_000_000.0, "fuel_share": 1.0},
                     {"map_id": "EARLY", "comfort_musd": 700.0, "floor_musd": 100.0, "full_quota_usd": 12_000_000.0, "fuel_share": 1.0},
                     {"map_id": "LATE", "comfort_musd": 250.0, "floor_musd": 0.0, "full_quota_usd": 12_000_000.0, "fuel_share": 1.0},
                     {"map_id": "HALF_BILL", "comfort_musd": 400.0, "floor_musd": 50.0, "full_quota_usd": 12_000_000.0, "fuel_share": 0.5}],
            "evidence_class": "ASSUMPTION",
            "source_ref": "Level: BCB monthly reserves by component, foreign currency (divisas), USD 776M at end November 2026, preliminary. "
                          "The link from reserves to daily dollar sales is an assumption",
            "note": "Rationing starts at USD 400M because divisas fell through that level in January 2023, when dollars became scarce, and stops all "
                    "sales at 50M, about the lowest months of 2024 and 2025. Full quota: the S08 STRESS regime. Outflows of 75, 150 and 300 "
                    "a month compare with an observed worst six-month average of 157 since 2022 and 338 since 2014"},
        "families": FAMILIES, "traced": [1, 1], "variants": VARIANTS,
        "overlay_condition": "BASE", "overlay_months": 36, "overlay_paths": 10_000, "overlays": OVERLAYS,
        "hypothetical_weights": [0.0, 0.1, 0.25, 0.5, 1.0], "reverse": REVERSE,
        "windows": [dict(zip(("window_id", "title", "first", "last", "fx_note", "confounders"), w)) for w in WINDOWS],
        "indicator_rule": {"horizons": [1, 3, 6], "decision_horizon": 3, "min_train": 60, "max_t_statistic": -2.0, "coverage_80_low": 0.7,
                           "coverage_80_high": 0.9, "rise": 0.15},
        "indicators": [
            {"indicator_id": "BRENT", "title": "Brent crude: 1- and 3-month change, and diesel over crude", "status": "HELD",
             "vintage": "Latest vintage, retrieved 2026-12-22; released with the diesel average"},
            {"indicator_id": "GPR", "title": "Geopolitical Risk index (Caldara and Iacoviello)", "status": "MISSING",
             "vintage": "Dated vintages are published under CC BY",
             "reason": "www.matteoiacoviello.com is not reachable from the build environment"},
            {"indicator_id": "OTHERS", "title": "PortWatch, JODI, ACLED, OPEC and IEA indicators [R28-R33]", "status": "MISSING",
             "vintage": "Not checked", "reason": "Not acquired; access, licence and vintages unreviewed"}],
    }


if __name__ == "__main__":
    (HERE / "geo.json").write_text(json.dumps(plan(), indent=1, ensure_ascii=False) + "\n")
