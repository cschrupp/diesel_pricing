"""Write the S06 control tapes. Deterministic: rerunning gives byte-identical files.

    uv run python experiments/s06/make_tapes.py

Every cost path is SYNTHETIC and built to exercise E32–E37, CHV-02 and CHV-03, not to look like
history. Net cost = reference (USD/L) × FX + other. The base case is 1.00 × 12.00 + 3.66 = 15.66
BOB/L net, 18.00 gross with 13% inclusive VAT; +0.29 USD/L is +3.48 net, exactly +4.00 gross.
Controller parameters are candidates from the project brief and R2 §10, not calibrated values.
"""

from __future__ import annotations

import importlib.util
import json
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
_spec = importlib.util.spec_from_file_location("s05_make_tapes", HERE.parent / "s05/make_tapes.py")
s05 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(s05)

BASE, SHOCK = "1.00", "1.29"
ADOPTED = "2026-11-20T15:00:00Z"
SRC = "experiments/s06/make_tapes.py deterministic challenge path (R2 §10.2)"


def easter(y: int) -> date:
    a, b, c = y % 19, y // 100, y % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * k) // 451
    month, day = divmod(h + k - 7 * m + 114, 31)
    return date(y, month, day + 1)


def calendar() -> dict:
    """The S05 national list extended to 2030 by the same rules; still an ASSUMPTION."""
    hol = [{"on": "2026-12-25", "name": "Navidad"}]
    for y in range(2027, 2031):
        e = easter(y)
        fixed = [("01-01", "Año Nuevo"), ("01-22", "Día del Estado Plurinacional"), ("05-01", "Día del Trabajo"),
                 ("06-21", "Año Nuevo Andino"), ("08-06", "Día de la Patria"), ("11-02", "Todos Santos"),
                 ("12-25", "Navidad")]
        moving = [(-48, "Carnaval"), (-47, "Carnaval"), (-2, "Viernes Santo"), (60, "Corpus Christi")]
        rows = [(f"{y}-{d}", n) for d, n in fixed] + [((e + timedelta(days=k)).isoformat(), n) for k, n in moving]
        hol += [{"on": d, "name": n} for d, n in sorted(rows)]
    return s05.CALENDAR | {"calendar_id": "BO_NATIONAL_2026_2030", "holidays": hol}


CALENDAR = calendar()


def point(on: str, ref: str, known: str | None = None, fx: str = "12.00", other: str = "3.66") -> dict:
    """``known`` is the release day (default: 20 days ahead, i.e. announced); 11:00 La Paz."""
    release = known or (date.fromisoformat(on) - timedelta(days=20)).isoformat()
    return {"effective_on": on, "reference_usd_per_l": ref, "fx_bob_per_usd": fx, "other_net_bob_per_l": other,
            "available_at": f"{release}T15:00:00Z"}


def path(end: str, *points: dict, start: str = "2026-12-01") -> dict:
    return {"source": "DECLARED", "start": start, "end": end, "calendar": CALENDAR, "schedule": s05.MONTHLY,
            "tax_rule": s05.TEMPLATE["tax_rule"], "initial_price_bob_per_l": "18.00",
            "points": [point(start, BASE, "2026-11-20"), *points], "evidence_class": "SYNTHETIC", "source_ref": SRC}


MONTHLY_VOLUME = {"litres_per_month": 210_000_000, "evidence_class": "ASSUMPTION",
                  "source_ref": "R2 §4.3 illustrative 210M L/month (7M L/day × 30)"}
DAILY_VOLUME = {"litres_per_day": 7_000_000, "evidence_class": "ASSUMPTION",
                "source_ref": "Project brief: 7M L/day illustrative demand"}
SUPPLY = {"cargo_every_days": 5, "lead_time_days": 20, "buffer_days": 10, "storage_capacity_l": 400_000_000,
          "opening_cash_bob": "700000000", "local_cost_bob_per_l": "1.16", "evidence_class": "ASSUMPTION",
          "source_ref": "Illustrative import programme: prepaid cargoes every 5 days, 20 days' lead, 10 days' buffer; "
                        "importer working capital BOB 700M; local cost 0.36 + 0.80 BOB/L (30 Nov 2026 breakdown)"}


def cap(up: str | None = None, down: str | None = None, *, rel: str | None = None, down_rel: str | None = None) -> dict:
    c = {"up_abs": up, "down_abs": down or up, "up_rel": rel, "down_rel": down_rel or rel}
    return {k: v for k, v in c.items() if v is not None}


