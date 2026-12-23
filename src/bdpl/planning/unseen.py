"""Crises written by somebody else, read from the form (one row per event), and run once the rules are locked.

Rows with the same name are one crisis. The empty form, the list of crisis types and the instructions are in
``experiments/planning/crisis_form``.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import numpy as np

from bdpl.planning import experiment as e
from bdpl.planning.kernel import Around
from bdpl.scenarios.sampler import Paths

# column of the form -> (key, lowest, highest)
NUMBERS = {"Starts in month": ("start", 1, 30), "Lasts (months)": ("lasts", 1, 36), "Diesel price %": ("diesel", -90, 400), "Crude oil price %": ("crude", -90, 400),
           "Freight and supplier premium %": ("freight", -90, 500), "Dollar rate %": ("fx", -50, 400), "Dollars leaving (USD million a month)": ("outflow", 0, 2000),
           "Fuel need %": ("need", -80, 100), "Neighbours' pump price %": ("neighbour", -90, 400), "Cargoes lost %": ("lost", 0, 100), "Cargo delay (days)": ("delay", 0, 120)}
NAME, TYPE, AFTER, FX_AFTER, SOURCE = "Crisis name", "Type", "World prices afterwards", "Dollar rate afterwards", "Source or note"
COLUMNS = (NAME, TYPE, *list(NUMBERS)[:7], *list(NUMBERS)[7:], AFTER, FX_AFTER, SOURCE)
STAYS = {"": 0.0, "back to normal": 0.0, "half stays": 0.5, "all stays": 1.0}


class FormError(ValueError):
    pass


def read_form(path: Path) -> dict[str, list[dict[str, Any]]]:
    """Crisis name -> its events. Every problem is reported at once, by line."""
    try:
        with path.open(newline="", encoding="utf-8-sig") as f:
            lines = list(csv.DictReader(f))
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise FormError(f"{path}: {exc}") from exc
    missing = set(COLUMNS) - set(lines[0] if lines else COLUMNS)
    if missing:
        raise FormError(f"columns missing: {sorted(missing)}")
    out, bad = {}, []
    for n, line in enumerate(lines, 2):
        cell = {k: (line.get(k) or "").strip() for k in COLUMNS}
        if not any(cell.values()):
            continue
        event: dict[str, Any] = {"type": cell[TYPE]}
        for column, (key, low, high) in NUMBERS.items():
            text = cell[column].replace("%", "").replace(",", ".").strip()
            try:
                x = float(text) if text else 0.0
            except ValueError:
                bad.append(f"line {n}, {column}: '{cell[column]}' is not a number")
                continue
            if (text or key in ("start", "lasts")) and not low <= x <= high:
                bad.append(f"line {n}, {column}: must be from {low} to {high}")
            event[key] = x
        for column, key in ((AFTER, "stays"), (FX_AFTER, "fx_stays")):
            if cell[column].lower() not in STAYS:
                bad.append(f"line {n}, {column}: choose one of {[k for k in STAYS if k]}")
            event[key] = STAYS.get(cell[column].lower(), 0.0)
        if not cell[NAME]:
            bad.append(f"line {n}: the crisis has no name")
        if not any(event.get(k) for k in ("diesel", "crude", "freight", "fx", "outflow", "need", "neighbour", "lost", "delay")):
            bad.append(f"line {n}: nothing changes")
        out.setdefault(cell[NAME], []).append(event)
    if bad or not out:
        raise FormError("; ".join(bad) or "the form is empty")
    return out


def apply(b: e.Bench, events: list[dict[str, Any]], p: Paths) -> tuple[Paths, np.ndarray, Around]:
    shape, m = p.diesel.shape, np.arange(p.diesel.shape[1])
    base = b.lab.geo.plan.baseline
    diesel, fx, freight, need, neighbour, kept = (np.ones(shape[1]) for _ in range(6))
    outflow, delay = np.zeros(shape[1]), np.zeros(shape[1])
    for v in events:
        on = (m >= v["start"]) & (m < v["start"] + v["lasts"])
        after = m >= v["start"] + v["lasts"]
        level = on + after * v["stays"]
        diesel *= (1 + v["diesel"] / 100 * level) * (1 + v["crude"] / 100 * base.crude / (base.crude + base.crack) * level)
        freight *= 1 + v["freight"] / 100 * level
        neighbour *= 1 + v["neighbour"] / 100 * level
        fx *= 1 + v["fx"] / 100 * (on + after * v["fx_stays"])
        need *= 1 + v["need"] / 100 * on
        kept *= 1 - v["lost"] / 100 * on
        outflow += v["outflow"] * on
        delay = np.maximum(delay, np.round(v["delay"]) * on)
    moving = (base.premium + base.freight) / (base.premium + base.freight + base.import_costs)
    q = Paths(np.round(p.diesel * diesel, 6), np.round(p.fx * fx, 4), p.quota, np.round(p.logistics * (1 + (freight - 1) * moving), 6), p.regime)
    border = next(c.border for c in b.plan.cases if c.case_id == b.plan.unseen_border)
    abroad = np.maximum(border.neighbour_usd_per_l + border.follows * (q.diesel - q.diesel[:, :1]), 0.1) * neighbour
    wide = lambda x: np.broadcast_to(x, shape).copy()
    return q, wide(outflow), Around(wide(need), abroad, wide(1 - kept), wide(delay).astype(int), border)


def run_unseen(b: e.Bench, path: Path) -> dict[str, Any]:
    """Every crisis of the form, every rule and amount, judged by the limits of the plan. Nothing is left out."""
    crises = read_form(path)
    e._start(b)
    p, _, _ = e._paths(b.plan.cases[0].condition, "ORDINARY", False)
    rows = []
    for name, events in crises.items():
        q, outflow, around = apply(b, events, p)
        here = [{"case": name, "policy": r.policy_id, "contribution": c, **e.summarize(b, e.run(b, q, outflow, around, r.policy_id, c)[0], c)}
                for c in b.plan.contributions_bob for r in b.plan.policies]
        best = min(r["unserved_share"] for r in here)
        rows += [e.judge(b.plan, r, best) for r in here]
    return {"crises": len(crises), "events": sum(map(len, crises.values())), "rows": rows}


__all__ = ["COLUMNS", "FormError", "NUMBERS", "apply", "read_form", "run_unseen"]
