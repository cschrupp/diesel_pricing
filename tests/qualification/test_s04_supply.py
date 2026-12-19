"""S04 qualification on the committed plan and tapes: E22–E26 against the independent replay and hand values."""

import json
from decimal import Decimal
from pathlib import Path

import pytest
from s04_oracle import HAND, replay

from bdpl.__main__ import main
from bdpl.ledger.supply.runner import DEFAULT_PLAN, run_plan

D = Decimal
EVIDENCE = Path("docs/slices/S04/evidence")
TAPES = Path("experiments/s04/tapes")
ALL_CHECKS = {
    "JOURNAL_BALANCED", "RUNNING_EQUALS_JOURNAL", "NO_NEGATIVE_CASH", "MASS_BALANCE", "STOCK_WITHIN_BOUNDS",
    "NO_DOUBLE_SALES", "SERVICE_IDENTITY", "LOT_CONSERVATION", "FAILED_LOTS_ADD_NO_STOCK", "INVENTORY_VALUE_MATCHES",
    "ADVANCES_AND_CLAIMS_RECONCILE", "PAYABLES_RECONCILE", "PREPAID_CARGO_PAID_BEFORE_DEPARTURE",
    "SHORTFALL_EXPLAINED", "FX_LEGS_LINKED", "FX_QUOTA_RESPECTED", "VOLUME_SPLIT"}


@pytest.fixture(scope="module")
def report():
    return run_plan(DEFAULT_PLAN)


def _book(rep, tid):
    return next(b for b in rep["books"] if b["tape_id"] == tid)


def _day(book, on):
    return next(d for d in book["days"] if d["on"] == on)


def _lot(book, lid):
    return next(x for x in book["lots"] if x["lot_id"] == lid)


def test_every_book_passes_every_identity(report):
    assert report["status"] == "PASS"
    for b in report["books"]:
        assert {c["id"] for c in b["checks"]} == ALL_CHECKS
        assert not [c["id"] for c in b["checks"] if not c["passed"]], b["tape_id"]


@pytest.mark.parametrize("tid", ["E22_MASS_BALANCE", "E24_DISRUPTION", "E25_VOLUME", "E26_PAYMENT"])
def test_independent_replay(report, tid):
    """Every day's stock, sales and eligible litres, origin split and final cash equal the no-bdpl replay."""
    b, o = _book(report, tid), replay(TAPES / f"{tid.lower()}.json")
    assert len(b["days"]) == len(o["days"])
    for d, od in zip(b["days"], o["days"], strict=True):
        assert d["on"] == od["on"]
        for k, ok in (("open_l", "open"), ("close_l", "close"), ("requested_l", "requested"), ("sold_l", "sold"),
                      ("eligible_requested_l", "eligible_requested"), ("eligible_sold_l", "eligible_sold"),
                      ("discharged_l", "discharged"), ("domestic_l", "domestic"), ("lost_l", "lost")):
            assert D(d[k]) == od[ok], (tid, d["on"], k)
    vol = b["summary"]["volumes"]
    for origin in ("IMPORTED", "DOMESTIC"):
        assert D(vol["sold_by_origin_l"][origin]) == o["sold_by_origin"].get(origin, 0)
        assert D(vol["eligible_sold_by_origin_l"][origin]) == o["eligible_by_origin"].get(origin, 0)
    cash = b["summary"]["cash"]
    assert D(cash["cash_bob"]) == o["cash"]["BOB"] and D(cash["cash_usd"]) == o["cash"]["USD"]
    assert {x["lot_id"]: x["state"] for x in b["lots"]} == {
        k: {"DONE": "DISCHARGED", "WAITING": "AWAITING_DISCHARGE"}.get(v, v) for k, v in o["states"].items()}


