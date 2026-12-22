"""Write the S08 risk plan. Deterministic: rerunning gives a byte-identical file.

    uv run python experiments/s08/make_inputs.py

Conditions, sample sizes, tolerances and stress tapes were fixed here before the first full run.
Only the diesel return history is observed. Exchange-rate regimes, quotas, logistics, demand and
dependence are ASSUMPTIONS chosen to span mild to severe cases, not estimates. Controllers are the
S06 candidates; the starting costs are the 30 November 2026 breakdown in the project brief.
"""

from __future__ import annotations

import importlib.util
import json
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
_spec = importlib.util.spec_from_file_location("s06_make_tapes", HERE.parent / "s06/make_tapes.py")
s06 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(s06)

SEED_BOB = "1500000000"  # one-off treasury seed, equal to the S06 reserve target; the launch arm starts empty
MONTHS = 121  # month 0 plus ten years
# Added after the first full run: an empty fund "missed" BOB 12,000 a day because the starting price rounds down by
# 0.2 centavos. BOB 10M is about two hours of the starting daily cost of supply (BOB 115M).
MATERIAL = 10_000_000


def calendar() -> dict:
    """The S06 holiday rules applied to December 2026 to 2037; still an ASSUMPTION."""
    hol = [{"on": "2026-12-25", "name": "Navidad"}]
    for y in range(2027, 2038):
        e = s06.easter(y)
        rows = {f"{y}-{d}": n for d, n in [
            ("01-01", "Año Nuevo"), ("01-22", "Día del Estado Plurinacional"), ("05-01", "Día del Trabajo"),
            ("06-21", "Año Nuevo Andino"), ("08-06", "Día de la Patria"), ("11-02", "Todos Santos"), ("12-25", "Navidad")]}
        for k, n in [(-48, "Carnaval"), (-47, "Carnaval"), (-2, "Viernes Santo"), (60, "Corpus Christi")]:
            rows.setdefault(date.fromordinal(e.toordinal() + k).isoformat(), n)
        hol += [{"on": d, "name": n} for d, n in sorted(rows.items())]
    return s06.CALENDAR | {"calendar_id": "BO_NATIONAL_2026_2037", "holidays": hol}


# --------------------------------------------------------------------------- arms

FUND = {"funding": [s06.seed(SEED_BOB)], "settlement_lag_days": 7}
R = s06.reserve(SEED_BOB)
ARMS = [
    s06.arm("PASS_THROUGH", "Full monthly pass-through", s06.PASS, **FUND),
    s06.arm("CAP_060", "Fixed cap 0.60", s06.CAP60, **FUND),
    s06.arm("CAP_060_LEVY", "Fixed cap 0.60 with levy and refund", s06.ctl("P04_FIXED_CAP", cap=s06.cap("0.60"), reserve=R), **FUND),
    s06.arm("ADAPTIVE", "Adaptive cap by fund health", s06.ctl("P05_ADAPTIVE_CAP", bands=s06.BANDS, reserve=R), **FUND),
    s06.arm("ADAPTIVE_EMERGENCY", "Adaptive cap with the bounded +10% emergency band",
            s06.ctl("P05_ADAPTIVE_CAP", bands=s06.BANDS, reserve=R, emergency=s06.EMERGENCY), **FUND),
    s06.arm("CORRIDOR_WIDE", "Corridor 0.581-1.274 USD/L, no tariff cap", s06.ctl("P06_CORRIDOR", corridor=s06.WIDE), **FUND),
    s06.arm("CORRIDOR_AND_CAP", "Corridor 0.581-1.274 USD/L with the 0.60 cap",
            s06.ctl("P06_CORRIDOR", corridor=s06.WIDE, cap=s06.cap("0.60")), **FUND),
    s06.arm("LAUNCH_EMPTY", "Phased launch from an empty fund", s06.LAUNCH, settlement_lag_days=7),
]

# --------------------------------------------------------------------------- models

BLOCK = {"kind": "BLOCK", "block_months": 6}
T_JUMP = {"kind": "STUDENT_T", "jump_probability": 0.02, "jump_sd": 0.25}
NEED = 12_000_000  # USD a day comfortably above the 9.3M that 7M litres cost at the start


