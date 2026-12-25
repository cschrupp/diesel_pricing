"""Readable tables."""

from __future__ import annotations

from typing import Any

from bdpl.planning.reports import _table, band
from bdpl.today.reports import budget


def markdown(rep: dict[str, Any]) -> str:
    t, plan = rep["today"], rep["plan"]
    rules, links, cases = ({x[k]: x["title"] for x in t[w]} for w, k in (("rules", "rule_id"), ("links", "link_id"), ("cases", "case_id")))
    name = lambda c: cases[c] if c in cases else c.partition("/")[2]
    by = {(r["case"], r["link"], r["rule"]): r for r in rep["rows"]}
    ids = list(dict.fromkeys(r["case"] for r in rep["rows"]))
    main, w = t["main_link"], t["worth"]
    yes = lambda v: "yes" if v else "no"
    out = [f"# {plan['title']}: run `{rep['run_id']}`, {rep['status']}", "", "Shares hold inside the assumed models. **They are not probabilities for Bolivia, and this is not a policy recommendation.**", "",
           "## Where the answer against today's rule is not the same in dollars and in bolivianos", "", f"Every case and reading of the dollar limit not listed gives the same answers ({len(rep['verdicts']) // 2} comparisons).", ""]
    out += _table(["Case", "Dollars", "Fund", "Test", "In bolivianos", "In dollars"], [[name(d["case"]), links[d["link"]], rules[d["in_dollars"]], d["test"], yes(d["bolivianos"]), yes(d["dollars"])] for d in rep["differences"]])
    out += ["## Is the fund useful, against today's rule?", "", (f"Limits of the study of today's rule: at least {w['fewer_rises']:.0%} fewer sharp rises, a {w['months']}-month budget range narrower by {w['narrower_budget'] * 100:g} points or more, "
            f"no more than {w['extra_unserved_max'] * 100:g} points of extra missing diesel, and the fund pays."), ""]
    out += _table(["Case", "Fund", "Fewer rises", "Budget range narrower by", "Extra price", "Extra missing diesel", "Pays", "Useful"],
                  [[name(v["case"]), rules[v["rule"]], f"{v['fewer_rises']:.0%}", f"{v['narrower_budget'] * 100:.1f} points", f"{v['extra_price']:+.2f}", f"{v['extra_unserved'] * 100:+.2f}", yes(v["pays"]), yes(v["useful"])]
                   for v in rep["verdicts"] if v["link"] == main])
    out += ["## Diesel not supplied", ""]
    out += _table(["Case", "Rule", *links.values()], [[name(c), rules[r], *(f"{by[c, k, r]['unserved_share']:.1%}" for k in links)] for c in ids for r in rules])
    for c in ids:
        out += [f"## {name(c)}", "", f"Dollars: {links[main].lower()}.", ""]
        out += _table(["Rule", "Rises above BOB 1 a year", "Changes a year", "Largest monthly rise, median", *(f"Budget {h} months" for h in t["horizons"]), "Average price", "Fund misses a payment (upper bound)", "Importer short of BOB", "Time filled in dollars"],
                      [[title, f"{x['big_rises']:.2f}", f"{x['changes']:.1f}", f"{x['largest_rise_p50']:.2f}", *(band(budget(x, h)) for h in t["horizons"]), f"{x['average_price']:.2f}",
                        "no fund" if k == t["comparator"] else f"{x['broken']['share']:.2%} ({x['broken']['high']:.2%})", f"{x['importer_short']:.0%}", f"{x['dollars']['filled_time']:.0%}" if "dollars" in x else "-"]
                       for k, title in rules.items() for x in [by[c, main, k]]])
    out += ["## Checks", "", *(f"- {'PASS' if c['passed'] else 'FAIL'} `{c['id']}`" for c in rep["checks"]), ""]
    return "\n".join(out)


__all__ = ["markdown"]
