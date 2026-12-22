"""Write the S07 plan, ablation tapes and synthetic curves. Deterministic: rerunning gives byte-identical files.

    uv run python experiments/s07/make_inputs.py

The pass criteria (``retention`` and ``rule``) and every model setting were fixed here before the
first run. Observed windows are consecutive 36-month blocks from the end of the first 60 months of
training data; none was chosen for its content. Controllers and fund sizes are S06 candidates.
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

ADOPTED = "2011-05-02T15:00:00Z"
SEED = "1500000000"


def month(y: int, m: int, k: int = 0) -> date:
    a, b = divmod(y * 12 + m - 1 + k, 12)
    return date(a, b + 1, 1)


def calendar() -> dict:
    """The S06 holiday rules applied to 2011–2029; still an ASSUMPTION."""
    hol = []
    for y in range(2011, 2030):
        e = s06.easter(y)
        fixed = [("01-01", "Año Nuevo"), ("01-22", "Día del Estado Plurinacional"), ("05-01", "Día del Trabajo"),
                 ("06-21", "Año Nuevo Andino"), ("08-06", "Día de la Patria"), ("11-02", "Todos Santos"), ("12-25", "Navidad")]
        moving = [(-48, "Carnaval"), (-47, "Carnaval"), (-2, "Viernes Santo"), (60, "Corpus Christi")]
        rows = {f"{y}-{d}": n for d, n in fixed}
        for k, n in moving:
            rows.setdefault(date.fromordinal(e.toordinal() + k).isoformat(), n)
        hol += [{"on": d, "name": n} for d, n in sorted(rows.items())]
    return s06.CALENDAR | {"calendar_id": "BO_NATIONAL_2011_2029", "holidays": hol}


HISTORY = {"w_history": "1", "blend": "0.35"}
FORWARD = {"target_benchmark": "US_GULF_ULSD_SPOT", "tenor_months": [12, 24], "max_age_days": 14}
BASIS = {"from_benchmark": "NYH_ULSD_FUTURES", "to_benchmark": "US_GULF_ULSD_SPOT", "usd_per_gal": "-0.05",
         "available_at": "2026-11-20T15:00:00Z", "evidence_class": "SYNTHETIC",
         "source_ref": "experiments/s07/make_inputs.py: placeholder location basis, not estimated"}
ARMS = [
    {"arm_id": "NO_ANCHOR", "title": "S06 controller as accepted"},
    {"arm_id": "HISTORY_12", "title": "35% weight on the 12-month median", "anchor": HISTORY | {"history_months": 12}},
    {"arm_id": "HISTORY_24", "title": "35% weight on the 24-month median", "anchor": HISTORY | {"history_months": 24}},
    {"arm_id": "MODEL_24", "title": "35% weight on the AR(1) level 24 months ahead",
     "anchor": {"blend": "0.35", "w_model": "1", "model": {"model": "LOG_AR1", "horizon": 24}}},
    {"arm_id": "FORECAST_2M", "title": "Price the two-month forecast of the DIFF_AR1 challenger instead of the last month",
     "anchor": {"blend": "1", "w_model": "1", "model": {"model": "DIFF_AR1", "horizon": 2}}},
    {"arm_id": "FORWARD_MIX", "title": "35% weight on half 12-month median, half synthetic forward curve", "synthetic_only": True,
     "anchor": {"blend": "0.35", "w_history": "0.5", "w_forward": "0.5", "history_months": 12, "forward": FORWARD,
                "fallback": "HISTORY_ONLY"}},
]


def ctl(family: str, **kw) -> dict:
    return {"family": family, "adopted_at": ADOPTED} | kw


CHASSIS = [
    {"chassis_id": "CAP_060", "title": "Fixed cap 0.60",
     "controller": ctl("P04_FIXED_CAP", cap=s06.cap("0.60")), "seed_bob": SEED},
    {"chassis_id": "ADAPTIVE", "title": "Adaptive cap with levy and refund",
     "controller": ctl("P05_ADAPTIVE_CAP", bands=s06.BANDS, reserve=s06.reserve(SEED)), "seed_bob": SEED},
]


def observed(i: int) -> dict:
    a = month(2011, 6, 36 * i)
    b = date.fromordinal(month(2011, 6, 36 * (i + 1)).toordinal() - 1)
    return {"tape_id": f"OBSERVED_{a:%Y_%m}", "title": f"Proxy price {a:%b %Y} to {b:%b %Y}", "start": a.isoformat(),
            "end": b.isoformat(), "note": "Real USD proxy path, fixed FX and local costs."}


def synthetic(tid: str, title: str, months: int | None, note: str) -> dict:
    """40 flat months at 1.00, then +0.29 USD/L (+4.00 BOB/L gross) from April 2027."""
    first = month(2023, 9)
    vals = []
    for k in range(70):
        m = month(first.year, first.month, k)
        up = m >= date(2027, 4, 1) and (months is None or m < month(2027, 4, months))
        vals.append({"month": m.isoformat(), "usd_per_l": s06.SHOCK if up else s06.BASE})
    return {"tape_id": tid, "title": title, "start": "2027-01-01", "end": "2029-06-30", "values": vals,
            "curve": "curves/synthetic_returns_to_base.json", "note": note}


def curve(cid: str, *, drop: str | None = None) -> dict:
    """Settled on the 15th; 12 and 24 months after the next effective month; 1.00 USD/L once the basis is added."""
    qs = []
    for k in range(31):
        s = month(2026, 12, k)
        for tenor in (12, 24):
            c = month(s.year, s.month, 1 + tenor)
            if c.isoformat() != drop:
                qs.append({"contract_month": c.isoformat(), "settled_on": s.replace(day=15).isoformat(),
                           "available_at": f"{s:%Y-%m}-15T22:00:00Z", "usd_per_gal": "3.8354"})
    return {"curve_id": cid, "benchmark_id": "NYH_ULSD_FUTURES", "evidence_class": "SYNTHETIC",
            "source_ref": "experiments/s07/make_inputs.py: always expects a return to 1.00 USD/L. Not a market quote",
            "quotes": qs}


def main() -> None:
    tapes = {f"observed_{i + 1}.json": observed(i) for i in range(5)}
    tapes["synthetic_temporary.json"] = synthetic("SYNTHETIC_TEMPORARY", "Three months at +4.00 gross, then back", 3,
                                                  "The curve's expectation of a return is right here.")
    tapes["synthetic_persistent.json"] = synthetic("SYNTHETIC_PERSISTENT", "+4.00 gross for good", None,
                                                   "The same curve is wrong here.")
    curves = {"synthetic_returns_to_base.json": curve("SYN_RETURNS_TO_BASE"),
              "synthetic_missing_maturity.json": curve("SYN_MISSING_MATURITY", drop="2029-01-01")}
    at = {"cutoff": "2026-12-24T16:00:00Z", "effective_from": "2027-01-01"}
    full, gap = (f"curves/{n}" for n in curves)
    plan = {
        "schema_version": 1, "plan_id": "S07_FORECAST", "catalogue": "data/catalogue/catalogue.json",
        "title": "S07 rolling-origin forecasts, anchors, forward adapter and anchor ablation (E38-E43, CHV-04)",
        "forecast": {
            "series_id": "V01_EIA_GULF_ULSD_M_TRANSCRIBED",
            "release": {"day_of_next_month": 10, "hour_utc": 15, "evidence_class": "ASSUMPTION",
                        "source_ref": "Assumed: monthly averages known by the 10th of the next month. No release record archived"},
            "min_train": 60, "horizons": [1, 2, 3, 6, 12, 24],
            "baselines": ["NO_CHANGE", "MEAN_12", "SEASONAL_NAIVE", "LOG_AR1"], "challengers": ["DIFF_AR1", "EW_VOL"],
            "ew_lambda": 0.97, "tail_event_rise": 0.1,
            "retention": {"baseline": "NO_CHANGE", "decision_horizon": 2, "max_t_statistic": -1.645,
                          "coverage_80_low": 0.7, "coverage_80_high": 0.9, "coverage_horizons": [1, 2, 3, 6, 12]}},
        "anchor_history_months": [6, 12, 24], "anchor_model": {"model": "LOG_AR1", "horizon": 24},
        "anchor_targets_months": [12, 24], "forward": FORWARD,
        "measured_curve_note": "No live or historical futures curve has been acquired or licensed (R2 §7.1, R21).",
        "curve_checks": [
            {"check_id": "SYNTHETIC_COMPLETE", "curve": full, **at},
            {"check_id": "MISSING_MATURITY", "curve": gap, **at},
            {"check_id": "NO_DECLARED_BASIS", "curve": full, "with_basis": False, **at},
            {"check_id": "STALE_SETTLEMENT", "curve": full, "cutoff": "2029-07-24T16:00:00Z", "effective_from": "2029-08-01"},
            {"check_id": "BEFORE_FIRST_SETTLEMENT", "curve": full, "cutoff": "2026-11-24T16:00:00Z",
             "effective_from": "2026-12-01"},
            {"check_id": "NO_CURVE", "curve": None, **at}],
        "bands": [
            {"band_id": "TAIL_MEAN_EXPANDING", "method": "TAIL_MEAN", "tail": 6 / 22},
            {"band_id": "TAIL_MEAN_36M", "method": "TAIL_MEAN", "tail": 6 / 22, "window_months": 36},
            {"band_id": "QUANTILE_EXPANDING", "method": "QUANTILE", "tail": 0.1},
            {"band_id": "QUANTILE_36M", "method": "QUANTILE", "tail": 0.1, "window_months": 36},
            {"band_id": "EW_QUANTILE_12M", "method": "EW_QUANTILE", "tail": 0.1, "half_life_months": 12},
            {"band_id": "VOL_ADJUSTED", "method": "VOL_ADJUSTED", "z": 1.2816},
            {"band_id": "FORWARD_ANCHORED", "method": "FORWARD_ANCHORED"}],
        "late_origins": 48,
        "ablation": {
            "calendar": calendar(), "schedule": s06.s05.MONTHLY, "tax_rule": s06.s05.TEMPLATE["tax_rule"],
            "fx_bob_per_usd": "12.00", "other_net_bob_per_l": "3.66", "demand": s06.DAILY_VOLUME, "basis": BASIS,
            "chassis": CHASSIS, "arms": ARMS, "tapes": [f"tapes/{n}" for n in tapes],
            "rule": {"min_windows_steadier": 4, "min_windows_not_costlier": 4, "max_prefunding_ratio": "1.10",
                     "persistent_tape": "SYNTHETIC_PERSISTENT"}},
    }
    for folder, items in (("tapes", tapes), ("curves", curves)):
        (HERE / folder).mkdir(exist_ok=True)
        for name, t in items.items():
            (HERE / folder / name).write_text(json.dumps(t, indent=1, ensure_ascii=False) + "\n")
    (HERE / "forecast.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
