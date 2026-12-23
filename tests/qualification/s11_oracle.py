"""One path of the S11 simulator in plain Python, written without the package.

Takes the pump price of each day as given (the pricing rules are checked against S08). Demand, fund, importer,
cargoes, supplier credit and dollar reserves are recomputed with ordinary variables, cargo by cargo and bill by bill.
"""

import math


def run(months, diesel, logistics, fx, own_quota, outflow, price, *, need, home, elasticity, seed, usd_share, limit, used, term, halt, stock_days, lead, cycle, lag,
        importer_cash, comfort, floor, full, opening_musd, base_landed, local=0.8, keep=0.87):
    n, p0, base = len(price), price[0], need - home
    net = [math.floor(((d + g) * x + local) * 1e6 + 0.5 + 1e-6) / 1e6 for d, g, x in zip(diesel, logistics, fx)]
    usd = [round((c - local) / x, 6) for c, x in zip(net, fx)]
    fund_usd = math.floor(seed * usd_share / fx[0] * 100) / 100
    fund = seed - fund_usd * fx[0]
    unpaid, claims = 0.0, []
    tank, stock, outside = (stock_days + cycle) * base, stock_days * base, 0.0
    at_sea = {t: base * cycle for t in range(0, lead, cycle)}
    money = importer_cash
    bills = [[limit * used / term, k] for k in range(term)]  # [USD left, due day]: the opening debt in equal parts, then each cargo
    level, spent = opening_musd - fund_usd / 1e6, 0.0
    out = {k: [] for k in ("ask", "sold", "fund", "fund_usd", "unpaid", "stock", "money", "debt", "limit")}

    def pay(amount):
        """Oldest bill first. Money beyond every bill is kept as a credit with the supplier."""
        for b in bills:
            part = min(b[0], amount)
            b[0] -= part
            amount -= part
        if amount > 0:
            bills.append([-amount, 10**9])

    for t in range(n):
        m = months[t]
        rate = fx[m]
        ask = max(need * (price[t] / p0) ** -elasticity, home) - home
        if t == 0 or months[t - 1] != m:
            if t:
                level = max(level + (base * months.count(m - 1) * base_landed - spent) / 1e6 - outflow[m - 1], 0)
            spent = 0.0
            caps = [q for q in (own_quota[m],) if q is not None]
            if level < comfort:
                caps.append(float(round(full * max((level - floor) / (comfort - floor), 0))))
            cap = min(caps) if caps else math.inf
            if usd_share and t and cap == math.inf and unpaid <= 0:
                add = min(max(usd_share * max(fund + fund_usd * rate, 0) / rate - fund_usd, 0), max(fund, 0) / rate)
                fund_usd, fund, spent = fund_usd + add, fund - add * rate, spent + add
        outside += at_sea.pop(t, 0.0)
        moved = min(outside, max(tank - stock, 0))
        stock, outside = stock + moved, outside - moved
        sold = min(ask, stock)
        stock -= sold

        claims.append(sold * (price[t] * keep - net[m]))
        due = claims[t - lag] if t >= lag else 0.0
        fund += max(due, 0)
        unpaid += max(-due, 0)
        a = min(max(fund, 0), unpaid)
        b = min(fund_usd, (unpaid - a) / rate)
        fund, fund_usd, unpaid = fund - a, fund_usd - b, unpaid - a - b * rate
        money += sold * (price[t] * keep - local) + a - max(due, 0)
        if b:
            pay(b)
        if t % cycle == 0 and t + lead < n:
            want = max((lead + cycle + stock_days - 1) * ask - stock - outside - sum(at_sea.values()), 0)
            debt = sum(x[0] for x in bills)
            late = sum(x[0] for x in bills if x[1] <= t - 1) + sum(x[0] for x in bills if x[1] == 10**9) > 1e-4
            room = 0 if late and halt else max(limit - debt, 0)
            litres = min(want, 1.5 * cycle * ask, math.floor(room / usd[m] + 1e-6))
            if litres > 0:
                at_sea[t + lead] = at_sea.get(t + lead, 0.0) + litres
                credit = sum(x[0] for x in bills if x[1] == 10**9)
                bills = [x for x in bills if x[1] != 10**9]
                bills.append([litres * usd[m], t + term])
                if credit:
                    pay(-credit)
        debt = sum(x[0] for x in bills)
        now = sum(x[0] for x in bills if x[1] <= t)
        usual = min(limit * used, max(limit - cycle * ask * usd[m], 0))
        needed = max(debt - usual, now, 0)
        affordable = max(money, 0) / rate
        buy = min(needed, cap, affordable)
        swap = min(min(needed, affordable) - buy, fund_usd)
        pay(buy + swap)
        money -= (buy + swap) * rate
        fund, fund_usd, spent = fund + swap * rate, fund_usd - swap, spent + buy
        for k, v in (("ask", ask), ("sold", sold), ("fund", fund), ("fund_usd", fund_usd), ("unpaid", unpaid), ("stock", stock + outside), ("money", money),
                     ("debt", sum(x[0] for x in bills)), ("limit", cap)):
            out[k].append(v)
    return out


def brute_frontier(values, eps):
    """Names nobody beats: pairwise, by the definition."""
    names = list(values)
    keep = []
    for a in names:
        beaten = False
        for b in names:
            if a != b and all(values[b][i] <= values[a][i] for i in range(len(eps))) and any(values[a][i] - values[b][i] > eps[i] for i in range(len(eps))):
                beaten = True
        if not beaten:
            keep.append(a)
    return keep
