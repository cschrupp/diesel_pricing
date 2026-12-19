"""S04 unit tests: contract validation, engine rules and the identity checks catching tampering."""

import copy
import json
from decimal import Decimal

import pytest
from pydantic import ValidationError

from bdpl.ledger.supply.contracts import SupplyTape
from bdpl.ledger.supply.engine import Account, Posting, simulate
from bdpl.ledger.supply.reports import checks, report
from bdpl.pricing.contracts import Currency

D = Decimal


def _base(**kw):
    t = {
        "tape_id": "UNIT", "title": "unit", "evidence_class": "SYNTHETIC", "start": "2026-12-01", "end": "2026-12-05",
        "storage_capacity_l": "1000", "opening_stock": [
            {"layer_id": "OPEN", "litres": "500", "origin": "IMPORTED", "cost_currency": "USD", "cost_per_l": "1",
             "evidence_class": "SYNTHETIC"}],
        "opening_cash_bob": "10000", "opening_cash_usd": "0", "routes": ["RT"],
        "fx": {"event_id": "FX0", "on": "2026-12-01", "type": "FX_REGIME", "bob_per_usd": "10",
               "daily_quota_usd": None, "provider": "P", "evidence_class": "SYNTHETIC"},
        "demand": {"event_id": "D0", "on": "2026-12-01", "type": "DEMAND_RATE", "litres_per_day": "100",
                   "eligible_share": "0.5", "cash_bob_per_l": "2", "evidence_class": "SYNTHETIC"},
        "domestic": {"event_id": "M0", "on": "2026-12-01", "type": "DOMESTIC_RATE", "litres_per_day": "0",
                     "cost_bob_per_l": "1", "producer": "R", "evidence_class": "SYNTHETIC"},
        "events": [],
    }
    t.update(kw)
    return t


def _order(eid="O1", on="2026-12-01", litres="300", term="PREPAY", lead=2, **kw):
    return {"event_id": eid, "on": on, "type": "ORDER", "lot_id": kw.pop("lot_id", eid), "supplier": "S", "route": "RT",
            "litres": litres, "usd_per_l": "1", "term": term, "lead_time_days": lead, "evidence_class": "SYNTHETIC", **kw}


def _tape(**kw) -> SupplyTape:
    return SupplyTape.model_validate_json(json.dumps(_base(**kw)))


def _failed(book):
    return [c["id"] for c in checks(book) if not c["passed"]]


# ----------------------------------------------------------------- contracts (E25: zero/negative invalid)

@pytest.mark.parametrize("patch", [
    {"storage_capacity_l": "0"},
    {"storage_capacity_l": "-5"},
    {"storage_capacity_l": "100"},  # opening stock above capacity
    {"end": "2026-11-30"},
    {"routes": []},
    {"events": [_order(litres="0")]},
    {"events": [_order(litres="-10")]},
    {"events": [_order(lead=0)]},
    {"events": [_order(route="NOWHERE")]},
    {"events": [_order(), _order(eid="O2", lot_id="O1")]},  # duplicate lot
    {"events": [_order(lot_id="OPEN")]},  # clashes with an opening layer
    {"events": [{"event_id": "DX", "on": "2026-12-02", "type": "CARGO_DELAY", "lot_id": "GHOST", "days": 1, "cause": "c"}]},
    {"events": [{"event_id": "LX", "on": "2026-12-02", "type": "LOSS", "litres": "0", "reason": "r"}]},
    {"events": [_order(on="2026-12-03"), _order(eid="O2", on="2026-12-02")]},  # out of order
    {"events": [_order(on="2027-01-01")]},
])
def test_invalid_tapes_rejected(patch):
    with pytest.raises(ValidationError):
        _tape(**patch)


@pytest.mark.parametrize("field,value", [("eligible_share", "1.5"), ("eligible_share", "-0.1"),
                                         ("litres_per_day", "-1"), ("cash_bob_per_l", "0")])
def test_invalid_demand_rejected(field, value):
    t = _base()
    t["demand"][field] = value
    with pytest.raises(ValidationError):
        SupplyTape.model_validate_json(json.dumps(t))


def test_inverted_fx_rate_rejected():
    t = _base()
    t["fx"]["bob_per_usd"] = "0.1"
    with pytest.raises(ValidationError, match="inverted"):
        SupplyTape.model_validate_json(json.dumps(t))


def test_opening_rates_must_start_the_tape():
    t = _base()
    t["fx"]["on"] = "2026-12-02"
    with pytest.raises(ValidationError, match="opening"):
        SupplyTape.model_validate_json(json.dumps(t))


# ----------------------------------------------------------------- engine rules

