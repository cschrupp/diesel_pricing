"""Independent oracle for S09. Imports nothing from ``bdpl``: only the standard library.

It settles a hedge tape from its JSON with exact fractions and one equity figure per day, without a
journal, and restates the payoff, retention and attribution rules in their plainest form.
"""

from collections import defaultdict
from datetime import date, timedelta
from fractions import Fraction as F

LITRES = F(42_000) * F("3.785411784")  # one contract


def call(price, strike):
    return max(price - strike, F(0))


def put(price, strike):
    return max(strike - price, F(0))


class _Purse:
    """Free cash, posted collateral, a credit line, and what is owed and could not be paid."""

    def __init__(self):
        self.free = self.posted = self.debt = self.interest = F(0)
        self.owed = F(0)
        self.line = None
        self.day = None

    def room(self):
        ok = self.line and self.line.get("available", True) and self.day < date.fromisoformat(self.line["maturity"])
        return F(self.line["limit_usd"]) - self.debt if ok else F(0)

    def reach(self, need):
        x = min(max(need - self.free, F(0)), self.room())
        self.free += x
        self.debt += x

    def pay(self, x):
        self.reach(x)
        done = min(self.free, x)
        self.free -= done
        self.owed += x - done

    def clear(self):
        x, self.owed = self.owed, F(0)
        self.pay(x)


def settle(t):
    """{day: (cash, collateral, receivable, unpaid, debt, interest due)}, trades opened, BOB handed to the fund."""
    p, book, documented, coming = _Purse(), {}, {}, []
    opened, bob, out = [], F(0), {}
    rate, cut = F(t["margin"]["initial_rate"]), 1 - F(t["margin"].get("haircut", "0"))
    by_day = defaultdict(list)
    for e in t["events"]:
        by_day[date.fromisoformat(e["on"])].append(e)
    lag = timedelta(days=t["payout_lag_days"])

    def collateral():
        margined = [x for x in book.values() if x["kind"] != "CALL"]
        need = (sum(rate * x["fwd"] * x["l"] for x in margined) + max(sum((x["put"] - x["call"]) * x["l"] for x in margined), F(0))) / cut
        short = need - p.posted
        if short > 0:
            p.reach(short)
        if (short > 0 and (p.free < short or p.owed)):
            return leave()
        p.free, p.posted = p.free - short, need
        p.clear()
        if p.owed and p.posted:
            leave()

    def leave():
        p.free, p.posted = p.free + p.posted, F(0)
        worth = sum((x["call"] - x["put"]) * x["l"] for x in book.values() if x["kind"] == "COLLAR")
        for k in [k for k, x in book.items() if x["kind"] != "CALL"]:
            del book[k]
        p.free += max(worth, F(0))
        p.pay(max(-worth, F(0)))
        p.clear()

    day, end = date.fromisoformat(t["start"]), date.fromisoformat(t["end"])
    while day <= end:
        p.day = day
        p.free += sum(x for d, x, _ in coming if d == day)
        coming = [c for c in coming if c[0] != day]
        p.clear()
        for e in by_day[day]:
            kind = e["type"]
            if kind == "FUND":
                p.free += F(e["usd"])
            elif kind == "FACILITY":
                p.line = e
            elif kind == "TOP_UP":
                p.free += min(F(e["bob"]) / F(e["bob_per_usd"]), F(e["usd_available"]))
            elif kind == "EXPOSURE":
                documented[e["month"]] = F(e["litres"])
            elif kind == "TRANSFER":
                p.reach(F(e["usd"]))
                x = min(p.free, F(e["usd"]))
                p.free -= x
                bob += x * F(e["bob_per_usd"])
            elif kind == "OPEN":
                litres = e["contracts"] * LITRES
                already = sum(x["l"] for x in book.values() if x["month"] == e["covers"])
                fair_call, fair_put = F(e.get("call_value", "0")), F(e.get("put_value", "0"))
                first = F(e.get("premium_usd_per_l", "0")) * litres + F(e.get("fee_usd", "0"))
                lock = 0 if e["instrument"] == "CALL" else (rate * F(e["forward"]) + max(fair_put - fair_call, F(0))) * litres / cut
                if already + litres <= documented.get(e["covers"], F(0)) and not p.owed and first + lock <= p.free + p.room():
                    p.pay(first)
                    book[e["trade_id"]] = {"kind": e["instrument"], "month": e["covers"], "l": litres, "fwd": F(e["forward"]), "call": fair_call, "put": fair_put,
                                           "kc": F(e.get("call_strike") or 0), "kp": F(e.get("put_strike") or 0), "who": e["counterparty"]}
                    opened.append(e["trade_id"])
                collateral()
            elif kind == "CLOSE":
                x = book.pop(e["trade_id"])
                p.free += 0 if x["kind"] == "FUTURES" else (x["call"] - x["put"]) * x["l"]
                p.pay(F(e.get("fee_usd", "0")))
                collateral()
            elif kind == "MARK":
                price, values, moved = F(e["benchmark"]), {v["trade_id"]: v for v in e["values"]}, F(0)
                done = [k for k, x in book.items() if date.fromisoformat(x["month"]) <= day]
                for k, x in book.items():
                    now = price if k in done else F(values[k]["forward"])
                    moved += (now - x["fwd"]) * x["l"] if x["kind"] == "FUTURES" else 0
                    x["fwd"] = now
                    x["call"], x["put"] = (F(0), F(0)) if k in done else (F(values[k].get("call", "0")), F(values[k].get("put", "0")))
                p.free += max(moved, F(0))
                p.pay(max(-moved, F(0)))
                for k in done:
                    x = book.pop(k)
                    if x["kind"] != "FUTURES" and call(price, x["kc"]):
                        coming.append((day + lag, call(price, x["kc"]) * x["l"], x["who"]))
                    if x["kind"] == "COLLAR":
                        p.pay(put(price, x["kp"]) * x["l"])
                collateral()
            elif kind == "COUNTERPARTY_DEFAULT":
                coming = [(date.fromisoformat(e["recovery_on"]), x * F(e["recovery"]), w) if w == e["counterparty"] else (d, x, w) for d, x, w in coming]
                book = {k: x for k, x in book.items() if x["who"] != e["counterparty"]}
        if p.line and p.line.get("available", True) and day <= date.fromisoformat(p.line["maturity"]):
            p.interest += (p.debt * F(p.line["annual_rate"]) + (F(p.line["limit_usd"]) - p.debt) * F(p.line["commitment_rate"])) / 360
            if day == date.fromisoformat(p.line["maturity"]):
                x, p.debt, p.interest = p.debt + p.interest, F(0), F(0)
                p.pay(x)
        out[day] = (p.free, p.posted, sum((x for _, x, _ in coming), F(0)), p.owed, p.debt, p.interest)
        day += timedelta(days=1)
    return out, opened, bob


def opening_cash_needed(flows):
    """[(day, signed USD)] → least opening cash, tried day by day."""
    return max([F(0)] + [-sum(x for d, x in flows if d <= day) for day, _ in flows])


def keep(base, others, limit):
    """base/others: {alternative: {measure: (difference, standard error)}}; lower is better. True only without any defect."""
    for ms in base.values():
        if not any(d < -limit * s for d, s in ms.values()):
            return False
    return not any(d > limit * s for table in [base, *others] for ms in table.values() for d, s in ms.values())


def cost_rise(litres, before, after):
    """Total rise in BOB: litres times the difference between two prices in BOB."""
    usd = lambda x: x["benchmark"] + x["basis"] + x["logistics"]
    return litres * (usd(after) * after["fx"] - usd(before) * before["fx"])