def regimes(crisis_quota: float = 6_000_000, jump: float = 0.18) -> list[dict]:
    """A freeze sells no USD. Crisis quota covers about two thirds of the starting need."""
    return [{"name": "CALM", "monthly_drift": 0.001, "monthly_vol": 0.008},
            {"name": "STRESS", "monthly_drift": 0.012, "monthly_vol": 0.025, "daily_usd_quota": NEED},
            {"name": "CRISIS", "monthly_drift": 0.010, "monthly_vol": 0.05, "entry_jump_mean": jump, "entry_jump_sd": 0.08,
             "daily_usd_quota": crisis_quota},
            {"name": "FREEZE", "monthly_drift": 0.0, "monthly_vol": 0.05, "entry_jump_mean": 0.10, "entry_jump_sd": 0.05,
             "daily_usd_quota": 0}]


MILD = [[0.970, 0.030, 0.0, 0.0], [0.150, 0.800, 0.050, 0.0], [0.0, 0.200, 0.750, 0.050], [0.0, 0.0, 0.500, 0.500]]
SEVERE = [[0.940, 0.060, 0.0, 0.0], [0.100, 0.780, 0.120, 0.0], [0.0, 0.120, 0.780, 0.100], [0.0, 0.0, 0.400, 0.600]]
REGIME = {"kind": "REGIME", "regimes": regimes(), "transition": MILD, "diesel_correlation": 0.3}
V01 = {"kind": "LOGNORMAL", "annual_drift": 0.05, "annual_vol": 0.15, "diesel_correlation": 0.3}
LOGISTICS = {"persistence": 0.9, "monthly_vol": 0.04, "diesel_correlation": 0.3}


def cond(cid: str, title: str, diesel: dict = BLOCK, fx: dict = REGIME, **kw) -> dict:
    return {"condition_id": cid, "title": title, "diesel": diesel, "fx": fx, "logistics": LOGISTICS} | kw


CONDITIONS = [
    cond("BASE", "Six-month blocks of observed returns; mild exchange-rate regimes"),
    cond("BLOCK_3", "Three-month blocks", BLOCK | {"block_months": 3}),
    cond("BLOCK_12", "Twelve-month blocks", BLOCK | {"block_months": 12}),
    cond("STATIONARY_6", "Random block lengths, six months on average", {"kind": "STATIONARY", "block_months": 6}),
    cond("MEAN_REVERTING", "Diesel returns to its historical level (log AR(1))", {"kind": "LOG_AR1", "block_months": 6}),
    cond("FAT_TAILS", "t(4) diesel returns with jumps; joint extremes with the exchange rate", T_JUMP, REGIME | {"shared_tail": True}),
    cond("TREND_KEPT", "Observed returns with their 2006-2026 trend", BLOCK | {"keep_trend": True}),
    cond("FX_FIXED", "Exchange rate fixed, USD always available", fx={"kind": "FIXED"}),
    cond("FX_V01", "The v0.1 exchange-rate model: 5% drift, 15% volatility, USD always available", fx=V01),
    cond("FX_SEVERE", "Crises and freezes more frequent and longer", fx=REGIME | {"transition": SEVERE}),
    cond("FX_NO_QUOTA", "Same exchange rates as BASE, but USD always available", ignore_quota=True),
    cond("INDEPENDENT", "Diesel and exchange rate independent", fx=REGIME | {"diesel_correlation": 0.0}),
    cond("TAIL_COUPLED", "A large diesel rise makes a worse exchange-rate regime five times likelier",
         fx=REGIME | {"worsening_multiplier": 5.0}),
    cond("DEMAND_UP", "Demand grows 3% a year", annual_demand_growth=0.03),
    cond("DEMAND_DOWN", "Demand falls 3% a year", annual_demand_growth=-0.03),
]

# --------------------------------------------------------------------------- stress tapes (unweighted)

FREEZE = [{"from_month": 4, "fx": 1.3}, {"from_month": 4, "to_month": 5, "daily_usd_quota": 0},
          {"from_month": 6, "to_month": 11, "daily_usd_quota": 6_000_000}]
