"""Independent S04 oracle: a physical and cash replay that never imports ``bdpl``, and hand-derived values.

R2 §9 asks for evaluators built without the production engine. ``replay`` reads a tape's JSON with
``json`` and ``Decimal`` only and follows the documented day order (events, arrivals, domestic
output, discharge, sales, payments, departures). It assumes USD is always available (no quota or
freeze binds), so it covers E22, E24, E25 and E26; E23's FX freeze is checked against ``HAND``.
``HAND`` holds values derived by hand from each tape's ``source_note``.
"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

D = Decimal


def _d(s: str) -> date:
    return date.fromisoformat(s)


def replay(path: Path) -> dict:
    t = json.loads(path.read_text())
    cap = D(t["storage_capacity_l"])
    layers = [[s["origin"], D(s["litres"])] for s in t["opening_stock"]]  # FIFO: [origin, litres left]
    cash = defaultdict(D, {"BOB": D(t["opening_cash_bob"]), "USD": D(t["opening_cash_usd"])})
    demand, dom = t["demand"], t["domestic"]
    routes = {r: True for r in t["routes"]}
    lots: dict[str, dict] = {}
    due: list[tuple[date, str, D]] = []  # (due date, currency, amount): all paid on the due date
    days = []
    sold_origin, elig_origin = defaultdict(D), defaultdict(D)
    events = defaultdict(list)
    for e in t["events"]:
        events[_d(e["on"])].append(e)
    day, end = _d(t["start"]), _d(t["end"])
    while day <= end:
        lost = D(0)
        for e in events[day]:
            k = e["type"]
            if k == "DEMAND_RATE":
                demand = e
            elif k == "DOMESTIC_RATE":
                dom = e
            elif k == "ROUTE_STATUS":
                routes[e["route"]] = e["open"]
            elif k == "ORDER":
                value = D(e["litres"]) * D(e["usd_per_l"])
                lots[e["lot_id"]] = {"e": e, "state": "ORDERED", "eta": None, "left": D(e["litres"]),
                                     "reject": False, "value": value, "paid": D(0), "claim": D(0)}
                if e["term"] == "PREPAY":
                    due.append((day + timedelta(days=e["pay_within_days"]), "USD", value))
                    lots[e["lot_id"]]["paid"] = value  # oracle assumption: USD available on the due date
            elif k == "CARGO_DELAY":
                lots[e["lot_id"]]["eta"] += timedelta(days=e["days"])
            elif k == "QUALITY_REJECTION":
                lots[e["lot_id"]]["reject"] = True
            elif k == "SUPPLIER_DEFAULT":
                lot = lots[e["lot_id"]]
                if lot["state"] in ("ORDERED", "IN_TRANSIT"):
                    lot["state"] = "DEFAULTED"
                    lot["claim"] = lot["paid"]
            elif k == "SUPPLIER_REFUND":
                lots[e["lot_id"]]["claim"] -= D(e["usd_amount"])
                cash["USD"] += D(e["usd_amount"])
            elif k == "WRITE_OFF":
                lots[e["lot_id"]]["claim"] -= D(e["usd_amount"])
            elif k == "LOSS":
                q = D(e["litres"])
                lost += q
                for ly in layers:
                    take = min(ly[1], q)
                    ly[1] -= take
                    q -= take
        stock = lambda: sum((ly[1] for ly in layers), D(0))
        open_l = stock() + lost
        for lot in lots.values():  # arrivals
            if lot["state"] == "IN_TRANSIT" and lot["eta"] <= day:
                if not routes[lot["e"]["route"]]:
                    lot["eta"] = day + timedelta(days=1)
                elif lot["reject"]:
                    lot["state"] = "REJECTED"
                    lot["claim"] = lot["paid"]
                else:
                    lot["state"] = "WAITING"
                    if lot["e"]["term"] == "ON_ARRIVAL":
                        due.append((day + timedelta(days=lot["e"]["pay_within_days"]), "USD", lot["value"]))
        made = min(D(dom["litres_per_day"]), cap - stock())
        if made > 0:
            layers.append(["DOMESTIC", made])
            due.append((day + timedelta(days=dom["pay_within_days"]), "BOB", made * D(dom["cost_bob_per_l"])))
        discharged = D(0)
        for lot in lots.values():
            if lot["state"] == "WAITING":
                take = min(lot["left"], cap - stock())
                if take > 0:
                    layers.append(["IMPORTED", take])
                    lot["left"] -= take
                    discharged += take
                if lot["left"] == 0:
                    lot["state"] = "DONE"
        req = D(demand["litres_per_day"])
        share = D(demand["eligible_share"])
        sold = min(req, stock())
        elig = sold * share if t["rationing"] == "PRO_RATA" else min(sold, req * share)
        q, el = sold, elig
        for ly in layers:
            take = min(ly[1], q)
            e_take = min(take, el)
            ly[1] -= take
            q -= take
            el -= e_take
            sold_origin[ly[0]] += take
            elig_origin[ly[0]] += e_take
        cash["BOB"] += sold * D(demand["cash_bob_per_l"])
        for when, ccy, amount in due:
            if when == day:
                cash[ccy] -= amount
        for lot in lots.values():  # departures
            e = lot["e"]
            if lot["state"] == "ORDERED" and routes[e["route"]]:
                pay_day = _d(e["on"]) + timedelta(days=e["pay_within_days"]) if e["term"] == "PREPAY" else _d(e["on"])
                if day >= pay_day:
                    lot["state"] = "IN_TRANSIT"
                    lot["eta"] = day + timedelta(days=e["lead_time_days"])
        days.append({"on": day.isoformat(), "open": open_l, "close": stock(), "requested": req, "sold": sold,
                     "eligible_requested": req * share, "eligible_sold": elig, "discharged": discharged,
                     "domestic": made, "lost": lost})
        day += timedelta(days=1)
    return {"days": days, "cash": dict(cash), "sold_by_origin": dict(sold_origin),
            "eligible_by_origin": dict(elig_origin), "claims": {k: v["claim"] for k, v in lots.items()},
            "states": {k: v["state"] for k, v in lots.items()}}


HAND = {
    "E22_MASS_BALANCE": {
        # 400,000 + 500,000 + 450,000 + 10 × 30,000 − 10 × 100,000 − 5,000
        "close": D(645000),
        # L2 arrives 6 Dec with 420,000 L of room (580,000 in stock after domestic): 30,000 wait one day
        "awaiting_on": ("2026-12-06", D(30000)),
        # 10,000,000 + 1,000,000 L × 16.41 − 5 domestic days paid (1–5 Dec) × 30,000 × 9.00
        "cash_bob": D(25060000),
        # 1,000,000 − 500,000 × 0.72 − 450,000 × 0.72
        "cash_usd": D(316000),
        "domestic_payable_bob": D(1350000),  # 6–10 Dec output, due 11–15 Dec
    },
    "E23_FX_FREEZE": {
        "unserved": D(700000),  # 7–13 Dec at 100,000 L/day
        "stockout": ("2026-12-07", "2026-12-13"),
        "short_days": {"FX_FROZEN": 7, "FX_QUOTA_EXHAUSTED": 1},  # 1–7 Dec frozen; 8 Dec 200,000 of 360,000
        "gap": {"2026-12-01": D(360000), "2026-12-08": D(160000), "2026-12-09": D(0)},
        "departed": "2026-12-09", "arrived": "2026-12-14", "delay_days": 8,
        # 50,000,000 + 900,000 L × 16.41 − 360,000 × 12.50 × 1.005
        "cash_bob": D(60246500),
    },
    "E24_DISRUPTION": {
        "unserved": D(340000),  # 20,000 on 4 Dec, 80,000 a day 5–8 Dec
        "arrivals": {"A1": "2026-12-09", "B1": "2026-12-11"},
        "late_causes": {"ROUTE_OUTAGE": 3, "CARGO_DELAY": 1},  # stockout days 6–8 Dec (A1), 8 Dec (B1)
    },
    "E25_VOLUME": {
        "sold_by_origin": {"DOMESTIC": D(50000), "IMPORTED": D(100000)},
        "eligible_by_origin": {"DOMESTIC": D(50000), "IMPORTED": D(70000)},
        "unserved": D(90000), "eligible_unserved": D(60000), "zero_demand_days": 4,
    },
    "E26_PAYMENT": {
        "cash_usd": D(1566000),  # 2,000,000 − 350,000 − 216,000 + 200,000 + 216,000 − 284,000
        "claims_open": {"PP1": D(100000), "PP2": D(0)},  # 350,000 − 200,000 refund − 50,000 written off
        "states": {"PP1": "DEFAULTED", "PP2": "REJECTED", "CR1": "REJECTED", "CR2": "DISCHARGED"},
        "close": D(600000),  # 1,200,000 + 400,000 (CR2) − 20 × 50,000
        "rejected_events": ["DEF_CR2"],
    },
}
