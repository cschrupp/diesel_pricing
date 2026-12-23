"""Write the S09 plan and the hand tapes. Deterministic: rerunning gives byte-identical files.

    uv run python experiments/s09/make_inputs.py

Programmes, money, margin, the retention rule, crises and checks were fixed here before the first full
run. Every option and forward price is hypothetical: no market quote is held. Only the diesel and New York
prices are observed.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).parent
NY = "experiments/s09/data/nyh_ulsd_monthly.csv"
CAPITAL = 128_000_000.0  # about BOB 1.5 billion at 11.75: the S08 fund seed, once more


def mandate(kind: str, cover: float, ahead: int, **kw) -> dict:
    return {"instrument": kind, "cover": cover, "months_ahead": ahead, "loading": 0.0 if kind == "FUTURES" else 0.20} | kw


def usd(pid: str, title: str, m: dict | None = None, **kw) -> dict:
    return {"programme_id": pid, "title": title, "place": "USD"} | ({"mandate": m} if m else {}) | kw


PROGRAMMES = [
    {"programme_id": "NONE", "title": "No extra money (S08 as accepted)", "place": "NOWHERE", "core": True},
    {"programme_id": "FUND_BOB", "title": "Bolivianos in the fund", "place": "FUND_BOB", "core": True},
    {"programme_id": "IMPORTER_BOB", "title": "Bolivianos as the importer's working capital", "place": "IMPORTER_BOB", "core": True},
    usd("USD_RESERVE", "Dollars in a separate account, no hedge", core=True),
    usd("CALL_6M", "Calls, 6 months ahead, half the imports", mandate("CALL", 0.5, 6), core=True),
    usd("CALL_6M_FAIR", "The same calls at a fair price, no seller's margin", mandate("CALL", 0.5, 6, loading=0.0), core=True),
    usd("COLLAR_6M", "Collars, 6 months ahead, half the imports, put 15% below", mandate("COLLAR", 0.5, 6, put_below=0.15), core=True),
    usd("FUTURES_6M", "Futures, 6 months ahead, half the imports", mandate("FUTURES", 0.5, 6), core=True),
    usd("CALL_6M_QUARTER", "Calls on a quarter of the imports", mandate("CALL", 0.25, 6)),
    usd("CALL_6M_ALL", "Calls on all the imports", mandate("CALL", 1.0, 6)),
    usd("CALL_3M", "Calls, 3 months ahead", mandate("CALL", 0.5, 3)),
    usd("CALL_12M", "Calls, 12 months ahead", mandate("CALL", 0.5, 12)),
    usd("CALL_6M_HIGH", "Calls that start paying 15% above the forward", mandate("CALL", 0.5, 6, call_above=0.15)),
    usd("CALL_6M_DEAR", "Calls with a 50% seller's margin", mandate("CALL", 0.5, 6, loading=0.50)),
    usd("CALL_6M_LATE", "Calls paid 60 days after expiry", mandate("CALL", 0.5, 6, payout_lag_days=60)),
    usd("CALL_6M_SELLER_FAILS", "Calls whose seller fails once it owes over USD 30M in a month", mandate("CALL", 0.5, 6, seller_fails_above_usd=30_000_000.0)),
    usd("FUTURES_6M_QUARTER", "Futures on a quarter of the imports", mandate("FUTURES", 0.25, 6), core=True),
    usd("USD_RESERVE_ABROAD", "Dollar reserve paid from abroad, not from the central bank", core=True, from_reserves=False),
    usd("CALL_6M_ABROAD", "Calls paid with dollars from abroad", mandate("CALL", 0.5, 6), core=True, from_reserves=False),
]

SYN = "Synthetic; no probability."
CRISES = [
    {"crisis_id": "ORDINARY", "title": "Ordinary paths with the reserves link", "overlay": "ORDINARY"},
    {"crisis_id": "WAR", "title": "Diesel +30% for six months", "overlay": "WAR_ONLY"},
    {"crisis_id": "WAR_BASIS_FAILS", "title": "The same war, but only half of the rise reaches the hedge benchmark", "overlay": "WAR_ONLY", "benchmark_share": 0.5},
    {"crisis_id": "SHORTAGE", "title": "Dollar shortage without a war", "overlay": "SHORTAGE_ONLY"},
    {"crisis_id": "BOTH", "title": "War and dollar shortage together", "overlay": "LINKED"},
]
GEO_CHECKS = [{"case_id": c, "arm_id": "PASS_THROUGH"} for c in ("GS01_HIGH_6M", "GS05_HIGH_6M", "GS10_HIGH_90D", "GS04_HIGH_180D", "GS09_HIGH_12M", "GS11_MID_6M")]

# --------------------------------------------------------------------------- hand tapes

T0, T1, T2, T3 = "2027-01-01", "2027-02-01", "2027-03-01", "2027-04-01"
SELL, EXCH = "seller (hypothetical)", "exchange (hypothetical)"


def tape(tid: str, title: str, *events: dict, end: str = "2027-06-30", margin: dict | None = None, **kw) -> dict:
    ev = [{"event_id": f"E{i:02d}"} | e for i, e in enumerate(events)]
    return {"tape_id": tid, "title": title, "start": T0, "end": end, "margin": margin or {"initial_rate": "0.10"}, "payout_lag_days": 10, "events": ev} | kw


def cash(on: str, x: str, source: str = "FISCAL_USD") -> dict:
    return {"type": "FUND", "on": on, "usd": x, "source": source, "authorization": "hand fixture"}


def exposure(on: str, month: str, litres: str, doc: str = "hand fixture") -> dict:
    return {"type": "EXPOSURE", "on": on, "month": month, "litres": litres, "document": doc}


def trade(tid: str, kind: str, on: str, covers: str, n: int = 10, **kw) -> dict:
    return {"type": "OPEN", "on": on, "trade_id": tid, "instrument": kind, "contracts": n, "covers": covers, "forward": "1.00",
            "counterparty": EXCH if kind == "FUTURES" else SELL} | kw


def mark(on: str, price: str, **values: dict) -> dict:
    return {"type": "MARK", "on": on, "benchmark": price, "values": [{"trade_id": t} | v for t, v in values.items()]}


CALL = {"call_strike": "1.05", "premium_usd_per_l": "0.06", "fee_usd": "200"}
LINE = {"type": "FACILITY", "on": T0, "limit_usd": "300000", "annual_rate": "0.07", "commitment_rate": "0.005", "maturity": "2027-05-31",
        "provider": "contingent lender (hypothetical)", "authorization": "hand fixture"}
FALL = [exposure(T0, T3, "3000000"), trade("F1", "FUTURES", T0, T3), mark(T1, "0.85", F1={"forward": "0.90"}), mark(T2, "0.70", F1={"forward": "0.72"}), mark(T3, "0.80")]
TAPES = {
    "e50_call": tape("E50_CALL", "Ten calls: premium first, payout ten days after expiry", cash(T0, "500000"), exposure(T0, T2, "3000000"),
                     trade("C1", "CALL", T0, T2, **CALL), mark(T1, "1.10", C1={"forward": "1.12", "call": "0.09"}), mark(T2, "1.30")),
    "e50_collar": tape("E50_COLLAR", "Collar: the sold put is an obligation when diesel falls", cash(T0, "900000"), exposure(T0, T2, "3000000"),
                       trade("K1", "COLLAR", T0, T2, call_strike="1.05", put_strike="0.90", premium_usd_per_l="0.02"),
                       mark(T1, "0.80", K1={"forward": "0.82", "put": "0.10", "call": "0.01"}), mark(T2, "0.70")),
    "e50_roll": tape("E50_ROLL", "Futures rolled from March to April", cash(T0, "900000"), exposure(T0, T2, "3000000"), exposure(T0, T3, "3000000"),
                     trade("F1", "FUTURES", T0, T2, fee_usd="200"), mark(T1, "1.05", F1={"forward": "1.08"}), {"type": "CLOSE", "on": T1, "trade_id": "F1", "fee_usd": "200"},
                     trade("F2", "FUTURES", T1, T3, forward="1.11", fee_usd="200"), mark(T2, "1.10", F2={"forward": "1.12"}), mark(T3, "1.20")),
    "e52_margin_met": tape("E52_MARGIN_MET", "Falling diesel: futures lose cash first, and it does not come back", cash(T0, "900000"), *FALL),
    "e52_margin_unmet": tape("E52_MARGIN_UNMET", "The same fall with less cash: the position is closed at the worst moment", cash(T0, "350000"), *FALL),
    "e52_haircut": tape("E52_HAIRCUT", "A tenth of what is posted does not count", cash(T0, "900000"), *FALL, margin={"initial_rate": "0.10", "haircut": "0.10"}),
    "e53_volume_falls": tape("E53_VOLUME_FALLS", "Imports fall after the trade; more cover is refused", cash(T0, "900000"), exposure(T0, T2, "2000000"),
                             trade("C1", "CALL", T0, T2, **CALL), trade("C2", "CALL", T0, T2, 5, **CALL), exposure(T1, T2, "1000000", "imports cut (hand fixture)"),
                             mark(T1, "1.10", C1={"forward": "1.12", "call": "0.09"}), mark(T2, "1.30")),
    "e54_seller_fails": tape("E54_SELLER_FAILS", "The seller fails while it owes a payout", cash(T0, "900000"), exposure(T0, T2, "3000000"), exposure(T0, T3, "3000000"),
                             trade("C1", "CALL", T0, T2, **CALL), trade("C2", "CALL", T0, T3, **CALL), mark(T2, "1.30", C2={"forward": "1.30", "call": "0.26"}),
                             {"type": "COUNTERPARTY_DEFAULT", "on": T2, "counterparty": SELL, "recovery": "0.40", "recovery_on": "2027-06-01"}, mark(T3, "1.40")),
    "geo09_freeze": tape("GEO09_FREEZE", "Bolivianos on hand, a margin call due, and no dollars for sale", cash(T0, "350000"), exposure(T0, T3, "3000000"),
                         trade("F1", "FUTURES", T0, T3),
                         {"type": "TOP_UP", "on": T1, "bob": "11750000", "bob_per_usd": "11.75", "usd_available": "0", "authorization": "hand fixture"},
                         mark(T1, "0.85", F1={"forward": "0.86"}), mark(T3, "0.80")),
    "chv06_pay_late": tape("CHV06_PAY_LATE", "Dollars come in before they go out", cash(T0, "1"), cash("2027-01-10", "400000", "OTHER"),
                           {"type": "TRANSFER", "on": "2027-02-10", "usd": "400000", "bob_per_usd": "11.75", "purpose": "CLAIMS"}),
    "chv06_pay_early": tape("CHV06_PAY_EARLY", "The same dollars, but they are needed first", cash(T0, "1"),
                            {"type": "TRANSFER", "on": "2027-01-10", "usd": "400000", "bob_per_usd": "11.75", "purpose": "CLAIMS"}, cash("2027-02-10", "400000", "OTHER")),
    "chv07_credit": tape("CHV07_CREDIT", "A credit line pays the premium and is owed back with interest", LINE, exposure(T0, T2, "3000000"), trade("C1", "CALL", T0, T2, **CALL),
                         mark(T1, "1.10", C1={"forward": "1.12", "call": "0.09"}), mark(T2, "1.30")),
    "chv07_no_credit": tape("CHV07_NO_CREDIT", "The same line was sought and not granted: no hedge", LINE | {"available": False}, exposure(T0, T2, "3000000"),
                            trade("C1", "CALL", T0, T2, **CALL), mark(T1, "1.10"), mark(T2, "1.30")),
}


def plan() -> dict:
    return {
        "schema_version": 1, "plan_id": "S09_HEDGE", "title": "S09 hedge lifecycle and reserve risk (E50-E54, CHV-06, CHV-07, GEO-08, GEO-09)",
        "base_plan": "experiments/s08/risk.json", "geo_plan": "experiments/s08_geo/geo.json", "benchmark_file": NY,
        "benchmark_sha256": hashlib.sha256(Path(NY).read_bytes()).hexdigest(),
        "arms": ["PASS_THROUGH", "CAP_060", "ADAPTIVE", "LAUNCH_EMPTY"], "months": 36, "paths": 10_000, "base_condition": "BASE",
        "conditions": ["BLOCK_12", "MEAN_REVERTING", "FAT_TAILS", "TREND_KEPT", "FX_SEVERE", "FX_NO_QUOTA", "DEMAND_DOWN"],
        "terms": {"capital_usd": CAPITAL, "initial_margin": 0.10, "stress_buffer": 0.20, "fee_usd_per_contract": 20.0, "recovery": 0.40, "recovery_days": 360,
                  "credit_rate": 0.07, "commitment_rate": 0.005, "evidence_class": "ASSUMPTION",
                  "source_ref": "No exchange, dealer or lender was asked. Margin, fees, recovery and credit terms are round numbers to be replaced by a treasury specialist"},
        "quotes": {"paths": 2500, "windows": 24, "quote_class": "HYPOTHETICAL",
                   "note": "Average payoff on separate BASE pricing paths (TUNING seeds), 24 start months pooled. The seller adds 20% to what it sells and pays 20% less for "
                           "what it buys. No interest-rate discounting"},
        "programmes": PROGRAMMES,
        "retention": {"against": ["FUND_BOB", "IMPORTER_BOB", "USD_RESERVE"], "standard_errors": 3.0,
                      "note": "R2 section 10: outperform the unhedged alternative at equal money, or reject. Four measures: share of paths with a missed payment, worst 5% of "
                              "unpaid claims, mean litres not served, worst 5% of litres not served. Keep only if, in the base condition and against each alternative, at least one "
                              "measure is better and none is worse, and none is worse in any other condition tested"},
        "crises": CRISES, "stress": ["DIESEL_JUMP_TEMPORARY", "DIESEL_JUMP_PERSISTENT", "HISTORY_2007_2010", "HISTORY_2014_2017", "HISTORY_2020_2023"],
        "extra_stress": [{"tape_id": "DIESEL_FALL", "title": "Diesel -40% from month 3, for good", "months": 37, "steps": [{"from_month": 3, "diesel": 0.6}], "note": SYN}],
        "geo_checks": GEO_CHECKS, "exact_paths": [0, 7777], "max_money_gap": 1.0, "hand_tapes": [f"experiments/s09/tapes/{n}.json" for n in TAPES],
    }


if __name__ == "__main__":
    dump = lambda p, x: p.write_text(json.dumps(x, indent=1, ensure_ascii=False) + "\n")
    (HERE / "tapes").mkdir(exist_ok=True)
    for name, t in TAPES.items():
        dump(HERE / "tapes" / f"{name}.json", t)
    dump(HERE / "hedge.json", plan())
