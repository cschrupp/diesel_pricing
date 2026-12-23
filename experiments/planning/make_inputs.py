"""Writes ``planning.json``. Deterministic: ``uv run python experiments/planning/make_inputs.py``."""

import json
from pathlib import Path

BN = 1e9
S11 = json.loads(Path("experiments/s11/frontier.json").read_text())
from_s11 = {p["policy_id"]: p for p in S11["policies"]}


def variant(of: str, pid: str, title: str, *, cap: str | None = None, down: str | None = None, average: int | None = None) -> dict:
    p = json.loads(json.dumps(from_s11[of]))
    p |= {"policy_id": pid, "title": title}
    if cap:
        p["controller"]["cap"] = {"up_abs": cap, "down_abs": down or cap}
    if average:
        p["average_months"] = average
    return p


POLICIES = [from_s11[k] for k in ("PASS", "CAP_060", "CAP_100", "PASS_SAFE", "CAP_060_SAFE", "CAP_100_SAFE", "CAP_150_SAFE", "AVERAGE_4M_SAFE", "CORRIDOR_SAFE")] + [
    # New: slower rules, tried because a producer wants a price that is easy to plan
    variant("CAP_060_SAFE", "CAP_030_SAFE", "Cap 0.30 with the safety valve", cap="0.30"),
    variant("CAP_060_SAFE", "CAP_060_DOWN_100_SAFE", "Cap 0.60 up and 1.00 down, with the safety valve", cap="0.60", down="1.00"),
    variant("AVERAGE_4M_SAFE", "AVERAGE_6M_SAFE", "Six-month average with the safety valve", average=6),
    variant("AVERAGE_4M_SAFE", "AVERAGE_12M_SAFE", "Twelve-month average with the safety valve", average=12),
    variant("CAP_060_SAFE", "AVERAGE_6M_CAP_060_SAFE", "Six-month average, cap 0.60, with the safety valve", average=6),
]


def border(threshold: float, slope: float = 1.5, price: float = 1.56, follows: float = 1.0) -> dict:
    return {"neighbour_usd_per_l": price, "follows": follows, "threshold": threshold, "slope": slope, "most": 0.30}


def shrink(drop: float, months: int = 12) -> dict:
    return {"drop": drop, "months": months, "recovery_months": 6}


def case(cid: str, title: str, **more) -> dict:
    return {"case_id": cid, "title": title, **more}


GRADUAL = border(0.0, slope=0.4)
CASES = [
    case("ORDINARY", "Ordinary years"),
    case("FAT_TAILS", "Sudden large moves in diesel and the dollar", condition="FAT_TAILS"),
    case("WAR", "War: diesel +30% for six months", overlay="WAR_ONLY"),
    case("DOLLARS", "Dollar shortage", overlay="SHORTAGE_ONLY"),
    case("BOTH", "War and dollar shortage together", overlay="LINKED"),
    case("RECESSION_5", "Recession: 5% less diesel needed for a year", contraction=shrink(0.05)),
    case("RECESSION_10", "Recession: 10% less for a year", contraction=shrink(0.10)),
    case("RECESSION_20_LONG", "Deep recession: 20% less for two years", contraction=shrink(0.20, 24)),
    case("BORDER_GRADUAL", "Border: 4% of the need leaves for every 10 points of gap", border=GRADUAL),
    case("BORDER_10", "Border: starts at a 10% gap, 30% of the need leaves at 30%", border=border(0.10)),
    case("BORDER_20", "Border: starts at a 20% gap, 30% leaves at 40%", border=border(0.20)),
    case("BORDER_30", "Border: starts at a 30% gap, 30% leaves at 50%", border=border(0.30)),
    case("BORDER_PERU", "Border: the neighbour is Peru, much dearer; gradual", border=border(0.0, 0.4, 1.95)),
    case("BORDER_NEIGHBOURS_HOLD", "Border: starts at 10%, neighbours keep their price fixed in dollars", border=border(0.10, follows=0.0)),
    case("DOLLARS_RECESSION_10", "Dollar shortage and recession of 10%", overlay="SHORTAGE_ONLY", contraction=shrink(0.10)),
    case("BOTH_BORDER_GRADUAL", "War, dollar shortage and gradual border", overlay="LINKED", border=GRADUAL),
    case("BOTH_BORDER_10", "War, dollar shortage and border from a 10% gap", overlay="LINKED", border=border(0.10)),
    case("BOTH_BORDER_20", "War, dollar shortage and border from a 20% gap", overlay="LINKED", border=border(0.20)),
    case("EVERYTHING", "War, dollar shortage, recession of 10% and border from a 10% gap", overlay="LINKED", contraction=shrink(0.10), border=border(0.10)),
]

PLAN = {
    "schema_version": 1, "plan_id": "S11_PLANNING", "title": "S11 follow-up: planning ahead, a recession and the borders",
    "base_plan": "experiments/s11/frontier.json", "seeds": {"root": 20261224}, "namespace": "DESIGN", "paths": 5000, "setting": S11["setting"],
    "contributions_bob": [x * BN for x in (0.5, 1, 1.5, 2, 3, 4, 6)], "policies": POLICIES, "suggested": "CAP_100_SAFE", "suggested_bob": 3 * BN, "cases": CASES,
    "horizons": [3, 6, 12], "main_horizon": 6, "limits": S11["limits"], "rank": {"unserved_share": 0.002, "range_80": 0.04, "average_price": 0.25, "big_rises": 0.1},
    "orders": {"PLANNING_FIRST": ["SHORTAGES", "PLANNING", "PRICE", "JUMPS"], "JUMPS_FIRST": ["SHORTAGES", "JUMPS", "PLANNING", "PRICE"], "PRICE_FIRST": ["SHORTAGES", "PRICE", "PLANNING", "JUMPS"]},
    "unseen_border": "BORDER_GRADUAL",
    "evidence_class": "ASSUMPTION",
    "sources": {
        "setting": "As in S11. The owner called need, price response and credit reasonable on 2026-12-23",
        "neighbours": "Mean of Argentina 1.55-1.59, Brazil 1.24-1.35, Chile 1.51-1.52, Paraguay 1.44-1.51 and Peru 1.94-1.99 USD/L, press, November 2026 "
                      "(eldiario.net and abyayala.tv.bo, 24 Nov 2026): 1.56. Peru alone 1.95",
        "border_slope": "S. M. Medinaceli, Removing Fuel Subsidies (2026), as reported by eldeber.com.bo on 21 Sep 2026: diesel sales grew 2.6% for each USD 0.10 of gap with Peru. "
                        "USD 0.10 is 6.4% of 1.56, so 0.4 for each unit of gap. UDAPE (2025) also finds that diesel demand follows the relative price across the border",
        "border_most": "ANH director: about 30% of subsidized fuel, 'not official data' (correodelsur.com, 19 Nov 2025). The hydrocarbons minister later said just under half (eju.tv, 6 Jan 2026)",
        "border_threshold": "Unknown. Tested at 0, 10, 20 and 30%",
        "contraction": "IMF: GDP -3.0% in 2026 and -1.5% in 2027 (correodelsur.com, 14 Oct 2026). UDAPE (2025, table 1): diesel moves 1.56% for each 1% of GDP per person. "
                       "That gives about 5%; 10 and 20% are harder cases",
    },
}

Path("experiments/planning/planning.json").write_text(json.dumps(PLAN, indent=1, ensure_ascii=False) + "\n")
