"""S03 unit tests: contract validation, engine rules and the identity checks catching tampering."""

import dataclasses
import json
from decimal import Decimal

import pytest
from pydantic import ValidationError
from s03_helpers import opening, purchase, sale, seed, tape

from bdpl.ledger.contracts import Account, Entity, Sale
from bdpl.ledger.engine import Posting, SettlementError, settle
from bdpl.ledger.reports import checks, report
from bdpl.pricing.contracts import Currency

D = Decimal
BASE = [opening("OT", "TREASURY", "BOB", "10000000"), opening("OI", "IMPORTER", "BOB", "1000000"), seed("1000000")]


def _failed(book):
    return [c["id"] for c in checks(book) if not c["passed"]]


# ----------------------------------------------------------------- contracts

def test_levy_needs_explicit_tax_treatment():
    with pytest.raises(ValidationError, match="levy_in_vat_base"):
        Sale.model_validate_json(json.dumps(sale("S1", "2026-12-02", "16.41", levy_bob_per_l="0.25")))


def test_cost_source_exclusive():
    with pytest.raises(ValidationError, match="not both"):
        Sale.model_validate_json(json.dumps(sale("S1", "2026-12-02", "16.41", cost_ref="GOV_2026_11_30")))
    with pytest.raises(ValidationError, match="required"):
        Sale.model_validate_json(json.dumps({"event_id": "S1", "on": "2026-12-02", "type": "SALE", "litres": "1", "pump_price_bob_per_l": "1",
                             "settlement_lag_days": 0}))


@pytest.mark.parametrize("bad", [
    {"events": [sale("S1", "2027-01-02", "16")]},  # outside the tape
    {"events": [sale("S1", "2026-12-03", "16"), sale("S2", "2026-12-02", "16")]},  # out of order
    {"events": [sale("S1", "2026-12-02", "16"), sale("S1", "2026-12-03", "16")]},  # duplicate id
])
def test_tape_validation(bad):
    with pytest.raises(ValidationError):
        tape(**bad)


def test_inverted_fx_and_usd_input_vat_rejected():
    with pytest.raises(ValidationError, match="inverted"):
        tape([{"event_id": "FX", "on": "2026-12-02", "type": "FX_TRADE", "entity": "FUND", "buy": "USD",
               "usd_amount": "1", "bob_per_usd": "0.085", "provider": "P"}])
    with pytest.raises(ValidationError, match="input VAT"):
        tape([purchase("P1", "2026-12-02", "FUND", "USD", "100", "2026-12-05", vat="13")])


# ----------------------------------------------------------------- engine

def test_unknown_cost_ref_is_an_error():
    t = tape([*BASE, {**sale("S1", "2026-12-02", "0"), "compensated_cost_bob_per_l": None, "vat_rate": None,
                      "cost_evidence": None, "cost_ref": "NOPE"}])
    with pytest.raises(SettlementError, match="NOPE"):
        settle(t)


def test_fx_trade_without_cash_rejected_not_negative():
    b = settle(tape([*BASE, {"event_id": "FX", "on": "2026-12-02", "type": "FX_TRADE", "entity": "FUND", "buy": "USD",
                             "usd_amount": "1000000", "bob_per_usd": "11.80", "provider": "P"}]))
    (a,) = [a for a in b.audit if a.event_id == "FX"]
    assert a.status == "REJECTED" and b.cash(Entity.FUND, Currency.USD) == 0
    assert not _failed(b)


def test_no_partial_payment_option_keeps_whole_claim_unpaid():
    b = settle(tape([*BASE, sale("S1", "2026-12-02", "17.50", lag=1)], allow_partial_payment=False))
    ob = b.obligations["CLAIM-S1"]
    assert ob.paid == 0 and ob.outstanding == D("1091800") and b.cash(Entity.FUND, Currency.BOB) == D("1000000")


