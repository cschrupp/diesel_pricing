"""Writes ``frontier.json``. Deterministic: ``uv run python experiments/s11/make_inputs.py``."""

import json
from pathlib import Path

ADOPTED = "2026-11-20T15:00:00Z"
BN = 1e9


def cap(x: float) -> dict:
    return {"up_abs": f"{x:.2f}", "down_abs": f"{x:.2f}"}


def reserve(levy: float = 0.25) -> dict:  # target_bob is replaced in each run by the larger of the contribution and base_target_bob
    return {"target_bob": "1500000000", "levy_min": "0.10", "levy_max": f"{levy:.2f}", "recovery_months": 12, "refund_max": f"{levy:.2f}"}


SAFE = {"floor_bob": 1.25 * BN, "surcharge_max": 1.0, "notice_days": 7}
PASS, FIXED, CORRIDOR = "P02_PASS_THROUGH", "P04_FIXED_CAP", "P06_CORRIDOR"
BANDS = [{"band_id": f"HEALTH_{n}", "min_health": h, "cap": cap(c)} for n, h, c in (("80", "0.80", 0.6), ("50", "0.50", 0.8), ("25", "0.25", 1.0), ("LOW", None, 1.5))]
PHASES = [{"phase_id": "PHASE_1_WIDE", "enter_at_bob": "0", "leave_below_bob": "0", "cap": cap(2.0)},
          {"phase_id": "PHASE_2_MEDIUM", "enter_at_bob": "400000000", "leave_below_bob": "200000000", "min_decisions_before": 3, "cap": cap(1.2)},
          {"phase_id": "PHASE_3_TIGHT", "enter_at_bob": "1000000000", "leave_below_bob": "600000000", "min_decisions_before": 3, "cap": cap(0.6)}]
wide, middle, narrow = ({"lower_usd_per_l": a, "upper_usd_per_l": b} for a, b in (("0.581", "1.274"), ("0.65", "1.10"), ("0.70", "0.95")))


def rule(pid: str, title: str, family: str, *, valve: dict | None = None, average: int = 1, coverage: float = 1.0, **spec) -> dict:
    return {"policy_id": pid, "title": title, "controller": {"family": family, "adopted_at": ADOPTED, **spec}, "average_months": average, "coverage": coverage, "valve": valve}


