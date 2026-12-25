"""Write ``dollar.json``. Deterministic: ``uv run python experiments/dollar/make_inputs.py``."""

import json
from pathlib import Path

BN = 1e9


def holding(name, title, share=1.0, change=0.0, month=None, always=False, lends=True, keeps=0.0):
    return {"holding_id": name, "title": title, "usd_share": share, "reserves_change": change, "refill_musd_month": month, "refill_in_shortage": always, "lends_dollars": lends, "keeps_musd": keeps}


KEEPS = 106.0  # the safety valve's floor, BOB 1.25 billion, in dollars at 11.75
HOLDINGS = [
    holding("BOB", "All bolivianos (already studied)", share=0.0),
    holding("BOB_NEW", "All bolivianos; new dollars go to the central bank", share=0.0, change=1.0),
    holding("HALF_NEW", "Half and half, new dollars", share=0.5, keeps=KEEPS / 2),
    holding("HALF_BCB", "Half and half, dollars from the central bank", share=0.5, change=-0.5, keeps=KEEPS / 2),
    holding("USD_NEW", "All dollars, new to the country", keeps=KEEPS),
    holding("USD_BCB", "All dollars, taken from the central bank", change=-1.0, keeps=KEEPS),
    # how fast the central bank changes bolivianos into dollars
    *(holding(f"USD_NEW_{x}M", f"New dollars; at most USD {x} million changed a month", month=float(x), keeps=KEEPS) for x in (25, 10)),
    holding("USD_NEW_NEVER", "New dollars; never changed back", month=0.0, keeps=KEEPS),
    holding("USD_NEW_ALWAYS", "New dollars; only its own payments, changed back even in a shortage", always=True, lends=False),
    holding("USD_BCB_25M", "From the central bank; at most USD 25 million a month", change=-1.0, month=25.0, keeps=KEEPS),
    holding("USD_BCB_NEVER", "From the central bank; never changed back", change=-1.0, month=0.0, keeps=KEEPS),
    holding("USD_BCB_ALWAYS", "From the central bank; only its own payments, changed back even in a shortage", change=-1.0, always=True, lends=False),
    # what the dollars may be used for
    holding("USD_NEW_OWN_USE", "New dollars; only for the fund's own payments", lends=False),
    holding("USD_BCB_OWN_USE", "From the central bank; only for the fund's own payments", change=-1.0, lends=False),
    holding("USD_NEW_LEND_ALL", "New dollars; may lend the importer all of them"),
]
MAIN = [h["holding_id"] for h in HOLDINGS]


def long(name, months, outflow):
    return {"case_id": name, "title": f"Dollar shortage of {months} months, USD {outflow} million a month", "start": 3, "months": months, "outflow_musd": float(outflow), "fx_rise": 0.2}


PLAN = {
    "schema_version": 1, "plan_id": "DOLLAR_FUND", "title": "The stabilization fund held in dollars",
    "planning_plan": "experiments/planning/planning.json", "crises_file": "experiments/planning/unseen/crises.csv",
    "seeds": {"root": 20261225}, "namespace": "DESIGN", "paths": 5000, "policies": ["AVERAGE_6M_SAFE", "CAP_100_SAFE"],
    "reference": "BOB", "main": ["USD_NEW", "USD_BCB"], "main_bob": 3 * BN, "holdings": HOLDINGS,
    "runs": [{"holdings": MAIN, "contributions_bob": [3 * BN]},
             {"holdings": ["BOB", "USD_NEW", "USD_BCB"], "contributions_bob": [1 * BN, 2 * BN, 4 * BN, 6 * BN]},
             {"policies": ["CAP_100"], "holdings": ["BOB", "USD_NEW", "USD_BCB"], "contributions_bob": [3 * BN]}],
    "long_shortages": [long("LONG_12", 12, 100), long("LONG_24", 24, 50), long("LONG_24_DEEP", 24, 100)],
    "surroundings": [
        {"surrounding_id": "EARLY_LIMITS", "title": "The central bank limits dollars from USD 700 million", "comfort_musd": 700.0, "floor_musd": 100.0},
        {"surrounding_id": "LATE_LIMITS", "title": "The central bank limits dollars only from USD 250 million", "comfort_musd": 250.0, "floor_musd": 0.0},
        {"surrounding_id": "MORE_RESERVES", "title": "The central bank starts with USD 1,232 million", "opening_musd": 1232.0},
        {"surrounding_id": "CREDIT_NEARLY_FULL", "title": "Supplier credit 95% used", "credit_used": 0.95}],
    "surrounding_holdings": ["BOB", "BOB_NEW", "USD_NEW", "USD_BCB"], "surrounding_cases": ["ORDINARY", "BOTH"],
    "reverse": {"fx_levels": [0.0, 0.25, 0.5, 0.8, 1.0, 1.5, 2.0], "diesel_levels": [round(0.1 * k, 1) for k in range(0, 41)], "onset_month": 6},
    "reverse_policies": ["AVERAGE_6M_SAFE", "CAP_100_SAFE", "CAP_100"],
    "reverse_holdings": ["BOB", "HALF_NEW", "USD_NEW", "USD_BCB", "USD_NEW_NEVER"],
    "evidence_class": "ASSUMPTION",
    "sources": {
        "design": "Owner, 2026-12-24: the fund fully in dollars; daily pump sales cover local costs in bolivianos; the central bank keeps the fund filled in dollars",
        "rules": "The two rules the owner keeps: six-month average and BOB 1.00 a month, both with the safety valve",
        "reserves": "S08-GEO: USD 776 million of foreign currency at the end of November 2026 (BCB); limits start at 400 and sales stop at 50, an assumption",
        "refill": "No published figure for what the central bank could change each month. Tested from nothing to no limit",
    },
}

Path("experiments/dollar/dollar.json").write_text(json.dumps(PLAN, indent=1, ensure_ascii=False) + "\n")
