"""Builders shared by the S03 ledger tests. Values are SYNTHETIC."""

import json
from decimal import Decimal

from bdpl.ledger.contracts import EventTape

D = Decimal
MARK = {"event_id": "MARK0", "on": "2026-12-01", "type": "FX_MARK", "bob_per_usd": "11.75", "kind": "REFERENCE",
        "evidence_class": "SYNTHETIC", "source_ref": "test"}


def tape(events, *, start="2026-12-01", end="2026-12-31", **kw) -> EventTape:
    return EventTape.model_validate_json(json.dumps({"tape_id": "T_TEST", "title": "test", "evidence_class": "SYNTHETIC",
                                                     "start": start, "end": end, "mark": MARK, "events": events, **kw}))


def opening(i, entity, ccy, amount, on="2026-12-01"):
    return {"event_id": i, "on": on, "type": "OPENING", "entity": entity, "currency": ccy, "amount": amount}


def seed(amount, ccy="BOB", on="2026-12-01"):
    return {"event_id": f"SEED_{ccy}", "on": on, "type": "CAPITAL_INJECTION", "currency": ccy, "amount": amount,
            "authorization": "test"}


def sale(i, on, cost, lag=5, q="1000000", p="18.86", **kw):
    return {"event_id": i, "on": on, "type": "SALE", "litres": q, "pump_price_bob_per_l": p,
            "compensated_cost_bob_per_l": cost, "vat_rate": "0.13", "cost_evidence": "SYNTHETIC",
            "settlement_lag_days": lag, **kw}


def purchase(i, on, entity, ccy, net, due, vat="0"):
    return {"event_id": i, "on": on, "type": "PURCHASE", "entity": entity, "supplier": "SUP", "currency": ccy,
            "net_amount": net, "input_vat_bob": vat, "due": due}