def ctl(family: str, **kw) -> dict:
    return {"family": family, "adopted_at": ADOPTED} | kw


def reserve(target: str, *, lo: str = "0.10", hi: str = "0.25", months: int = 12, refund: str = "0.25") -> dict:
    return {"target_bob": target, "levy_min": lo, "levy_max": hi, "recovery_months": months, "refund_max": refund}


def seed(amount: str, on: str = "2026-12-01") -> dict:
    return {"on": on, "amount_bob": amount, "authorization": "Scenario: explicit one-off treasury transfer (D10)"}


def arm(aid: str, title: str, controller: dict, **fund) -> dict:
    return {"arm_id": aid, "title": title, "controller": controller, "fund": fund}


def tape(tid: str, title: str, p: dict, demand: dict, arms: list[dict], note: str, supply: dict | None = None) -> dict:
    t = {"schema_version": 1, "tape_id": tid, "title": title, "path": p, "demand": demand, "arms": arms,
         "source_note": note}
    return t | {"supply": supply} if supply else t


# Brief §6: caps by fund health. Below 25% the brief says "≥1.50"; a published limit needs a number, so 1.50.
BANDS = [{"band_id": "HEALTH_80", "min_health": "0.80", "cap": cap("0.60")},
         {"band_id": "HEALTH_50", "min_health": "0.50", "cap": cap("0.80")},
         {"band_id": "HEALTH_25", "min_health": "0.25", "cap": cap("1.00")},
         {"band_id": "HEALTH_LOW", "min_health": None, "cap": cap("1.50")}]
EMERGENCY = {"up_rel": "0.10", "max_consecutive": 2, "max_uses": 3, "window_decisions": 12,
             "authority": "a published emergency rule (scenario; legal authority to be verified)"}
TARGET = "1500000000"
PHASES = [{"phase_id": "PHASE_1_WIDE", "enter_at_bob": "0", "leave_below_bob": "0", "cap": cap("2.00")},
          {"phase_id": "PHASE_2_MEDIUM", "enter_at_bob": "400000000", "leave_below_bob": "200000000",
           "min_decisions_before": 3, "cap": cap("1.20")},
          {"phase_id": "PHASE_3_TIGHT", "enter_at_bob": "1000000000", "leave_below_bob": "600000000",
           "min_decisions_before": 3, "cap": cap("0.60")}]
PASS = ctl("P02_PASS_THROUGH")
CAP60 = ctl("P04_FIXED_CAP", cap=cap("0.60"))
ADAPTIVE = ctl("P05_ADAPTIVE_CAP", bands=BANDS, reserve=reserve(TARGET))
LAUNCH = ctl("P11_LAUNCH", phases=PHASES, reserve=reserve(TARGET))
WIDE = {"lower_usd_per_l": "0.581", "upper_usd_per_l": "1.274"}
MIDDLE = {"lower_usd_per_l": "0.65", "upper_usd_per_l": "1.10"}
NARROW = {"lower_usd_per_l": "0.70", "upper_usd_per_l": "0.95"}


def e32() -> dict:
    arms = [arm("PASS_THROUGH", "Full monthly pass-through", PASS),
            arm("CAP_060_EXACT_SEED", "Cap 0.60, seed equal to the analytic bound", CAP60, funding=[seed("2082780000")]),
            arm("CAP_060_ONE_CENT_SHORT", "Cap 0.60, seed one centavo below the bound", CAP60,
                funding=[seed("2082779999.99")]),
            arm("CAP_030", "Cap 0.30, seed equal to its bound", ctl("P04_FIXED_CAP", cap=cap("0.30")),
                funding=[seed("4512690000")]),
            arm("CAP_100", "Cap 1.00, seed equal to its bound", ctl("P04_FIXED_CAP", cap=cap("1.00")),
                funding=[seed("1096200000")])]
    return tape("E32_PERSISTENT", "Persistent +4.00 gross from 1 Jan 2027, known before the cutoff",
                path("2028-03-31", point("2027-01-01", SHOCK)), MONTHLY_VOLUME, arms,
                "R2 §4.3 analytic bound: first adjustment immediate, constant 210M L/month.")


def e32_late() -> dict:
    arms = [arm("PASS_THROUGH", "Full monthly pass-through", PASS),
            arm("CAP_060", "Cap 0.60, seed equal to the zero-lag bound", CAP60, funding=[seed("2082780000")])]
    return tape("E32_MIDMONTH_SURPRISE", "The same step on 16 Jan 2027, known only that day",
                path("2028-01-31", point("2027-01-16", SHOCK, "2027-01-16")), MONTHLY_VOLUME, arms,
                "Lagged implementation adds exposure: 16 days of January at the full gap before the first adjustment.")


