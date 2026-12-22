"""S08-GEO run checks and the readable atlas. A passing check means the experiment is well formed, not that a rule works."""

from __future__ import annotations

from typing import Any

from bdpl.geo.contracts import FAMILIES


def checks(rep: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    add = lambda cid, ok, detail: out.append({"id": cid, "passed": bool(ok), "detail": detail})
    plan, atlas, arms = rep["plan"], rep["atlas"], list(rep["arms"])
    a = rep["arithmetic"]
    add("GEO-02_HAND_FIXTURE", a["GEO-02"]["passed"], f"net {a['GEO-02']['net_bob_per_l']}, fund gap {a['GEO-02']['fund_gap_bob']} BOB, exact")
    add("GEO-03_MODES_AGREE", a["GEO-03"]["passed"], f"largest gap {a['GEO-03']['largest_gap_usd_per_l']:.1e} USD/L; {len(a['GEO-03']['refused'])} mixtures refused")
    want = sum(len(f["severity_labels"]) * len(f["duration_labels"]) for f in plan["families"])
    cases = {t["case_id"] for t in rep["tapes"]}
    add("ALL_FAMILIES_RUN", {c[:4] for c in cases} == set(FAMILIES) and len(cases) == want and len(atlas) == want * len(arms),
        f"{len(cases)} cases of {len({c[:4] for c in cases})} families × {len(arms)} rules; failures kept")
    dig: dict[str, set[str]] = {}
    for r in atlas:
        dig.setdefault(r["case_id"], set()).add(r["tape_digest"])
    add("SAME_TAPE_FOR_EVERY_RULE", all(len(v) == 1 for v in dig.values()), "one shock tape per case, whatever the rule")
    worst = max(abs(t["attribution"]["unexplained"]) for t in rep["tapes"])
    add("COSTS_FULLY_ATTRIBUTED", worst < 1e-9, f"channel parts add up to the cost change within {worst:.1e} BOB/L: nothing is counted twice")
    traced = [r for r in [*rep["no_event"], *atlas] if "failed_checks" in r]
    bad = [f"{r['case_id']}/{r['arm_id']}: {r['failed_checks']}" for r in traced if r["failed_checks"]]
    add("ENGINE_IDENTITIES", not bad, f"{len(traced)} runs pass every S03, S04 and S06 identity (cash, litres, claims)" if not bad else "; ".join(bad[:5]))
    sim = [r["simulator"] for r in traced if "simulator" in r]
    ok = all(s["price_gap"] < 1e-9 and s["litres_gap"] == 0 and max(s["cash_gap_bob"], s["arrears_gap_bob"]) < 1 for s in sim)
    add("SIMULATOR_EQUALS_ENGINES", ok and sim, f"{len(sim)} price-and-dollar runs: prices and litres identical, money within 1 BOB")
    c = rep["continuations"]
    add("GEO-06_NO_FORESIGHT", c["passed"] and all(p["shared_decisions"] for p in c["pairs"]),
        f"{len(c['pairs'])} pairs: every rule decides the same until the continuations differ")
    add("GEO-11_NO_PROBABILITY", all(t["probability"] is None for t in rep["tapes"]) and all(o["probability_of_event"] is None for o in rep["overlays"]),
        "no case, event or overlay carries a probability")
    n = {s["paths"] for o in rep["overlays"] for x in o["arms"].values() for k, s in x.items() if isinstance(s, dict) and "share" in s}
    first = {tuple(o["path_digests"]) for o in rep["overlays"]}
    add("OVERLAYS_PAIRED", n == {plan["overlay_paths"]} and len(first) == 1, f"every overlay uses the same {plan['overlay_paths']} ordinary paths")
    frozen = [r["outcome"] for r in atlas if r["case_id"] == "GS10_HIGH_90D"]
    add("GEO-09_NO_INVENTED_DOLLARS", bool(frozen) and all(o["usd_blocked_days"] > 0 and o["bob_ready_but_no_usd_days"] > 0 for o in frozen),
        "with sales of dollars stopped, unpaid USD is shown even on days when the BOB were there")
    return out


# --------------------------------------------------------------------------- readable report


def _pct(x: float) -> str:
    return f"{100 * x:.0f}%"


def _days(x: int | None) -> str:
    return "—" if x is None else str(x)


def _table(head: list[str], rows: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(r) + " |" for r in rows), ""]