def test_e22_mass_balance(report):
    b, h = _book(report, "E22_MASS_BALANCE"), HAND["E22_MASS_BALANCE"]
    assert D(b["days"][-1]["close_l"]) == h["close"]
    on, waiting = h["awaiting_on"]
    d = _day(b, on)
    assert D(d["awaiting_discharge_l"]) == waiting  # the tank was full before the day's sales
    assert D(d["open_l"]) + D(d["domestic_l"]) + D(d["discharged_l"]) == D(b["storage_capacity_l"])
    assert _lot(b, "L2")["wait_days"] == {"STORAGE_FULL": 1}
    c = b["summary"]["cash"]
    assert D(c["cash_bob"]) == h["cash_bob"] and D(c["cash_usd"]) == h["cash_usd"]
    assert D(c["domestic_payable_outstanding_bob"]) == h["domestic_payable_bob"]
    assert D(_day(b, "2026-12-08")["lost_l"]) == 5000


def test_e23_fx_freeze_blocks_procurement_despite_bob(report):
    b, h = _book(report, "E23_FX_FREEZE"), HAND["E23_FX_FREEZE"]
    sv, fx = b["summary"]["service"], b["summary"]["fx"]
    assert D(sv["unserved_l"]) == h["unserved"]
    assert (sv["first_stockout"], sv["stockout_days"]) == (h["stockout"][0], 7)
    (ob,) = [o for o in b["obligations"] if o["lot_id"] == "P1"]
    assert ob["causes"] == h["short_days"]
    for on, gap in h["gap"].items():
        assert D(_day(b, on)["usd_gap"]) == gap
    # The freeze binds although BOB on hand would have bought the whole gap on every gap day.
    assert fx["days_with_usd_gap"] == fx["days_usd_gap_with_bob_to_cover"] == 8
    assert all(D(_day(b, f"2026-12-0{i}")["cash_bob"]) > 4_500_000 for i in range(1, 8))
    p1 = _lot(b, "P1")
    assert (p1["departed_on"], p1["arrived_on"], p1["arrival_delay_days"]) == (h["departed"], h["arrived"],
                                                                               h["delay_days"])
    assert p1["wait_days"] == h["short_days"]
    assert D(b["summary"]["cash"]["cash_bob"]) == h["cash_bob"]
    late = _day(b, "2026-12-10")["late_lots"]
    assert late == [{"lot_id": "P1", "state": "IN_TRANSIT", "missing_l": "500000",
                     "causes": ["FX_FROZEN", "FX_QUOTA_EXHAUSTED"]}]


def test_e24_route_outage_and_delay(report):
    b, h = _book(report, "E24_DISRUPTION"), HAND["E24_DISRUPTION"]
    assert D(b["summary"]["service"]["unserved_l"]) == h["unserved"]
    assert {k: _lot(b, k)["arrived_on"] for k in h["arrivals"]} == h["arrivals"]
    assert _lot(b, "A1")["wait_days"] == {"ROUTE_OUTAGE": 3} and _lot(b, "B1")["wait_days"] == {"CARGO_DELAY": 3}
    assert b["summary"]["causes"]["stockout_days_with_late_lot_by_cause"] == h["late_causes"]
    # Stockouts on 4–5 Dec have no late lot: demand outran supply before any cargo was due.
    assert _day(b, "2026-12-04")["late_lots"] == [] and D(_day(b, "2026-12-04")["unserved_l"]) == 20000
    assert _day(b, "2026-12-06")["routes_closed"] == ["ROUTE_A"]