POLICIES = [
    rule("PASS", "Full monthly pass-through, no charge", PASS),
    rule("PASS_LEVY", "Pass-through with a charge or refund up to 0.25", PASS, reserve=reserve()),
    rule("AVERAGE_4M", "Price follows the four-month average cost, with the charge", PASS, average=4, reserve=reserve()),
    rule("CAP_060", "Cap 0.60 a month, with the charge", FIXED, cap=cap(0.6), reserve=reserve()),
    rule("CAP_100", "Cap 1.00 a month, with the charge", FIXED, cap=cap(1.0), reserve=reserve()),
    rule("CAP_200", "Cap 2.00 a month, with the charge", FIXED, cap=cap(2.0), reserve=reserve()),
    rule("ADAPTIVE", "Cap from 0.60 to 1.50 by the health of the fund", "P05_ADAPTIVE_CAP", bands=BANDS, reserve=reserve()),
    rule("LAUNCH", "Phased launch: cap 2.00, then 1.20, then 0.60", "P11_LAUNCH", phases=PHASES, reserve=reserve()),
    rule("CORRIDOR_WIDE", "Chávez corridor 0.581-1.274 USD/L", CORRIDOR, corridor=wide),
    rule("CORRIDOR_MIDDLE", "Corridor 0.65-1.10 USD/L", CORRIDOR, corridor=middle),
    rule("CORRIDOR_NARROW", "Corridor 0.70-0.95 USD/L", CORRIDOR, corridor=narrow),
    rule("CORRIDOR_HALF", "Wide corridor on half of the litres", CORRIDOR, corridor=wide, coverage=0.5),
    rule("CORRIDOR_CAP_060", "Wide corridor and cap 0.60", CORRIDOR, corridor=wide, cap=cap(0.6)),
    rule("PASS_SAFE", "Pass-through with the safety valve", PASS, reserve=reserve(), valve=SAFE),
    rule("AVERAGE_4M_SAFE", "Four-month average with the safety valve", PASS, average=4, reserve=reserve(), valve=SAFE),
    rule("CAP_060_SAFE", "Cap 0.60 with the safety valve", FIXED, cap=cap(0.6), reserve=reserve(), valve=SAFE),
    rule("CAP_100_SAFE", "Cap 1.00 with the safety valve", FIXED, cap=cap(1.0), reserve=reserve(), valve=SAFE),
    rule("CAP_150_SAFE", "Cap 1.50 with the safety valve", FIXED, cap=cap(1.5), reserve=reserve(), valve=SAFE),
    rule("CAP_200_SAFE", "Cap 2.00 with the safety valve", FIXED, cap=cap(2.0), reserve=reserve(), valve=SAFE),
    rule("CORRIDOR_SAFE", "Wide corridor with the charge and the safety valve", CORRIDOR, corridor=wide, reserve=reserve(), valve=SAFE),
    rule("CAP_100_SAFE_MONTHLY", "Cap 1.00, valve opens only on the monthly date", FIXED, cap=cap(1.0), reserve=reserve(), valve=SAFE | {"notice_days": None}),
    rule("CAP_100_SAFE_STEP2", "Cap 1.00, valve opens by 2.00 at most", FIXED, cap=cap(1.0), reserve=reserve(), valve=SAFE | {"step_max": 2.0}),
    rule("CAP_100_SAFE_STEP4", "Cap 1.00, valve opens by 4.00 at most", FIXED, cap=cap(1.0), reserve=reserve(), valve=SAFE | {"step_max": 4.0}),
    rule("CAP_100_SAFE_KEEP075", "Cap 1.00 with the valve, keeping 0.75 billion for bills", FIXED, cap=cap(1.0), reserve=reserve(), valve=SAFE | {"floor_bob": 0.75 * BN}),
    rule("CAP_100_SAFE_LEVY50", "Cap 1.00 with the valve and a charge up to 0.50", FIXED, cap=cap(1.0), reserve=reserve(0.5), valve=SAFE),
]


def world(wid: str, title: str, role: str, condition: str = "BASE", overlay: str = "ORDINARY", **more) -> dict:
    return {"world_id": wid, "title": title, "condition": condition, "overlay": overlay, "role": role, **more}


