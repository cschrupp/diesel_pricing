"""Readable tables."""

from __future__ import annotations

from typing import Any

from bdpl.planning.reports import _table, band


def budget(row: dict[str, Any], months: int, how: str = "informed") -> dict[str, float]:
    return next(x[how] for x in row["budget"] if x["months_ahead"] == months)


def rule_rows(rep: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for r in rep["rows"]:
        row = {k: v for k, v in r.items() if k not in ("budget", "broken")} | {"broken_share": r["broken"]["share"], "broken_high": r["broken"]["high"]}
        for x in r["budget"]:
            for how in ("today", "informed"):
                row |= {f"budget_{x['months_ahead']}m_{how}_{k}": x[how][k] for k in ("p10", "p90")}
        out.append(row)
    return out


def markdown(rep: dict[str, Any]) -> str:
    plan = rep["plan"]
    rules, link, cases = ({x[k]: x["title"] for x in plan[w]} for w, k in (("rules", "rule_id"), ("links", "link_id"), ("cases", "case_id")))
    name = lambda c: cases[c] if c in cases else c.partition("/")[2]
    by = {(r["case"], r["link"], r["rule"]): r for r in rep["rows"]}
    ids = list(dict.fromkeys(r["case"] for r in rep["rows"]))
    main, first = plan["main_link"], ids[0]
    out = [f"# {plan['title']}: run `{rep['run_id']}`, {rep['status']}", "", "Shares hold inside the assumed models. **They are not probabilities for Bolivia, and this is not a policy recommendation.**", "",
           "## The dollar limit against what happened", "", "Dollars a day for imported diesel, USD million. The years used to fit are marked.", ""]
    years = list(dict.fromkeys(x["period"] for x in rep["past"]))
    seen = {x["period"]: x for x in rep["past"]}
    out += _table(["Reading", *(y + (" (fit)" if seen[y]["used_to_fit"] else "") for y in years)],
                  [["What Bolivia spent", *(f"{seen[y]['observed_usd_day'] / 1e6:.1f}" for y in years)]]
                  + [[t, *(f"{x['predicted_usd_day'] / 1e6:.1f} ({x['error']:+.0%})" for y in years for x in rep["past"] if x["link"] == k and x["period"] == y)] for k, t in link.items()])
    out += ["## Diesel not supplied", ""]
    out += _table(["Case", "Rule", *link.values()], [[name(c), rules[r], *(f"{by[c, k, r]['unserved_share']:.1%}" for k in link)] for c in ids for r in (plan["comparator"], *(x["rule_id"] for x in plan["rules"] if x["contribution_bob"]))])
    out += ["In ordinary years, by the mean price of diesel over the three years (Gulf Coast, USD 1.3 a litre):", ""]
    t = {k: by[first, k, plan["comparator"]] for k in link}
    share = t[main]["dear_paths"]
    out += _table([f"{rules[plan['comparator']]}", *link.values()], [[f"Dearer ({share:.0%} of paths)", *(f"{x['unserved_dear']:.1%}" for x in t.values())], [f"Not dearer ({1 - share:.0%})", *(f"{x['unserved_not_dear']:.1%}" for x in t.values())]])
    for c in ids:
        out += [f"## {name(c)}", "", f"Dollars: {link[main].lower()}.", ""]
        out += _table(["Rule", "Rises above BOB 1 a year", "Changes a year", "Largest monthly rise, median", *(f"Budget {h} months" for h in plan["horizons"]), "Average price", "Fund misses a payment (upper bound)", "Importer short of BOB",
                       "Worst gap, median, BOB bn"],
                      [[t, f"{x['big_rises']:.2f}", f"{x['changes']:.1f}", f"{x['largest_rise_p50']:.2f}", *(band(budget(x, h)) for h in plan["horizons"]), f"{x['average_price']:.2f}",
                        "no fund" if k == plan["comparator"] or not next(z for z in plan["rules"] if z["rule_id"] == k)["contribution_bob"] else f"{x['broken']['share']:.2%} ({x['broken']['high']:.2%})",
                        f"{x['importer_short']:.0%}", f"{-x['worst_gap_p50'] / 1e9:.2f}"] for k, t in rules.items() for x in [by[c, main, k]]])
    w = plan["worth"]
    out += ["## Is a fund useful, against today's rule?", "", (f"Set before the run: at least {w['fewer_rises']:.0%} fewer sharp rises, a {w['months']}-month budget range narrower by {w['narrower_budget'] * 100:g} points or more, "
            f"no more than {w['extra_unserved_max'] * 100:g} points of extra missing diesel, and the fund pays."), ""]
    yes = lambda v: "yes" if v else "no"
    out += _table(["Case", "Dollars", "Rule", "Fewer rises", "Budget range narrower by", "Extra price", "Extra missing diesel", "Pays", "Useful"],
                  [[name(v["case"]), link[v["link"]], rules[v["rule"]], f"{v['fewer_rises']:.0%}", f"{v['narrower_budget'] * 100:.1f} points", f"{v['extra_price']:+.2f}", f"{v['extra_unserved'] * 100:+.2f}", yes(v["pays"]), yes(v["useful"])]
                   for v in rep["verdicts"] if v["link"] == main or v["case"] == first])
    out += ["## Checks", "", *(f"- {'PASS' if c['passed'] else 'FAIL'} `{c['id']}`" for c in rep["checks"]), ""]
    return "\n".join(out)


__all__ = ["budget", "markdown", "rule_rows"]
