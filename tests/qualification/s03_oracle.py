"""Independent S03 oracle: hand-derived golden values and a cash recomputation that never imports ``bdpl``.

R2 §9 asks for an evaluator that builds cash oracles without the production engine. ``cash_oracle``
reads a tape's JSON with ``json`` and ``Decimal`` only and handles the cases where every obligation
is fully paid on its due date (E15, E16, E18, E20). ``HAND`` holds values derived by hand from the
fixture notes; the derivation of each number is written next to it.
"""

from __future__ import annotations

import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

D = Decimal


def cash_oracle(path: Path) -> dict[tuple[str, str], Decimal]:
    """Final unrestricted cash per (entity, currency), assuming no shortfall ever occurs."""
    tape = json.loads(path.read_text())
    cash: defaultdict[tuple[str, str], Decimal] = defaultdict(Decimal)
    vat_out: list[tuple[str, Decimal]] = []
    vat_in: list[tuple[str, Decimal]] = []
    carry = D(0)
    for e in tape["events"]:
        t = e["type"]
        if t == "OPENING":
            cash[(e["entity"], e["currency"])] += D(e["amount"])
        elif t == "CAPITAL_INJECTION":
            cash[("TREASURY", e["currency"])] -= D(e["amount"])
            cash[("FUND", e["currency"])] += D(e["amount"])
        elif t == "SALE":
            q, p, levy = D(e["litres"]), D(e["pump_price_bob_per_l"]), D(e.get("levy_bob_per_l", "0"))
            rate, cost = D(e["vat_rate"]), D(e["compensated_cost_bob_per_l"])
            base = p if (not levy or e.get("levy_in_vat_base")) else p - levy
            vat = q * rate * base
            j = q * p - vat - q * cost
            cash[("IMPORTER", "BOB")] += q * p - j  # consumers pay q × P; importer settles J with the fund
            cash[("FUND", "BOB")] += j
            vat_out.append((e["on"], vat))
        elif t == "PURCHASE":
            cash[(e["entity"], e["currency"])] -= D(e["net_amount"]) + D(e["input_vat_bob"])
            if D(e["input_vat_bob"]):
                vat_in.append((e["on"], D(e["input_vat_bob"])))
        elif t == "VAT_DECLARATION":
            out = sum((v for d, v in vat_out if d <= e["period_end"]), D(0))
            inp = sum((v for d, v in vat_in if d <= e["period_end"]), D(0)) + carry
            vat_out = [(d, v) for d, v in vat_out if d > e["period_end"]]
            vat_in = [(d, v) for d, v in vat_in if d > e["period_end"]]
            net = max(out - inp, D(0))
            carry = max(inp - out, D(0))
            cash[("IMPORTER", "BOB")] -= net
            cash[("TREASURY", "BOB")] += net
        elif t == "FX_TRADE":
            usd, bob = D(e["usd_amount"]), D(e["usd_amount"]) * D(e["bob_per_usd"])
            sign = 1 if e["buy"] == "USD" else -1
            cash[(e["entity"], "USD")] += sign * usd
            cash[(e["entity"], "BOB")] -= sign * bob + D(e["fee_bob"])
        elif t == "FX_MARK":
            pass  # valuation only: no cash
        else:
            raise ValueError(f"oracle does not model {t}")
    return dict(cash)


