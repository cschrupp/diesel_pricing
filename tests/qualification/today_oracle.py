"""One path, plain Python, one day at a time. Written from the text of the study, without the simulator's code or numpy.

Covers today's rule, and the monthly cap and the six-month average with the reserve charge and the safety valve, with the
fund, the importer, its cargoes, its credit and the central bank's dollars. No crisis on demand or cargoes.
``in_dollars``: the fund starts with dollars taken from the central bank, which changes its bolivianos while it does not limit dollars.
"""

import math


def up(x):
    return math.ceil(x * 100 - 1e-6) / 100


def down(x):
    return math.floor(x * 100 + 1e-6) / 100


def near(x, digits=2):
    return math.floor(x * 10**digits + 0.5 + 1e-6) / 10**digits


def life(diesel, fx, extra, quota, drain, month, weekday, decide, *, rule, quotations, fund, target, link, base_landed, start_price, usual_price, valve_every=7,
         keep=0.87, local=0.8, lag=7, lead=45, cycle=5, start_money=0.0, reserves=776.0, need=6.5e6, home=0.5e6, elastic=0.1, credit=500e6, used=0.43, term=90, stock_days=10, big_order=1.5, in_dollars=False, fund_keeps=106e6):
    """``quota``: rationing of dollars that belongs to the path itself. ``link(level)`` gives dollars a day. Returns daily lists."""
    days, size = len(month), {}
    for m in month:
        size[m] = size.get(m, 0) + 1
    seen_d, seen_r, known, ref = [diesel[0]] * quotations, [fx[0]] * quotations, [], []
    for t in range(days):
        if weekday[t]:
            seen_d, seen_r = seen_d[1:] + [diesel[t]], seen_r[1:] + [fx[month[t]]]
        ref.append(sum(seen_d) / quotations)
        known.append(near((ref[-1] + extra[month[t]]) * sum(seen_r) / quotations + local, 6))
    want = lambda p: max(need * (p / usual_price) ** -elastic, home) - home
    base = need - home
    price, in_force, ask = start_price, ref[0], want(start_price)
    cash, late_fund, money = fund, 0.0, start_money
    due, stock, tank = {}, stock_days * base, (stock_days + cycle) * base
    sea = {t: base * cycle for t in range(0, lead, cycle)}
    waiting = 0.0
    bills, paid, position, mode, planned = [], 0.0, fund, 0, {}
    level, spent, limit = reserves, 0.0, math.inf
    dollars, floor, goal = math.floor(fund / fx[0] * 100) / 100 if in_dollars else 0.0, 1.25e9, target
    if in_dollars:
        cash, level = fund - dollars * fx[0], reserves - fund / fx[0] / 1e6
    out = {k: [] for k in ("price", "sold", "ask", "position", "bought", "debt", "dollars", "bolivianos")}
    for t in range(days):
        m = month[t]
        new_month = t > 0 and month[t - 1] != m
        if t == 0 or new_month:
            if t:
                position += dollars * (fx[m] - fx[m - 1])
                level = max(level + (base * size[m - 1] * base_landed - spent) / 1e6 - drain[m - 1], 0)
            spent, limit, ask = 0.0, min(link(level), math.inf if math.isnan(quota[m]) else quota[m]), want(price)
            if in_dollars:  # what the fund aims for keeps its value in dollars
                floor, goal = 1.25e9 * fx[m] / fx[0], target * fx[m] / fx[0]
        if rule == "TODAY":
            if t and weekday[t - 1] and abs(ref[t - 1] / in_force - 1) >= 0.05 - 1e-12:
                in_force, planned[t] = ref[t - 1], near(known[t - 1] / keep)
        else:
            c = known[t]
            if t and t + 7 < days and (new_month or t % valve_every == 0):
                future = price
                for d in sorted(planned):
                    if d <= t + 7:
                        future = planned[d]
                litres = ((size[m] if new_month else 30) - 7) * ask
                then = position + 7 * ask * (planned.get(t, price) * keep - c)  # a price that starts today counts
                planned[t + 7] = max(future, min(up((floor - then + litres * c) / (litres * keep)), up(c / keep + 1)))
            if t in decide:
                _, first, stop = decide[t]
                litres, then = (stop - first) * ask, position + (first - t) * ask * (price * keep - c)
                if (mode == 1 and then >= goal) or (mode == -1 and then <= goal):
                    mode = 0
                if mode == 0:
                    mode = 1 if then < rule["start_below"] * goal else -1 if then > rule["refund_above"] * goal else 0
                whole = abs(goal - then) / keep / litres
                charge = min(0.25, whole, max(0.10, whole / 12)) if mode == 1 else -min(0.25, whole) if mode == -1 else 0
                cost = c
                if rule["kind"] == "AVERAGE":
                    begin = min(i for i in range(days) if month[i] == m)
                    now = sum(known[begin:t + 1]) / (t + 1 - begin)
                    past = []
                    for k in range(m - 5, m):
                        inside = [known[i] for i in range(days) if month[i] == max(k, 0)]
                        past.append(now if m == 0 else sum(inside) / len(inside))
                    cost = (sum(past) + now) / 6
                aim = near(cost / keep + charge)
                if rule["kind"] == "CAP":
                    aim = min(max(aim, up(price - 1)), down(price + 1))
                planned[first] = max(aim, min(up((floor - then + litres * c) / (litres * keep)), up(c / keep + 1)))
        if t in planned:
            price = planned.pop(t)
            ask = want(price)
        waiting += sea.pop(t, 0.0)
        room = min(waiting, max(tank - stock, 0))
        stock, waiting = stock + room, waiting - room
        sold = min(ask, stock)
        stock -= sold
        claim = 0.0 if rule == "TODAY" else sold * (price * keep - known[t])
        due[t + lag] = claim
        ripe = due.pop(t, 0.0)
        cash, late_fund = cash + max(ripe, 0), late_fund + max(-ripe, 0)
        direct = min(dollars, late_fund / fx[m])  # dollars first, to the supplier
        dollars, late_fund, paid = dollars - direct, late_fund - direct * fx[m], paid + direct
        given = min(max(cash, 0), max(late_fund, 0))
        cash, late_fund = cash - given, late_fund - given
        if in_dollars and limit == math.inf and late_fund <= 0.005:
            changed = min(max(cash, 0) / fx[m], max(level * 1e6 - spent, 0))
            dollars, cash, spent = dollars + changed, cash - changed * fx[m], spent + changed
        money += sold * (price * keep - local) + given - max(ripe, 0)
        landed, rate = diesel[t] + extra[m], fx[m]
        ripe_bills = lambda d: credit * used * min(max(d + 1, 0) / term, 1) + sum(b for day, b in bills if day <= d - term)
        owed = credit * used + sum(b for _, b in bills)
        if t % cycle == 0 and t + lead < days:
            missing = max((lead + cycle + stock_days - 1) * ask - stock - waiting - sum(sea.values()), 0)
            order = min(missing, big_order * cycle * ask, math.floor(max(credit - owed + paid, 0) / landed + 1e-6))
            if ripe_bills(t - 1) - paid > 1e-4:
                order = 0.0
            sea[t + lead] = order
            bills.append((t, order * landed))
            owed += order * landed
        usual = min(credit * used, max(credit - cycle * ask * landed, 0))
        buy = min(max(owed - paid - usual, ripe_bills(t) - paid, 0), limit, max(money, 0) / rate)
        wanted = min(max(owed - paid - usual, ripe_bills(t) - paid, 0), max(money, 0) / rate)
        lent = min(wanted - buy, max(dollars - fund_keeps, 0)) if in_dollars else 0.0
        money, paid, spent = money - (buy + lent) * rate, paid + buy + lent, spent + buy
        dollars, cash = dollars - lent, cash + lent * rate
        position = cash + dollars * rate - late_fund + sum(due.values())
        for k, v in (("price", price), ("sold", sold), ("ask", ask), ("position", position), ("bought", buy + lent + direct), ("debt", owed - paid), ("dollars", dollars), ("bolivianos", cash)):
            out[k].append(v)
    return out