PLAN = {
    "schema_version": 1, "plan_id": "S11_FRONTIER", "title": "S11 pricing rules on one self-sustaining fund (E61-E65, CHV-08)",
    "risk_plan": "experiments/s08/risk.json", "fx_plan": "experiments/s08/fx_history/risk.json", "geo_plan": "experiments/s08_geo/geo.json",
    "seeds": {"root": 20261223}, "namespace": "DESIGN", "months": 36, "batch": 5000, "paths": 10000, "paths_side": 5000, "confidence": 0.95,
    "material_bob": 1e7, "big_rise_bob": 1.0,
    "setting": {"need_l_per_day": 6.5e6, "home_l_per_day": 0.5e6, "elasticity": 0.10, "credit_limit_usd": 5e8, "credit_used": 0.43, "stock_days": 10},
    "evidence_class": "ASSUMPTION",
    "source_ref": "Proposed to the owner on 2026-12-23, not confirmed item by item. Need: YPFB 2025 supply, 6.56M L/day, 91% imported. Credit: press figure for one supplier's line, "
                  "43% used by YPFB's 2025 accounts. Price response: dispatch fell from 6.56M to 5.7M L/day while the price went from 3.74 to 18.86 (about -0.09); the first "
                  "week after 9.80 the ministry reported -30% (about -0.37), smuggling included",
    "base_target_bob": 1.5 * BN,
    "contributions_bob": [x * BN for x in (0, 0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4, 6, 8, 12, 16)],
    "contributions_side_bob": [x * BN for x in (0.5, 1, 1.5, 3, 6, 12)], "contributions_break_bob": [x * BN for x in (1.5, 3, 6)],
    "onset_months": [3, 9, 15], "crisis_months": 6, "policies": POLICIES, "comparator": "PASS",
    "worlds": [
        world("ORDINARY", "Ordinary years", "ORDINARY"),
        world("FAT_TAILS", "Sudden large moves in diesel and the dollar", "MODEL", "FAT_TAILS"),
        world("MEAN_REVERTING", "Diesel returns to its past level", "MODEL", "MEAN_REVERTING"),
        world("FX_FIXED", "The exchange rate stays fixed", "MODEL", "FX_FIXED"),
        world("FX_SEVERE", "More frequent and longer dollar crises", "MODEL", "FX_SEVERE"),
        world("FX_OBSERVED", "The exchange rate moves as the parallel rate did since 2024", "MODEL", "OBS_REGIMES", accepted_paths=True),
        world("WAR", "War: diesel +30% for six months", "CRISIS", overlay="WAR_ONLY"),
        world("DOLLARS", "Dollar shortage: reserves drain, rate +20% for good", "CRISIS", overlay="SHORTAGE_ONLY"),
        world("WAR_AND_DOLLARS", "War and dollar shortage together", "CRISIS", overlay="LINKED"),
    ],
    "variants": [
        {"variant_id": "NO_RESPONSE", "title": "Demand ignores the price", "change": {"elasticity": 0.0}},
        {"variant_id": "STRONG_RESPONSE", "title": "Demand reacts strongly (0.37)", "change": {"elasticity": 0.37}},
        {"variant_id": "NEED_LOW", "title": "Need 5.7M litres a day", "change": {"need_l_per_day": 5.7e6}},
        {"variant_id": "NEED_HIGH", "title": "Need 7.0M litres a day", "change": {"need_l_per_day": 7.0e6}},
        {"variant_id": "CREDIT_NEARLY_FULL", "title": "Supplier credit 95% used", "change": {"credit_used": 0.95}},
        {"variant_id": "KEEPS_SHIPPING", "title": "Suppliers accept new orders while a bill is late", "change": {"halt_when_overdue": False}},
        {"variant_id": "STOCK_20", "title": "20 days of stock instead of 10", "change": {"stock_days": 20}},
        {"variant_id": "HALF_IN_DOLLARS", "title": "Half of the fund held in dollars", "change": {"fund_usd_share": 0.5}},
    ],
    "limits": {"broken_share_max": 0.01, "looser": [0.05, 0.10], "served_min": 0.99, "extra_unserved_max": 0.005},
    "epsilon": {"unserved_share": 0.002, "big_rises": 0.1, "largest_rise": 0.25, "average_price": 0.10, "contribution": 0.0},
    "reverse": {"levels": [round(0.1 * k, 1) for k in range(13)], "fx_levels": [round(0.1 * k, 1) for k in range(13)], "months": [6, 33], "onset_month": 3},
    "story_policies": ["PASS", "CAP_060", "CAP_100", "ADAPTIVE", "PASS_SAFE", "CAP_100_SAFE"], "story_bob": 3 * BN,
    "note": "Limits, tolerances, policies and amounts were fixed after trials on the TUNING stream only (experiments/s11/TUNING.md) and before any DESIGN path of this plan was run. The FX_OBSERVED paths are the accepted S08 follow-up's and were seen in the trials",
}

if __name__ == "__main__":
    out = Path(__file__).with_name("frontier.json")
    out.write_text(json.dumps(PLAN, indent=1, ensure_ascii=False) + "\n")
    print(out)
