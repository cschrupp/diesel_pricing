"""S03 qualification on the committed plan and tapes: E15–E21 against the independent hand ledger, and run custody."""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from bdpl.__main__ import main
from bdpl.data.catalogue import load
from bdpl.ledger.runner import DEFAULT_PLAN, run_plan

from s03_oracle import HAND, cash_oracle

D = Decimal
EVIDENCE = Path("docs/slices/S03/evidence")
TAPES = Path("experiments/s03/tapes")


@pytest.fixture(scope="module")
def report():
    return run_plan(DEFAULT_PLAN, load())


def _book(rep, tid):
    return next(b for b in rep["books"] if b["tape_id"] == tid)


def _ob(book, oid):
    return next(o for o in book["obligations"] if o["obligation_id"] == oid)


def _cash(book, entity, ccy, on=None):
    rows = [r for r in book["cash_ladder"] if r["entity"] == entity and r["currency"] == ccy
            and (on is None or r["on"] <= on)]
    return D(rows[-1]["close"]) if rows else D(0)


def test_every_book_passes_every_identity(report):
    assert report["status"] == "PASS"
    for b in report["books"]:
        failed = [c["id"] for c in b["checks"] if not c["passed"]]
        assert not failed, (b["tape_id"], failed)
        assert {c["id"] for c in b["checks"]} >= {
            "JOURNAL_BALANCED", "CASH_IDENTITY", "NO_NEGATIVE_CASH", "CLAIMS_RECONCILE", "COLLATERAL_NOT_SPENT",
            "FX_LEGS_LINKED", "VALUATION_NOT_CASH", "LEVY_COUNTED_ONCE", "VAT_CREDIT_NOT_CASH", "NO_SILENT_WRITEOFF"}


@pytest.mark.parametrize("tid", ["E15_JOURNAL", "E16_LEVY", "E18_FX", "E20_TAX"])
def test_independent_cash_oracle(report, tid):
    b = _book(report, tid)
    for (entity, ccy), expected in cash_oracle(TAPES / f"{tid.lower()}.json").items():
        assert _cash(b, entity, ccy) == expected, (tid, entity, ccy)


def test_e15_journal_claims_payables_cash(report):
    b, h = _book(report, "E15_JOURNAL"), HAND["E15_JOURNAL"]
    for (entity, ccy), v in h["cash"].items():
        assert _cash(b, entity, ccy) == v
    for oid, on in h["paid_on"].items():
        o = _ob(b, oid)
        assert o["state"] == "PAID" and [p["on"] for p in o["payments"]] == [on]
    assert {s["event_id"]: D(s["claim_j"]) for s in b["sales"]} == h["j"]
    # Before the due date the claim is a receivable, not cash.
    assert _cash(b, "FUND", "BOB", "2026-12-06") == D("2000000")
    assert not b["outstanding"]


def test_e16_levy_not_received_twice(report):
    b, h = _book(report, "E16_LEVY"), HAND["E16_LEVY"]
    assert {s["event_id"]: D(s["claim_j"]) for s in b["sales"]} == h["j"]
    assert {s["event_id"]: D(s["vat_per_l"]) for s in b["sales"]} == h["vat_per_l"]
    assert D(b["fiscal_bridge"]["fund"]["levy_inside_j"]) == h["levy_total"]
    assert _cash(b, "FUND", "BOB") == h["fund_cash"]
    receipts = sum(D(r["receipt"]) for r in b["cash_ladder"] if r["entity"] == "FUND")
    assert receipts == sum(h["j"].values())  # the only fund receipts are the two claims


def test_e17_no_negative_cash_explicit_unpaid_claim(report):
    b, h = _book(report, "E17_LIQUIDITY"), HAND["E17_LIQUIDITY"]
    o = _ob(b, "CLAIM-S1")
    assert D(o["outstanding"]) == h["outstanding"] and o["state"] == "IN_ARREARS"
    assert o["days_outstanding"] == h["days_outstanding"]
    assert o["shortfall_days"] == h["shortfall_days"] and o["first_shortfall_on"] == h["first_shortfall"]
    assert _cash(b, "FUND", "BOB") == h["fund_cash"]
    assert min(D(r["close"]) for r in b["cash_ladder"]) >= 0
    assert D(b["balance_sheet"]["FUND"]["nav_bob_at_mark"]) == -h["outstanding"]  # liability stays on the books


def test_e18_linked_legs_valuation_not_cash(report):
    b, h = _book(report, "E18_FX"), HAND["E18_FX"]
    for (entity, ccy), v in h["cash"].items():
        assert _cash(b, entity, ccy) == v
    assert D(b["fiscal_bridge"]["fund"]["fx_fees_bob"]) == h["fees"]
    (val,) = b["valuations"]
    assert D(val["unrealized_gain_bob"]) == h["valuation_gain"] and val["cash"] == "0"
    assert _cash(b, "FUND", "BOB", "2026-12-10") == _cash(b, "FUND", "BOB", "2026-12-09")
    assert D(b["balance_sheet"]["FUND"]["nav_bob_at_mark"]) == h["nav_end"]
    trades = [j for j in b["journal"] if j["kind"] == "FX_TRADE"]
    assert len(trades) == 2
    for t in trades:
        legs = {(p["account"], p["currency"]) for p in t["postings"]}
        assert {("FX_POSITION", "USD"), ("FX_POSITION", "BOB"), ("CASH", "USD"), ("CASH", "BOB"), ("FX_FEE", "BOB")} <= legs
    mark = next(a for a in b["audit"] if a["event_id"] == "MARK1")
    assert mark["entries"] == []