SYN = "Synthetic; no probability."
REPLAY = "Observed proxy months rescaled to the starting price. Fixed exchange rate: not a past Bolivian price."
STRESS = [
    {"tape_id": "DIESEL_JUMP_PERSISTENT", "title": "Diesel +40% from month 4, for good", "months": 37,
     "steps": [{"from_month": 4, "diesel": 1.4}], "note": SYN},
    {"tape_id": "DIESEL_JUMP_TEMPORARY", "title": "Diesel +40% for six months", "months": 37,
     "steps": [{"from_month": 4, "to_month": 9, "diesel": 1.4}], "note": SYN},
    {"tape_id": "FX_JUMP_AND_FREEZE", "title": "BOB/USD +30%, no USD for two months, then rationed for six", "months": 37,
     "steps": FREEZE, "note": SYN},
    {"tape_id": "JOINT_CRISIS", "title": "The diesel jump and the exchange-rate crisis together", "months": 37,
     "steps": [{"from_month": 4, "diesel": 1.4}, *FREEZE], "note": SYN},
    {"tape_id": "TEN_YEAR_DRIFT", "title": "Diesel +5% and BOB/USD +8% a year for ten years", "months": MONTHS,
     "diesel_annual_drift": 0.05, "fx_annual_drift": 0.08, "note": SYN + " CHV-05: persistent drift."},
    {"tape_id": "FIVE_YEAR_PLATEAU", "title": "Diesel +40% from month 12 to 71, then back", "months": MONTHS,
     "steps": [{"from_month": 12, "to_month": 71, "diesel": 1.4}], "note": SYN + " CHV-05: long shift and recovery."},
    {"tape_id": "HISTORY_2007_2010", "title": "Shape of July 2007 to July 2010", "months": 37, "history_from": "2007-07-01", "note": REPLAY},
    {"tape_id": "HISTORY_2014_2017", "title": "Shape of June 2014 to June 2017", "months": 37, "history_from": "2014-06-01", "note": REPLAY},
    {"tape_id": "HISTORY_2020_2023", "title": "Shape of January 2020 to January 2023", "months": 37, "history_from": "2020-01-01", "note": REPLAY},
    {"tape_id": "HISTORY_2023_2026", "title": "Shape of August 2023 to August 2026", "months": 37, "history_from": "2023-08-01", "note": REPLAY},
]


def plan() -> dict:
    fx = 11.75
    return {
        "schema_version": 1, "plan_id": "S08_RISK", "title": "S08 joint scenarios and risk experiment (E44-E49, CHV-05)",
        "catalogue": "data/catalogue/catalogue.json", "series_id": "V01_EIA_GULF_ULSD_M_TRANSCRIBED",
        "seeds": {"root": 20261222},
        "start": {"start": "2026-12-01", "months": MONTHS, "diesel_usd_per_l": round(11.67 / fx, 6), "fx_bob_per_usd": fx,
                  "logistics_usd_per_l": round((1.96 + 1.62 + 0.36) / fx, 6), "local_bob_per_l": 0.80,
                  "litres_per_day": 7_000_000, "evidence_class": "ASSUMPTION",
                  "source_ref": "Project brief: 30 Nov 2026 cost breakdown at 11.75 BOB/USD; 7M L/day illustrative demand"},
        "calendar": calendar(), "schedule": s06.s05.MONTHLY, "tax_rule": s06.s05.TEMPLATE["tax_rule"],
        "supply": s06.SUPPLY | {"local_cost_bob_per_l": "0.80", "source_ref":
                                "S06 illustrative import programme; premium, freight and import costs are paid in USD here"},
        "arms": ARMS, "paired_with": "PASS_THROUGH", "base_condition": "BASE", "conditions": CONDITIONS,
        "monte_carlo": {"paths": 10_000, "batch": 2500, "horizons_months": [36, 120], "tail_levels": [0.95, 0.99],
                        "confidence": 0.95, "bootstrap": 500, "material_arrears_bob": MATERIAL},
        "stress": STRESS,
        "fixture": {"paths": 20_000, "months": 60, "max_standard_errors": 4.5, "tail_quantile": 0.99},
        "exact": {"conditions": ["BASE", "FAT_TAILS", "FX_SEVERE"], "months": 37, "random_paths": [0, 7777],
                  "worst_per_arm": 1, "max_money_gap_bob": 1.0},
    }


if __name__ == "__main__":
    (HERE / "risk.json").write_text(json.dumps(plan(), indent=1, ensure_ascii=False) + "\n")
