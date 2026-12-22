"""Write the follow-up plan: S08 with exchange-rate conditions fitted to observed USDT/BOB. Deterministic.

    uv run python experiments/s08/fx_history/make_plan.py

Everything except the exchange-rate conditions, the horizon, the stress tapes and the replayed conditions is the
S08 plan. BASE, FX_NO_QUOTA and FX_V01 are repeated as references, on the same shocks as the new conditions.

Horizon: 36 months only. 28 observed months cannot support ten years: a trial of the fitted states over 120 months
took some paths below 1 BOB/USD, which the contracts refuse. Shorter paths draw different shocks, so the repeated
conditions agree with the S08 evidence within sampling error, not digit by digit.
"""

from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path

HERE = Path(__file__).parent
_spec = importlib.util.spec_from_file_location("s08_make_inputs", HERE.parent / "make_inputs.py")
s08 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(s08)

FIT = json.loads((HERE / "fx_fit.json").read_text())
STATES = list(FIT["states"])
CRISIS_QUOTA = 6_000_000  # the S08 crisis quota: still an ASSUMPTION


def regimes(quota_when_rising: int | None = None) -> dict:
    """Three observed states. Paths start CALM, as the last observed months are.

    The counts alone would imply a long-run rise of about 1% a month (0.27% was observed), an artefact of
    27 transitions. As with diesel returns in S08, the long-run trend is removed: every state moves down by it.
    """
    t = [[FIT["transition_counts"][a][b] / sum(FIT["transition_counts"][a].values()) for b in STATES] for a in STATES]
    share = [1 / len(STATES)] * len(STATES)
    for _ in range(1000):
        share = [sum(share[i] * t[i][j] for i in range(len(STATES))) for j in range(len(STATES))]
    trend = sum(p * FIT["states"][s]["mean"] for p, s in zip(share, STATES))
    rows = [{"name": s, "monthly_drift": round(FIT["states"][s]["mean"] - trend, 6), "monthly_vol": FIT["states"][s]["sd"]} for s in STATES]
    if quota_when_rising is not None:
        rows[STATES.index("RISE")]["daily_usd_quota"] = quota_when_rising
    return {"kind": "REGIME", "regimes": rows, "transition": t, "diesel_correlation": 0.3}


VOL = {"kind": "LOGNORMAL", "annual_drift": 0.0, "annual_vol": round(FIT["monthly_log_change"]["sd"] * math.sqrt(12), 6),
       "diesel_correlation": 0.3}
KEEP = ("BASE", "FX_NO_QUOTA", "FX_V01")
CONDITIONS = [c for c in s08.CONDITIONS if c["condition_id"] in KEEP] + [
    s08.cond("OBS_VOLATILITY", "Observed USDT/BOB monthly spread, no trend, months independent; USD always available", fx=VOL),
    s08.cond("OBS_REGIMES", "Observed calm, falling and rising months with their persistence; USD always available", fx=regimes()),
    s08.cond("OBS_REGIMES_QUOTA", "As OBS_REGIMES, with the assumed crisis quota in rising months", fx=regimes(CRISIS_QUOTA)),
    s08.cond("OBS_REGIMES_INDEPENDENT", "As OBS_REGIMES, unrelated to diesel", fx=regimes() | {"diesel_correlation": 0.0}),
]


def stress() -> list[dict]:
    level = list(FIT["monthly_mean_bob_per_usdt"].values())
    n = len(level) - 1
    path = [{"from_month": i, "to_month": None if i == n else i, "fx": round(v / level[0], 6)} for i, v in enumerate(level) if i]
    return [
        {"tape_id": "USDT_2024_2026", "title": "Shape of USDT/BOB, August 2024 to December 2026, then flat", "months": 37, "steps": path,
         "note": "Observed offers rescaled to the starting rate, diesel fixed. One past path, no probability."},
        {"tape_id": "RATE_RELEASE_2026", "title": "BOB/USD +40% from month 4, for good", "months": 37, "steps": [{"from_month": 4, "fx": 1.4}],
         "note": "Size of the official move from 6.96 to 9.73 on 26 June 2026. No probability."}]


def plan() -> dict:
    p = s08.plan()
    return p | {"start": p["start"] | {"months": 37}, "monte_carlo": p["monte_carlo"] | {"horizons_months": [36]}, "plan_id": "S08_FX_HISTORY", "title": "S08 follow-up: exchange-rate conditions fitted to observed USDT/BOB",
                "conditions": CONDITIONS, "stress": stress(),
                "exact": p["exact"] | {"conditions": ["BASE", "OBS_VOLATILITY", "OBS_REGIMES_QUOTA"]}}


if __name__ == "__main__":
    (HERE / "risk.json").write_text(json.dumps(plan(), indent=1, ensure_ascii=False) + "\n")
