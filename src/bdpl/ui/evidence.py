"""Recorded evidence -> one JSON bundle for the page.

Every number is copied from a committed run whose files match their ``SHA256SUMS``. A missing or altered source stops the
dashboard: nothing is filled in. The bundle has one ID, a digest of its content, that every view and download carries.
"""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path
from typing import Any

from bdpl.baseline.custody import canonical_json, sha256_bytes, sha256_file
from bdpl.planning.unseen import read_form
from bdpl.ui import texts as t

SCHEMA = 1
CRISIS_FORM = Path("experiments/planning/unseen/crises.csv")
HORIZONS = (3, 6, 12)
RULE_FIELDS = ("unserved_share", "big_rises", "largest_rise_p50", "average_price", "end_position_p50", "end_below_contribution", "valve_never", "pays", "supplies")


class EvidenceError(ValueError):
    """A source is missing, altered, or does not say what the page needs."""


def verified(folder: Path) -> dict[str, str]:
    """File name -> digest, after checking every file of a recorded run."""
    try:
        lines = [x.split(maxsplit=1) for x in (folder / "SHA256SUMS").read_text().splitlines()]
        got = {name: digest for digest, name in lines}
        for name, digest in got.items():
            if sha256_file(folder / name) != digest:
                raise EvidenceError(f"{folder / name} no coincide con su registro")
    except (OSError, ValueError) as exc:
        if isinstance(exc, EvidenceError):
            raise
        raise EvidenceError(f"falta la evidencia {folder}: {exc}") from exc
    return got


def _short(x: Any) -> Any:
    return float(f"{x:.9g}") if isinstance(x, float) else x


def _table(columns: tuple[str, ...], rows: list[list[Any]]) -> dict[str, Any]:
    return {"columns": columns, "rows": [[_short(x) for x in r] for r in rows]}


def _load(root: Path) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    reports, sources = {}, []
    for key, (title, where) in t.SOURCES.items():
        digests = verified(root / where)
        reports[key] = json.loads((root / where / "report.json").read_text())
        run = reports[key]["run_id"]
        if run != Path(where).name:
            raise EvidenceError(f"{where} contiene la corrida {run}")
        sources.append({"id": key, "title": title, "run_id": run, "path": where, "sha256": digests["report.json"]})
    title, where = t.UNSEEN
    try:
        data = (root / where).read_bytes()
        form = sha256_file(root / CRISIS_FORM)
    except OSError as exc:
        raise EvidenceError(f"falta la evidencia {where}: {exc}") from exc
    unseen = reports["UNSEEN"] = json.loads(data)
    if unseen["locked_run_id"] != reports["PLANNING"]["run_id"] or unseen["form_sha256"] != form:
        raise EvidenceError("las quince crisis no corresponden a las reglas fijadas")
    title, where = t.DOLLAR_LIMIT
    try:
        data_check = (root / where).read_bytes()
    except OSError as exc:
        raise EvidenceError(f"falta la evidencia {where}: {exc}") from exc
    reports["DOLLAR_LIMIT"] = json.loads(data_check)
    sources.insert(1, {"id": "DOLLAR_LIMIT", "title": title, "run_id": reports["DOLLAR_LIMIT"]["run_id"], "path": where, "sha256": sha256_bytes(data_check)})
    title, where = t.UNSEEN
    sources.insert(4, {"id": "UNSEEN", "title": title, "run_id": unseen["locked_run_id"], "path": where, "sha256": sha256_bytes(data)})
    return reports, sources


def _named(ids: set[str], names: dict[str, Any], what: str) -> None:
    if ids != set(names):
        raise EvidenceError(f"{what}: los nombres no cubren la evidencia ({sorted(ids ^ set(names))})")


def _planning(rep: dict[str, Any]) -> dict[str, Any]:
    ranges = tuple(f"plan{h}_{q}" for h in HORIZONS for q in ("p10", "p90", "over_10"))
    rows = []
    for r in rep["rows"]:
        plan = {x["months_ahead"]: x["informed"] for x in r["planning"] if x["what"] == "average"}
        rows.append([r["case"], r["policy"], r["contribution"] / 1e9, r["broken"]["share"], r["broken"]["high"], *(r[k] for k in RULE_FIELDS),
                     *(plan[h][q] for h in HORIZONS for q in ("p10", "p90", "over_10"))])
    return _table(("case", "rule", "fund_bn", "broken_share", "broken_high", *RULE_FIELDS, *ranges), rows)


