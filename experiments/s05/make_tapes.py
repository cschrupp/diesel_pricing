"""Write the S05 replay tapes. Deterministic: rerunning gives byte-identical files.

    uv run python experiments/s05/make_tapes.py

Every quote is SYNTHETIC: the DS 5716 benchmark (Argus ULSD Colonial 62) is licensed and not held,
and no BCB FX series has been archived (S01). The paths are built to exercise E27–E31, not to look
like history. Cost lines other than the benchmark are the reported 30 Nov 2026 breakdown (S02).
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

D = Decimal
HERE = Path(__file__).parent
Q4 = D("0.0001")

HOLIDAYS = [
    ("2026-12-25", "Navidad"),
    ("2027-01-01", "Año Nuevo"), ("2027-01-22", "Día del Estado Plurinacional"),
    ("2027-02-08", "Carnaval"), ("2027-02-09", "Carnaval"), ("2027-03-26", "Viernes Santo"),
    ("2027-05-01", "Día del Trabajo"), ("2027-05-27", "Corpus Christi"), ("2027-06-21", "Año Nuevo Andino"),
    ("2027-08-06", "Día de la Patria"), ("2027-11-02", "Todos Santos"), ("2027-12-25", "Navidad"),
    ("2028-01-01", "Año Nuevo"), ("2028-01-22", "Día del Estado Plurinacional"),
    ("2028-02-28", "Carnaval"), ("2028-02-29", "Carnaval"), ("2028-04-14", "Viernes Santo"),
    ("2028-05-01", "Día del Trabajo"),
]
HOLIDAY_DATES = {date.fromisoformat(d) for d, _ in HOLIDAYS}

CALENDAR = {
    "calendar_id": "BO_NATIONAL_2026_2028",
    "timezone": "America/La_Paz",
    "holidays": [{"on": d, "name": n} for d, n in HOLIDAYS],
    "holidays_evidence": "ASSUMPTION",
    "holidays_source": "National holidays as usually observed (fixed dates; Carnaval, Viernes Santo and Corpus "
                       "Christi from the Easter date). Not taken from the annual official decree; regional holidays "
                       "and Monday transfers are ignored. To verify before any exact replay.",
}

BENCHMARK = {"role": "BENCHMARK", "series_id": "SYN_ULSD_BENCHMARK_D", "unit": "USD/gal", "evidence_class": "SYNTHETIC",
             "source_ref": "experiments/s05/make_tapes.py synthetic daily path standing in for ARGUS_ULSD_COLONIAL_62_D "
                           "(restricted, not held); 3.7596 USD/gal reproduces the 30 Nov 2026 benchmark 11.67 BOB/L at 11.75"}
FX = {"role": "FX", "series_id": "SYN_REFERENCE_FX_D", "unit": "BOB/USD", "evidence_class": "SYNTHETIC",
      "source_ref": "experiments/s05/make_tapes.py synthetic reference rate standing in for BCB_OFFICIAL_FX_D "
                    "(not archived)"}

_REPORTED = "U01/U02 government breakdown, 30 Nov 2026 (experiments/s02/sheets/gov_2026_11_30.json) [R06]"
TEMPLATE = {
    "template_id": "GOV_2026_11_30_EX_BENCHMARK",
    "grade": "diesel (ULSD reference)",
    "delivery_point": "Bolivia, pump-price build-up as reported",
    "components": [
        {"component_id": "GOV_PREMIUM", "category": "PREMIUM", "amount": "1.96", "unit": "BOB/L",
         "evidence_class": "REPORTED_CLAIM", "source_ref": _REPORTED,
         "note": "Held in BOB/L as reported; does not move with FX (simplification, see README)."},
        {"component_id": "GOV_FREIGHT", "category": "FREIGHT", "amount": "1.62", "unit": "BOB/L",
         "evidence_class": "REPORTED_CLAIM", "source_ref": _REPORTED},
        {"component_id": "GOV_IMPORT", "category": "IMPORT_COSTS", "amount": "0.36", "unit": "BOB/L",
         "evidence_class": "REPORTED_CLAIM", "source_ref": _REPORTED,
         "includes": ["STORAGE", "INSPECTION", "FINANCING", "CUSTOMS", "OTHER_LOCAL"]},
        {"component_id": "GOV_MARGIN", "category": "MARGIN", "amount": "0.80", "unit": "BOB/L",
         "evidence_class": "REPORTED_CLAIM", "source_ref": _REPORTED},
    ],
    "tax_rule": json.loads((HERE.parent / "s02/sheets/gov_2026_11_30.json").read_text())["tax_rule"],
    "source_note": "S02 GOV_2026_11_30 lines without the benchmark; the benchmark line comes from each decision.",
}

INITIAL = {"price_bob_per_l": "18.86", "reference_benchmark_usd_per_gal": "3.7596", "evidence_class": "REPORTED_CLAIM",
           "source_ref": "ANH notice 30 Nov 2026, Bs 18.86/L (ANH_NOTICE_2026_11_30, R06); reference benchmark is the "
                         "synthetic calibration value"}

MONTHLY = {"kind": "MONTHLY", "cutoff_local_time": "12:00:00", "publication_local_time": "18:00:00",
           "cutoff_days_before_effective": 7, "roll": "PRECEDING", "min_notice_days": 7}
DAILY = {"kind": "TRIGGER_DAILY", "cutoff_local_time": "12:00:00", "publication_local_time": "18:00:00",
         "effective_lag_days": 1}


def weekdays(a: date, b: date):
    d = a
    while d <= b:
        if d.weekday() < 5:
            yield d
        d += timedelta(days=1)


def bench_quote(d: date, v: Decimal, vintage: str = "v1", released: str | None = None) -> dict:
    return {"role": "BENCHMARK", "period": d.isoformat(), "value": str(v.quantize(Q4)),
            "available_at": released or f"{(d + timedelta(days=1)).isoformat()}T12:00:00Z", "vintage": vintage}


def fx_quotes(a: date, b: date, rate) -> list[dict]:
    return [{"role": "FX", "period": d.isoformat(), "value": str(rate(d)), "available_at": f"{d.isoformat()}T22:00:00Z",
             "vintage": "v1"} for d in weekdays(a, b) if d not in HOLIDAY_DATES]


def wiggle(k: int) -> Decimal:
    return D((k * 37) % 23 - 11) / D(1000)


def version(vid: str, adopted: str, effective: str, *, window="LAST_N_QUOTES", n=None, min_quotes=None,
            lookback: int, fx_n=1, age=7, stale="HOLD_PRIOR", fallbacks=1, trigger=None, inclusive=None,
            legal="ASSUMED", instruments=(), note="") -> dict:
    v = {"version_id": vid, "adopted_at": adopted, "effective_from": effective, "legal_status": legal,
         "instrument_ids": list(instruments), "window": window, "max_lookback_days": lookback, "fx_quotes": fx_n,
         "max_quote_age_days": age, "stale_rule": stale, "max_fallback_epochs": 0 if stale == "BLOCK" else fallbacks,
         "note": note}
    if n is not None:
        v["n_quotes"] = n
    if min_quotes is not None:
        v["min_quotes"] = min_quotes
    if trigger is not None:
        v |= {"trigger_pct": trigger, "trigger_inclusive": inclusive, "trigger_status": "ASSUMED"}
    return v


def p03(n: int, lookback: int, adopted="2026-11-20T15:00:00Z", effective="2026-12-01", **kw) -> dict:
    return {"policy_id": f"P03_MA{n}", "family": "P03_MOVING_AVERAGE",
            "title": f"Monthly price from the mean of the last {n} benchmark quotes known at cutoff",
            "schedule": MONTHLY | kw.pop("schedule", {}),
            "versions": [version(f"P03_MA{n}.V1", adopted, effective, n=n, lookback=lookback, **kw)]}


P01_NOTE = ("Proxy of the reported RM 177-2026 rule: 7-quote moving average, ±5% trigger. Trigger basis, "
            "threshold inclusion, notice and FX averaging (DS 5741) are assumptions; RAN 0050 N unspecified.")
P01_INSTRUMENTS = ("DS_5716", "DS_5741", "RM_177_2026")


def p01(pid: str, *, inclusive: bool, fx_n: int, lookback=21, age=5, fallbacks=3, requested="PROXY",
        extra_versions=()) -> dict:
    return {"policy_id": pid, "family": "P01_ANH", "requested_label": requested, "exact_target": "P01_ANH_REPLAY",
            "title": f"ANH rule {'exact replay' if requested == 'EXACT' else 'proxy'}: MA7 with "
                     f"{'≥' if inclusive else '>'}5% trigger, daily evaluation",
            "schedule": DAILY,
            "versions": [version(f"{pid}.V1", "2026-11-20T15:00:00Z", "2026-12-01", n=7, lookback=lookback, fx_n=fx_n,
                                 age=age, fallbacks=fallbacks, trigger="0.05", inclusive=inclusive,
                                 instruments=P01_INSTRUMENTS, note=P01_NOTE), *extra_versions]}


def tape(tid, title, start, end, quotes, policies, note) -> dict:
    return {"schema_version": 1, "tape_id": tid, "title": title, "start": start, "end": end, "calendar": CALENDAR,
            "benchmark": BENCHMARK, "fx": FX, "quotes": quotes, "template": TEMPLATE, "initial": INITIAL,
            "policies": policies, "source_note": note}


ORACLE = {"policy_id": "P00_ORACLE", "family": "P00_ORACLE",
          "title": "Same-day realized economic price (infeasible information, bound only)"}


def baseline() -> dict:
    qs = []
    for k, d in enumerate(weekdays(date(2026, 8, 3), date(2027, 6, 30))):
        shock = D("1.25") if date(2027, 2, 15) <= d <= date(2027, 3, 31) else D("1.10") if d >= date(2027, 4, 1) else D(1)
        qs.append(bench_quote(d, D("3.7596") * (1 + wiggle(k)) * shock))
    jan15 = next(q for q in qs if q["period"] == "2027-01-15")
    qs.append(bench_quote(date(2027, 1, 15), D(jan15["value"]) * D("1.04"), "v2", "2027-02-10T12:00:00Z"))
    qs += fx_quotes(date(2026, 8, 3), date(2027, 6, 30), lambda d: "12.4000" if d >= date(2027, 3, 1) else "11.7500")
    v2 = version("P01_ANH_PROXY.V2", "2027-03-10T15:00:00Z", "2027-04-15", n=7, lookback=21, fx_n=1, age=5,
                 fallbacks=3, trigger="0.05", inclusive=True, instruments=("DS_5716", "DS_5764", "RM_177_2026"),
                 note="Prospective change: DS 5764 reported to drop the FX averaging period (latest rate only).")
    pols = [ORACLE, p01("P01_ANH_PROXY", inclusive=True, fx_n=7, extra_versions=(v2,)),
            p01("P01_ANH_EXACT", inclusive=True, fx_n=7, requested="EXACT"),
            {"policy_id": "P02_MONTHLY", "family": "P02_MONTHLY_PASS_THROUGH",
             "title": "Monthly full pass-through of the prior calendar month's mean benchmark, no cap",
             "schedule": MONTHLY,
             "versions": [version("P02_MONTHLY.V1", "2026-11-20T15:00:00Z", "2026-12-01", window="PRIOR_CALENDAR_MONTH",
                                  min_quotes=15, lookback=62)]},
            p03(7, 21), p03(30, 60), p03(60, 110), p03(90, 160)]
    return tape("S05_BASELINE", "Baseline comparators, Dec 2026 to Jun 2027: +25% benchmark shock (15 Feb to 31 Mar), "
                "FX 11.75 to 12.40 (1 Mar), late revision of 15 Jan", "2026-12-01", "2027-06-30", qs, pols,
                "Synthetic. The 15 Jan 2027 benchmark is revised +4% on 10 Feb 2027 (vintage v2): decisions frozen "
                "before 10 Feb must use v1. P01 changes version on 15 Apr 2027 (adopted 10 Mar).")


def leap() -> dict:
    qs = [bench_quote(d, D("3.7596") * (1 + wiggle(k))) for k, d in enumerate(weekdays(date(2027, 8, 2), date(2028, 4, 28)))]
    qs += fx_quotes(date(2027, 8, 2), date(2028, 4, 28), lambda d: "11.7500")
    short = {"cutoff_days_before_effective": 2, "roll": "FOLLOWING", "min_notice_days": 1}
    pol_short = p03(7, 21, adopted="2027-11-15T15:00:00Z", effective="2027-12-01", schedule=short)
    pol_short["policy_id"] = "P03_MA7_SHORT_NOTICE"
    pol_short["versions"][0]["version_id"] = "P03_MA7_SHORT_NOTICE.V1"
    pol_short["title"] = "MA7, cutoff 2 days before, rolled to the following business day (counter-example)"
    pols = [p03(7, 21, adopted="2027-11-15T15:00:00Z", effective="2027-12-01"),
            {"policy_id": "P02_MONTHLY", "family": "P02_MONTHLY_PASS_THROUGH",
             "title": "Monthly full pass-through of the prior calendar month", "schedule": MONTHLY,
             "versions": [version("P02_MONTHLY.V1", "2027-11-15T15:00:00Z", "2027-12-01", window="PRIOR_CALENDAR_MONTH",
                                  min_quotes=15, lookback=62)]},
            pol_short]
    return tape("E28_LEAP_CALENDAR", "Leap February 2028, Christmas and Carnaval cutoffs", "2027-12-01", "2028-04-30",
                qs, pols, "Synthetic flat path. Cutoffs: 1 Jan 2028 nominal 25 Dec (holiday, Saturday) rolls to 24 Dec; "
                "1 Mar 2028 nominal 23 Feb (leap February counted); 1 Apr nominal 25 Mar (Saturday) rolls to 24 Mar. "
                "The short-notice counter-example rolls 28 Feb (Carnaval) past 29 Feb (Carnaval) to 1 Mar: blocked.")


def stale() -> dict:
    qs = [bench_quote(d, D("3.7596") * (1 + wiggle(k))) for k, d in enumerate(weekdays(date(2026, 11, 2), date(2027, 6, 30)))
          if not date(2027, 3, 10) <= d <= date(2027, 4, 30)]
    qs += fx_quotes(date(2026, 11, 2), date(2027, 6, 30), lambda d: "11.7500")
    hold, block = p03(7, 21), p03(7, 21, stale="BLOCK")
    hold["policy_id"], hold["versions"][0]["version_id"] = "P03_MA7_HOLD", "P03_MA7_HOLD.V1"
    block["policy_id"], block["versions"][0]["version_id"] = "P03_MA7_BLOCK", "P03_MA7_BLOCK.V1"
    hold["title"] = "MA7, stale data: hold the price in force for at most 1 epoch"
    block["title"] = "MA7, stale data: block (no fallback)"
    pols = [hold, block, p01("P01_ANH_PROXY", inclusive=True, fx_n=1)]
    return tape("E29_STALE_DATA", "Benchmark feed missing 10 Mar to 30 Apr 2027", "2027-02-01", "2027-06-30", qs, pols,
                "Synthetic. No benchmark quote for 10 Mar to 30 Apr 2027; FX continues. The monthly hold policy holds "
                "once (1 Apr) then blocks (1 May); the block policy blocks both; the daily P01 proxy holds 3 business "
                "days then blocks until quotes resume.")


def trigger() -> dict:
    def path(d: date) -> Decimal:
        if d < date(2027, 2, 1):
            return D("4.0000")
        if d <= date(2027, 2, 9):
            return D("4.2000")
        if d < date(2027, 2, 22):
            return D("4.2042")
        return D("3.9900")
    qs = [bench_quote(d, path(d)) for d in weekdays(date(2026, 12, 1), date(2027, 3, 31))]
    qs += fx_quotes(date(2026, 12, 1), date(2027, 3, 31), lambda d: "11.7500")
    init = INITIAL | {"reference_benchmark_usd_per_gal": "4.0000"}
    pols = [p01("P01_TRIGGER_INCLUSIVE", inclusive=True, fx_n=1), p01("P01_TRIGGER_EXCLUSIVE", inclusive=False, fx_n=1),
            p01("P01_EXACT_REQUEST", inclusive=True, fx_n=1, requested="EXACT")]
    t = tape("E30_TRIGGER", "±5% trigger exactly at and beyond the threshold", "2027-01-01", "2027-03-31", qs, pols,
             "Synthetic. Benchmark 4.0000 to 29 Jan; 4.2000 (exactly +5%) for the 7 quotes 1-9 Feb; 4.2042 from 10 Feb; "
             "3.9900 (exactly -5% of 4.2000) from 22 Feb. The 7-quote mean reaches exactly +5% at the 10 Feb cutoff.")
    t["initial"] = init
    return t


def invalid() -> dict[str, dict]:
    base = trigger()
    retro = json.loads(json.dumps(base))
    retro["tape_id"] = "E31_RETROACTIVE_VERSION"
    retro["policies"] = [retro["policies"][0]]
    retro["policies"][0]["versions"].append(version(
        "P01_TRIGGER_INCLUSIVE.V2", "2027-02-20T15:00:00Z", "2027-02-15", n=30, lookback=60, trigger="0.05",
        inclusive=True, note="Window changed to 30 quotes on 20 Feb, effective 15 Feb: retroactive"))
    window = json.loads(json.dumps(base))
    window["tape_id"] = "E31_UNFIXED_WINDOW"
    window["policies"] = [p03(45, 90)]
    oracle = json.loads(json.dumps(base))
    oracle["tape_id"] = "E31_ORACLE_WITH_CALENDAR"
    oracle["policies"] = [ORACLE | {"schedule": MONTHLY}]
    return {"retroactive_version.json": retro, "unfixed_window.json": window, "oracle_with_calendar.json": oracle}


def main() -> None:
    out = HERE / "tapes"
    out.mkdir(exist_ok=True)
    for name, t in (("baseline.json", baseline()), ("e28_leap_calendar.json", leap()), ("e29_stale_data.json", stale()),
                    ("e30_trigger.json", trigger())):
        (out / name).write_text(json.dumps(t, indent=1, ensure_ascii=False) + "\n")
    inv = HERE / "invalid"
    inv.mkdir(exist_ok=True)
    for name, t in invalid().items():
        (inv / name).write_text(json.dumps(t, indent=1, ensure_ascii=False) + "\n")
    plan = {"schema_version": 1, "plan_id": "S05_REPLAY", "catalogue": "data/catalogue/catalogue.json",
            "title": "S05 decision calendar and baseline comparators (E27-E31), synthetic quotes",
            "tapes": ["tapes/baseline.json", "tapes/e28_leap_calendar.json", "tapes/e29_stale_data.json",
                      "tapes/e30_trigger.json"]}
    (HERE / "replay.json").write_text(json.dumps(plan, indent=2) + "\n")


if __name__ == "__main__":
    main()
