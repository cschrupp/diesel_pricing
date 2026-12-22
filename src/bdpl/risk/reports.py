"""S08 run checks and the readable report.

A passing check means the experiment is well formed: seeds repeat, samplers match known values, the
fast simulator equals the accepted engines, the challenge set is locked. It says nothing about
whether a policy works. Policy failures are results and are always shown.
"""

from __future__ import annotations

from typing import Any

def checks(rep: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    add = lambda cid, ok, detail: out.append({"id": cid, "passed": bool(ok), "detail": detail})
    plan, conds = rep["plan"], rep["conditions"]
    add("SEEDS_REPEAT", rep["order"]["passed"], "same paths and results with the arms reversed and other draws in between")
    by = {c["condition_id"]: c for c in conds}
    spec = {c["condition_id"]: c for c in plan["conditions"]}
    twins = [(a, b) for i, a in enumerate(by) for b in list(by)[i + 1:] if spec[a]["diesel"] == spec[b]["diesel"]]
    add("COMMON_DIESEL_PATHS", all(by[a]["diesel_digests"] == by[b]["diesel_digests"] for a, b in twins),
        f"{len(twins)} pairs of conditions with one diesel model share identical diesel paths")
    f = rep["fixtures"]
    add("KNOWN_DISTRIBUTIONS", f["passed"], f"{sum(t['passed'] for t in f['tests'])} of {len(f['tests'])} within {f['max_standard_errors']} "
        "standard errors")
    want = plan["monte_carlo"]["paths"]
    counts = {s["paths"] for c in conds for h in c["horizons"].values() for a in h["arms"].values() for s in a["failures"].values()}
    add("NO_PATH_DROPPED", counts == {want} and all(c["paths"] == want for c in conds), f"every share is out of {want} paths")
    ex = rep["exact"]
    limit = plan["exact"]["max_money_gap_bob"]
    off = [f"{r['name']}/{r['arm_id']}" for r in ex if r["exact"]["price_gap"] > 1e-9 or r["exact"]["litres_gap"] or r["exact"]["stock_gap"]
           or r["exact"]["money_gap_bob"] > limit or r["exact"]["passes"] != 1]
    add("SIMULATOR_EQUALS_ENGINES", not off, f"{len(ex)} runs: prices, litres and stock identical every day, money within "
        f"{max(r['exact']['money_gap_bob'] for r in ex):.2f} BOB" if not off else f"differs: {off[:5]}")
    bad = [f"{r['name']}/{r['arm_id']}: {r['exact']['failed_checks']}" for r in ex if r["exact"]["failed_checks"]]
    add("ENGINE_IDENTITIES", not bad, "all S03, S04 and S06 identity checks pass" if not bad else "; ".join(bad[:5]))
    add("STRESS_HAS_NO_PROBABILITY", all(t["probability"] is None for t in plan["stress"]), "stress tapes carry no weight and enter no average")
    h = rep["holdout"]
    add("CHALLENGE_LOCKED", h["passed"] and (rep["namespace"] == "CHALLENGE" or rep["seeds"]["challenge"]["status"] != "OPENED"),
        f"{len(h['attempts'])} rehearsed attempts behave as required; real challenge seed {rep['seeds']['challenge']['status']}")
    return out


def condition_rows(rep: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for c in rep["conditions"]:
        for h, block in c["horizons"].items():
            for aid, a in block["arms"].items():
                r = {"condition_id": c["condition_id"], "months": h, "arm_id": aid, "paths": c["paths"]}
                for k, s in a["failures"].items():
                    r |= {f"{k}_share": s["share"], f"{k}_low": s["low"], f"{k}_high": s["high"]}
                for k, s in a["losses"].items():
                    r |= {f"{k}_{q}": v for q, v in s.items() if q in ("mean", "p50", "var_95", "cvar_95", "cvar_99", "max")}
                r |= {"share_cleared": a["recovery"]["share_cleared"], "infeasible_share_of_decisions": a["infeasible_share_of_decisions"]}
                rows.append(r)
    return rows


def _pct(x: float | None) -> str:
    return "—" if x is None else f"{100 * x:.1f}%"


def _bn(x: float) -> str:
    return f"{x / 1e9:,.2f}"


def _spread(rep: dict[str, Any], h: str, aid: str, what: str) -> str:
    v = sorted((c["horizons"][h]["arms"][aid]["failures"][what]["share"], c["condition_id"]) for c in rep["conditions"])
    return f"{_pct(v[0][0])} (`{v[0][1]}`) to {_pct(v[-1][0])} (`{v[-1][1]}`)"


def risk_markdown(rep: dict[str, Any]) -> str:
    plan, mc = rep["plan"], rep["plan"]["monte_carlo"]
    base = next(c for c in rep["conditions"] if c["condition_id"] == plan["base_condition"])
    hs = [str(h) for h in mc["horizons_months"]]
    title = {a["arm_id"]: a["title"] for a in plan["arms"]}
    L = [f"# S08 risk experiment `{rep['run_id']}`", "", rep["title"], "",
         f"Status **{rep['status']}** (the experiment is well formed; not a verdict on any policy). Each share below is **conditional on its "
         "model**. It is not a probability for Bolivia: only diesel returns are observed, and every exchange-rate, USD-quota, logistics "
         "and demand assumption is made up to span mild to severe cases. No arm is ranked.", "",
         "| Check | Result | Detail |", "|---|---|---|"]
    L += [f"| {c['id']} | {'PASS' if c['passed'] else 'FAIL'} | {c['detail']} |" for c in rep["checks"]]
    for h in hs:
        block = base["horizons"][h]
        L += ["", f"## Condition `{base['condition_id']}`, first {h} months", "",
              f"{base['title']}. {base['paths']:,} paths. 95% intervals measure sampling error only.", "",
              "| Arm | Misses a payment | Still owes at the end | Litres not served | USD not available for a cargo | Cannot fund a decision | Largest rise, mean / worst 5% (BOB/L) | "
              "Unpaid claims, mean of worst 5% (BOB bn) |", "|---|---|---:|---|---:|---:|---|---|"]
        for aid, a in block["arms"].items():
            f, s = a["failures"], a["losses"]
            ci = lambda k: f"{_pct(f[k]['share'])} ({_pct(f[k]['low'])}–{_pct(f[k]['high'])})"
            t = s["max_arrears_bob"]
            L.append(f"| `{aid}` {title[aid]} | {ci('fund_arrears')} | {_pct(f['fund_unpaid_at_end']['share'])} | {ci('stockout')} | "
                     f"{_pct(f['usd_blocked']['share'])} | {_pct(f['infeasible_decision']['share'])} | {s['largest_rise_bob_per_l']['mean']:.2f} / {s['largest_rise_bob_per_l']['cvar_95']:.2f} | "
                     f"{_bn(t['cvar_95'])} ({_bn(t['cvar_95_low'])}–{_bn(t['cvar_95_high'])}) |")
        L += ["", f"Litres go unserved under **every** arm in {_pct(block['stockout_in_every_arm']['share'])} of paths and under none in "
              f"{_pct(block['stockout_in_no_arm']['share'])}. The first figure is what no pricing rule here avoids.", "",
              f"A missed payment means unpaid claims above BOB {mc['material_arrears_bob'] / 1e6:g}M. A fund that sells less fuel also owes less, so read "
              "unpaid claims together with litres not served. The importer has no credit in this model: an unpaid claim is a cargo it cannot buy."]
        L += ["", f"Same paths, against `{plan['paired_with']}` (percentage points, paired standard error):", "",
              "| Arm | Misses a payment | Litres not served |", "|---|---:|---:|"]
        for aid, a in block["arms"].items():
            if "paired" in a:
                p = a["paired"]
                L.append(f"| `{aid}` | " + " | ".join(f"{100 * p[k]['difference']:+.1f} ± {100 * p[k]['standard_error']:.1f}"
                                                      for k in ("fund_arrears", "stockout")) + " |")
        L += ["", "Depletion and recovery (CHV-05):", "", "| Arm | Paths with unpaid claims | Cleared by the end | Median month of the first | "
              "Median months until cleared |", "|---|---:|---:|---:|---:|"]
        for aid, a in block["arms"].items():
            r = a["recovery"]
            num = lambda x: "—" if x is None else f"{x:.0f}"
            L.append(f"| `{aid}` | {r['paths_with_arrears']:,} | {_pct(r['share_cleared'])} | {num(r['median_month_of_first_arrears'])} | "
                     f"{num(r['median_months_first_to_last_when_cleared'])} |")
    L += ["", "## How much the answer depends on the model", "",
          "Lowest and highest share over all conditions. This spread is model uncertainty; more paths do not shrink it.", ""]
    for h in hs:
        L += [f"**First {h} months**", "", "| Arm | Misses a payment | Litres not served |", "|---|---|---|"]
        L += [f"| `{a}` | {_spread(rep, h, a, 'fund_arrears')} | {_spread(rep, h, a, 'stockout')} |" for a in title] + [""]
    h = hs[0]
    L += [f"### Share of paths with a missed payment, first {h} months, by condition", "",
          "| Condition | " + " | ".join(f"`{a}`" for a in title) + " |", "|---|" + "---:|" * len(title)]
    L += [f"| `{c['condition_id']}` {c['title']} | " + " | ".join(_pct(c["horizons"][h]["arms"][a]["failures"]["fund_arrears"]["share"]) for a in title)
          + " |" for c in rep["conditions"]]
    L += ["", f"### Share of paths with litres not served, first {h} months, by condition", "",
          "| Condition | " + " | ".join(f"`{a}`" for a in title) + " |", "|---|" + "---:|" * len(title)]
    L += [f"| `{c['condition_id']}` | " + " | ".join(_pct(c["horizons"][h]["arms"][a]["failures"]["stockout"]["share"]) for a in title)
          + " |" for c in rep["conditions"]]
    L += ["", "## How extreme the paths get", "",
          f"Diesel in USD/L. Observed range {rep['history']['min_usd_per_l']:.2f} to {rep['history']['max_usd_per_l']:.2f}. Nothing is truncated or "
          "redrawn: resampled returns compound, so long horizons reach levels never seen.", "",
          "| Condition | Month | Diesel p5 / p50 / p95 / p99 | Paths above the observed maximum | Above twice it | BOB/USD p50 / p95 | "
          "Reach a crisis / a freeze |", "|---|---:|---|---:|---:|---|---|"]
    for c in rep["conditions"]:
        for h in hs:
            v = c["levels"][h]
            d, x, g = v["diesel_end"], v["fx_end"], v["regime_reached"]
            L.append(f"| `{c['condition_id']}` | {h} | {d['p5']:.2f} / {d['p50']:.2f} / {d['p95']:.2f} / {d['p99']:.2f} | "
                     f"{_pct(v['share_above_history_max'])} | {_pct(v['share_above_twice_history_max'])} | {x['p50']:.1f} / {x['p95']:.1f} | "
                     + (f"{_pct(g['CRISIS'])} / {_pct(g['FREEZE'])}" if "CRISIS" in g and "FREEZE" in g else "—") + " |")
    L += ["", "## Stress atlas (no probabilities)", "", "One path each. Unpaid claims in BOB bn at the worst moment; service is litres served over litres asked.", ""]
    for t in plan["stress"]:
        rows = [r for r in rep["stress_full"] if r["name"] == t["tape_id"]]
        L += [f"**`{t['tape_id']}`** {t['title']}, {t['months'] - 1} months. {t['note']}", "",
              "| Arm | Largest rise | End price | Unpaid claims, worst | Still owed at the end | Days in arrears | Service | Days short |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for r in rows:
            m = r["metrics"]
            L.append(f"| `{r['arm_id']}` | {m['max_rise']:.2f} | {m['end_price']:.2f} | {_bn(m['max_arrears'])} | {_bn(m['end_arrears'])} | "
                     f"{m['arrears_days']:.0f} | {_pct(1 - m['unserved_l'] / m['requested_l'])} | {m['stockout_days']:.0f} |")
        L.append("")
    f = rep["fixtures"]
    L += ["## Known distributions (E45)", "", f"{f['paths']:,} paths of {f['months']} months. Limit {f['max_standard_errors']} standard errors, set in advance.", "",
          "| Test | Exact | Sampled | Standard errors away | |", "|---|---:|---:|---:|---|"]
    L += [f"| {t['test']} | {t['expected']:.6g} | {t['sampled']:.6g} | {t['errors_away']:.2f} | {'PASS' if t['passed'] else 'FAIL'} |" for t in f["tests"]]
    L += ["", "## Locked challenge set (E48)", "", f"Real challenge seed: **{rep['seeds']['challenge']['status']}**. The rehearsal uses a throwaway secret.", "",
          "| Attempt | Expected | Result | Reason |", "|---|---|---|---|"]
    L += [f"| {r['attempt']} | {r['expected']} | {r['result']} | {r['reason'] or '—'} |" for r in rep["holdout"]["attempts"]]
    return "\n".join(L) + "\n"


__all__ = ["checks", "condition_rows", "risk_markdown"]