def _unseen(rep: dict[str, Any]) -> dict[str, Any]:
    first = lambda x: x[0] if x else None
    rows = []
    for r in rep["no_crisis"] + rep["locked"]:
        d = r["details"]
        rows.append([r["case"], r["policy"], r["contribution"] / 1e9, r["broken"]["share"], r["broken"]["high"], *(r[k] for k in RULE_FIELDS),
                     d["first_missed_month"][1] if d["first_missed_month"] else None, first(d["missed_days_p50"]), first(d["owed_most_p50"]), d["owing_at_the_end"], first(d["peak_price_p50"])])
    return _table(("case", "rule", "fund_bn", "broken_share", "broken_high", *RULE_FIELDS, "first_missed_month", "missed_days", "owed_most", "owing_at_the_end", "peak_price"), rows)


def _today(rep: dict[str, Any]) -> dict[str, Any]:
    """Today's rule beside the two proposals, under each reading of the dollars there are for diesel."""
    table: list[list[Any]] = []
    held = {f["rule_id"]: f["holding"] for f in rep["plan"]["funds"]}
    funds = {r["rule_id"]: (held.get(r["rule_id"]), r["policy"], r["contribution_bob"]) for r in rep["today"]["rules"]}
    if rep["today"]["main_link"] != "FITTED" or any(funds[k] != ("USD_BCB", v, 3e9) for k, v in t.TODAY.items() if k != "TODAY"):
        raise EvidenceError("el estudio de la regla de hoy no usa las reglas de esta página")
    useful = {(v["case"], v["link"], v["rule"]): v["useful"] for v in rep["verdicts"]}
    for r in rep["rows"]:
        if r["rule"] not in t.TODAY or r["link"] not in ("RECORDED", *t.LINKS):
            continue
        plans = {x["months_ahead"]: x for x in r["budget"]}
        table.append([r["case"].removeprefix("CRISES/"), r["link"], t.TODAY[r["rule"]], *(r[k] for k in ("unserved_share", "big_rises", "largest_rise_p50", "average_price", "end_gap_mean", "end_position_p50")), r["broken"]["share"],
                      useful.get((r["case"], r["link"], r["rule"])), *(plans[h][how][q] for how in ("informed", "today") for h in HORIZONS for q in ("p10", "p90"))])
    return _table(("case", "link", "rule", "unserved_share", "big_rises", "largest_rise_p50", "average_price", "end_gap_mean", "end_position_p50", "broken_share", "useful",
                   *(f"{how}{h}_{q}" for how in ("plan", "flat") for h in HORIZONS for q in ("p10", "p90"))), table)


def _dollars(rep: dict[str, Any]) -> dict[str, Any]:
    """USD a day for imported diesel: what was spent and what each reading would have allowed."""
    spent = {p["period"]: p["observed_usd_day"] for p in rep["past"]}
    allowed = {k: {p["period"]: p["predicted_usd_day"] for p in rep["past"] if p["link"] == k} for k in ("RECORDED", *t.LINKS)}
    return {"years": list(spent), "spent": list(spent.values()),
            "readings": [{"id": k, "name": name, "allowed": [allowed[k][y] for y in spent]} for k, name in (("RECORDED", t.RECORDED_LINK), *((k, v[0]) for k, v in t.LINKS.items()))]}


DOLLAR_FIELDS = ("unserved_change", "big_rises", "largest_rise_p50", "average_price", "end_position_usd_p50", "end_fund_usd_p50", "first_break_month_p50", "broken_days_p50", "owed_most_p50", "owing_at_the_end",
                 "peak_price_p50", "filled_time", "waiting_loss_musd", "refilled_musd_year", "pays")


def _dollar(rep: dict[str, Any]) -> dict[str, Any]:
    """The owner's fund in dollars beside the same fund in bolivianos, on the same paths. Levels of missing diesel are in :func:`_readings`."""
    rows = []
    for r in rep["rows"]:
        if r["holding"] in t.HELD:
            plans = r.get("planning", {})
            rows.append([r["case"], r["policy"], t.HELD[r["holding"]], r["contribution"] / 1e9, r["broken"]["share"], r["broken"]["high"], *(r[k] for k in DOLLAR_FIELDS), *(plans.get(str(h), {}).get(q) for h in HORIZONS for q in ("p10", "p90", "over_10"))])
    return _table(("case", "rule", "held", "fund_bn", "broken_share", "broken_high", *DOLLAR_FIELDS, *(f"plan{h}_{q}" for h in HORIZONS for q in ("p10", "p90", "over_10"))), rows)


def _dollar_months(rep: dict[str, Any]) -> dict[str, Any]:
    """Medians month by month of the fund in dollars, for ordinary years and the crises."""
    out: dict[str, Any] = {}
    for r in rep["rows"]:
        if r["holding"] == "USD_BCB" and r["contribution"] == rep["plan"]["main_bob"] and r["policy"] in t.PROPOSALS and (r["case"] in t.CRISES or r["case"] == "ORDINARY"):
            m = r["months"]
            out.setdefault(r["case"], {})[r["policy"]] = {k: [round(x, 2) for x in m[k]] for k in ("price", "cost")} | {"fund_musd": [round(x / 1e6, 1) for x in m["fund_usd"]], "waiting_mbob": [round(x / 1e6, 1) for x in m["waiting"]]}
    return out