# Hand ledger. VAT T = 0.13 × 18.86 = 2.4518 throughout unless stated.
HAND = {
    "E15_JOURNAL": {
        # J1 = 1e6 × (18.86 − 2.4518 − 15.00) = +1,408,200 (importer → fund, due 7 Dec)
        # J2 = 1e6 × (18.86 − 2.4518 − 17.50) = −1,091,800 (fund → importer, due 8 Dec)
        # VAT: output 2 × 2,451,800 = 4,903,600 − input 3,900,000 = 1,003,600 paid 15 Jan
        "cash": {("FUND", "BOB"): D("2316400"),  # 2,000,000 + 1,408,200 − 1,091,800
                 ("IMPORTER", "BOB"): D("3500000"),  # 1,000,000 + 37,720,000 − 1,408,200 + 1,091,800 − 33,900,000 − 1,003,600
                 ("TREASURY", "BOB"): D("9003600")},  # 10,000,000 − 2,000,000 + 1,003,600
        "paid_on": {"CLAIM-S1": "2026-12-07", "CLAIM-S2": "2026-12-08", "TRADE-P1": "2026-12-20",
                    "VAT-V1": "2027-01-15"},
        "j": {"S1": D("1408200"), "S2": D("-1091800")},
    },
    "E16_LEVY": {
        # inside base: T = 0.13 × 19.11 = 2.4843; J = 1e6 × (19.11 − 2.4843 − 16.41) = 215,700
        # outside base: T = 0.13 × 18.86 = 2.4518; J = 1e6 × (19.11 − 2.4518 − 16.41) = 248,200
        "j": {"S_IN": D("215700"), "S_OUT": D("248200")},
        "vat_per_l": {"S_IN": D("2.4843"), "S_OUT": D("2.4518")},
        "levy_total": D("500000"),  # 2 × 1e6 × 0.25, inside J
        "fund_cash": D("963900"),  # 500,000 + 215,700 + 248,200: no second levy receipt
    },
    "E17_LIQUIDITY": {
        # J = −1,091,800 due 8 Dec; fund holds 500,000, no facility
        "fund_cash": D("0"), "outstanding": D("591800"), "days_outstanding": 23,  # 8 → 31 Dec
        "shortfall_days": 24, "first_shortfall": "2026-12-08",  # 8..31 Dec inclusive
    },
    "E18_FX": {
        # buy 100,000 USD at 11.80 = 1,180,000 + fee 1,180; sell 40,000 at 11.95 = 478,000 − fee 478
        "cash": {("FUND", "BOB"): D("4296342"), ("FUND", "USD"): D("60000")},
        "fees": D("1658"),
        "valuation_gain": D("25000"),  # 100,000 USD × (12.00 − 11.75), memo only
        "nav_end": D("5016342"),  # 4,296,342 + 60,000 × 12.00
    },
    "E19_COLLATERAL": {
        # 1,000,000 USD; 600,000 encumbered 5 Dec; invoice 700,000 due 10 Dec
        "payments": [("2026-12-10", D("400000")), ("2026-12-15", D("300000"))],
        "shortfall_days": 5,  # 10..14 Dec
        "fund_usd_end": D("300000"),
    },
    "E20_TAX": {
        # Nov: output 2,451,800 − credits 3,000,000 → 0 due, 548,200 carried
        # Dec: 2,451,800 − (1,500,000 + 548,200) = 403,600 paid 20 Jan
        "gross": D("4903600"), "credits": D("4500000"), "net_nov": D("0"), "carry_nov": D("548200"),
        "net_dec": D("403600"), "collected": D("403600"), "paid_on": "2027-01-20",
        "treasury_cash": D("1303600"),  # 1,000,000 − 100,000 + 403,600
    },
    "E21_TIMING": {
        # J −1,091,800 due 15 Dec vs 1,000,000 cash; +1,408,200 arrives 20 Dec
        "payments": [("2026-12-15", D("1000000")), ("2026-12-20", D("91800"))],
        "shortfall_days": 5, "first_shortfall": "2026-12-15",
        "fund_month_end_cash": D("1316400"),  # 1,000,000 + 1,408,200 − 1,091,800
    },
    "LIFECYCLE": {
        # 300,000 seed + 500,000 draw on 10 Dec pay 800,000 of 1,091,800; 291,800 paid 20 Dec
        # interest 500,000 × 0.08 × 12/360 = 1,333.33 by 22 Dec; + 1 day = 111.11 → 1,444.44 at repayment
        "draw": D("500000"), "first_payment": D("800000"), "shortfall_days": 10,
        "interest": D("1444.44"),
        "returned": D("614955.56"),  # 300,000 + 1,408,200 − 1,091,800 − 500,000 − 1,444.44
        "fund_result": D("314955.56"),
    },
    "GOV_DEC_2026": {
        # J per litre = 18.86 − 2.4518 − 16.41 = −0.0018; 4 × 49,000,000 L
        "j_week": D("-88200"), "fund_cash": D("4647200"),
    },
}
