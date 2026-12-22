"""S07 run checks and the readable report with its model card.

Checks say that the evidence is well formed. They do not say that any model has skill or that an
anchor helps: those are verdicts, and a negative verdict passes.
"""

from __future__ import annotations

from typing import Any

LEGACY = {"NO_CHANGE": (0.040392, 0.060305), "LOG_AR1": (0.040168, 0.060408), "MEAN_12": (0.091443, 0.131140)}  # R2 §7.2


def checks(rep: dict[str, Any]) -> list[dict[str, Any]]:
    b, books = rep["backtest"], rep["ablation"]["books"]
    out = []

    def add(cid: str, ok: bool, detail: str) -> None:
        out.append({"id": cid, "passed": bool(ok), "detail": detail})

    add("KNOWN_ORIGINS", b["months"] == 243 and b["scores"]["NO_CHANGE"]["1"]["n"] == 183,
        f"{b['months']} months, {b['scores']['NO_CHANGE']['1']['n']} one-month origins (E38: 243 and 183)")
    off = {m: max(abs(b["scores"][m]["1"]["mae"] - x), abs(b["scores"][m]["1"]["rmse"] - y)) for m, (x, y) in LEGACY.items()}
    add("LEGACY_SCORES_REPRODUCED", max(off.values()) < 1e-6, f"largest difference {max(off.values()):.1e} USD/L")
    add("NO_LOOK_AHEAD", b["leaks"] == 0, f"{b['leaks']} of {b['forecasts']} forecasts used data released after the cutoff")
    add("RETROSPECTIVE_LABEL", b["out_of_sample_claim"] == (b["vintage_mode"] == "POINT_IN_TIME"),
        f"vintage {b['vintage_mode']}: out-of-sample claim {b['out_of_sample_claim']}")
    f = rep["forward"]
    add("NO_MEASURED_CURVE_CLAIM", not any(c["measured_claim"] for c in f["checks"]) and not f["measured_claim_enabled"],
        f"measured curve {f['measured_curve']}")
    add("NO_INVENTED_CURVE", all((c["status"] == "UNAVAILABLE") == (c["usd_per_l"] is None) and
                                 (c["status"] != "UNAVAILABLE" or c["reasons"]) for c in f["checks"]),
        "an unavailable term has a reason and no value")
    ran = [a for k in books for a in k["arms"] if a["status"] != "BLOCKED"]
    bad = [f"{a['chassis_id']}.{a['arm_id']}: {a['failed_checks']}" for a in ran if a["failed_checks"]]
    add("S06_IDENTITIES", not bad, f"{len(ran)} arm runs, all S06 checks" if not bad else "; ".join(bad[:5]))
    paired = all(len({(tuple(d["cost_net"] for d in a["daily"]), tuple(d["requested_l"] for d in a["daily"]))
                      for a in k["arms"] if a["status"] != "BLOCKED"}) == 1 for k in books)
    add("PAIRED_TAPES", paired, "every arm of a tape settles the same daily cost and the same requested litres")
    return out


def _n(v: float | None, d: int = 4) -> str:
    return "n/a" if v is None else f"{v:.{d}f}"


def _m(v: str) -> str:
    return f"{float(v) / 1e6:,.0f}"


