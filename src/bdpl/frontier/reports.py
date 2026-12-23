"""Run checks, CSV rows and the readable report."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from bdpl.frontier.select import Candidate, frontier

MAIN = "MAIN"
MONEY_GAP, LITRE_GAP = 1.0, 1.0


def _bn(x: float | None) -> str:
    return "none tested" if x is None else f"{x / 1e9:g}"


def _table(head: Sequence[str], rows: Sequence[Sequence[Any]]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(str(c) for c in r) + " |" for r in rows), ""]


def _main(rep: dict[str, Any], world: str | None = None, variant: str = MAIN) -> list[dict[str, Any]]:
    w = world or rep["plan"]["worlds"][0]["world_id"]
    return [r for r in rep["rows"] if r["variant"] == variant and r["world"] == w]


# --------------------------------------------------------------------------- checks


def fixture() -> dict[str, bool]:
    """E61 and E62 on a hand-made set, inside every run."""
    eps = (0.0, 0.0)
    c = [Candidate("A", (1.0, 3.0)), Candidate("B", (3.0, 1.0)), Candidate("C", (3.0, 3.0)), Candidate("A2", (1.0, 3.0)), Candidate("BAD", (0.0, 0.0), valid=False)]
    f = frontier(c, eps)
    none = frontier([Candidate("X", (1.0, 1.0), valid=False)], eps)
    return {"nondominated": f["nondominated"] == ["A", "B"], "duplicate": f["same_as"] == {"A": ["A2"]}, "invalid_left_out": f["invalid"] == ["BAD"],
            "no_winner_when_all_fail": none["nondominated"] == []}


def checks(rep: dict[str, Any]) -> list[dict[str, Any]]:
    plan, out = rep["plan"], []
    add = lambda i, ok, detail: out.append({"id": i, "passed": bool(ok), "detail": detail})
    fx = fixture()
    add("DOMINANCE_FIXTURE", all(fx.values()), fx)
    worst: dict[str, float] = {}
    for r in rep["audit"]["identities"]:
        for k, v in r["gaps"].items():
            worst[k] = max(worst.get(k, 0.0), v)
    add("MONEY_AND_LITRES", max(worst.values()) < min(MONEY_GAP, LITRE_GAP), worst)
    s08 = rep["audit"]["against_s08"]
    add("AGREES_WITH_S08", all(r["compared"] > 0 and max(r["price_gap"], r["fund_cash_gap_bob"], r["unpaid_gap_bob"], r["position_gap_bob"]) < MONEY_GAP for r in s08),
        {r["policy"]: r["compared"] for r in s08})
    n = {(r["variant"], r["world"]) for r in rep["rows"]}
    add("EVERY_CASE_RAN", len(n) == len(plan["worlds"]) + len(plan["variants"]), len(n))
    amounts = lambda r: plan["contributions_bob"] if (r["variant"], r["world"]) == (MAIN, plan["worlds"][0]["world_id"]) else plan["contributions_side_bob"]
    want = sum(len(plan["policies"]) * len(amounts({"variant": v, "world": w})) for v, w in n)
    add("NO_RULE_DROPPED", len(rep["rows"]) == want, f"{len(rep['rows'])} of {want}")
    bad = [r for r in rep["rows"] if r["feasible"] and r["broken"]["high"] >= plan["limits"]["broken_share_max"]]
    add("NO_FAILED_RULE_PROMOTED", not bad, len(bad))
    listed = {(g["variant"], g["world"]): set(g["nondominated"]) for g in rep["frontiers"]["groups"]}
    ok = {(r["variant"], r["world"], f"{r['policy']}@{r['contribution'] / 1e9:g}") for r in rep["rows"] if r["feasible"]}
    add("FRONTIER_ONLY_FROM_PASSING_RULES", all((*k, x) in ok for k, v in listed.items() for x in v), sum(map(len, listed.values())))
    fund = {"unserved_if_always_paid"}
    add("COUNTERFACTUAL_PRESENT", sum(fund <= r.keys() for r in rep["rows"]) == len(plan["worlds"]) * len(plan["policies"]) * len(plan["contributions_break_bob"]), None)
    return out


# --------------------------------------------------------------------------- CSV


def rule_rows(rep: dict[str, Any]) -> list[dict[str, Any]]:
    keep = ("unserved_share", "extra_unserved", "dry_paths", "big_rises", "no_big_rise", "largest_rise", "largest_rise_p50", "largest_rise_p95", "mean_change", "average_price",
            "usd_bought_musd", "end_position_p50", "end_position_p5", "end_below_contribution", "valve_months", "valve_never", "pays", "supplies", "served_target", "feasible")
    return [{"variant": r["variant"], "world": r["world"], "policy": r["policy"], "contribution_bob": r["contribution"], "broken_share": r["broken"]["share"],
             "broken_low": r["broken"]["low"], "broken_high": r["broken"]["high"]} | {k: r[k] for k in keep} for r in rep["rows"]]


def required_rows(rep: dict[str, Any]) -> list[dict[str, Any]]:
    b = lambda x: "" if x is None else x
    return [{"policy": r["policy"], "ordinary": b(r["ordinary"]), "every_model": b(r["every_model"]), "every_crisis": b(r["every_crisis"]), "everywhere": b(r["everywhere"])}
            | {f"ordinary_under_{k}": b(v) for k, v in r["looser"].items()} | {k: b(v) for k, v in r["worlds"].items()} | {k: b(v) for k, v in r["variants"].items()}
            for r in rep["required"]]


BREAK_KEYS = ("paths", "broken", "month_p10", "month_p50", "month_p90", "in_first_year", "months_after_crisis_starts_p50", "before_the_crisis", "price_p50", "price_below_cost_p50",
              "fuel_cost_change_p50", "fx_change_p50", "mostly_fuel", "warning_days_p50", "peak_arrears_p50", "months_owing_p50", "cleared_by_end", "with_extra_shortage",
              "days_to_shortage_p50", "extra_days_without_fuel_mean", "extra_days_without_fuel_p50_when_hurt")


def break_rows(rep: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for r in rep["rows"]:
        if "break_study" in r:
            b = r["break_study"]
            out.append({"world": r["world"], "policy": r["policy"], "contribution_bob": r["contribution"]} | {k: "" if b.get(k) is None else b[k] for k in BREAK_KEYS})
    return out


# --------------------------------------------------------------------------- Markdown


def frontier_markdown(rep: dict[str, Any]) -> str:
    plan = rep["plan"]
    title = {p["policy_id"]: p["title"] for p in plan["policies"]}
    worlds = {w["world_id"]: w["title"] for w in plan["worlds"]}
    variants = {v["variant_id"]: v["title"] for v in plan["variants"]}
    pct = lambda x, k=1: f"{100 * x:.{k}f}%"
    s, lim = plan["setting"], plan["limits"]
    z = [f"# S11 run `{rep['run_id']}`: {rep['status']}", "",
         "One fund, one starting contribution, no later loan. Shares hold inside the assumed models, and for a crisis only if it happens. **They are not probabilities for "
         "Bolivia, and this is not a policy recommendation.**", "",
         f"Horizon {plan['months']} months after December 2026. Need {s['need_l_per_day'] / 1e6:g}M litres a day, {s['home_l_per_day'] / 1e6:g}M made at home, price response "
         f"{s['elasticity']:g}, supplier credit USD {s['credit_limit_usd'] / 1e6:g}M ({pct(s['credit_used'], 0)} used), {s['stock_days']} days of stock. Money in BOB billions; "
         f"BOB 1 billion is about USD {1e3 / rep['start_fx']:.0f}M at the starting rate.", "",
         f"A rule **pays** when the upper {pct(plan['confidence'], 0)} bound of the share of paths with a missed payment is under {pct(lim['broken_share_max'], 0)}. It **supplies** when it "
         f"leaves at most {100 * lim['extra_unserved_max']:g} points more litres unserved than the best rule in the same case. A sharp jump is a rise above Bs {plan['big_rise_bob']:g} within a month.", ""]
    z += ["## Smallest starting contribution that keeps the fund paying", ""]
    z += _table(["Rule", "Ordinary", *(f"Ordinary, {100 * x:g}% accepted" for x in lim["looser"]), "Every price model", "Every crisis", "Everything, with other settings"],
                [[title[r["policy"]], _bn(r["ordinary"]), *(_bn(x) for x in r["looser"].values()), _bn(r["every_model"]), _bn(r["every_crisis"]), _bn(r["everywhere"])] for r in rep["required"]])
    z += ["## Every rule on ordinary paths", ""]
    for c in plan["contributions_break_bob"]:
        z += [f"### Contribution {_bn(c)}", ""]
        z += _table(["Rule", "Fund misses a payment", "Litres not served", "Sharp jumps a year", "Largest rise, median", "Average price", "End of fund, median", "Passes"],
                    [[title[r["policy"]], pct(r["broken"]["share"]), pct(r["unserved_share"], 2), f"{r['big_rises']:.2f}", f"{r['largest_rise_p50']:.2f}", f"{r['average_price']:.2f}",
                      f"{r['end_position_p50'] / 1e9:.2f}", "yes" if r["feasible"] else "no: " + ", ".join(k for k, ok in (("pay", r["pays"]), ("supply", r["supplies"])) if not ok)]
                     for r in _main(rep) if r["contribution"] == c])
    z += ["## What a larger fund buys, for the rules that pay", ""]
    paying = [r["policy"] for r in rep["required"] if r["ordinary"] is not None]
    amounts = [c for c in plan["contributions_bob"] if c >= 5e8]
    by = {(r["policy"], r["contribution"]): r for r in _main(rep)}
    z += ["Sharp jumps a year. In brackets: the amount is too small to keep this rule paying.", ""]
    show = lambda r, t: t if r["pays"] else f"({t})"
    z += _table(["Rule", *map(_bn, amounts)], [[title[p], *(show(by[p, c], f"{by[p, c]['big_rises']:.2f}") for c in amounts)] for p in paying])
    valves = [p["policy_id"] for p in plan["policies"] if p["valve"] and p["policy_id"] in paying]
    z += ["Share of paths where the valve never opens in the whole period:", ""]
    z += _table(["Rule", *map(_bn, amounts)], [[title[p], *(show(by[p, c], pct(by[p, c]["valve_never"], 0)) for c in amounts)] for p in valves])
    z += ["## When the fund breaks", "", "First missed payment, on ordinary paths. The shortage columns compare with the same rule if somebody else had paid every claim on time.", ""]
    for w in [plan["worlds"][0]["world_id"], plan["worlds"][-1]["world_id"]]:
        z += [f"### {worlds[w]}", ""]
        rows = []
        for r in _main(rep, w):
            b = r.get("break_study")
            if not b or b["broken"] < 25:
                continue
            f = lambda k, d=1: "" if b.get(k) is None else f"{b[k]:.{d}f}"
            rows.append([title[r["policy"]], _bn(r["contribution"]), pct(r["broken"]["share"]), f"{f('month_p50', 0)} ({f('month_p10', 0)}-{f('month_p90', 0)})", f("price_below_cost_p50"),
                         f"{100 * b['fuel_cost_change_p50']:+.0f}% / {100 * b['fx_change_p50']:+.0f}%", f("warning_days_p50", 0), f"{b['peak_arrears_p50'] / 1e9:.1f}", f("months_owing_p50", 0),
                         pct(b["with_extra_shortage"], 0), f("days_to_shortage_p50", 0), f("extra_days_without_fuel_mean")])
        z += _table(["Rule", "Fund", "Breaks in", "Month, median (10-90%)", "Price below cost that day, Bs", "Fuel / dollar since the start", "Days from half empty to break", "Peak unpaid", "Months owing",
                     "Broken paths with extra shortage", "Days to that shortage", "Extra days without fuel, average"], rows)
    z += ["## How large a shock breaks it", "", f"Everything else flat; the shock starts in month {plan['reverse']['onset_month']}. The dollar does not come back down. Largest tested: "
          f"{pct(plan['reverse']['levels'][-1], 0)}.", ""]
    lv = lambda x: "not reached" if x is None else f"+{100 * x:.0f}%"
    z += _table(["Rule", "Fund", "Fuel, lasting", "Diesel alone", "Dollar alone", "Both by the same share"],
                [[title[r["policy"]], _bn(r["contribution"]), f"{r['months']} months", lv(r["fuel_rise_that_breaks"]), lv(r["fx_rise_that_breaks"]), lv(r["both_together"])] for r in rep["reverse"]])
    z += ["## Do the same rules pass in every case?", "", f"{len(worlds) + len(variants)} cases: {len(worlds)} price models and crises, and {len(variants)} other settings.", ""]
    z += _table(["Rule", "Fund", "Pays in", "Supplies in", "Passes in", "Worst share with a missed payment", "Most jumps a year above the best passing rule"],
                [[title[r["policy"]], _bn(r["contribution"]), r["pays_in"], r["supplies_in"], f"{r['passes_in']} of {r['cases']}", pct(r["worst_broken"]),
                  "" if r["worst_gap"]["big_rises"] is None else f"{r['worst_gap']['big_rises']:.2f}"] for r in rep["robust"] if r["pays_in"] >= r["cases"] / 2])
    z += ["## Cases side by side", "", "Best value reached by any rule that passes, for a contribution of " + _bn(plan["contributions_break_bob"][1]) + ".", ""]
    side = []
    for g in rep["frontiers"]["groups"]:
        rs = [r for r in rep["rows"] if (r["variant"], r["world"]) == (g["variant"], g["world"])]
        ok = [r for r in rs if r["feasible"] and r["contribution"] == plan["contributions_break_bob"][1]]
        name = worlds[g["world"]] if g["variant"] == MAIN else variants[g["variant"]]
        side.append([name, f"{sum(r['feasible'] for r in rs)} of {len(rs)}", g["strictly_feasible"], *((pct(min(r["unserved_share"] for r in ok), 2), f"{min(r['big_rises'] for r in ok):.2f}",
                                                                                              f"{min(r['average_price'] for r in ok):.2f}") if ok else ("", "", ""))])
    z += _table(["Case", "Rule and amount pairs that pass", f"Also serve {pct(lim['served_min'], 0)} of litres", "Least litres not served", "Fewest sharp jumps a year", "Lowest average price"], side)
    z += ["## Nobody does better on everything", "", "Passing rules on ordinary paths that no other passing rule and amount beats on shortages, jumps, average price and contribution together:", ""]
    main = rep["frontiers"]["groups"][0]
    z += [", ".join(f"`{x}`" for x in main["nondominated"]) or "**No rule passes.**", ""]
    z += ["If one criterion had to come first (survivors, for each amount):", ""]
    z += _table(["Fund", "Shortages, then jumps", "Jumps, then shortages", "Average price first"],
                [[c, *(", ".join(x.split("@")[0] for x in v["first_by_order"][o]) or "none passes" for o in rep["frontiers"]["orders"])] for c, v in main["by_contribution"].items()])
    z += ["## Checks", ""] + [f"- {'PASS' if c['passed'] else 'FAIL'} `{c['id']}` {c['detail'] if c['detail'] is not None else ''}" for c in rep["checks"]]
    return "\n".join(z) + "\n"


__all__ = ["break_rows", "checks", "fixture", "frontier_markdown", "required_rows", "rule_rows"]
