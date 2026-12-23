"""S10 plan → immutable run record.

A digest-named directory, never overwritten: ``report.json``, ``MEASURES.md`` (readable),
``purchasing.csv``, ``physical.csv``, ``tax_paths.csv``, ``capture.csv``, ``claims.csv``,
``equal_budget.csv`` and ``SHA256SUMS``.
"""

from __future__ import annotations

import csv
import io
import json
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum
from multiprocessing import get_context
from pathlib import Path
from typing import Any

import numpy as np

from bdpl import __version__
from bdpl.baseline.custody import canonical_json, sha256_bytes, sha256_file, write_immutable
from bdpl.geo.contracts import Channel
from bdpl.geo.experiment import Geo
from bdpl.geo.runner import GeoRunError, code_digests as geo_code, geo, load_plan as load_geo
from bdpl.geo.shocks import expand
from bdpl.measures import bridge, purchasing, sourcing, tax
from bdpl.measures.contracts import MeasuresPlan
from bdpl.measures.reports import checks, markdown
from bdpl.pricing.contracts import CostSheet
from bdpl.pricing.engine import calculate_reference
from bdpl.risk import exact, metrics
from bdpl.risk.kernel import half_up, simulate
from bdpl.scenarios.sampler import Paths, sample
from bdpl.social import incidence
from bdpl.social.ledger import settle

DEFAULT_PLAN = Path("experiments/s10/measures.json")
REPORT_SCHEMA = 1
MONTHS_A_YEAR = 12


class MeasuresError(ValueError):
    pass


def load_plan(path: Path) -> MeasuresPlan:
    try:
        return MeasuresPlan.model_validate_json(path.read_bytes())
    except (OSError, ValueError) as exc:
        raise MeasuresError(f"{path}: {exc}") from exc


def load_sheet(path: str) -> CostSheet:
    try:
        return CostSheet.model_validate_json(Path(path).read_bytes())
    except (OSError, ValueError) as exc:
        raise MeasuresError(f"{path}: {exc}") from exc


def context(plan: MeasuresPlan) -> tuple[Geo, dict[str, str]]:
    """Accepted plans and every reference checked before anything runs."""
    try:
        g, inputs = geo(load_geo(Path(plan.geo_plan)))
        purchasing.build(plan.purchasing, g)
    except (GeoRunError, purchasing.PurchasingError, OSError) as exc:
        raise MeasuresError(str(exc)) from exc
    arms, overlays = {a.arm_id for a in g.risk.plan.arms}, {o.overlay_id for o in g.plan.overlays}
    p = plan.purchasing
    if not {*p.rules, *p.physical_rules} <= arms or not {*p.overlays, plan.incidence.crisis_overlay} <= overlays or \
            not set(p.physical_families) <= {f.family for f in g.plan.families}:
        raise MeasuresError("unknown rule, overlay or family")
    mc = g.risk.plan.monte_carlo
    if plan.paths % mc.batch or plan.months >= g.risk.plan.start.months:
        raise MeasuresError(f"paths must be a multiple of {mc.batch}, and the horizon shorter than the S08 plan")
    return g, inputs


def code_digests() -> dict[str, str]:
    src = Path(__file__).parents[1]
    code = geo_code()
    for sub in ("measures", "social", "pricing"):
        code |= {f"{sub}/{p.name}": sha256_file(p) for p in sorted((src / sub).glob("*.py"))}
    return code


def identity(path: Path) -> tuple[str, dict[str, str], dict[str, str]]:
    plan = load_plan(path)
    g, inputs = context(plan)
    sheets = {plan.bridge.base_sheet, *plan.bridge.other_sheets, *(o.sheet for o in plan.purchasing.options if o.sheet)}
    inputs = inputs | {f"plan:{p}": sha256_file(Path(p)) for p in (plan.geo_plan, g.plan.base_plan)} | {f"sheet:{s}": sha256_file(Path(s)) for s in sorted(sheets)}
    code = code_digests()
    body = {"code": code, "plan": plan.model_dump(mode="json"), "inputs": inputs, "bdpl": __version__, "report_schema": REPORT_SCHEMA}
    return sha256_bytes(canonical_json(body))[:16], inputs, code


# --------------------------------------------------------------------------- the parts


