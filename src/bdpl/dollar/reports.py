"""Readable tables."""

from __future__ import annotations

from typing import Any

from bdpl.planning.reports import _table

BN = 1e9
SKIP = ("planning", "months", "broken")


def csv_rows(rep: dict[str, Any]) -> list[dict[str, Any]]:
    return [{k: v for k, v in r.items() if k not in SKIP} | {"broken_share": r["broken"]["share"], "broken_high": r["broken"]["high"]} for r in rep["rows"]]


def markdown(rep: dict[str, Any]) -> str:
    plan, case, rule = rep["plan"], rep["case_titles"], rep["policy_titles"]
    hold = {h["holding_id"]: h["title"] for h in plan["holdings"]}
    get = {(r["case"], r["policy"], r["holding"], r["contribution"]): r for r in rep["rows"]}
    c, ref, first = plan["main_bob"], plan["reference"], rep["rows"][0]["case"]
    shown = [ref, "BOB_NEW", "HALF_NEW", "HALF_BCB", *plan["main"]]
    shown = [h for h in shown if (first, plan["policies"][0], h, c) in get]
    out = [f"# {plan['title']}: run `{rep['run_id']}`, {rep['status']}", "",
           "Shares hold inside the assumed models. **They are not probabilities for Bolivia, and this is not a policy recommendation.** "
           f"Starting money BOB {c / BN:g} billion, about USD {c / rep['start_fx'] / 1e6:.0f} million, unless another amount is given.", "",
           "The owner's crises were chosen before this design, but their results were already known. They are not an unseen test of it.", ""]
    for p in plan["policies"]:
        rows = [(k, [get[k, p, h, c] for h in shown]) for k in case]
        out += [f"## {rule[p]}", "", "### Diesel not supplied, share of the need", ""]
        out += _table(["Case", *(hold[h] for h in shown)], [[case[k], *(f"{r['unserved_share']:.1%}" for r in rs)] for k, rs in rows])
        out += ["### The fund misses a payment, share of paths (upper bound)", ""]
        out += _table(["Case", *(hold[h] for h in shown)], [[case[k], *(f"{r['broken']['share']:.2%} ({r['broken']['high']:.2%})" for r in rs)] for k, rs in rows if any(r["broken"]["share"] for r in rs)])
        out += ["### A supplier bill is paid late at some point, share of paths", ""]
        out += _table(["Case", *(hold[h] for h in shown)], [[case[k], *(f"{r['overdue_share']:.0%}" for r in rs)] for k, rs in rows])
        for k in (first, "BOTH"):
            out += [f"### Every way of holding the fund: {case[k]}", ""]
            out += _table(["Holding", "Not supplied", "Misses a payment", "Supplier paid late", "Sharp rises a year", "Average price", "Fund at the end, USD millions", "Of it in dollars", "Time it is filled in dollars",
                           "Runs out of dollars at some point", "Changed by the bank, USD millions a year", "Most in a month (1 path in 10 is higher)", "Lost while waiting, USD millions", "Bank's lowest dollars"],
                          [[t, f"{r['unserved_share']:.2%}", f"{r['broken']['share']:.2%}", f"{r['overdue_share']:.0%}", f"{r['big_rises']:.2f}", f"{r['average_price']:.2f}", f"{r['end_position_usd_p50']:.0f}",
                            f"{r['end_fund_usd_p50']:.0f}", f"{r['filled_time']:.0%}", f"{r['empty_ever']:.0%}", f"{r['refilled_musd_year']:.0f}", f"{r['refill_month_max_p90']:.0f}", f"{r['waiting_loss_musd']:.0f}",
                            f"{r['lowest_reserves_p50']:.0f}"] for h, t in hold.items() for r in [get[k, p, h, c]]])
        amounts = sorted({r["contribution"] for r in rep["rows"] if r["policy"] == p and r["holding"] == ref})
        three = [ref, *plan["main"]]
        out += ["### Cases in which the fund pays, of " + str(len(case)) + ", and average share not supplied", ""]
        out += _table(["Starting money", *(hold[h] for h in three)],
                      [[f"{x / BN:g}", *(f"{sum(get[k, p, h, x]['pays'] for k in case)}; {sum(get[k, p, h, x]['unserved_share'] for k in case) / len(case):.2%}" for h in three)] for x in amounts])
        plans = {h: get[first, p, h, c]["planning"] for h in three}
        out += ["### Planning ahead: eight plans in ten miss by", ""]
        out += _table(["Months ahead", *(hold[h] for h in three)], [[k, *(f"{plans[h][k]['p10']:+.0%} to {plans[h][k]['p90']:+.0%}" for h in three)] for k in plans[ref]])
    other = [p for p in rule if p not in plan["policies"]]
    for p in other:
        hs = [h for h in hold if (first, p, h, c) in get]
        out += [f"## If the safety valve does not open: {rule[p]}", "", "Share of paths that miss a payment; median month of the first one; median of the most owed, BOB billions; diesel not supplied.", ""]
        show = lambda r: f"{r['broken']['share']:.0%}" + (f"; {r['first_break_month_p50']:.0f}; {r['owed_most_p50'] / BN:.1f}" if r["broken"]["share"] else "") + f"; {r['unserved_share']:.1%}"
        out += _table(["Case", *(hold[h] for h in hs)], [[case[k], *(show(get[k, p, h, c]) for h in hs)] for k in case])
    out += ["## Smallest lasting rise of diesel that breaks the fund", "", "Nothing else moves. The dollar rises for good in the same month.", ""]
    fx = plan["reverse"]["fx_levels"]
    rev = {(r["policy"], r["holding"], r["fx_rise"]): r["breaks_at_diesel_rise"] for r in rep["reverse"]}
    most = max(plan["reverse"]["diesel_levels"])
    out += _table(["Rule", "Holding", *(f"Dollar {x:+.0%}" for x in fx)], [[rule.get(p, p), hold[h], *(f"{rev[p, h, x]:+.0%}" if rev[p, h, x] is not None else f"none to {most:+.0%}" for x in fx)]
                                                                         for p in plan["reverse_policies"] for h in plan["reverse_holdings"]])
    out += ["## With other assumptions about the country: diesel not supplied", ""]
    sur = {(r["surrounding"], r["case"], r["policy"], r["holding"]): r["unserved_share"] for r in rep["surroundings"]}
    hs = plan["surrounding_holdings"]
    out += _table(["Assumption", "Case", "Rule", *(hold[h] for h in hs)], [[s["title"], case[k], rule[p], *(f"{sur[s['surrounding_id'], k, p, h]:.1%}" for h in hs)]
                                                                         for s in plan["surroundings"] for k in plan["surrounding_cases"] for p in plan["policies"]])
    out += ["## Checks", "", *(f"- {'PASS' if x['passed'] else 'FAIL'} `{x['id']}`" for x in rep["checks"]), ""]
    return "\n".join(out)


__all__ = ["csv_rows", "markdown"]