def _readings(rep: dict[str, Any], check: dict[str, Any], most: float) -> dict[str, Any]:
    """Both ways of holding the fund under each reading of the dollars there are. The first reading is the recorded run itself."""
    if check["run_id"] != rep["run_id"] or check["largest_gap_to_the_recorded_run"] != 0 or not set(t.LINKS) <= set(check["readings"]):
        raise EvidenceError("la prueba de los cuatro supuestos no corresponde al estudio del fondo en dólares")
    recorded = [{"reading": "RECORDED", **{k: r[k] for k in ("case", "policy", "holding", "unserved_share", "filled_time")}, "broken_share": r["broken"]["share"], "broken_high": r["broken"]["high"]}
                for r in rep["rows"] if r["contribution"] == rep["plan"]["main_bob"]]
    rows = [[r["reading"], r["case"], r["policy"], t.HELD[r["holding"]], r["unserved_share"], r["broken_share"], r["broken_high"] < most, r["filled_time"]]
            for r in recorded + [x for x in check["rows"] if x["reading"] != "RECORDED"] if r["holding"] in t.HELD and r["policy"] in t.PROPOSALS]
    return _table(("reading", "case", "rule", "held", "unserved_share", "broken_share", "pays", "filled_time"), rows)


def _studies(rep: dict[str, dict[str, Any]]) -> dict[str, Any]:
    scores = rep["S07"]["backtest"]["scores"]["NO_CHANGE"]
    geo = {o["overlay_id"]: o["arms"] for o in rep["S08-GEO"]["overlays"]}
    hedge = rep["S09"]["conditions"]["BASE"]["arms"]
    buy = {(r["option_id"], r["overlay_id"]): r["mean_unserved_share"] for r in rep["S10"]["purchasing"]["on_paths"] if r["rule"] == "PASS_THROUGH"}
    cost = {o["option_id"]: o["net_change_bob_per_l"] for o in rep["S10"]["purchasing"]["options"]}
    return {
        "forecast": [{"months": int(h), "miss_usd": s["mae"], "coverage_80": s["coverage_80"]} for h, s in sorted(scores.items(), key=lambda x: int(x[0]))],
        "geo": [{"event": e, "rule": c, "unserved": geo[e][c]["unserved_share"]["mean"], "missed": geo[e][c]["fund_arrears"]["share"]} for c in t.CONTROLLERS for e in t.EVENTS],
        "hedge": [{"use": k, "missed": hedge["PASS_THROUGH"][k]["fund_arrears"]["share"], "unserved": hedge["PASS_THROUGH"][k]["unserved_share"]} for k in t.HEDGES],
        "purchases": [{"option": k, "cost": cost[k], "ordinary": buy[k, "ORDINARY"], "both": buy[k, "LINKED"]} for k in t.PURCHASES],
        "support": [{"instrument": r["instrument"], **{k: r[f"vulnerable{x}_bob"] / r["budget_bob"] for k, x in (("middle", ""), ("low", "_low"), ("high", "_high"))}}
                    for r in rep["S10"]["incidence"]["equal_budget"] if r["budget_bob"] == 1e9],
        "vat": [{"credit": r["credit"], "cut": r["largest_cut"], "rise_when_it_ends": r["rise_when_it_ends"]} for r in rep["S10"]["tax"]["per_litre"]],
    }


def _formula(plan: dict[str, Any]) -> dict[str, Any]:
    """The constants of the two proposals, as the plan has them. The page explains the formulas with these."""
    average, cap = (next(p for p in plan["policies"] if p["policy_id"] == k) for k in t.PROPOSALS)
    if average["valve"] != cap["valve"] or average["controller"]["reserve"] != cap["controller"]["reserve"]:
        raise EvidenceError("las dos propuestas ya no comparten válvula y aporte")
    valve, reserve = cap["valve"], cap["controller"]["reserve"]
    return {"vat": 0.13, "average_months": average["average_months"], "cap": float(cap["controller"]["cap"]["up_abs"]), "floor_bn": valve["floor_bob"] / 1e9, "surcharge": valve["surcharge_max"],
            "notice_days": valve["notice_days"], "recovery_months": reserve["recovery_months"], **{k: float(reserve[k]) for k in ("levy_min", "levy_max", "refund_max")}}


def _data_status(rep: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"id": q["series_id"], "evidence_class": q["evidence_class"], "observations": q["observations"], "first": q["first_period"], "last": q["last_period"]} for q in rep["quality"]["series"]]