def test_facility_limit_is_finite():
    fac = {"event_id": "F0", "on": "2026-12-01", "type": "CREDIT_FACILITY", "facility_id": "F1", "entity": "FUND",
           "currency": "BOB", "limit": "50000", "annual_rate": "0", "provider": "B", "authorization": "a"}
    b = settle(tape([*BASE, fac, sale("S1", "2026-12-02", "17.50", lag=1)]))
    f = b.facilities["F1"]
    assert f.drawn == D("50000") and b.obligations["CLAIM-S1"].outstanding == D("41800")
    assert not _failed(b)


def test_write_off_needs_an_event_and_reconciles():
    t = [*BASE, sale("S1", "2026-12-02", "17.50", lag=1),
         {"event_id": "W1", "on": "2026-12-10", "type": "WRITE_OFF", "obligation_id": "CLAIM-S1", "amount": "91800",
          "authorization": "synthetic board resolution"}]
    b = settle(tape(t))
    ob = b.obligations["CLAIM-S1"]
    assert ob.outstanding == 0 and ob.written_off == D("91800") and ob.state(b.tape.end).value == "WRITTEN_OFF"
    assert b.bal(Entity.IMPORTER, Account.WRITEOFF_LOSS, Currency.BOB) == D("91800")
    assert not _failed(b)
    too_much = [*t[:-1], {**t[-1], "amount": "999999"}]
    assert settle(tape(too_much)).audit[-1].status == "REJECTED"


def test_collateral_release_beyond_posted_rejected():
    b = settle(tape([opening("OF", "FUND", "USD", "100"),
                     {"event_id": "R1", "on": "2026-12-02", "type": "COLLATERAL_RELEASE", "entity": "FUND",
                      "currency": "USD", "amount": "1", "counterparty": "XX"}]))
    assert b.audit[-1].status == "REJECTED"


def test_receipt_same_day_funds_payment():
    # Fund owes 1,091,800 and is owed 1,408,200 on the same day with 0 cash: clearing loops until settled.
    b = settle(tape([opening("OI", "IMPORTER", "BOB", "1000000"), sale("SN", "2026-12-02", "17.50", lag=3),
                     sale("SP", "2026-12-03", "15.00", lag=2)]))
    assert all(o.outstanding == 0 and o.shortfall_days == 0 for o in b.obligations.values())


def test_capital_injection_needs_treasury_cash():
    b = settle(tape([seed("1")]))
    assert b.audit[0].status == "REJECTED"


def test_report_is_json_ready():
    rep = report(settle(tape([*BASE, sale("S1", "2026-12-02", "15.00")])))
    assert rep["status"] == "PASS" and rep["claim"] == "SYNTHETIC"


# ----------------------------------------------------------------- checks catch tampering

def _book():
    return settle(tape([*BASE, sale("S1", "2026-12-02", "15.00"),
                        purchase("P1", "2026-12-02", "IMPORTER", "BOB", "1000", "2026-12-04", vat="130")]))


def test_tampered_entry_detected():
    b = _book()
    je = b.journal[3]
    b.journal[3] = dataclasses.replace(je, postings=je.postings[:-1])
    assert "JOURNAL_BALANCED" in _failed(b) and "RUNNING_EQUALS_JOURNAL" in _failed(b)


def test_hidden_payable_detected():
    b = _book()
    b.obligations["CLAIM-S1"].paid += D("1")
    assert "CLAIMS_RECONCILE" in _failed(b)


def test_collateral_spend_detected():
    b = _book()
    b.journal.append(dataclasses.replace(b.journal[0], entry_id="JX", kind="PAY_TRADE", postings=(
        Posting(Entity.FUND, Account.COLLATERAL_POSTED, Currency.USD, D("-5")),
        Posting(Entity.FUND, Account.TRADE_PAYABLE, Currency.USD, D("5")))))
    assert "COLLATERAL_NOT_SPENT" in _failed(b)


def test_silent_writeoff_detected():
    b = _book()
    b.obligations["CLAIM-S1"].written_off += D("1")
    assert "NO_SILENT_WRITEOFF" in _failed(b)
