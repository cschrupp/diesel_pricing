"""One path of a fund held in dollars, in plain Python, written without the package.

The pump price of each day is given. Fund, central bank, importer, cargoes and supplier bills are recomputed cargo by cargo
and bill by bill. The bank's dollars are followed as a list of movements, not as a running level.
"""

import math

CREDIT = 10**9  # due day of money the supplier holds for us


def run(months, diesel, logistics, fx, own_quota, outflow, price, *, need, home, elasticity, seed, share, change, refill_month, always, lends, keeps, limit, used, term, stock_days,
        lead, cycle, lag, importer_cash, comfort, floor, full, opening_musd, base_landed, local=0.8, keep=0.87):
    n, p0, base = len(price), price[0], need - home
    net = [math.floor(((d + g) * x + local) * 1e6 + 0.5 + 1e-6) / 1e6 for d, g, x in zip(diesel, logistics, fx)]
    usd = [round((c - local) / x, 6) for c, x in zip(net, fx)]
    dollars = math.floor(seed * share / fx[0] * 100) / 100
    bolivianos = seed - dollars * fx[0]
    unpaid, claims = 0.0, []
    tank, stock, outside = (stock_days + cycle) * base, stock_days * base, 0.0
    at_sea = {t: base * cycle for t in range(0, lead, cycle)}
    money = importer_cash
    bills = [[limit * used / term, k] for k in range(term)]
    bank = opening_musd + change * seed / fx[0] / 1e6
    sold_by_bank = changed = 0.0
    out = {k: [] for k in ("ask", "sold", "cash", "fund_usd", "arrears", "stock", "debt", "refill", "lent", "level")}

    def pay(amount):
        for b in sorted((b for b in bills if b[1] != CREDIT), key=lambda b: b[1]):
            part = min(b[0], amount)
            b[0] -= part
            amount -= part
        if amount > 0:
            bills.append([-amount, CREDIT])

    for t in range(n):
        m = months[t]
        rate = fx[m]
        ask = max(need * (price[t] / p0) ** -elasticity, home) - home
        if t == 0 or months[t - 1] != m:
            if t:
                usual_month = base * months.count(m - 1) * base_landed
                bank = max(bank + (usual_month - sold_by_bank - changed) / 1e6 - outflow[m - 1], 0)
            sold_by_bank = changed = 0.0
            caps = [] if own_quota[m] is None else [own_quota[m]]
            if bank < comfort:
                caps.append(float(round(full * max((bank - floor) / (comfort - floor), 0))))
            cap = min(caps, default=math.inf)
        outside += at_sea.pop(t, 0.0)
        moved = min(outside, max(tank - stock, 0))
        stock, outside = stock + moved, outside - moved
        sold = min(ask, stock)
        stock -= sold

        claims.append(sold * (price[t] * keep - net[m]))
        due = claims[t - lag] if t >= lag else 0.0
        bolivianos += max(due, 0)
        unpaid += max(-due, 0)
        x = min(dollars, unpaid / rate)
        y = min(max(bolivianos, 0), max(unpaid - x * rate, 0))
        dollars, bolivianos, unpaid = dollars - x, bolivianos - y, unpaid - x * rate - y
        if x:
            pay(x)
        money += sold * (price[t] * keep - local) + y - max(due, 0)
        turned = 0.0
        if share and (cap == math.inf or always) and unpaid <= 0.005:
            lacks = share * max(bolivianos + dollars * rate, 0) / rate - dollars
            left = math.inf if refill_month is None else refill_month * 1e6 - changed
            turned = max(min(lacks, max(bolivianos, 0) / rate, left, max(bank * 1e6 - sold_by_bank - changed, 0)), 0)
            dollars, bolivianos, changed = dollars + turned, bolivianos - turned * rate, changed + turned
        if t % cycle == 0 and t + lead < n:
            want = max((lead + cycle + stock_days - 1) * ask - stock - outside - sum(at_sea.values()), 0)
            debt = sum(b[0] for b in bills)
            late = sum(b[0] for b in bills if b[1] <= t - 1) + sum(b[0] for b in bills if b[1] == CREDIT) > 1e-4
            room = 0 if late else max(limit - debt, 0)
            litres = min(want, 1.5 * cycle * ask, math.floor(room / usd[m] + 1e-6))
            if litres > 0:
                at_sea[t + lead] = at_sea.get(t + lead, 0.0) + litres
                held = -sum(b[0] for b in bills if b[1] == CREDIT)
                bills = [b for b in bills if b[1] != CREDIT]
                bills.append([litres * usd[m], t + term])
                if held:
                    pay(held)
        debt = sum(b[0] for b in bills)
        ripe = sum(b[0] for b in bills if b[1] <= t or b[1] == CREDIT)
        usual = min(limit * used, max(limit - cycle * ask * usd[m], 0))
        needed, affordable = max(debt - usual, ripe, 0), max(money, 0) / rate
        buy = min(needed, cap, affordable)
        lent = min(min(needed, affordable) - buy, max(dollars - keeps * 1e6, 0)) if share and lends else 0.0
        pay(buy + lent)
        money -= (buy + lent) * rate
        bolivianos, dollars, sold_by_bank = bolivianos + lent * rate, dollars - lent, sold_by_bank + buy
        for k, v in (("ask", ask), ("sold", sold), ("cash", bolivianos), ("fund_usd", dollars), ("arrears", unpaid), ("stock", stock + outside), ("debt", sum(b[0] for b in bills)),
                     ("refill", turned), ("lent", lent), ("level", bank)):
            out[k].append(v)
    return out