def test_e25_volume_split_and_zero_demand(report):
    b, h = _book(report, "E25_VOLUME"), HAND["E25_VOLUME"]
    vol, sv = b["summary"]["volumes"], b["summary"]["service"]
    assert {k: D(v) for k, v in vol["sold_by_origin_l"].items()} == h["sold_by_origin"]
    assert {k: D(v) for k, v in vol["eligible_sold_by_origin_l"].items()} == h["eligible_by_origin"]
    assert D(sv["unserved_l"]) == h["unserved"] and D(sv["eligible_unserved_l"]) == h["eligible_unserved"]
    assert sv["zero_demand_days"] == h["zero_demand_days"]
    d1 = _day(b, "2026-12-01")
    assert d1["service_ratio"] is None and d1["days_of_cover"] is None and d1["unserved_l"] == "0"
    d6 = _day(b, "2026-12-06")  # no stock and no demand: not a stockout
    assert d6["close_l"] == "0" and d6["service_ratio"] is None and d6["unserved_l"] == "0"
    assert D(_day(b, "2026-12-04")["eligible_unserved_l"]) == 0  # eligible first
    # Hedgeable USD exposure is the imported eligible volume, not national demand.
    assert D(vol["eligible_sold_by_origin_l"]["IMPORTED"]) < D(sv["eligible_requested_l"])


def test_e26_prepayment_default_rejection(report):
    b, h = _book(report, "E26_PAYMENT"), HAND["E26_PAYMENT"]
    assert D(b["summary"]["cash"]["cash_usd"]) == h["cash_usd"]
    assert {k: D(_lot(b, k)["claim_open_usd"]) for k in h["claims_open"]} == h["claims_open"]
    assert {k: _lot(b, k)["state"] for k in h["states"]} == h["states"]
    assert D(b["days"][-1]["close_l"]) == h["close"]
    assert [a["event_id"] for a in b["audit"] if a["status"] != "POSTED"] == h["rejected_events"]
    assert not [o for o in b["obligations"] if o["lot_id"] == "CR1"]  # rejected credit cargo: never invoiced
    pp1 = _lot(b, "PP1")
    assert (D(pp1["paid_usd"]), D(pp1["refunded_usd"]), D(pp1["written_off_usd"])) == (350000, 200000, 50000)
    bs = b["balance_sheet"]["balances"]
    assert D(bs["SUPPLIER_RECEIVABLE/USD"]) == 100000 and D(bs["WRITEOFF_LOSS/USD"]) == 50000


def test_national_scenario_is_labelled_and_quota_binds(report):
    b = _book(report, "NATIONAL_USD_QUOTA")
    assert b["claim"] == "SCENARIO"
    sv, fx, ca = b["summary"]["service"], b["summary"]["fx"], b["summary"]["causes"]
    assert D(sv["unserved_l"]) > 0 and sv["stockout_days"] > 0
    assert set(ca["obligation_days_short_by_cause"]) == {"FX_QUOTA_EXHAUSTED"}
    assert all(D(d["usd_bought"]) <= D(d["fx_quota_usd"]) for d in b["days"])
    assert min(D(d["cash_bob"]) for d in b["days"]) > 0 and fx["days_usd_gap_with_bob_to_cover"] > 0


def test_run_custody_and_cli(tmp_path, capsys):
    out = tmp_path / "runs"
    assert main(["supply", "run", "--out", str(out)]) == 0
    summary = json.loads(capsys.readouterr().out)
    run_dir = Path(summary["run_dir"])
    assert {p.name for p in run_dir.iterdir()} == {"report.json", "SUPPLY.md", "days.csv", "SHA256SUMS"}
    assert main(["supply", "run", "--out", str(out)]) == 3  # never overwritten
    capsys.readouterr()
    assert main(["supply", "tape", str(TAPES / "e23_fx_freeze.json")]) == 0
    assert json.loads(capsys.readouterr().out)["unserved_l"] == "700000"
    bad = tmp_path / "bad.json"
    bad.write_text("{}")
    assert main(["supply", "tape", str(bad)]) == 2


def test_committed_evidence_matches(report):
    run_dir = EVIDENCE / report["run_id"]
    assert run_dir.is_dir(), f"commit evidence run {report['run_id']} under {EVIDENCE}"
    committed = json.loads((run_dir / "report.json").read_text())
    committed.pop("generated_at")
    assert committed == json.loads(json.dumps(report))
