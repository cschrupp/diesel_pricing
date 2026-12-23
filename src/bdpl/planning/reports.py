"""Readable tables."""

from __future__ import annotations

from typing import Any

BN = 1e9


def _table(head: list[str], rows: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(r) + " |" for r in rows), ""]


def pick(row: dict[str, Any], months: int, what: str = "average", how: str = "informed") -> dict[str, float]:
    return next(x[how] for x in row["planning"] if x["months_ahead"] == months and x["what"] == what)


def band(x: dict[str, float]) -> str:
    return f"{x['p10']:+.0%} to {x['p90']:+.0%}"


def rule_rows(rep: dict[str, Any]) -> list[dict[str, Any]]:
    return [{k: v for k, v in r.items() if k not in ("planning", "broken")} | {"broken_share": r["broken"]["share"], "broken_high": r["broken"]["high"]} for r in rep["rows"]]


def planning_rows(rep: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"case": r["case"], "policy": r["policy"], "contribution": r["contribution"], "months_ahead": x["months_ahead"], "what": x["what"], "how": how, **x[how]}
            for r in rep["rows"] for x in r["planning"] for how in ("today", "informed")]


def markdown(rep: dict[str, Any]) -> str:
    plan = rep["plan"]
    title = {p["policy_id"]: p["title"] for p in plan["policies"]}
    case = {c["case_id"]: c["title"] for c in plan["cases"]}
    get = {(r["case"], r["policy"], r["contribution"]): r for r in rep["rows"]}
    amounts, first, hs = plan["contributions_bob"], plan["cases"][0]["case_id"], plan["horizons"]
    s, sb = plan["suggested"], plan["suggested_bob"]
    out = [f"# {plan['title']}: run `{rep['run_id']}`, {rep['status']}", "",
           "Shares and errors hold inside the assumed models. **They are not probabilities for Bolivia, and this is not a policy recommendation.** Amounts in BOB billions.", "",
           "## How far ahead can the price be planned?", "",
           "Error of a plan written with the price, the cost and the fund of the day: actual over planned. Eight plans in ten fall in the range. The first three "
           "columns are the average price until that month, the next one the price on the day, and the last one that price in dollars.", ""]
    for c in amounts:
        out += [f"### {case[first]}, contribution {c / BN:g}", ""]
        out += _table(["Rule", *(f"Average, next {h} months" for h in hs), f"On the day, {plan['main_horizon']} months", "Same, in dollars", f"{plan['main_horizon']}-month plan is more than 10% short",
                       "Jumps a year", "Average price", "Passes here"],
                      [[title[p], *(band(pick(r, h)) for h in hs), band(pick(r, plan["main_horizon"], "on_the_day")), band(pick(r, plan["main_horizon"], "in_dollars")),
                        f"{pick(r, plan['main_horizon'])['over_10']:.0%}", f"{r['big_rises']:.2f}", f"{r['average_price']:.2f}", "yes" if r["feasible"] else "no"]
                       for p in title for r in [get[first, p, c]]])
    out += [f"### The same in every case: {title[s]}, contribution {sb / BN:g}", ""]
    out += _table(["Case", *(f"Average, next {h} months" for h in hs)], [[t, *(band(pick(get[c, s, sb], h)) for h in hs)] for c, t in case.items()])
    out += ["## A recession, the borders and the rule", "", f"{title[s]}, contribution {sb / BN:g}.", ""]
    out += _table(["Case", "Fund misses a payment", "Upper bound", "Litres not served", "Diesel that leaves", "End of fund, median", "Dollars bought, millions", "Passes"],
                  [[t, f"{r['broken']['share']:.2%}", f"{r['broken']['high']:.2%}", f"{r['unserved_share']:.2%}", f"{r['leaked_share']:.2%}", f"{r['end_position_p50'] / BN:.2f}",
                    f"{r['usd_bought_musd']:.0f}", "yes" if r["feasible"] else "no: " + ", ".join(k for k, ok in (("pay", r["pays"]), ("supply", r["supplies"])) if not ok)]
                   for c, t in case.items() for r in [get[c, s, sb]]])
    out += ["Cases passed, of " + str(len(case)) + ":", ""]
    out += _table(["Rule", *(f"{c / BN:g}" for c in amounts)], [[t, *(str(sum(get[k, p, c]["feasible"] for k in case)) for c in amounts)] for p, t in title.items()])
    out += ["Diesel that leaves over the border, share of the litres sold:", ""]
    borders = [c["case_id"] for c in plan["cases"] if c["border"]]
    out += _table(["Rule", *(f"{case[k]}" for k in borders)], [[t, *(f"{get[k, p, sb]['leaked_share']:.1%}" for k in borders)] for p, t in title.items()])
    out += ["## Which rules are left", "", "Rules that pass every case, then the criteria one after the other, on ordinary paths.", ""]
    out += _table(["Fund", "Pass every case", *plan["orders"]], [[f"{x['contribution'] / BN:g}", ", ".join(x["pass_every_case"]) or "none", *(", ".join(x["left"][o]) or "none" for o in plan["orders"])]
                                                               for x in rep["choice"]])
    out += [f"- `{k}`: {', then '.join(v).lower()}" for k, v in plan["orders"].items()]
    out += ["", "What stops the others:", ""]
    out += [f"- {x['contribution'] / BN:g}: " + "; ".join(f"`{p}` {', '.join(f'{k} in {len(v)}' for k, v in f.items() if v)}" for p, f in x["fails"].items()) for x in rep["choice"]]
    out += ["", "## Checks", "", *(f"- {'PASS' if c['passed'] else 'FAIL'} `{c['id']}`" for c in rep["checks"]), ""]
    return "\n".join(out)


__all__ = ["band", "markdown", "pick", "planning_rows", "rule_rows"]
