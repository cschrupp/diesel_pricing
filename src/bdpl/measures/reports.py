"""S10 run checks and the readable report. A passing check means the comparison is well formed, not that a measure works."""

from __future__ import annotations

from typing import Any

EXIT_RISE = 1 / 0.87 - 1  # E56, by hand


def checks(rep: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    add = lambda cid, ok, detail: out.append({"id": cid, "passed": bool(ok), "detail": detail})
    t, p, i, plan = rep["tax"], rep["purchasing"], rep["incidence"], rep["plan"]
    bad = [b["other"] for b in rep["bridge"] if not all(b["checks"].values()) or b["lines"]["BENCHMARK"]["kind"] != "NOT_A_SAVING"]
    add("E55_BRIDGE_ADDS_UP", not bad, "benchmark, cost lines, margin and tax add up exactly; the benchmark is never a saving")
    full = next(x for x in t["per_litre"] if float(x["vat_still_paid"]) == 0)
    add("E56_EXIT_RISE", abs(float(full["rise_when_it_ends"]) - EXIT_RISE) < 1e-12, f"price rises {float(full['rise_when_it_ends']):.4%} when VAT returns and the net price is unchanged")
    add("E56_EQUALS_S08_SIMULATOR", all(v == 0 for k, v in t["simulator"].items() if k.endswith(("price_gap", "unserved_l"))) and
        all(v < 1 for k, v in t["simulator"].items() if k.endswith("fund_gap_bob")), "without a holiday the monthly walk gives the S08 simulator's prices and fund need, within 1 BOB")
    add("E57_LOSS_FULLY_ASSIGNED", all(r["adds_up"] for r in t["capture"]), f"{len(t['capture'])} cases: treasury loss = lower prices + seller margin")
    fails = [f"{c['case_id']}:{k}" for c in rep["programmes"] for k, v in c["checks"].items() if not v]
    add("E58_LEDGER", not fails, f"{len(rep['programmes'])} programmes: money adds up, never above the appropriation, no sale paid twice" if not fails else "; ".join(fails))
    seen = {o for c in rep["programmes"] for o, n in c["claims_by_outcome"].items() if n}
    add("E58_EVERY_OUTCOME_SHOWN", len(seen) == len(rep["programmes"][0]["claims_by_outcome"]), f"outcomes exercised: {', '.join(sorted(map(str, seen)))}")
    sums = {(r["budget_bob"], r["instrument"]): sum(r[f"{k}_bob"] for k in ("administration", "unspent", "kept_by_sellers", "vulnerable", "others")) for r in i["equal_budget"]}
    add("E59_EQUAL_BUDGET", all(b == s for (b, _), s in sums.items()), f"{len(sums)} budget lines, each split into five uses that add up exactly")
    digests = {}
    for k, v in p["path_digests"].items():
        digests.setdefault(tuple(v), []).append(k)
    add("E60_SAME_SHOCKS", len(digests) == 1, f"{len(p['path_digests'])} option and overlay pairs use the same {plan['paths']} paths")
    traced = [r for r in p["physical"] if r["failed_checks"] is not None]
    broken = [f"{r['option_id']}/{r['case_id']}/{r['rule']}" for r in traced if r["failed_checks"]]
    add("E60_ENGINE_IDENTITIES", traced and not broken, f"{len(traced)} of {len(p['physical'])} physical runs pass every S03, S04 and S06 identity" if not broken else "; ".join(broken[:5]))
    add("E60_SAME_DEMAND", all(len({r["requested_l"] for r in p["physical"] if (r["case_id"], r["rule"]) == k}) == 1 for k in {(r["case_id"], r["rule"]) for r in p["physical"]}),
        "every option is asked for the same litres in the same case")
    labels = {o["option_id"]: o["saving_status"] for o in p["options"]}
    add("E60_SAVINGS_LABELLED", all(v != "NONE" for k, v in labels.items() if k != p["options"][0]["option_id"]), "no option's cost change is presented as verified")
    return out


# --------------------------------------------------------------------------- readable report


def _pct(x: Any, d: int = 0) -> str:
    return f"{100 * float(x):.{d}f}%"


def _m(x: Any) -> str:
    return f"{round(float(x) / 1e6) + 0:,}"


def _b(x: Any, d: int = 2) -> str:
    v = round(float(x), d)
    return f"{v + 0:.{d}f}"


def _table(head: list[str], rows: list[list[Any]]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(map(str, r)) + " |" for r in rows), ""]