def e33() -> dict:
    rule = reserve("1534680000", lo="0.25", hi="0.25")
    arms = [arm("CAP_060_SYMMETRIC", "Symmetric cap 0.60, no levy", CAP60, funding=[seed("1534680000")]),
            arm("CAP_060_RECOVERY_LEVY", "The same cap with a 0.25 recovery levy inside it",
                ctl("P04_FIXED_CAP", cap=cap("0.60"), reserve=rule), funding=[seed("1534680000")])]
    return tape("E33_TEMPORARY", "Temporary +4.00 gross for three months, then full reversal",
                path("2029-12-31", point("2027-01-01", SHOCK), point("2027-04-01", BASE)), MONTHLY_VOLUME, arms,
                "Seed equals the analytic three-month net drawdown.")


def e34() -> dict:
    pts = [point("2027-01-01", "1.21"), point("2027-07-01", "0.90"), point("2028-01-01", "1.05")]
    r = reserve("300000000")
    f = {"funding": [seed("2000000000")]}
    arms = [arm("ABSOLUTE_060", "±0.60 BOB/L", ctl("P04_FIXED_CAP", cap=cap("0.60"), reserve=r), **f),
            arm("RELATIVE_3", "±3%", ctl("P04_FIXED_CAP", cap=cap(rel="0.03"), reserve=r), **f),
            arm("TIGHTER_OF_BOTH", "The tighter of ±0.60 and ±3%",
                ctl("P04_FIXED_CAP", cap=cap("0.60", rel="0.03"), reserve=r), **f),
            arm("SLOWER_DOWN", "+0.60 up, −0.30 down", ctl("P04_FIXED_CAP", cap=cap("0.60", "0.30"), reserve=r), **f),
            arm("BIMONTHLY_120", "±1.20 every two months (same cumulative speed)",
                ctl("P04_FIXED_CAP", cap=cap("1.20"), reserve=r, every_n_months=2), **f)]
    return tape("E34_CAPS", "Rise, fall and partial return: absolute, relative, combined, asymmetric and bimonthly caps",
                path("2028-06-30", *pts), DAILY_VOLUME, arms,
                "Levy, refund, VAT and rounding all sit inside the capped tariff.")


def e35() -> dict:
    lag = {"settlement_lag_days": 7}
    r = reserve(TARGET)
    arms = [arm("PASS_THROUGH", "Full pass-through, empty fund", PASS, **lag),
            arm("CAP_060_NO_MONEY", "Cap 0.60, empty fund", CAP60, **lag),
            arm("CAP_060_EMERGENCY", "Cap 0.60 with a levy and a bounded +10% emergency band, empty fund",
                ctl("P04_FIXED_CAP", cap=cap("0.60"), reserve=r, emergency=EMERGENCY), **lag),
            arm("ADAPTIVE_NO_MONEY", "Adaptive cap by fund health, empty fund", ADAPTIVE, **lag),
            arm("ADAPTIVE_EMERGENCY", "Adaptive cap with the emergency band, empty fund",
                ctl("P05_ADAPTIVE_CAP", bands=BANDS, reserve=r, emergency=EMERGENCY), **lag),
            arm("CAP_060_SEEDED", "Cap 0.60 with an explicit BOB 2,200M seed", CAP60, funding=[seed("2200000000")], **lag)]
    return tape("E35_EMPTY_FUND", "Persistent +4.00 gross with no reserve and no credit line",
                path("2027-10-31", point("2027-01-01", SHOCK)), DAILY_VOLUME, arms,
                "No facility exists. An unpaid claim leaves the importer short of cash for the next prepaid cargo.", SUPPLY)


def e36() -> dict:
    pts = [point("2027-01-01", "0.80"), point("2027-08-01", "1.00"), point("2028-02-01", "1.15"),
           point("2028-06-01", "1.00"), point("2028-10-01", "1.12"), point("2029-02-01", "0.95")]
    arms = [arm("SYMMETRIC_ONLY", "Cap 0.60, no levy or refund", CAP60, funding=[seed("500000000")]),
            arm("WITH_RESERVE_RULE", "Cap 0.60 with levy below and refund above a BOB 600M target",
                ctl("P04_FIXED_CAP", cap=cap("0.60"), reserve=reserve("600000000", refund="0.50")),
                funding=[seed("500000000")]),
            arm("ADAPTIVE", "Adaptive cap, BOB 600M target",
                ctl("P05_ADAPTIVE_CAP", bands=BANDS, reserve=reserve("600000000", refund="0.50")),
                funding=[seed("500000000")])]
    return tape("E36_CYCLES", "Fall, return, two repeated rises and a fall, then flat",
                path("2029-12-31", *pts), DAILY_VOLUME, arms, "Three years, six cost changes, all announced.")


