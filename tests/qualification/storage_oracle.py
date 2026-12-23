"""One path of the storage study in plain Python, written without the package.

Takes the pump price of each day as given. Everything else is recomputed: fund, importer cash, cargoes one by
one, dollars, reserves and the stock account.
"""

import math


def run(months, litres, diesel, logistics, fx, own_quota, outflow, price, *, want, opening_days, size_days, base_landed, comfort, floor, full, opening_musd,
        seed, cash0, local=0.8, keep=0.87, lead=20, cycle=5, lag=7, flexible=0.5, plan=False, tank=None, credit=None):
    day = litres[0]
    n = len(litres)
    net = [math.floor((d + g) * x * 1e6 + local * 1e6 + 0.5 + 1e-6) / 1e6 for d, g, x in zip(diesel, logistics, fx)]
    usd = [round((c - local) / x, 6) for c, x in zip(net, fx)]
    tank = (size_days + cycle) * day if tank is None else tank
    stock, waiting = opening_days * day, 0.0
    arrivals = {t: day * cycle for t in range(0, lead, cycle)}
    queue = []  # [litres, usd still to pay]
    fund, owed, claims, money, carry = 0.0, 0.0, [], cash0, 0.0
    level, limit, extra_month = opening_musd, None, 0.0
    since = 0.0  # litres sold since the last order
    target_now = opening_days
    ordered_position = (opening_days + lead + cycle - 1) * day
    position = stock + day * lead
    bought, sold_all, levels, paid_ages, lost = 0.0, [], [], [], 0.0
    debts = []  # [usd left, due day]; the line pays oldest first
    if credit:
        debts = [[credit["usual"] / credit["term"], k] for k in range(credit["term"])] if credit["usual"] else []
    for t in range(n):
        m = months[t]
        if t == 0 or months[t - 1] != m:
            if t:
                k = m - 1
                num = months.count(k)
                bill = max(sum(q for q, mm in zip(litres, months) if mm == k) * (diesel[k] + logistics[k]) + extra_month, 0)
                for cap in (limit, own_quota[k]):
                    if cap is not None:
                        bill = min(bill, cap * num)
                normal = sum(q for q, mm in zip(litres, months) if mm == k) * base_landed
                level = max(level + (normal - bill) / 1e6 - outflow[k], 0)
            extra_month = 0.0
            levels.append(level)
            limit = own_quota[m]
            if level < comfort:
                mine = float(round(full * max(min((level - floor) / (comfort - floor), 1), 0)))
                limit = mine if limit is None else min(limit, mine)
            target_now = want[m]
        waiting += arrivals.pop(t, 0.0)
        move = min(waiting, max(tank - stock, 0))
        stock, waiting = stock + move, waiting - move
        sold = min(litres[t], stock)
        stock -= sold
        position -= sold
        since += sold
        lost += litres[t] - sold
        sold_all.append(sold)
        fund += seed if t == 0 else 0
        claims.append(sold * (price[t] * keep - net[m]))
        due = claims[t - lag] if t >= lag else 0.0
        fund += max(due, 0)
        owed += max(-due, 0)
        paid = min(fund, owed)
        fund, owed = fund - paid, owed - paid
        money += sold * (price[t] * keep - local) + paid - max(due, 0) if sold else 0
        carry += 0 if sold else paid - max(due, 0)
        if sold and carry:
            money, carry = money + carry, 0.0
        if t % cycle == 0 and t < n - lead:
            normal = sum(litres[t + lead:t + lead + cycle])
            if plan:
                order, extra = normal, 0.0
            else:
                replace = max(ordered_position - position, 0)
                gap = round((target_now + lead + cycle - 1) * day - position)
                order = max(min(max(gap, replace - flexible * normal), replace + flexible * normal), 0)
                extra = order - replace
            wanted = position + order
            if credit:
                free = max(credit["limit"] - sum(x[0] for x in debts), 0)
                if credit["halt"] and sum(x[0] for x in debts if x[1] < t) > 1e-4:
                    free = 0
                ships = min(order, (1 + flexible) * normal, math.floor(free / usd[m] + 1e-6))
                extra = extra * ships / max(order, 1) if order else extra
                order = ships
                arrivals[t + lead] = arrivals.get(t + lead, 0.0) + order
                debts.append([order * usd[m], t + credit["term"]])
            position += order
            ordered_position = wanted
            since = 0.0
            bought += extra * usd[m]
            extra_month += extra * usd[m]
            money += extra * usd[m] * fx[m]
            if not credit:
                queue.append([order, order * usd[m], t, usd[m]])
        can = max(money / fx[m], 0)
        if limit is not None:
            can = min(can, limit)
        if credit:
            usual = min(credit["usual"], max(credit["limit"] - cycle * day * usd[m], 0))
            pay = min(max(sum(x[0] for x in debts) - usual, sum(x[0] for x in debts if x[1] <= t), 0), can)
            money -= pay * fx[m]
            while debts and pay > 0:
                part = min(pay, debts[0][0])
                debts[0][0] -= part
                pay -= part
                if debts[0][0] <= 1e-9:
                    debts.pop(0)
        while queue and can > 0 or queue and queue[0][1] <= 1e-4:
            pay = min(queue[0][1], can)
            queue[0][1] -= pay
            can -= pay
            money -= pay * fx[m]
            if queue[0][1] > 1e-4:
                break
            q = queue.pop(0)
            arrivals[t + lead] = arrivals.get(t + lead, 0.0) + q[0]
            paid_ages.append((t, t - q[2], q[3] / usd[m]))
    left = position - ((opening_days + lead + cycle - 1) * day - since)
    return {"sold": sold_all, "lost": lost, "money": money, "fund": fund, "owed": owed, "levels": levels, "trade": left * usd[months[-1]] - bought,
            "ages": paid_ages, "queue": len(queue)}
