"""S09 run checks and the readable report. A passing check means the experiment is well formed, not that a hedge is worth buying."""

from __future__ import annotations

from typing import Any

MEASURE_NAMES = {"fund_arrears": "missed payments", "arrears_tail_bob": "worst unpaid claims", "unserved_share": "litres not served",
                 "unserved_tail": "worst litres not served"}


def checks(rep: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    add = lambda cid, ok, detail: out.append({"id": cid, "passed": bool(ok), "detail": detail})
    plan = rep["plan"]
    tapes = rep["hand_tapes"]
    add("ACCOUNT_BALANCES", len(tapes) == len(plan["hand_tapes"]) and all(float(t["lowest_cash_usd"]) >= 0 for t in tapes),
        f"{len(tapes)} hand tapes: every journal balances in each currency, cash never negative")
    ex = [(r, r["exact"]) for k in ("stress", "paths", "geo_checks") for r in rep[k] if r.get("exact")]
    limit = plan["max_money_gap"]
    bad = [f"{r.get('name') or r['case_id']}/{r['arm_id']}/{r['programme_id']}" for r, e in ex if e["failed_checks"] or e["price_gap"] > 1e-9 or e["litres_gap"] or e["stock_gap"] > 1e-3
           or max(e["fund_gap_bob"], e["importer_gap_bob"], e["account_gap_usd"]) > limit]
    worst = max((max(e["fund_gap_bob"], e["importer_gap_bob"], e["account_gap_usd"]) for _, e in ex), default=0.0)
    add("SIMULATOR_EQUALS_ENGINES", ex and not bad, f"{len(ex)} hedged runs settled again by the exact account and the S03, S04 and S06 engines: prices and litres identical, "
        f"money within {worst:.2f}" if not bad else "; ".join(bad[:5]))
    groups = {**rep["conditions"], **rep["crises"]}
    gaps = [abs(r["bridge_bob"]["unexplained"]) for g in groups.values() for a in g["arms"].values() for r in a.values()]
    add("FUNDING_FULLY_EXPLAINED", max(gaps) < 1.0, f"{len(gaps)} funding tables close within {max(gaps):.1e} BOB")
    sizes = {r["fund_arrears"]["paths"] for g in groups.values() for a in g["arms"].values() for r in a.values()}
    over = {tuple(g["path_digests"]) for g in rep["crises"].values()}
    add("SAME_PATHS_FOR_ALL", sizes == {plan["paths"]} and len(over) <= 1, f"every programme meets the same {plan['paths']:,} paths of its condition")
    base = rep["conditions"][plan["base_condition"]]["arms"]
    capital = plan["terms"]["capital_usd"]
    fair = [r["CALL_6M_FAIR"]["account"] for r in base.values() if "CALL_6M_FAIR" in r]
    add("FAIR_QUOTES_ARE_FAIR", fair and all(abs(a["net_cost_usd"]) < 0.08 * max(a["premium"], 1) for a in fair),
        "calls without a seller's margin cost on average " + ", ".join(f"{100 * a['net_cost_usd'] / max(a['premium'], 1):+.1f}%" for a in fair) + " of their premium in the base condition")
    unpaid = [r["account"]["unpaid_usd"] for a in base.values() for p, r in a.items() if p.startswith("CALL")]
    add("BOUGHT_CALLS_NEVER_OWE", all(x == 0 for x in unpaid), "a bought call never creates a debt or a margin call")
    add("EVERY_HEDGE_DECIDED", all(r["decision"] in ("KEEP", "REJECT", "NOT_DECIDED") for r in rep["retention"]) and rep["retention"],
        f"the rule fixed beforehand is applied to {len(rep['retention'])} pairs of pricing rule and hedge; {sum(r['decision'] == 'NOT_DECIDED' for r in rep['retention'])} undecided "
        "because they were run in the base condition only")
    add("QUOTES_LABELLED", plan["quotes"]["quote_class"] == "HYPOTHETICAL", f"no market quote is used; USD {capital / 1e6:.0f}M in every programme")
    return out


def programme_rows(rep: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for kind in ("conditions", "crises"):
        for cid, g in rep[kind].items():
            for arm, ps in g["arms"].items():
                for pid, r in ps.items():
                    a = r.get("account", {})
                    out.append({"group": kind, "id": cid, "arm_id": arm, "programme_id": pid, "fund_arrears": r["fund_arrears"]["share"], "fund_arrears_low": r["fund_arrears"]["low"],
                                "fund_arrears_high": r["fund_arrears"]["high"], "stockout": r["stockout"]["share"], "unserved_share": r["unserved_share"],
                                "unserved_tail": r["unserved_tail"], "arrears_tail_bob": r["arrears_tail_bob"], "money_left_bob_vs_none": r["money_left_bob_vs_none"]}
                               | {k: a.get(k, "") for k in ("premium", "payouts", "margin_result", "net_cost_usd", "net_cost_p5_usd", "net_cost_p95_usd", "sold_for_claims", "sold_for_imports",
                                                            "end_usd", "unpaid_usd", "share_with_unmet_margin_call", "peak_collateral_p95_usd", "share_of_covered_litres_overhedged")})
    return out


def _pct(x: float, k: int = 0) -> str:
    return f"{100 * x:.{k}f}%"


def _m(x: float, k: int = 0) -> str:
    return f"{x / 1e6:,.{k}f}"


def _table(head: list[str], rows: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|---|" + "---:|" * (len(head) - 1), *("| " + " | ".join(r) + " |" for r in rows), ""]


def _shares(rep: dict[str, Any], group: dict[str, Any], what: str) -> list[str]:
    arms = list(rep["arms"])
    get = lambda r: r["fund_arrears"]["share"] if what == "fund_arrears" else r[what]
    fmt = (lambda x: _m(x)) if what == "arrears_tail_bob" else (lambda x: _pct(x, 1))
    pids = list(next(iter(group["arms"].values())))
    return _table(["Extra money", *arms], [[p, *(fmt(get(group["arms"][a][p])) for a in arms)] for p in pids])


def hedge_markdown(rep: dict[str, Any]) -> str:
    plan, T = rep["plan"], rep["plan"]["terms"]
    base = rep["conditions"][plan["base_condition"]]
    arms = list(rep["arms"])
    L = [f"# S09 hedge and reserve report `{rep['run_id']}`", "",
         f"Status: **{rep['status']}**. **Every option and forward price is hypothetical: no market quote is held.** Shares are conditional on their model, never probabilities for "
         "Bolivia. Nothing here authorizes a trade.", "", "## Run checks", ""]
    L += [*_table(["Check", "Result", "Detail"], [[c["id"], "PASS" if c["passed"] else "**FAIL**", c["detail"]] for c in rep["checks"]])]
    L += ["## 1. The same money, used in different ways", "",
          f"Each row adds USD {T['capital_usd'] / 1e6:.0f}M (BOB {_m(rep['capital_bob'])}M) to the S08 case and uses it differently. {plan['paths']:,} `{plan['base_condition']}` paths, "
          f"{plan['months']} months.", "", *_table(["Programme", "What it is"], [[k, v] for k, v in rep["programmes"].items()])]
    for what, title in (("fund_arrears", "The fund misses a payment, share of paths"), ("unserved_share", "Litres not served, mean"),
                        ("unserved_tail", "Litres not served, mean of the worst 5% of paths"), ("arrears_tail_bob", "Largest unpaid claims, mean of the worst 5% of paths, BOB million")):
        L += [f"**{title}**", "", *_shares(rep, base, what)]
    L += ["## 2. Is any hedge better than the same money held?", "", f"Rule fixed before the full run. {plan['retention']['note']}. A difference counts at {plan['retention']['standard_errors']:g} "
          "standard errors.", ""]
    L += _table(["Pricing rule", "Hedge", "Decision", "First reasons"], [[r["arm_id"], r["programme_id"], r["decision"], "; ".join(r["reasons"][:3]) or "—"] for r in rep["retention"]])
    L += ["**Against each alternative, base condition**: + better, − worse, = no difference, in the order missed payments, worst unpaid claims, litres, worst litres.", ""]
    sign = {"BETTER": "+", "WORSE": "−", "NO_DIFFERENCE": "="}
    ag = plan["retention"]["against"]
    L += _table(["Rule and hedge", *ag], [[f"{a} {p}", *(" ".join(sign[r["against"][o][m]["verdict"]] for m in MEASURE_NAMES) for o in ag)]
                                         for a in arms for p, r in base["arms"][a].items() if "against" in r])
    L += ["## 3. What the hedge account did", "", "USD million, mean over paths. Net cost is premium and fees minus payouts and futures results.", ""]
    for a in arms:
        L += [f"**{a}**", "", *_table(["Programme", "Premium", "Payouts", "Futures and puts", "Net cost", "Net cost, best and worst 5%", "To pay claims", "For imports", "Left", "Margin call unmet",
                                       "Collateral, 95th pct"],
                                      [[p, *(_m(x[k]) for k in ("premium", "payouts", "margin_result", "net_cost_usd")), f"{_m(x['net_cost_p5_usd'])} to {_m(x['net_cost_p95_usd'])}",
                                        *(_m(x[k]) for k in ("sold_for_claims", "sold_for_imports", "end_usd")), _pct(x["share_with_unmet_margin_call"]), _m(x["peak_collateral_p95_usd"])]
                                       for p, r in base["arms"][a].items() if (x := r.get("account"))])]
    L += ["## 4. Other conditions", "", "Mean litres not served, and share of paths with a missed payment, per condition.", ""]
    pids = [p["programme_id"] for p in plan["programmes"] if p["core"] and p["from_reserves"]]
    for a in arms:
        L += [f"**{a}**: missed payments / litres not served", "",
              *_table(["Condition", *pids], [[c, *(f"{_pct(g['arms'][a][p]['fund_arrears']['share'])} / {_pct(g['arms'][a][p]['unserved_share'], 1)}" for p in pids)]
                                             for c, g in rep["conditions"].items()])]
    L += ["## 5. Crises", "", "Given the event. With the S08-GEO reserves link, dollars put aside at the start are taken from the central bank's liquid reserves, except in the `ABROAD` rows.", ""]
    pids = [p["programme_id"] for p in plan["programmes"] if p["core"]]
    for a in arms:
        L += [f"**{a}**: missed payments / litres not served", "",
              *_table(["Extra money", *rep["crises"]], [[p, *(f"{_pct(g['arms'][a][p]['fund_arrears']['share'])} / {_pct(g['arms'][a][p]['unserved_share'], 1)}" for g in rep["crises"].values())]
                                                       for p in pids])]
    b = rep["basis"]
    L += ["## 6. Would New York follow the Gulf?", "", f"Observed monthly averages, {b['months']} months. New York over Gulf: mean {b['mean']:.3f}, from {b['lowest']:.3f} ({b['lowest_month'][:7]}) to "
          f"{b['highest']:.3f} ({b['highest_month'][:7]}). Bolivia's own reference is an Argus assessment that is not held.", "",
          *_table(["Months held", "Correlation of changes", "Variance removed", "Worst shortfall, USD/L", "Largest excess, USD/L"],
                  [[str(e["months"]), f"{e['correlation']:.3f}", _pct(e["variance_removed"]), f"{e['worst_shortfall_usd_per_l']:.3f}", f"{e['largest_excess_usd_per_l']:.3f}"] for e in b["effectiveness"]])]
    L += ["## 7. Hypothetical quotes", "", "Per litre, at today's price. The volatility is the one at which the Black formula gives the same price; it is only a way to compare with a real quote.", "",
          *_table(["Months", "Strike above forward", "Forward over spot", "Price, USD/L", "Volatility, fair", "Volatility, quoted"],
                  [[str(q["months"]), _pct(q["strike_above_forward"]), f"{q['forward_over_spot']:.3f}", f"{q['price_usd_per_l']:.4f}", _pct(q["implied_volatility_fair"]),
                    _pct(q["implied_volatility_with_loading"])] for q in rep["quotes"]])]
    L += ["## 8. Whose money (CHV-07)", "", "BOB million, mean over paths, base condition. Lines before the last add up to it.", ""]
    names = ("treasury_seed", "extra_treasury_bob", "collected_from_consumers", "usd_account_at_starting_rate", "exchange_rate_gain_on_usd", "claims_paid", "closing_cash")
    L += _table(["Rule and programme", *(n.replace("_", " ") for n in names)], [[f"{a} {p}", *(_m(base["arms"][a][p]["bridge_bob"][n]) for n in names)] for a in arms
                                                                              for p in ("NONE", "FUND_BOB", "USD_RESERVE", "CALL_6M") if p in base["arms"][a]])
    L += [f"The dollar reserve could be a credit line instead. Then it is debt, not income ({_pct(T['credit_rate'])} a year, {_pct(T['commitment_rate'], 1)} on the undrawn part; hypothetical, no "
          f"lender was asked). Raising the same amount from consumers over the {plan['months']} months would take a levy of BOB {rep['levy_that_raises_the_same_bob_per_l']:.2f} per litre, and the money would "
          "arrive month by month.", "",
          *_table(["Pricing rule", "Drawn, USD M", "Interest", "Commitment fee", "Debt at the end", "Paths that use it", "Paths that use it all"],
                  [[a, *(_m(c[k], 1) for k in ("drawn_usd", "interest_usd", "commitment_fee_usd", "debt_at_end_usd")), _pct(c["share_of_paths_using_it"]), _pct(c["share_using_all"])]
                   for a in arms if (c := base["arms"][a].get("USD_RESERVE", {}).get("as_credit"))])]
    L += ["## 9. Hedges in S08-GEO cases (GEO-08)", "", "The month with the dearest imports, against the first month. BOB million. `audited` cases lose cargoes or demand: the payout is compared with the "
          "litres really served and does not feed back.", "",
          *_table(["Case", "Hedge", "Kind", "Cost rise", "of it diesel", "local gap", "logistics", "exchange rate", "Payout", "Left", "Covered that month, M litres", "Months overhedged", "Litres not served, M"],
                  [[g["case_id"], g["programme_id"], "integrated" if g["integrated"] else "audited", *(_m(g["parts_bob"][k]) for k in ("total", "benchmark", "basis", "logistics", "fx", "payout", "left")),
                    _m(g["covered_l"]), f"{g['months_overhedged']} of {g['months_covered']}", _m(g["unserved_l"])] for g in rep["geo_checks"]])]
    L += ["## 10. Stress tapes", "", "Single paths without a probability. `traces.csv` has them month by month.", "",
          *_table(["Tape", "Rule", "Extra money", "Missed payment", "Largest unpaid, BOB M", "Litres not served", "Premium, USD M", "Payouts", "Futures and puts", "USD left"],
                  [[r["name"], r["arm_id"], r["programme_id"], "yes" if o["fund_missed_payment"] else "no", _m(o["max_arrears_bob"]), _pct(o["unserved_share"], 1),
                    *(_m(o[k], 1) for k in ("premium", "payouts", "margin_result", "end_usd"))] for r in rep["stress"] for o in (r["outcome"],)])]
    L += ["## 11. Hand tapes", "", *_table(["Tape", "What it shows", "Cash at the end, USD", "Most collateral", "Most unpaid", "Most debt", "Opening cash the transfers needed"],
                                          [[t["tape_id"], t["title"], *(f"{float(x):,.2f}" for x in (t["final"]["cash"], t["highest_collateral_usd"], t["highest_unpaid_usd"], t["highest_debt_usd"], t["opening_usd_that_transfers_needed"]))]
                                           for t in rep["hand_tapes"]])]
    return "\n".join(L).rstrip() + "\n"


__all__ = ["checks", "hedge_markdown", "programme_rows"]