def e37() -> dict:
    lag = {"settlement_lag_days": 15, "close_at_end": True}
    wind = {"wind_down_from": "2027-10-01"}
    rule = ctl("P04_FIXED_CAP", cap=cap("0.60"), reserve=reserve("800000000", lo="0.40", hi="0.40", refund="0.60"), **wind)
    arms = [arm("SEEDED", "Seed above the need: closes, the rest goes back to the treasury", rule,
                funding=[seed("2500000000")], **lag),
            arm("SEEDED_REFUND", "The same seed, the rest refunded to consumers before closing",
                rule | {"wind_down_surplus": "CONSUMERS"}, funding=[seed("2500000000")], **lag),
            arm("UNDER_SEEDED", "Seed below the need: the levy settles the arrears before closing", rule,
                funding=[seed("1200000000")], **lag),
            arm("EMPTY_NO_RECOVERY", "Empty fund, cap 0.60, no levy: cannot close", CAP60, **lag)]
    return tape("E37_CLOSURE", "Persistent +4.00 gross, fund wound down from October 2027 and closed at the end",
                path("2028-12-31", point("2027-01-01", SHOCK)), DAILY_VOLUME, arms,
                "Closure is the S03 rule: blocked while anything is outstanding, never by writing it off.")


def launch() -> dict:
    lag = {"settlement_lag_days": 7}
    arms = [arm("LAUNCH_PHASED", "Start empty: wide cap and levy, tighten only when the reserve allows", LAUNCH, **lag),
            arm("LAUNCH_PHASED_SMALL_SEED", "The same with a BOB 400M seed", LAUNCH, funding=[seed("400000000")], **lag),
            arm("TIGHT_FROM_DAY_ONE", "Start empty with the 0.60 cap and the same levy",
                ctl("P04_FIXED_CAP", cap=cap("0.60"), reserve=reserve(TARGET)), **lag)]
    pts = [point("2027-10-01", SHOCK)]
    return tape("P11_LAUNCH", "Ten quiet months, then a persistent +4.00 gross",
                path("2028-08-31", *pts), DAILY_VOLUME, arms, "Tests H10: a phased launch avoids promises it cannot fund.",
                SUPPLY)


def chv03() -> dict:
    pts = [point("2027-01-01", "1.08"), point("2027-03-01", "1.32"), point("2027-08-01", "0.60"),
           point("2027-12-01", "1.00")]
    f = {"funding": [seed("1000000000")]}
    arms = [arm("CORRIDOR_ONLY", "Fixed corridor 0.65–1.10 USD/L, no tariff cap", ctl("P06_CORRIDOR", corridor=MIDDLE), **f),
            arm("CAP_ONLY", "Cap 0.60, no corridor", CAP60, **f),
            arm("CORRIDOR_AND_CAP", "The same corridor and the 0.60 cap", ctl("P06_CORRIDOR", corridor=MIDDLE, cap=cap("0.60")),
                **f),
            arm("NARROW_AND_CAP", "Corridor 0.70–0.95 USD/L and the 0.60 cap",
                ctl("P06_CORRIDOR", corridor=NARROW, cap=cap("0.60")), **f)]
    return tape("CHV03_CORRIDOR_AND_CAP", "Reference inside, above and below the corridor",
                path("2028-03-31", *pts), DAILY_VOLUME, arms,
                "CHV-03: same path, information and seed. The corridor limits the USD reference, not the pump tariff.")


def baseline() -> dict:
    f = {"funding": [seed("600000000")], "settlement_lag_days": 7}
    small = reserve("600000000")
    arms = [arm("PASS_THROUGH", "Full pass-through of the S05 signal", PASS, **f),
            arm("CAP_060", "Cap 0.60", CAP60, **f),
            arm("ADAPTIVE", "Adaptive cap by fund health", ctl("P05_ADAPTIVE_CAP", bands=BANDS, reserve=small), **f),
            arm("CORRIDOR_WIDE", "Corridor 0.581–1.274 USD/L", ctl("P06_CORRIDOR", corridor=WIDE), **f),
            arm("CORRIDOR_AND_CAP", "Corridor 0.65–1.10 USD/L with the 0.60 cap",
                ctl("P06_CORRIDOR", corridor=MIDDLE, cap=cap("0.60")), **f),
            arm("LAUNCH", "Phased launch", LAUNCH, **f)]
    return tape("S05_BASELINE_CONTROLLED", "The S05 baseline quotes: +25% benchmark, FX 11.75 → 12.40",
                {"source": "S05_REPLAY", "tape": "../s05/tapes/baseline.json", "signal_policy": "P03_MA7"}, DAILY_VOLUME,
                arms, "Signals are the S05 P03_MA7 decisions; costs settle at the S05 realized (oracle) cost.", SUPPLY)