def _backtest_md(b: dict[str, Any], spec: dict[str, Any]) -> list[str]:
    hs = [str(h) for h in spec["horizons"]]
    out = ["## Forecast backtest (E38, E40, E42)", "",
           f"Series `{b['series_id']}` ({b['evidence_class']}, {b['vintage_mode']}), {b['first_month']} to {b['last_month']}. "
           f"{b['origins']} origins, expanding window, {b['forecasts']} forecasts. USD per litre. Not out-of-sample evidence: "
           "the values are today's revised series with assumed release dates.", ""]
    for key, name in (("mae", "Mean absolute error"), ("crps", "CRPS"), ("coverage_80", "Coverage of the 80% interval"),
                      ("coverage_90", "Coverage of the 90% interval"), ("width_80", "Width of the 80% interval"),
                      ("brier_rise", f"Brier score, price up more than {spec['tail_event_rise']:.0%}")):
        out += [f"**{name}** by months ahead", "", "| Model | " + " | ".join(hs) + " |", "|---|" + "---:|" * len(hs)]
        out += [f"| `{m}` | " + " | ".join(_n(s[h][key]) for h in hs) + " |" for m, s in b["scores"].items()]
        out.append("")
    dh = str(spec["retention"]["decision_horizon"])
    out += [f"**By volatility regime at the origin**, {dh} months ahead (the pricing decision's horizon)", "",
            "| Regime | Model | n | MAE | CRPS | Coverage 80% |", "|---|---|---:|---:|---:|---:|"]
    out += [f"| {g} | `{m}` | {s[dh]['n']} | {_n(s[dh]['mae'])} | {_n(s[dh]['crps'])} | {_n(s[dh]['coverage_80'], 2)} |"
            for g, ms in b["by_regime"].items() for m, s in ms.items() if dh in s]
    out += ["", "**Against the baseline** (rule fixed in the plan; it decides on challengers only)", "",
            "| Model | Verdict | CRPS change by horizon | HAC t at decision horizon | Conditions failed |", "|---|---|---|---:|---|"]
    for v in b["retention"]:
        out.append(f"| `{v['model']}` | **{v['verdict']}** | " + ", ".join(f"{h}m {x:+.1%}" for h, x in v["crps_change"].items())
                   + f" | {_n(v['hac_t'][dh], 2)} | {', '.join(k for k, ok in v['checks'].items() if not ok) or 'none'} |")
    out += ["", "`WOULD_PASS` and `WOULD_NOT_PASS` put the other baselines through the same conditions. That comparison was added "
            "after the first run, so it is a lead for a new test, not a selection."]
    return [*out, "", f"Forecast in use after this rule: **`{b['champion']}`**.", ""]


def _anchor_md(a: dict[str, Any], f: dict[str, Any]) -> list[str]:
    out = ["## Anchor terms (R2 §6.1)", "", f"Each term against the mean of the following months. `SPOT` is the last known month; "
           f"`MODEL` is `{a['model']['model']}` at {a['model']['horizon']} months. USD per litre.", "",
           "| Term | " + " | ".join(f"MAE, next {k}m | Bias, next {k}m" for k in a["scores"]) + " |",
           "|---|" + "---:|" * (2 * len(a["scores"]))]
    names = list(next(iter(a["scores"].values())))
    out += [f"| `{n}` | " + " | ".join(f"{_n(s[n]['mae'])} | {s[n]['bias']:+.4f}" for s in a["scores"].values()) + " |" for n in names]
    out += ["", "## Forward curve adapter (E41)", "", f"Measured curve: **{f['measured_curve']}**. {f['note']} "
            f"Contracts used: exactly {' and '.join(map(str, f['tenor_months']))} months after the effective month.", "",
            "| Case | Status | USD/L | Settled | Reason |", "|---|---|---:|---|---|"]
    out += [f"| `{c['check_id']}` | {c['status']} | {c['usd_per_l'] or 'none'} | {c['settled_on'] or 'none'} | "
            f"{'; '.join(c['reasons']) or 'ok'} |" for c in f["checks"]]
    return [*out, ""]