def base_paths(g: Geo, paths: int, months: int) -> Paths:
    c = g.risk
    size = c.plan.monte_carlo.batch
    got = [sample(c.plan.condition(g.plan.overlay_condition), c.plan.start, c.history, c.book, c.plan.namespace, b, size) for b in range(paths // size)]
    return Paths(*(np.concatenate([getattr(p, k)[:, :months] for p in got]) for k in ("diesel", "fx", "quota", "logistics", "regime")))


def tax_part(plan: MeasuresPlan, g: Geo) -> dict[str, Any]:
    """E56 and E57: per litre, by who captures it, through a cap, and on the S08 paths."""
    start, vat = g.risk.plan.start, g.risk.plan.tax_rule.vat_rate
    net = calculate_net(plan)
    year = Decimal(start.litres_per_day * 365)
    p = base_paths(g, plan.paths, plan.months + 1)
    fr = exact.frame(exact.world(g.risk.plan, plan.months + 1))
    cost = half_up((p.diesel + p.logistics) * p.fx + start.local_bob_per_l, 6)
    litres = np.bincount(fr.month, weights=fr.litres)
    holiday = next(t for t in plan.tax.plans if t.zero_from is not None)
    return {"net_bob_per_l": net, "annual_litres": year, "per_litre": [{"credit": c.case_id, "title": c.title} | tax.per_litre(net, vat, c) for c in plan.tax.credits],
            "capture": [tax.capture_row(net, vat, c, s, w, year, holiday.zero_months) for c in plan.tax.credits for w in plan.tax.scopes for s in plan.tax.capture],
            "through_a_cap": tax.cliff_through_a_cap(net, vat, Decimal(str(plan.tax.cap_bob_per_l)), year / MONTHS_A_YEAR),
            "on_paths": tax.on_paths(cost, litres, plan.tax, float(vat), fr.initial_price, plan.months), "simulator": tax_against_simulator(plan, g, p, fr, cost, litres)}


def tax_against_simulator(plan: MeasuresPlan, g: Geo, p: Paths, fr: Any, cost: np.ndarray, litres: np.ndarray) -> dict[str, float]:
    """Without a holiday, and with dollars and importer cash unlimited, the monthly walk must equal the S08 simulator."""
    n = min(len(p), g.risk.plan.monte_carlo.batch)
    q = Paths(p.diesel[:n], p.fx[:n], np.full_like(p.quota[:n], np.nan), p.logistics[:n], p.regime[:n])
    rich = replace(fr, supply=fr.supply.model_copy(update={"opening_cash_bob": Decimal(10) ** 13}))
    out = {}
    for rule, arm in (("PASS_THROUGH", "PASS_THROUGH"), ("CAP_TOTAL", "CAP_060")):
        a = next(x for x in g.risk.plan.arms if x.arm_id == arm)
        m = simulate(q, rich, a, [plan.months])[0][plan.months]
        w = tax.walk(cost[:n], litres, tax.rates(plan.tax.plans[0], fr.vat, plan.months + 1), fr.initial_price, rule, plan.tax.cap_bob_per_l)
        out[f"{rule}_price_gap"] = float(np.abs(w["price"][:, -1] - m["end_price"]).max())
        out[f"{rule}_fund_gap_bob"] = float(np.abs(np.maximum(-w["balance"].min(axis=1), 0) - m["prefunding"]).max())
        out[f"{rule}_unserved_l"] = float(m["unserved_l"].max())
    return out


def calculate_net(plan: MeasuresPlan) -> Decimal:
    return calculate_reference(load_sheet(plan.bridge.base_sheet)).net_bob_per_l


def crisis(plan: MeasuresPlan, g: Geo) -> tuple[Decimal, Decimal]:
    """(rise of the net cost in BOB/L, litres sold while it lasts) of the overlay's event, from the starting costs."""
    b, start = g.plan.baseline, g.risk.plan.start
    e = next(o for o in g.plan.overlays if o.overlay_id == plan.incidence.crisis_overlay).events
    if len(e) != 1 or {x.channel for x in e[0].effects} - {Channel.DIESEL, Channel.PREMIUM, Channel.FREIGHT}:
        raise MeasuresError("the crisis to compensate must be one event on diesel, premium or freight")
    part = {Channel.DIESEL: b.crude + b.crack, Channel.PREMIUM: b.premium, Channel.FREIGHT: b.freight}
    dec = lambda x: Decimal(str(round(x, 9)))
    usd = sum((dec(part[x.channel]) * dec(x.magnitudes[0]) for x in e[0].effects), Decimal(0))
    return usd * dec(start.fx_bob_per_usd), Decimal(start.litres_per_day * e[0].durations_days[0])


def purchasing_part(plan: MeasuresPlan, g: Geo) -> dict[str, Any]:
    s = plan.purchasing
    options = purchasing.build(s, g)
    batches = plan.paths // g.risk.plan.monte_carlo.batch
    cases = [c for f in g.plan.families if f.family in s.physical_families for c in expand(f)]
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1), mp_context=get_context("spawn")) as pool:
        jobs = {(o.spec.option_id, v): [pool.submit(purchasing.run_batch, g, s, plan.months, o, v, b) for b in range(batches)] for o in options for v in s.overlays}
        phys = [pool.submit(purchasing.run_physical, g, o, c, r, k) for o in options for c in cases for r in s.physical_rules for k in s.physical_start_shifts_days]
        got = {k: [j.result() for j in v] for k, v in jobs.items()}
        physical = [j.result() for j in phys]
    conf = g.risk.plan.monte_carlo.confidence
    join = lambda k, rule, what: np.concatenate([b["rules"][rule][what] for b in got[k]])
    first, rows = options[0].spec.option_id, []
    for o in options:
        for v in s.overlays:
            for rule in s.rules:
                k = (o.spec.option_id, v)
                u, base = join(k, rule, "unserved_share"), join((first, v), rule, "unserved_share")
                d = u - base
                rows.append({"option_id": k[0], "overlay_id": v, "rule": rule, "mean_unserved_share": float(u.mean()), "change_from_today": float(d.mean()),
                             "paired_standard_error": float(d.std(ddof=1) / np.sqrt(len(d))), "fund_missed_payment": metrics.share(join(k, rule, "fund_missed_payment"), conf),
                             "stockout": metrics.share(join(k, rule, "stockout"), conf), "mean_largest_rise_bob_per_l": float(join(k, rule, "largest_rise_bob_per_l").mean()),
                             "mean_paid_per_litre_sold": float(join(k, rule, "paid_per_litre_sold").mean())})
    extra = max(o.extra_stock_days for o in s.options)
    held = [purchasing.stock_cost(extra, g.risk.plan.start.litres_per_day, landed_now(g), Decimal(str(g.risk.plan.start.fx_bob_per_usd)), c) for c in s.stock_costs]
    premium, freight = purchasing.today(s, g.plan.exposure)
    return {"sourcing": sourcing.table(s, plan.bridge.fx_bob_per_usd, premium + freight), "options": purchasing.summary(g, options), "stock_cost_range": held,
            "on_paths": rows, "physical": physical, "path_digests": {f"{k[0]}/{k[1]}": [b["digest"] for b in v] for k, v in got.items()}}


