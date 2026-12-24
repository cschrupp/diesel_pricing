"""Writes ``today.json``. Deterministic: ``uv run python experiments/today/make_inputs.py``."""

import json
from pathlib import Path

HERE = Path(__file__).parent
BN = 1e9


def rule(rid: str, title: str, policy: str | None = None, bn: float = 0, **more) -> dict:
    return {"rule_id": rid, "title": title, "policy": policy, "contribution_bob": bn * BN, **more}


RULES = [
    rule("TODAY", "Today's rule: 7 quotations, 5% band, no fund"),
    rule("TODAY_RATE", "Today's rule, if a move of the dollar alone also changes the price", follows_rate=True),
    rule("TODAY_4", "Today's rule with 4 quotations", quotations=4),
    rule("CAP_100_3", "Cap 1.00 a month with the valve, 3 billion", "CAP_100_SAFE", 3),
    rule("AVERAGE_6M_3", "Six-month average with the valve, 3 billion", "AVERAGE_6M_SAFE", 3),
    rule("CAP_100_1", "Cap 1.00 a month with the valve, 1 billion", "CAP_100_SAFE", 1),
]
LINKS = [
    {"link_id": "RECORDED", "title": "As in S11"},
    {"link_id": "FITTED", "title": "Never below USD 4.5 million a day", "least_usd": 4.5e6},
    {"link_id": "STEADY", "title": "Always USD 4.9 million a day", "least_usd": 4.9e6, "most_usd": 4.9e6},
    {"link_id": "FREE", "title": "Reserves never limit", "binds": False},
]


def case(cid: str, title: str, **more) -> dict:
    return {"case_id": cid, "title": title, **more}


CASES = [
    case("ORDINARY", "Ordinary years"),
    case("MEAN_REVERTING", "Ordinary years, diesel returns to its past level", condition="MEAN_REVERTING"),
    case("NOW", "Ordinary years from the prices of 22 December 2026", diesel_start=0.849, fx_start=11.71),
    case("REAL_HISTORY", "Real daily diesel prices since 2006, fixed dollar", kind="REAL_HISTORY"),
    case("WAR", "War: diesel +30% for six months", overlay="WAR_ONLY"),
    case("DOLLARS", "Dollar shortage", overlay="SHORTAGE_ONLY"),
    case("BOTH", "War and dollar shortage together", overlay="LINKED"),
    case("CRISES", "The owner's 15 crises", kind="CRISES"),
]
PLAN = {
    "schema_version": 1, "plan_id": "TODAY_RULE", "title": "Today's price rule beside the fund, with the dollar limit checked against the past",
    "base_plan": "experiments/planning/planning.json", "crises": "experiments/planning/unseen/crises.csv", "daily_prices": "experiments/today/data/gulf_ulsd_daily.csv",
    "past_dollars": "experiments/today/data/dollars_2022_2026.json", "seeds": {"root": 20261225}, "paths": 5000, "batch": 1000, "valve_every_days": 7,
    "rules": RULES, "comparator": "TODAY", "links": LINKS, "main_link": "FITTED", "cases": CASES, "horizons": [3, 6, 12], "broken_share_max": 0.01,
    "worth": {"fewer_rises": 0.5, "narrower_budget": 0.03, "months": 6, "extra_unserved_max": 0.005},
    "evidence_class": "ASSUMPTION",
    "sources": {
        "today": "ANH, 10 Dec 2026 (reduno.com.bo): mean of the last seven Argus quotations, BCB rate of the same seven dates, new price only outside a 5% band. "
                 "El Diario (5 Dec 2026) reports a cut to four, without a legal basis; tested beside it",
        "fitted": "Least squares on 2023 and 2024, in steps of USD 0.1 million: 4.5 million a day at least. 2022 and 2025 were not used to fit",
        "steady": "Mean spent on imported diesel in 2023 and 2024: USD 4.9 million a day",
        "now": "EIA Gulf Coast price and BCB rate of 22 Dec 2026",
    },
    "note": "Written before the evaluation run. Seen before: a rough test on real prices and the shortages without the reserve limit, both in the review of 24 Dec 2026, and the trials in TUNING.md",
}
(HERE / "today.json").write_text(json.dumps(PLAN, indent=1, ensure_ascii=False) + "\n")
