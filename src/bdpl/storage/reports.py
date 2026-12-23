"""Checks and the readable report of the storage study."""

from __future__ import annotations

from typing import Any

from bdpl.storage.experiment import find

M = 1e6
GEO_HEADLINE = {10: 0.43, 30: 0.24}  # S08-GEO and S10, full pass-through, rounded as published


def checks(rep: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    add = lambda i, ok, detail: out.append({"id": i, "passed": bool(ok), "detail": detail})
    ag = rep["agreement"]
    worst = lambda rule, k: max((r[k] for r in ag if r["rule"] == rule), default=0.0)
    add("PLAN_EQUALS_S08", worst("PLAN", "price_gap") == 0 and worst("PLAN", "litres_gap") < 1e-3 and worst("PLAN", "money_gap_bob") < 1,
        f"largest gaps: {worst('PLAN', 'litres_gap'):.3g} L, BOB {worst('PLAN', 'money_gap_bob'):.3g}")
    add("STEADY_EQUALS_S08_WITHOUT_SHORTAGE", worst("STEADY", "litres_gap") < 1e-3 and worst("STEADY", "money_gap_bob") < 1 and sum(r["paths"] for r in ag if r["rule"] == "STEADY") > 0,
        f"{sum(r['paths'] for r in ag if r['rule'] == 'STEADY')} path and rule pairs without a shortage")
    base = rep["plan"]["pricing_rule"]
    habit = {r["size_days"]: r["unserved_share"] for r in rep["order_habit"] if (r["pricing_rule"], r["orders"]) == (base, "PLAN")}
    add("S08_GEO_AND_S10_HEADLINES_REPRODUCED", all(abs(habit[k] - v) < 0.005 for k, v in GEO_HEADLINE.items()), str({k: round(v, 4) for k, v in habit.items()}))
    t = {(r["prices"], r["size_days"], r["rule"]): r["yearly_result_usd"] for r in rep["trading"]}
    add("NO_RULE_BEATS_PERFECT_FORESIGHT", all(v <= t[p, k, "PERFECT"] + 1e-6 for (p, k, _), v in t.items()), f"{len(t)} results")
    small = rep["plan"]["opening_days"]
    add("NO_STOCK_NO_COST", all(r["yearly_cost_usd"]["mean"] == 0 for r in rep["rows"] if r["size_days"] == small), "the smallest size buys nothing extra")
    late = [r for r in rep["credit"] if r["limit_musd"] and r["most_debt_usd"] > r["limit_musd"] * M + 1]
    add("DEBT_NEVER_ABOVE_THE_LIMIT", not late, f"{sum(r['limit_musd'] is not None for r in rep['credit'])} credit cases")
    return out


def pct(x: float, d: int = 1) -> str:
    return f"{100 * x:.{d}f}%"


def markdown(rep: dict[str, Any]) -> str:
    p, rows = rep["plan"], rep["rows"]
    L = [f"# Storage and refill timing, run {rep['run_id']}", "", f"Status: **{rep['status']}**. {p['paths']:,} paths, {p['months']} months, pump price rule {p['pricing_rule']}. "
         "Shares are conditional on the assumed model and event. They are **not probabilities for Bolivia**.", ""]
    names = [s["scenario_id"] for s in p["scenarios"]]
    L += ["## Litres not served, tanks kept full", "", "| Reserve, days | " + " | ".join(names) + " |", "|---:|" + "---:|" * len(names)]
    L += [f"| {k} | " + " | ".join(pct(find(rows, "BASE", s, k)["unserved_share"]["mean"]) for s in names) + " |" for k in p["sizes"]]
    k = p["adoption"]["at_days"]
    L += ["", f"## Refill rules with tanks for {k} days", "", "Cost is finance less trading result, USD million a year, on ordinary paths. Tanks cost the same for every rule.", "",
          "| Rule | Cost | Against STEADY (95%) | " + " | ".join(f"Not served, {s}" for s in names) + " |", "|---|---:|---:|" + "---:|" * len(names)]
    for r in p["rules"]:
        a = find(rows, "BASE", "ORDINARY", k, r)
        d = a.get("against_steady", {}).get("yearly_cost_usd")
        L.append(f"| {r} | {a['yearly_cost_usd']['mean'] / M:.1f} | " + (f"{d['mean'] / M:+.1f} ({d['low'] / M:+.1f} to {d['high'] / M:+.1f})" if d else "") + " | "
                 + " | ".join(pct(find(rows, "BASE", s, k, r)["unserved_share"]["mean"], 2) for s in names) + " |")
    L += ["", "## Rule fixed before the run", "", "| Rule | " + " | ".join(f"Cost against STEADY, {c}" for c in p["adoption"]["cheaper_conditions"]) + " | Most extra litres not served | Adopted |", "|---|" + "---:|" * len(p["adoption"]["cheaper_conditions"]) + "---:|---|"]
    for r in rep["adoption"]:
        c = r["cost_difference_usd_per_year"]
        L.append(f"| {r['rule']} | " + " | ".join(f"{v['mean'] / M:+.1f} ({v['low'] / M:+.1f} to {v['high'] / M:+.1f})" for v in c.values()) + f" | {pct(max(r['extra_unserved_share'].values()), 2)} | {'yes' if r['adopted'] else 'no'} |")
    L += ["", "## What timing alone is worth, dollars never short", "", "Gain over holding the floor, BOB per litre sold. PERFECT knows every future price.", "", "| Prices | Reserve | PERFECT | CHEAP | STEADY |", "|---|---:|---:|---:|---:|"]
    t = {(r["prices"], r["size_days"], r["rule"]): r for r in rep["trading"]}
    for pr, kk in dict.fromkeys((r["prices"], r["size_days"]) for r in rep["trading"]):
        L.append(f"| {pr} | {kk} | " + " | ".join(f"{t[pr, kk, r]['gain_bob_per_litre_sold']:+.3f}" for r in ("PERFECT", "CHEAP", "STEADY")) + " |")
    s = rep["size"]
    L += ["", "## Cost of each size", "", "USD million. Yearly cost is finance and tanks at the middle building cost, with no gain or loss from prices.", "",
          "| Reserve, days | Extra fuel | New tanks, m3 | Building (low, middle, high) | Yearly cost | Lost litres per ordinary year, M | Extra per crisis, M |", "|---:|---:|---:|---:|---:|---:|---:|"]
    for x in s["sizes"]:
        b = x["tanks"]
        L.append(f"| {x['size_days']} | {x['fuel_usd'] / M:.0f} | {b['middle']['new_m3']:,.0f} | {b['low']['build_usd'] / M:.0f}, {b['middle']['build_usd'] / M:.0f}, {b['high']['build_usd'] / M:.0f} | "
                 f"{x['yearly_usd'] / M:.1f} | {x['lost_l_per_ordinary_year'] / M:.0f} | {x['lost_l_per_crisis'] / M:.0f} |")
    L += ["", f"Cost per litre kept, step by step, with one crisis every {p['size_case']['central_years']:g} years:", ""]
    L += [f"- {x['from_days']} to {x['to_days']} days: " + ("no litre kept" if x["usd_per_litre_kept"] is None else f"USD {x['usd_per_litre_kept']:.2f}") for x in s["steps"]]
    for counted in (True, False):
        L += ["", f"## Best size in days, ordinary shortages {'counted' if counted else 'left out'}", "", "Columns: harm of one litre not served, in USD, beyond the fuel itself. In brackets: sizes with at least 95% of the best saving.", "",
              "| Years between crises | " + " | ".join(f"{v:g}" for v in p["size_case"]["lost_litre_usd"]) + " |", "|---:|" + "---:|" * len(p["size_case"]["lost_litre_usd"])]
        for y in p["size_case"]["years_between_crises"]:
            got = [b for b in s["best"] if b["years_between_crises"] == y and b["ordinary_shortages_counted"] is counted]
            L.append(f"| {y:g} | " + " | ".join(f"{b['best_days']} ({', '.join(map(str, b['nearly_as_good']))})" for b in got) + " |")
    L += ["", "## How orders are placed matters more than tanks", "", "War and dollar shortage from month 3, stock in place from the first day. PLAN is the S08 schedule: fixed orders, never cancelled. STEADY replaces what was sold.", "",
          "| Pump price rule | Orders | 10 days | 30 days |", "|---|---|---:|---:|"]
    h = {(r["pricing_rule"], r["orders"], r["size_days"]): r["unserved_share"] for r in rep["order_habit"]}
    L += [f"| {a} | {o} | {pct(h[a, o, 10])} | {pct(h[a, o, 30])} |" for a, o in dict.fromkeys((a, o) for a, o, _ in h)]
    c = p["credit"]
    L += ["", "## Suppliers' credit limit", "", f"Litres not served. Bills fall due after {c['term_days']} days. PREPAID is the S08 assumption: no cargo leaves before it is paid. "
          "Line used is the debt carried in normal times. Halt: suppliers ship nothing while a bill is overdue.", "",
          "| Scenario | Stock, days | Limit, USD M | Line used | Fixed orders, halt | Fixed orders, no halt | Replace what was sold, halt | Replace, no halt |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    g = {(r["scenario"], r["orders"], r["size_days"], r["limit_musd"], r["used_share"], r["halt_when_overdue"]): r["unserved_share"] for r in rep["credit"]}
    for sc in c["scenarios"]:
        for kk in c["size_days"]:
            a, b = (pct(g[sc, o, kk, None, None, None]) for o in ("PLAN", "STEADY"))
            L.append(f"| {sc} | {kk} | PREPAID | | {a} | {a} | {b} | {b} |")
            L += [f"| {sc} | {kk} | {m:g} | {pct(u, 0)} | " + " | ".join(pct(g[sc, o, kk, m, u, h]) for o in ("PLAN", "STEADY") for h in (True, False)) + " |" for m in c["limits_musd"] for u in c["used_shares"]]
    L += ["", "## One assumption changed", "", "Litres not served, tanks kept full.", "", "| Variant | Scenario | " + " | ".join(f"{x} days" for x in p["variant_sizes"]) + " |", "|---|---|" + "---:|" * len(p["variant_sizes"])]
    for v in [{"variant_id": "BASE", "scenarios": names}, *p["variants"]]:
        L += [f"| {v['variant_id']} | {sc} | " + " | ".join(pct(find(rows, v["variant_id"], sc, x)["unserved_share"]["mean"]) for x in p["variant_sizes"]) + " |" for sc in v["scenarios"]]
    L += ["", "## Checks", ""] + [f"- {'PASS' if c['passed'] else 'FAIL'} {c['id']}: {c['detail']}" for c in rep["checks"]]
    return "\n".join(L) + "\n"


__all__ = ["checks", "markdown"]