def landed_now(g: Geo) -> Decimal:
    b = g.plan.baseline
    return Decimal(str(round(b.crude + b.crack + b.premium + b.freight + b.import_costs, 6)))


def ledger_part(plan: MeasuresPlan) -> list[dict[str, Any]]:
    return [settle(c) for c in plan.programmes]


def bridge_part(plan: MeasuresPlan) -> list[dict[str, Any]]:
    base = load_sheet(plan.bridge.base_sheet)
    try:
        return [bridge.bridge(base, load_sheet(s), plan.bridge) for s in plan.bridge.other_sheets]
    except bridge.BridgeError as exc:
        raise MeasuresError(str(exc)) from exc


def incidence_part(plan: MeasuresPlan, g: Geo) -> dict[str, Any]:
    rise, litres = crisis(plan, g)
    return incidence.run(plan.incidence, Decimal(g.risk.plan.start.litres_per_day * 365), calculate_net(plan), g.risk.plan.tax_rule.vat_rate, rise, litres)


def run_plan(path: Path) -> dict[str, Any]:
    plan = load_plan(path)
    g, _ = context(plan)
    run_id, inputs, code = identity(path)
    rep = {"run_id": run_id, "plan_id": plan.plan_id, "title": plan.title, "bdpl_version": __version__, "inputs": inputs, "code": code, "plan": plan.model_dump(mode="json"),
           "bridge": bridge_part(plan), "tax": tax_part(plan, g), "purchasing": purchasing_part(plan, g), "programmes": ledger_part(plan),
           "incidence": incidence_part(plan, g)}
    rep["checks"] = checks(rep)
    rep["status"] = "PASS" if all(c["passed"] for c in rep["checks"]) else "FAIL"
    return plain(rep)


def plain(v: Any) -> Any:
    """JSON types, numbers to twelve significant digits. Exact checks are made before this, on the decimals."""
    if isinstance(v, Enum):
        return v.value
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, (Decimal, float, np.floating)):
        return float(f"{v:.12g}")
    if isinstance(v, dict):
        return {k: plain(x) for k, x in v.items()}
    return [plain(x) for x in v] if isinstance(v, (list, tuple)) else v


# --------------------------------------------------------------------------- record


def _csv(rows: list[dict[str, Any]]) -> bytes:
    flat = [{k: x for k, x in ((k, v["share"] if isinstance(v, dict) and "share" in v else v) for k, v in r.items()) if not isinstance(x, (dict, list))} for r in rows]
    keys = list(dict.fromkeys(k for r in flat for k in r))
    buf = io.StringIO()
    w = csv.DictWriter(buf, keys, lineterminator="\n")
    w.writeheader()
    w.writerows(flat)
    return buf.getvalue().encode()


def write_run(rep: dict[str, Any], out_root: Path) -> Path:
    run_dir = out_root / rep["run_id"]
    if run_dir.exists():
        raise MeasuresError(f"measures run {rep['run_id']} already recorded at {run_dir}")
    claims = [{"case_id": p["case_id"]} | c for p in rep["programmes"] for c in p["claims"]]
    files = {"report.json": (json.dumps(rep | {"generated_at": datetime.now(UTC).isoformat(timespec="seconds")}, sort_keys=True, indent=1) + "\n").encode(),
             "MEASURES.md": markdown(rep).encode(), "purchasing.csv": _csv(rep["purchasing"]["on_paths"]), "physical.csv": _csv(rep["purchasing"]["physical"]),
             "tax_paths.csv": _csv(rep["tax"]["on_paths"]), "capture.csv": _csv(rep["tax"]["capture"]), "claims.csv": _csv(claims),
             "equal_budget.csv": _csv(rep["incidence"]["equal_budget"])}
    sums = "".join(f"{sha256_bytes(b)}  {n}\n" for n, b in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir


__all__ = ["DEFAULT_PLAN", "MeasuresError", "context", "identity", "load_plan", "run_plan", "write_run"]