def markdown(rep: dict[str, Any]) -> str:
    t, p, i, plan = rep["tax"], rep["purchasing"], rep["incidence"], rep["plan"]
    out = [f"# {rep['title']}", "", f"Run `{rep['run_id']}`. Status {rep['status']}. Costs of 30 Nov 2026 as reported; 13% VAT inside the price is assumed; IEHD is unknown and left out.", "",
           "**Supplier offers, group shares and delivery rates are invented.** They show how the answer is built and what it depends on. "
           "Shares of paths are conditional on the S08 model and on the event, never probabilities for Bolivia. No measure is ranked or recommended.", "",
           "## 1. Stated costs on one benchmark (E55)", "",
           "BOB per litre before tax, against the government's build-up. The benchmark is a world price: a lower one is a different date, grade or exchange rate, not a saving.", ""]
    out += _table(["Build-up", "Stated gap", "Benchmark, not a saving", "Premium, freight, import", "Margin", "Gap on the same benchmark", "Same, if the benchmark gap is exchange rate", "Same, leaving out the import line", "Pump price on the same benchmark"],
                  [[b["title"], _b(b["reported_net_gap"]), _b(b["benchmark_part"]), _b(b["of_which_cost_lines"]), _b(b["of_which_margin"]), _b(b["normalized_net_change"]),
                    _b(b["if_the_benchmark_gap_is_exchange_rate"]["normalized_net_change"]), _b(b["without_the_import_line"]), _b(b["normalized_gross"])] for b in rep["bridge"]])
    out += ["## 2. A year without VAT (E56, E57)", ""]
    out += _table(["Treatment of VAT already paid on purchases", "Largest price cut", "VAT still in the price", "Treasury loses", "Rise when VAT returns"],
                  [[r["title"], _b(r["largest_cut"]), _b(r["vat_still_paid"]), _b(r["treasury_loses"]), _pct(r["rise_when_it_ends"], 2)] for r in t["per_litre"]])
    c = t["through_a_cap"]
    out += [f"With costs unchanged and a cap of {plan['tax']['cap_bob_per_l']:.2f} a month, the price needs {c['months_to_catch_up']} months to catch up after VAT returns at once. "
            f"The fund pays BOB {_m(c['fund_pays_bob'])}M of VAT meanwhile.", "", "**Who keeps the cut.** Twelve months, BOB million.", ""]
    out += _table(["Credit", "Who is exempt", "Cut passed to the price", "Exempt share of sales", "Price gap between sellers", "Treasury loses", "Buyers gain", "Sellers gain"],
                  [[r["credit"], r["scope"], _pct(r["captured_by_price"]), _pct(r["exempt_share"]), _b(r["price_gap_between_sellers"]), _m(r["treasury_loses_bob"]), _m(r["buyers_gain_bob"]), _m(r["sellers_gain_bob"])]
                   for r in t["capture"]])
    out += [f"**The holiday on {plan['paths']:,} ordinary S08 paths, {plan['months']} months.** Every litre is served, full pass-through of the cut, purchase VAT refunded. "
            "`CAP_TOTAL` limits the whole price. `CAP_NET_OF_TAX` lets the tax change through at once.", ""]
    out += _table(["Plan", "Rule", "Mean largest monthly rise", "Mean rise in the first month after", "Fund needs more than its 1.5bn", "VAT lost, M", "Paid less at the pump, M", "Fund worse off, M"],
                  [[r["title"], r["rule"], _b(r["mean_largest_monthly_rise"]), _b(r["mean_rise_in_first_month_after"]) if "mean_rise_in_first_month_after" in r else "—", _pct(r["fund_needs_more_than_seed"]["share"]),
                    *(_m(r[k]) if k in r else "—" for k in ("mean_vat_lost_bob", "mean_paid_at_pump_less_bob", "mean_fund_worse_off_bob"))] for r in t["on_paths"]])
    out += ["## 3. Buying differently (E60)", "", "**Cheapest feasible mix from the invented offers.** Change against today's premium and freight, BOB per litre before tax.", ""]
    out += _table(["Stress", "Most per supplier and route", "Deliverable", "Suppliers", "Routes", "Change in cost"],
                  [[r["title"], f"{r['limit_percent']}%", f"{r['deliverable_percent']}%", " / ".join(f"{10 * v}%" for v in r["suppliers"].values()) if r["feasible"] else "not feasible",
                    " / ".join(f"{10 * v}%" for v in r["routes"].values()) if r["feasible"] else "not feasible", _b(r["net_change_bob_per_l"]) if r["feasible"] else "—"] for r in p["sourcing"]])
    out += ["**Options with nothing happening.** BOB per litre.", ""]
    out += _table(["Option", "Premium", "Freight", "Import", "Margin", "Stock", "Net change", "Pump price", "Status of the change"],
                  [[o["title"], *(_b(o[k]) for k in ("premium_bob", "freight_bob", "import_bob", "margin_bob", "stock_bob", "net_change_bob_per_l", "gross_bob_per_l")), o["saving_status"]] for o in p["options"]])
    out += ["**Cost of 20 more days of stock.**", ""]
    out += _table(["Assumption", "USD to buy it, M", "BOB to buy it, M", "Finance a year, M", "Storage a year, M", "Net BOB/L"],
                  [[s["level"], _m(s["usd_to_buy_it"]), _m(s["bob_to_buy_it"]), _m(s["finance_bob_per_year"]), _m(s["storage_bob_per_year"]), _b(s["net_bob_per_l"], 3)] for s in p["stock_cost_range"]])
    titles = {o["option_id"]: o["title"] for o in p["options"]}
    for rule in plan["purchasing"]["rules"]:
        out += [f"**Litres not served, mean share, rule `{rule}`.** Given each event, over {plan['months']} months. In brackets, the share of paths where the fund misses a payment.", ""]
        cell = {(r["option_id"], r["overlay_id"]): r for r in p["on_paths"] if r["rule"] == rule}
        out += _table(["Option", *plan["purchasing"]["overlays"]],
                      [[titles[o], *(f"{_pct(cell[(o, v)]['mean_unserved_share'], 1)} ({_pct(cell[(o, v)]['fund_missed_payment']['share'])})" for v in plan["purchasing"]["overlays"])] for o in titles])
    out += [f"**Lost suppliers and closed routes, middle and worst cases, with pass-through.** Million litres not served in 25 months: mean over {len(plan['purchasing']['physical_start_shifts_days'])} start dates, lowest and highest in brackets. The date decides which cargoes are at sea, so one date alone can mislead.", ""]
    rows = [r for r in p["physical"] if r["rule"] == plan["purchasing"]["physical_rules"][0]]
    cases = sorted({r["case_id"] for r in rows if "_LOW_" not in r["case_id"]})
    at = {(o, c): [r["unserved_l"] for r in rows if (r["option_id"], r["case_id"]) == (o, c)] for o in titles for c in cases}
    spread = lambda v: f"{_m(sum(v) / len(v))} ({_m(min(v))} to {_m(max(v))})"
    out += _table(["Case", *(o for o in titles)], [[c, *(spread(at[(o, c)]) for o in titles)] for c in cases])
    out += ["## 4. A voucher programme that cannot overspend (E58)", "", "Small worked examples in BOB.", ""]
    out += _table(["Case", "Appropriation", "Administration", "Paid", "Unspent", "Valid but unmet", "Leakage found later", "Waiting list", "Promised beyond the budget", "Owed beyond it"],
                  [[c["title"], *(_b(c[k]) for k in ("appropriation_bob", "administration_bob", "benefits_paid_bob", "unspent_bob", "unmet_bob", "leakage_bob")), c["waiting_list"], _b(c["promised_beyond_budget_bob"]),
                    _b(c["owed_beyond_appropriation_bob"])] for c in rep["programmes"]])
    out += ["## 5. The same budget, four ways (E59)", "", "Where each BOB 100 goes with the middle assumptions. The last column is the lowest and highest over all the invented ranges.", ""]
    out += _table(["Instrument", "Administration", "Unspent", "Kept by sellers", "Vulnerable people", "Others", "Vulnerable, range", "Spending capped"],
                  [[r["title"], *(_b(100 * r["split"][k], 0) for k in ("administration", "unspent", "kept_by_sellers", "vulnerable", "others")), f"{100 * r['vulnerable_low']:.0f} to {100 * r['vulnerable_high']:.0f}",
                    "yes" if r["capped"] else "no"] for r in i["instruments"]])
    v, e, k = i["vulnerable_share_of_fuel_cost"], i["break_even"], i["crisis"]
    out += [f"**Break-even.** Cash matches the VAT cut in its middle case with an uptake of {_pct(e['mid']['smallest_uptake_for_cash_to_match'])}, and in its best case with "
            f"{_pct(e['best_case_for_vat_cut']['smallest_uptake_for_cash_to_match'])}.", "",
            f"**In the war case** the net cost rises BOB {_b(k['net_rise_bob_per_l'])} a litre for six months. Holding the price for everyone costs BOB {_m(k['hold_price_for_everyone_bob'])}M. Vulnerable people bear "
            f"{_pct(v['mid'])} of the rise ({_pct(v['low'])} to {_pct(v['high'])}), BOB {_m(k['extra_paid_by_vulnerable_bob']['mid'])}M. Cash that fully covers it needs a budget of BOB {_m(k['cash_budget_to_cover_it_bob']['mid'])}M "
            f"({_m(k['cash_budget_to_cover_it_bob']['low'])}M to {_m(k['cash_budget_to_cover_it_bob']['high'])}M).", "", "## Run checks", ""]
    out += _table(["Check", "Result", "Detail"], [[c["id"], "pass" if c["passed"] else "FAIL", c["detail"]] for c in rep["checks"]])
    return "\n".join(out)