def test_prepaid_cargo_waits_for_usd_and_bob_shortage_is_named():
    # 300 USD needed at 10 BOB/USD = 3,000 BOB; only 1,000 BOB: buys 100 USD (partial), cause BOB_INSUFFICIENT.
    book = simulate(_tape(opening_cash_bob="1000", demand={**_base()["demand"], "litres_per_day": "0"},
                          events=[_order()]))
    assert not _failed(book)
    ob = book.obligations["PREPAY-O1"]
    assert ob.paid == 100 and ob.causes == {"BOB_INSUFFICIENT": 5}
    assert book.lots["O1"].state == "ORDERED" and book.lots["O1"].departed_on is None
    assert book.days[0].bob_covers_usd_gap is False


def test_quota_is_respected_and_counted():
    fx = {**_base()["fx"], "daily_quota_usd": "120"}
    book = simulate(_tape(fx=fx, events=[_order()]))
    assert [d.usd_bought for d in book.days[:3]] == [D(120), D(120), D(60)]
    assert book.obligations["PREPAY-O1"].causes == {"FX_QUOTA_EXHAUSTED": 2}
    assert book.lots["O1"].departed_on.isoformat() == "2026-12-03"
    assert not _failed(book)


def test_fee_is_separate_and_rounding_never_overdraws():
    fx = {**_base()["fx"], "bob_per_usd": "11.77", "fee_rate": "0.003"}
    book = simulate(_tape(fx=fx, opening_cash_bob="1000", events=[_order()]))
    assert not _failed(book)
    assert all(book.cash(c) >= 0 for c in Currency)
    (first,) = [j for j in book.journal if j.kind == "FX_PURCHASE"][:1]
    usd, rate, fee = first.fx
    assert usd == usd.quantize(D("0.01")) and fee == usd * rate * D("0.003")


def test_rejected_events_are_audited_not_applied():
    book = simulate(_tape(events=[
        {"event_id": "L1", "on": "2026-12-01", "type": "LOSS", "litres": "9999", "reason": "too much"},
        _order(term="ON_ARRIVAL", lead=1),
        {"event_id": "DL", "on": "2026-12-03", "type": "CARGO_DELAY", "lot_id": "O1", "days": 2, "cause": "late"},
        {"event_id": "RF", "on": "2026-12-03", "type": "SUPPLIER_REFUND", "lot_id": "O1", "usd_amount": "1"},
        {"event_id": "QR", "on": "2026-12-04", "type": "QUALITY_REJECTION", "lot_id": "O1", "reason": "late"},
    ]))
    status = {a.event_id: a.status for a in book.audit}
    assert status["L1"] == status["DL"] == status["RF"] == status["QR"] == "REJECTED"
    assert book.lots["O1"].state == "DISCHARGED" and not _failed(book)


def test_no_sale_without_stock_and_unserved_kept():
    book = simulate(_tape(demand={**_base()["demand"], "litres_per_day": "200"}))
    sold = [d.sold_l for d in book.days]
    assert sold == [D(200), D(200), D(100), D(0), D(0)]
    assert [d.unserved_l for d in book.days] == [D(0), D(0), D(100), D(200), D(200)]
    assert book.stock == 0 and not _failed(book)


def test_domestic_output_curtailed_by_storage():
    dom = {**_base()["domestic"], "litres_per_day": "600"}
    book = simulate(_tape(domestic=dom))
    assert book.days[0].domestic_l == 500 and book.days[0].domestic_curtailed_l == 100
    assert all(d.open_l + d.domestic_l + d.discharged_l <= 1000 for d in book.days) and not _failed(book)


# ----------------------------------------------------------------- tampering is caught

def _book():
    return simulate(_tape(events=[_order(term="ON_ARRIVAL", lead=1, pay_within_days=1)],
                          opening_cash_usd="1000"))


def test_clean_book_passes():
    assert not _failed(_book())
    assert report(_book())["status"] == "PASS"


def test_tamper_mass_balance():
    book = _book()
    book.layers[0].litres_in += 1
    assert "MASS_BALANCE" in _failed(book)


def test_tamper_double_sale():
    book = _book()
    d = book.days[1]
    book.days[1] = type(d)(**{**d.__dict__, "draws": d.draws + d.draws[:1]})
    assert "NO_DOUBLE_SALES" in _failed(book)


def test_tamper_inventory_value_and_journal():
    book = _book()
    book.journal.append(type(book.journal[0])("JX", book.days[0].on, "X", "X",
                                              (Posting(Account.INVENTORY, Currency.USD, D(5)),)))
    book.balances[(Account.INVENTORY, Currency.USD)] += 5
    failed = _failed(book)
    assert {"JOURNAL_BALANCED", "INVENTORY_VALUE_MATCHES"} <= set(failed)


def test_tamper_lot_and_shortfall():
    book = _book()
    book.lots["O1"].discharged -= 1
    ob = next(iter(book.obligations.values()))
    ob.shortfall_days += 1
    assert {"LOT_CONSERVATION", "SHORTFALL_EXPLAINED"} <= set(_failed(book))


def test_report_is_json_serialisable_and_exact():
    rep = report(copy.deepcopy(_book()))
    text = json.dumps(rep)
    assert "E+" not in text and json.loads(text)["status"] == "PASS"
