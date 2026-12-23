"""Write the storage study plan. Deterministic: run it again and nothing changes."""

import json
from pathlib import Path

crisis = ["ORDINARY", "LINKED"]
plan = {
    "schema_version": 1, "plan_id": "STORAGE_REFILL", "title": "Refill timing and tank storage (owner's question of 2026-12-23, before S11)",
    "geo_plan": "experiments/s08_geo/geo.json", "months": 36, "paths": 10000, "pricing_rule": "PASS_THROUGH", "condition": "BASE",
    "opening_days": 5, "sizes": [5, 10, 15, 20, 30, 45, 60, 90],
    "rules": ["STEADY", "CHEAP", "DOLLARS", "WARNING", "CHEAP_OR_WARNING", "PLANNER"],
    "terms": {"floor_days": 10, "average_months": 12, "cheap_below": 0.95, "dear_above": 1.05, "plentiful_musd": 500.0, "warning_musd": 600.0,
              "warning_fx_rise": 0.03, "warning_months": 12, "flexible_share": 0.5},
    "onset_months": [3, 9, 15, 21], "crisis_months": 6,
    "scenarios": [{"scenario_id": "ORDINARY", "title": "Ordinary paths", "overlay_id": "ORDINARY"},
                  {"scenario_id": "WAR", "title": "War for six months", "overlay_id": "WAR_ONLY"},
                  {"scenario_id": "SHORTAGE", "title": "Dollar shortage for six months", "overlay_id": "SHORTAGE_ONLY"},
                  {"scenario_id": "LINKED", "title": "War and dollar shortage together", "overlay_id": "LINKED"}],
    "variants": [
        {"variant_id": "MEAN_REVERTING", "title": "Diesel drifts back to its usual level", "condition": "MEAN_REVERTING", "scenarios": crisis},
        {"variant_id": "CAP_060", "title": "Pump price with the fixed 0.60 cap", "pricing_rule": "CAP_060", "scenarios": crisis},
        {"variant_id": "ADAPTIVE", "title": "Pump price with the adaptive cap", "pricing_rule": "ADAPTIVE", "scenarios": crisis},
        {"variant_id": "SLOW_FILL", "title": "Orders can change by 20%, not 50%", "flexible_share": 0.2, "scenarios": ["LINKED"]},
        {"variant_id": "FAST_FILL", "title": "Orders can change by 100%", "flexible_share": 1.0, "scenarios": ["LINKED"]},
        {"variant_id": "EARLY_RATIONING", "title": "Dollars are rationed earlier (from USD 700M)", "reserve_map": "EARLY", "scenarios": ["LINKED"]},
        {"variant_id": "LATE_RATIONING", "title": "Dollars are rationed later (from USD 250M)", "reserve_map": "LATE", "scenarios": ["LINKED"]}],
    "variant_sizes": [5, 10, 30, 60], "planner_lost_litre_usd": 5.0,
    "costs": {"finance_rate": 0.10, "build_usd_per_m3": [150.0, 324.0, 500.0], "life_years": 25, "operate_usd_per_m3_year": 13.0, "existing_m3": [85289.0, 105289.0],
              "evidence_class": "ASSUMPTION",
              "source_ref": "Middle building cost: Senkata 2023, USD 11.65M for 36,000 m3 of diesel and gasoline tanks (infodiez.com, 11 July 2023). Low: about the top of the "
                            "IEA 2018 range for very large terminals, EUR 110-150/m3 (Costs and Benefits of Emergency Stockholding, p. 14). High: assumed. Operation: IEA, EUR "
                            "10-12.5/m3 a year. Existing: per-tank list of YPFB Logistica read 2026-12-22, 85,289 m3 of diesel tanks in operation; high adds the 20,000 m3 "
                            "built at Senkata, which the list does not seem to include. Finance rate as in S10"},
    "adoption": {"at_days": 30, "cheaper_conditions": ["BASE", "MEAN_REVERTING"], "max_extra_unserved": 0.005},
    "size_case": {"years_between_crises": [5, 10, 20, 40], "lost_litre_usd": [0.5, 1.0, 2.0, 5.0], "central_years": 10, "central_usd": 2.0},
    "credit": {"limits_musd": [300.0, 500.0, 800.0], "used_shares": [0.0, 0.5, 1.0], "term_days": 120, "central_musd": 500.0, "size_days": [10, 30], "scenarios": crisis,
               "evidence_class": "ASSUMPTION",
               "source_ref": "Press reports, no contract seen. 500: revolving line of Trafigura with YPFB, some tenders missed because it was in use (El Deber, 17 November 2026). "
                             "120 days: Hydrocarbons minister, June 2026. 800: about what YPFB's president said was owed to Trafigura and Vitol together (El Post, 31 August "
                             "2026), diesel share unknown. 300: a smaller diesel share, assumed. No limit for Vitol was found"},
}
Path(__file__).with_name("storage.json").write_text(json.dumps(plan, indent=1) + "\n")