def _opening(rep: dict[str, Any]) -> float:
    """The central bank's dollars before the fund takes its share, as the run has them: USD million."""
    first = next(r["months"]["reserves"][0] for r in rep["rows"] if (r["case"], r["policy"], r["holding"], r["contribution"]) == ("ORDINARY", "CAP_100_SAFE", "BOB", 3e9))
    return round(first, 1)


@cache
def bundle(root: Path = Path()) -> dict[str, Any]:
    rep, sources = _load(root)
    plan = rep["PLANNING"]["plan"]
    _named({p["policy_id"] for p in plan["policies"]}, t.RULES, "reglas")
    dollar = rep["DOLLAR"]["plan"]
    _named({c["case_id"] for c in plan["cases"]}, t.CASES, "casos")
    _named({c["case_id"] for c in dollar["long_shortages"]}, t.LONG_CASES, "casos largos")
    if dollar["main_bob"] != 3e9 or rep["DOLLAR"]["start_fx"] != float(rep["S11"]["start_fx"]) or set(dollar["policies"]) != set(t.PROPOSALS):
        raise EvidenceError("el estudio del fondo en dólares no usa las reglas o el dinero de esta página")
    _named(set(rep["UNSEEN"]["crises"]) | {t.NO_CRISIS}, t.CRISES, "crisis")
    valves = {p["policy_id"]: p["valve"] is not None for p in plan["policies"]}
    sheets = {s["sheet_id"]: s for s in rep["S02"]["sheets"]}
    now, proxy = sheets["GOV_2026_11_30"], sheets["PPI_PROXY_2026_08"]
    events = read_form(root / CRISIS_FORM)
    out = {
        "schema": SCHEMA, "sources": sources, "proposals": t.PROPOSALS, "amounts": [x / 1e9 for x in plan["contributions_bob"]], "shown_bn": 3.0, "paths": plan["paths"], "seed": plan["seeds"]["root"],
        "limits": {k: plan["limits"][k] for k in ("broken_share_max", "extra_unserved_max")}, "setting": plan["setting"],
        "rules": [{"id": k, "name": n, "short": s, "how": h, "valve": valves[k]} for k, (n, s, h) in t.RULES.items()],
        "cases": [{"id": k, "name": v} for k, v in t.CASES.items()],
        "today_cases": [{"id": k, "name": v} for k, v in t.TODAY_CASES.items()],
        "long_cases": [{"id": k, "name": v} for k, v in t.LONG_CASES.items()],
        "crises": [{"id": k, "name": n, "what": w, "events": [{f: v for f, v in e.items() if f != "type"} for e in events.get(k, [])]} for k, (n, w) in t.CRISES.items()],
        "planning": _planning(rep["PLANNING"]), "unseen": _unseen(rep["UNSEEN"]), "dollar": _dollar(rep["DOLLAR"]), "dollar_months": _dollar_months(rep["DOLLAR"]), "readings": _readings(rep["DOLLAR"], rep["DOLLAR_LIMIT"], plan["limits"]["broken_share_max"]),
        "bank": {"start_musd": _opening(rep["DOLLAR"]), "keeps_musd": next(x["keeps_musd"] for x in dollar["holdings"] if x["holding_id"] == "USD_BCB")},
        "today": _today(rep["TODAY_DOLLAR"]), "dollars": _dollars(rep["TODAY"]), "links": [{"id": k, "name": n, "short": s} for k, (n, s) in t.LINKS.items()], "main_cases": t.MAIN_CASES, "price_now": t.PRICE_NOW,
        "cost": {"date": "2026-11-30", "price": float(now["gross_rounded"]), "claim": now["claim"], "fx": float(rep["S11"]["start_fx"]), "lines": [{"id": k, "name": n, "bob": float(now["by_category"][k])} for k, n in t.COSTS.items()],
                 "vat": float(now["gross_unrounded"]) - float(now["net_bob_per_l"]), "proxy_price": float(proxy["gross_rounded"])},
        "history": [{"when": w, "bob": b} for w, b in t.HISTORY], "press": t.PRESS, "symbols": t.SYMBOLS, "assumptions": t.ASSUMPTIONS, "formula": _formula(plan),
        "studies": _studies(rep), "names": {"hedge": t.HEDGES, "purchase": t.PURCHASES, "support": t.SUPPORT, "event": t.EVENTS, "controller": t.CONTROLLERS, "series": t.SERIES},
        "data": _data_status(rep["S01"]), "blocked": [x["target_id"] for x in rep["S01"]["legal_completeness"] if x["status"] == "BLOCKED"],
        "caveats": t.CAVEATS, "gaps": t.GAPS, "glossary": t.GLOSSARY,
    }
    out = json.loads(json.dumps(out))
    return {"id": sha256_bytes(canonical_json(out))[:16], **out}


__all__ = ["EvidenceError", "bundle", "verified"]