def benchmark() -> dict:
    # High quotes first: the fund pays before it collects, so its peak outlay exceeds the net over the horizon.
    quotes = ["0.86", "0.92", "1.00", "1.15", "1.25", "1.35", "1.396", "1.30", "1.20", "1.05", "0.95", "0.84", "0.80",
              "0.74", "0.648", "0.58", "0.50", "0.54", "0.60", "0.62", "0.72", "0.78"]
    mk = lambda i, c, n, h, **kw: {"corridor_id": i, "corridor": c, "net_musd": n, "net_half_musd": h} | kw
    return {"benchmark_id": "CHV_02", "title": "R40 fixed USD corridors on a synthetic 22-quote fixture",
            "replay_target": "P06_CHV_REPLAY", "quotes_usd_per_l": quotes, "quotes_evidence": "SYNTHETIC", "tail_n": 6,
            "annual_litres": "2000000000", "horizon_months": 23, "coverages": ["1", "0.5"],
            "corridors": [mk("WIDE", WIDE, "17.4", "8.7", payment_musd="28", collection_musd="10.5"),
                          mk("INTERMEDIATE", MIDDLE, "96.4", "48.2"), mk("NARROW", NARROW, "224.4", "112.2")],
            "reported_high_tail_mean": "1.274333", "reported_low_tail_mean": "0.581333",
            "source_ref": "R40 (El Deber, 6 Dec 2026) as summarized in R2-A1; original quotes not supplied"}


def invalid() -> dict[str, dict]:
    def one(tid: str, controller: dict) -> dict:
        return tape(tid, "Rejected on load", path("2027-06-30"), DAILY_VOLUME, [arm("BAD", "Rejected", controller)], "")
    unlimited = {k: v for k, v in EMERGENCY.items() if k != "up_rel"}
    late = path("2027-06-30", point("2027-03-01", SHOCK))
    late["points"][1]["available_at"] = "2027-03-05T15:00:00Z"
    return {"unlimited_emergency.json": one("E35_UNLIMITED_EMERGENCY",
                                            ctl("P04_FIXED_CAP", cap=cap("0.60"), emergency=unlimited)),
            "cap_without_down_limit.json": one("E34_ONE_SIDED_CAP", ctl("P04_FIXED_CAP", cap={"up_abs": "0.60"})),
            "cost_known_late.json": tape("S06_COST_KNOWN_LATE", "Rejected on load", late, DAILY_VOLUME,
                                         [arm("CAP_060", "Cap", CAP60)], "")}


def main() -> None:
    tapes = {"e32_persistent.json": e32(), "e32_midmonth_surprise.json": e32_late(), "e33_temporary.json": e33(),
             "e34_caps.json": e34(), "e35_empty_fund.json": e35(), "e36_cycles.json": e36(), "e37_closure.json": e37(),
             "p11_launch.json": launch(), "chv03_corridor_and_cap.json": chv03(), "s05_baseline.json": baseline()}
    for folder, items in (("tapes", tapes), ("invalid", invalid())):
        (HERE / folder).mkdir(exist_ok=True)
        for name, t in items.items():
            (HERE / folder / name).write_text(json.dumps(t, indent=1, ensure_ascii=False) + "\n")
    (HERE / "chv02_benchmark.json").write_text(json.dumps(benchmark(), indent=1, ensure_ascii=False) + "\n")
    plan = {"schema_version": 1, "plan_id": "S06_CONTROL", "catalogue": "data/catalogue/catalogue.json",
            "title": "S06 capped, adaptive, corridor and launch controllers (E32-E37, CHV-02, CHV-03), synthetic paths",
            "tapes": [f"tapes/{n}" for n in tapes], "benchmark": "chv02_benchmark.json"}
    (HERE / "control.json").write_text(json.dumps(plan, indent=2) + "\n")


if __name__ == "__main__":
    main()