def _bands_md(b: dict[str, Any]) -> list[str]:
    out = ["## Corridor bands on rolling origins (CHV-04)", "",
           f"Band from months known at the origin, price {b['horizon']} months later, {b['origins']} origins. Net cost and peak "
           "outlay in USD per litre of monthly volume, summed over all months, at 100% / 50% coverage. Positive net cost: "
           "the fund paid more than it collected.", "",
           "| Band | Status | Above | Below | Mean width | Net cost | Peak outlay | Late origins: above / below | Late net cost |",
           "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in [*b["bands"], b["full_sample"]]:
        if "all_origins" not in r:
            out.append(f"| `{r['band_id']}` | {r['status']}: {r['reason']} | | | | | | | |")
            continue
        s, late = r["all_origins"], r.get("late_origins")
        c, k = s["coverage_100"], s["coverage_50"]
        tail = f"{late['above']:.0%} / {late['below']:.0%} | {late['coverage_100']['net_cost']:+.2f}" if late else "n/a | n/a"
        out.append(f"| `{r['band_id']}` | {r['status']} | {s['above']:.0%} | {s['below']:.0%} | {_n(s['mean_width'], 3)} | "
                   f"{c['net_cost']:+.2f} / {k['net_cost']:+.2f} | {c['peak_outlay']:.2f} / {k['peak_outlay']:.2f} | {tail} |")
    return [*out, "", f"Late origins: the last {b['late_origins']}. They were not held back from the author, so they are not a "
            "pristine holdout.", ""]


def _ablation_md(ab: dict[str, Any]) -> list[str]:
    out = ["## Controller with and without an anchor (E43)", "", "Same tape, controller, fund and litres; only the published "
           f"reference changes. Observed windows use the proxy USD price with FX fixed at {ab['fx_bob_per_usd']} and other costs at "
           f"{ab['other_net_bob_per_l']} BOB/L: they are scenarios, not past Bolivian prices. Fund amounts in BOB millions.", "",
           "| Controller | Arm | Verdict | Windows steadier | Windows not costlier | Persistent shock not costlier |",
           "|---|---|---|---:|---:|---|"]
    for v in ab["verdicts"]:
        n = v.get("windows")
        out.append(f"| `{v['chassis_id']}` | `{v['arm_id']}` | **{v['verdict']}** | "
                   + (f"{v['steadier_windows']}/{n} | {v['not_costlier_windows']}/{n}" if n else "n/a | n/a")
                   + f" | {'yes' if v['persistent_not_costlier'] else 'no'} |")
    out.append("")
    for b in ab["books"]:
        out += [f"### `{b['tape_id']}`: {b['title']}", "", f"{b['reference']}, {b['start']} to {b['end']}, start price "
                f"{b['initial_price']} BOB/L. {b['note']}".rstrip(), "",
                "| Controller | Arm | Mean monthly move | Largest rise / fall | Mean distance to cost | Prefunding needed | "
                "Max arrears | Anchor decisions |", "|---|---|---:|---|---:|---:|---:|---|"]
        for a in b["arms"]:
            if a["status"] == "BLOCKED":
                out.append(f"| `{a['chassis_id']}` | `{a['arm_id']}` | BLOCKED: {a['reason']} | | | | | |")
                continue
            m = a["metrics"]
            out.append(f"| `{a['chassis_id']}` | `{a['arm_id']}` | {m['mean_abs_change']} | +{m['largest_rise']} / "
                       f"{m['largest_fall']} | {m['mean_abs_gap']} | {_m(m['prefunding_needed_bob'])} | {_m(m['max_arrears_bob'])} | "
                       f"{', '.join(f'{k} {n}' for k, n in a['anchor_status'].items()) or 'none'} |")
        out.append("")
    return out


def _card_md(rep: dict[str, Any]) -> list[str]:
    b, s = rep["backtest"], rep["spec"]
    return ["## Model card", "",
            f"- **Use**: research comparison of price expectations inside BDPL. In use: `{b['champion']}`. Not for announcing a price.",
            f"- **Target**: monthly average US Gulf Coast ULSD, USD/L, {', '.join(map(str, s['horizons']))} months ahead. A proxy for "
            "the Argus benchmark, which is not held. No forecast of the exchange rate, freight or premium.",
            f"- **Data cutoff**: {b['last_month'][:7]}. Training starts {b['first_month'][:7]}; refitted at every origin; first origin has "
            f"{s['min_train']} months.",
            f"- **Release times**: assumed day {s['release']['day_of_next_month']} of the next month. No archived vintages.",
            "- **Uncertainty**: the model's own past errors, applied to the current centre. Few independent errors exist at 12 and "
            "24 months because the windows overlap.",
            f"- **Fixed settings**: volatility decay {s['ew_lambda']}, set before any result; nothing was tuned on these scores.",
            "- **Random numbers**: none. The run is deterministic.",
            "- **Known artefact**: a monthly average of daily prices moves partly for a mechanical reason: the month's last days "
            "already contain part of next month's average. A model of monthly changes can use this without any real foresight.", ""]


def forecasts_markdown(rep: dict[str, Any]) -> str:
    lines = [f"# S07 forecasts and anchors `{rep['run_id']}`", "", rep["title"], "",
             f"Run checks **{rep['status']}** (well-formed evidence, not skill). No official price and no recommendation.", "",
             "| Check | Result | Detail |", "|---|---|---|"]
    lines += [f"| {c['id']} | {'PASS' if c['passed'] else 'FAIL'} | {c['detail']} |" for c in rep["checks"]]
    lines += ["", *_backtest_md(rep["backtest"], rep["spec"]), *_anchor_md(rep["anchors"], rep["forward"]), *_bands_md(rep["bands"]),
              *_ablation_md(rep["ablation"]), *_card_md(rep)]
    return "\n".join(lines).rstrip() + "\n"