def atlas_markdown(rep: dict[str, Any]) -> str:
    plan, arms = rep["plan"], list(rep["arms"])
    by = {(r["case_id"], r["arm_id"]): r["outcome"] for r in rep["atlas"]}
    tape = {t["case_id"]: t for t in rep["tapes"]}
    L = [f"# S08-GEO stress atlas `{rep['run_id']}`", "",
         f"Status: **{rep['status']}**. Every magnitude is an assumption. No event has a probability, and the number of cells that fail is not one.", "",
         "## Run checks", ""]
    L += _table(["Check", "Result", "Detail"], [[c["id"], "PASS" if c["passed"] else "**FAIL**", c["detail"]] for c in rep["checks"]])

    L += ["## 1. War and dollar shortage, apart and together", "",
          f"{plan['overlay_paths']:,} ordinary S08 `{plan['overlay_condition']}` paths over {plan['overlay_months']} months, each with the event added. "
          "The shares are conditional on the event happening. They are not probabilities for Bolivia. A share of paths cannot pass 100%, so when it "
          "is near that, compare the litres instead.", ""]
    for k, title in (("fund_arrears", "The fund misses a payment, share of paths"), ("stockout", "Some fuel demand is not met, share of paths"),
                     ("unserved_share", "Litres not served, mean share of all litres asked")):
        L += [f"**{title}**", ""]
        L += _table(["Rule", "Ordinary", "War", "War, if reserves were untouched", "Dollar shortage", "Both", "Extra from both", "Sum of each alone"],
                    [[rep["arms"][r["arm_id"]], *(_pct(r[o]) for o in ("ORDINARY", "WAR_ONLY", "WAR_UNLINKED", "SHORTAGE_ONLY", "LINKED")),
                      f"{100 * r['effect_together']:+.0f}", f"{100 * r['sum_of_separate_effects']:+.0f}"] for r in rep["linkage"] if r["measure"] == k])
    L += ["**All overlays: share of paths with unmet fuel demand, and mean share of litres not served**", ""]
    L += _table(["Overlay", "Paths with a USD limit", *arms],
                [[o["title"], _pct(o["share_of_paths_with_usd_limit"]),
                  *(f"{_pct(o['arms'][a]['stockout']['share'])} / {100 * o['arms'][a]['unserved_share']['mean']:.1f}%" for a in arms)] for o in rep["overlays"]])
    L += ["**All overlays: share of paths where the fund misses a payment**", ""]
    L += _table(["Overlay", *arms], [[o["title"], *(_pct(o["arms"][a]["fund_arrears"]["share"]) for a in arms)] for o in rep["overlays"]])

    L += ["## 2. Atlas", "", "Each cell: largest unpaid fund claims in BOB million / litres not served. Days are counted from the onset.", ""]
    for f in plan["families"]:
        L += [f"### {f['family']} {f['title']}", ""]
        for e in f["events"]:
            L.append(f"- **{e['title']}** ({e['geography']}). {e['exposure']} Evidence: {', '.join(e['evidence_ids'])}.")
        L.append("")
        rows = []
        for s in f["severity_labels"]:
            for d in f["duration_labels"]:
                cid = f"{f['family']}_{s}_{d}"
                t = tape[cid]
                rows.append([f"{s} {d}", f"{t['attribution']['net_bob_per_l']:.2f}", f"{t['lowest_reserves_musd']:.0f}", str(t["days_with_usd_limit"]),
                             *(f"{by[(cid, a)]['max_arrears_bob'] / 1e6:,.0f} / {100 * by[(cid, a)]['unserved_share']:.1f}%" for a in arms)])
        L += _table(["Case", "Extreme net cost, BOB/L", "Lowest reserves, USD M", "Days with a USD limit", *arms], rows)
    L += ["### Middle cases: when it starts and when it ends", ""]
    rows = []
    for f in plan["families"]:
        cid = f"{f['family']}_{f['severity_labels'][plan['traced'][0]]}_{f['duration_labels'][plan['traced'][1]]}"
        for a in arms:
            o = by[(cid, a)]
            rows.append([cid, a, _days(o["first_missed_day"]), "still owing" if o["arrears_at_end"] else _days(o["arrears_cleared_day"]),
                         _days(o["first_short_day"]), "still short" if o["short_at_end"] else _days(o["supply_restored_day"]), f"{o['largest_rise_bob_per_l']:.2f}",
                         f"{o['highest_price_bob_per_l']:.2f}", str(o["usd_blocked_days"]), str(o["bob_short_days"])])
    L += _table(["Case", "Rule", "First missed payment, day", "Cleared, day", "First shortage, day", "Supply back, day", "Largest rise", "Highest price",
                 "Days short of USD", "Importer days short of BOB"], rows)

    L += ["## 3. Same shock, different continuation (GEO-06)", "",
          "Diesel +30% on 1 March 2027. Rules see costs as they come, never how long the shock will last.", ""]
    runs = {(r["case_id"], r["arm_id"]): r["outcome"] for r in rep["continuations"]["runs"]}
    L += _table(["Continuation", *arms], [[v["title"], *(f"{runs[(v['variant_id'], a)]['max_arrears_bob'] / 1e6:,.0f} / {100 * runs[(v['variant_id'], a)]['unserved_share']:.1f}%"
                                                         for a in arms)] for v in plan["variants"]])

    L += ["## 4. Reverse stress: the smallest tested shock that breaks each rule (GEO-11)", "",
          "Flat costs before the shock. “—”: nothing tested breaks it. An asterisk: some larger tested shock passes, so the limit is not a clean line.", ""]
    for g in rep["reverse"]:
        unit = (lambda x: _pct(x)) if g["vary"] == "DIESEL" else (lambda x: f"{x:.0f}M")
        for k, title in (("fund_arrears", "fund misses a payment"), ("stockout", "fuel demand not met")):
            L += [f"**{g['title']}: {title}**", ""]
            months = sorted({r["months"] for r in g["rows"]})
            cell = {(r["arm_id"], r["months"]): r for r in g["rows"] if r["constraint"] == k}
            L += _table(["Rule", *(f"{m} mo" for m in months)],
                        [[a, *("—" if (r := cell[(a, m)])["smallest_tested_breach"] is None else unit(r["smallest_tested_breach"]) + ("*" if r["passes_above_it"] else "")
                               for m in months)] for a in arms])

    ev = rep["evidence"]
    L += ["## 5. What past crises looked like (GEO-01)", "", "Observed Gulf Coast diesel and Brent. Not the effect of any one event.", ""]
    L += _table(["Window", "Diesel", "Crude, same month", "Largest rise of the diesel margin, USD/L", "Months to extreme", "Months back to the start", "Missing"],
                [[f"{w['title']} ({w['first'][:7]} to {w['last'][:7]})", f"{100 * w['diesel_change']:+.0f}%", f"{100 * w['crude_change_same_month']:+.0f}%",
                  f"{w['largest_crack_change_usd_per_l']:.2f}", str(w["months_to_extreme"]),
                  "not within the window" if w["months_from_extreme_back_to_start"] is None else str(w["months_from_extreme_back_to_start"]), ", ".join(w["missing"])]
                 for w in ev["windows"]])
    L += ["## 6. Do outside indicators improve the diesel forecast? (GEO-10)", ""]
    L += _table(["Indicator", "CRPS change at 1, 3, 6 months", "t at 3 months", "80% coverage", "Verdict"],
                [[r["indicator"], ", ".join(f"{100 * h['crps_change']:+.1f}%" for h in r["horizons"].values()),
                  f"{r['horizons'][str(plan['indicator_rule']['decision_horizon'])]['hac_t']:.2f}" if "verdict" in r else "—",
                  ", ".join(_pct(h["coverage_80"]) for h in r["horizons"].values()), r.get("verdict", "baseline")] for r in ev["ablation"]])
    L += _table(["Source", "Status", "Vintage", "Reason"], [[i["title"], i["status"], i["vintage"], i["reason"] or "—"] for i in ev["indicators"]])
    L += ["## 7. For later slices", "",
          "`channel_tapes.csv` holds the middle case of each family, segment by segment, with the price a hedge would settle on. For GS05, a call bought at "
          "the starting price on half of a month's litres, in whole contracts, paid 30 days later (arithmetic only, no premium or quote):", ""]
    L += _table(["Case", "Extra fuel cost, USD M", "Payout, USD M", "Lost to the basis, USD M", "Not covered at the end, USD M"],
                [[h["case_id"], *(f"{h[k] / 1e6:.1f}" for k in ("extra_cost_usd", "payout_usd", "basis_loss_usd", "residual_usd"))] for h in rep["hedge_interface"]])
    L += [f"Unseen cases (GEO-12): **{rep['unseen']['status']}**. A reviewer writes them; `bdpl geo commit FILE` gives the digest that goes in the plan.", ""]
    return "\n".join(L)


__all__ = ["atlas_markdown", "checks"]