def test_e19_collateral_not_double_spent(report):
    b, h = _book(report, "E19_COLLATERAL"), HAND["E19_COLLATERAL"]
    inv = _ob(b, "TRADE-INV1")
    assert [(p["on"], D(p["amount"])) for p in inv["payments"]] == h["payments"]
    assert inv["shortfall_days"] == h["shortfall_days"]
    day10 = next(r for r in b["cash_ladder"] if r["on"] == "2026-12-10" and r["entity"] == "FUND" and r["currency"] == "USD")
    assert D(day10["close"]) == 0 and D(day10["collateral"]) == D("600000") and D(day10["arrears"]) == D("300000")
    assert _cash(b, "FUND", "USD") == h["fund_usd_end"]
    lad = next(u for u in b["usd_ladder"] if u["on"] == "2026-12-31")
    assert D(lad["encumbered_usd"]) == 0


def test_e20_tax_bridge(report):
    b, h = _book(report, "E20_TAX"), HAND["E20_TAX"]
    v = b["fiscal_bridge"]["vat"]
    assert D(v["gross_output_vat_model"]) == h["gross"] and D(v["input_credits_accrued"]) == h["credits"]
    assert D(v["net_vat_accrued_treasury"]) == h["gross"] - h["credits"]
    assert D(v["cash_collected_by_treasury"]) == h["collected"]
    nov, dec = (a for a in b["audit"] if a["type"] == "VAT_DECLARATION")
    assert D(nov["detail"]["net_due"]) == h["net_nov"] and D(nov["detail"]["credit_carried"]) == h["carry_nov"]
    assert D(dec["detail"]["net_due"]) == h["net_dec"]
    assert _ob(b, "VAT-V_DEC")["payments"][0]["on"] == h["paid_on"]
    assert _cash(b, "TREASURY", "BOB") == h["treasury_cash"]
    # Accrued in December, but the treasury has none of it in cash until 20 January.
    assert _cash(b, "TREASURY", "BOB", "2027-01-19") == D("900000")


def test_e21_shortfall_retained_despite_month_end(report):
    b, h = _book(report, "E21_TIMING"), HAND["E21_TIMING"]
    o = _ob(b, "CLAIM-S_NEG")
    assert [(p["on"], D(p["amount"])) for p in o["payments"]] == h["payments"]
    assert o["state"] == "PAID" and o["shortfall_days"] == h["shortfall_days"]
    assert o["first_shortfall_on"] == h["first_shortfall"]
    (dec,) = b["monthly"]
    fund = dec["entities"]["FUND"]
    assert D(fund["month_end_nav_bob"]) > 0 and D(fund["month_end_arrears_bob"]) == 0
    assert fund["days_with_arrears"] == 5 and D(fund["max_arrears_bob"]) == D("91800")
    assert fund["hidden_by_month_end"] is True
    assert D(fund["month_end_cash_bob"]) == h["fund_month_end_cash"]


def test_lifecycle_inception_credit_closure(report):
    b, h = _book(report, "LIFECYCLE"), HAND["LIFECYCLE"]
    (fac,) = b["facilities"]
    assert D(fac["draws"][0]["amount"]) == h["draw"] and D(fac["drawn"]) == 0
    assert D(fac["interest_paid"]) == h["interest"]
    o = _ob(b, "CLAIM-S_NEG")
    assert D(o["payments"][0]["amount"]) == h["first_payment"] and o["shortfall_days"] == h["shortfall_days"]
    status = {a["event_id"]: a["status"] for a in b["audit"]}
    assert status["CLOSE1"] == "BLOCKED" and status["CLOSE2"] == "POSTED" and status["S_AFTER"] == "REJECTED"
    closure = b["fiscal_bridge"]["fund"]["closure"]
    assert D(closure["returned_BOB"]) == h["returned"] and D(closure["result_BOB"]) == h["fund_result"]
    assert D(b["balance_sheet"]["FUND"]["nav_bob_at_mark"]) == 0


def test_reported_price_month(report):
    b, h = _book(report, "GOV_DEC_2026"), HAND["GOV_DEC_2026"]
    assert b["claim"] == "SCENARIO"
    assert all(D(s["claim_j"]) == h["j_week"] and s["cost_source"].startswith("S02 GOV_2026_11_30") for s in b["sales"])
    assert _cash(b, "FUND", "BOB") == h["fund_cash"]


def test_run_custody_and_cli(tmp_path, capsys):
    out = tmp_path / "runs"
    assert main(["ledger", "--store", str(tmp_path / "empty"), "run", "--out", str(out)]) == 0
    summary = json.loads(capsys.readouterr().out)
    run_dir = Path(summary["run_dir"])
    assert {p.name for p in run_dir.iterdir()} == {"report.json", "LEDGER.md", "journal.csv", "SHA256SUMS"}
    assert main(["ledger", "--store", str(tmp_path / "empty"), "run", "--out", str(out)]) == 3  # never overwritten
    capsys.readouterr()
    assert main(["ledger", "tape", str(TAPES / "e17_liquidity.json")]) == 0
    assert json.loads(capsys.readouterr().out)["outstanding"] == {"CLAIM-S1": "591800.0000"}
    bad = tmp_path / "bad.json"
    bad.write_text("{}")
    assert main(["ledger", "tape", str(bad)]) == 2
    gov = TAPES / "gov_dec_2026.json"
    assert main(["ledger", "tape", str(gov)]) == 2  # cost_ref needs the plan's S02 sheets


def test_committed_evidence_matches(report):
    run_dir = EVIDENCE / report["run_id"]
    assert run_dir.is_dir(), f"commit evidence run {report['run_id']} under {EVIDENCE}"
    committed = json.loads((run_dir / "report.json").read_text())
    committed.pop("generated_at")
    assert committed == json.loads(json.dumps(report))
