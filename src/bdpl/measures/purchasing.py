"""E60, second half: each purchasing option on the same shocks, demand, rules and daily dollar limit.

The accepted S08 simulator, S08-GEO overlays and physical cases are used unchanged. An option changes
three things only: the USD cost of premium, freight and import lines, who supplies and by which
route, and how many days of extra fuel are kept. The dollar limit is the one today's programme would
face, so a cheaper option is not also credited with a better-supplied central bank.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import numpy as np

from bdpl.geo import physical
from bdpl.geo.contracts import ALL, Baseline, Channel, DriverMode, ExposureMap, Overlay
from bdpl.geo.experiment import Geo, overlay_paths
from bdpl.geo.shocks import Case, Lines, compose, lines
from bdpl.measures.contracts import TENTHS, OptionKind, PurchasingOption, PurchasingSpec, StockCost
from bdpl.measures.sourcing import cheapest
from bdpl.policies.calendar import days
from bdpl.policies.stabilize.reports import arm_report
from bdpl.pricing.contracts import CostCategory, CostSheet
from bdpl.pricing.engine import calculate_reference
from bdpl.risk import exact
from bdpl.risk.kernel import simulate
from bdpl.scenarios.contracts import RiskPlan
from bdpl.scenarios.sampler import USD_DECIMALS, Paths, sample

DAYS_A_YEAR = 365
SHOWN = {"unserved_share": lambda m: m["unserved_l"] / m["requested_l"], "fund_missed_payment": lambda m: m["arrears_days"] > 0,
         "stockout": lambda m: m["stockout_days"] > 0, "largest_rise_bob_per_l": lambda m: m["max_rise"],
         "paid_per_litre_sold": lambda m: m["paid_by_consumers"] / np.maximum(m["requested_l"] - m["unserved_l"], 1)}


class PurchasingError(ValueError):
    pass


@dataclass(frozen=True)
class Option:
    """A purchasing option turned into the inputs the accepted engines read."""

    spec: PurchasingOption
    premium: float  # USD/L
    freight: float
    import_costs: float
    local: float  # BOB/L: margins, plus the cost of keeping extra stock
    exposure: ExposureMap
    stock: dict[str, Any] | None

    @property
    def logistics(self) -> float:
        return self.premium + self.freight + self.import_costs


def stock_cost(extra_days: int, litres_per_day: int, landed_usd: Decimal, fx: Decimal, c: StockCost) -> dict[str, Any]:
    """What it takes to buy and keep the extra stock, spread over a year of sales."""
    litres = Decimal(extra_days * litres_per_day)
    usd = litres * landed_usd
    finance = usd * Decimal(str(c.finance_rate)) * fx
    storage = litres / 1000 * Decimal(str(c.storage_usd_per_m3_month)) * 12 * fx
    return {"level": c.level, "extra_days": extra_days, "litres": litres, "usd_to_buy_it": usd, "bob_to_buy_it": usd * fx, "finance_bob_per_year": finance,
            "storage_bob_per_year": storage, "net_bob_per_l": (finance + storage) / (litres_per_day * DAYS_A_YEAR)}


def _exposure(base: ExposureMap, suppliers: dict[str, int], routes: dict[str, int]) -> ExposureMap:
    pick = lambda x: [{"name": k, "share": v / TENTHS} for k, v in x.items() if v]
    return ExposureMap.model_validate({"routes": tuple(pick(routes)), "suppliers": tuple(pick(suppliers)), "evidence_class": base.evidence_class,
                                       "source_ref": base.source_ref}, strict=False)


def today(spec: PurchasingSpec, e: ExposureMap) -> tuple[Decimal, Decimal]:
    """Premium and freight of today's shares in the offer book, USD/L."""
    s, r = {x.name: Decimal(str(x.share)) for x in e.suppliers}, {x.name: Decimal(str(x.share)) for x in e.routes}
    if set(s) != {o.name for o in spec.suppliers} or set(r) != {o.name for o in spec.routes}:
        raise PurchasingError("the offer book and the S08-GEO exposure map name different suppliers or routes")
    return sum(o.usd_per_l * s[o.name] for o in spec.suppliers), sum(o.usd_per_l * r[o.name] for o in spec.routes)


def build(spec: PurchasingSpec, g: Geo, stock_level: str = "MID") -> list[Option]:
    b, start, e = g.plan.baseline, g.risk.plan.start, g.plan.exposure
    now = today(spec, e)
    if max(abs(float(now[0]) - b.premium), abs(float(now[1]) - b.freight)) > 1e-9:
        raise PurchasingError(f"the offer book gives {now} USD/L at today's shares; the accepted baseline is {b.premium} and {b.freight}")
    out = []
    for o in spec.options:
        premium, freight, imports, local, exposure = b.premium, b.freight, b.import_costs, Decimal(str(start.local_bob_per_l)), e
        if o.kind is OptionKind.REPORTED:
            lines_ = calculate_reference(CostSheet.model_validate_json(Path(o.sheet).read_bytes())).by_category()
            usd = lambda c: round(float(lines_[c]) / start.fx_bob_per_usd, USD_DECIMALS)
            premium, freight, imports, local = usd(CostCategory.PREMIUM), usd(CostCategory.FREIGHT), usd(CostCategory.IMPORT_COSTS), lines_[CostCategory.MARGIN]
        elif o.limit_tenths is not None:
            sup, rou = cheapest(spec.suppliers, o.limit_tenths), cheapest(spec.routes, o.limit_tenths)
            if sup is None or rou is None:
                raise PurchasingError(f"{o.option_id}: the volume cannot be bought under its own limit")
            premium, freight, exposure = float(sup.usd_per_l), float(rou.usd_per_l), _exposure(e, sup.tenths, rou.tenths)
        held = None
        if o.extra_stock_days:
            c = next(x for x in spec.stock_costs if x.level == stock_level)
            landed = Decimal(str(round(b.crude + b.crack + premium + freight + imports, USD_DECIMALS)))
            held = stock_cost(o.extra_stock_days, start.litres_per_day, landed, Decimal(str(start.fx_bob_per_usd)), c)
            local = (local + held["net_bob_per_l"]).quantize(Decimal("0.0001"))
        out.append(Option(o, premium, freight, imports, float(local), exposure, held))
    return out


def risk_plan(g: Geo, o: Option) -> RiskPlan:
    p = g.risk.plan
    s = p.supply
    return p.model_copy(update={
        "start": p.start.model_copy(update={"logistics_usd_per_l": round(o.logistics, USD_DECIMALS), "local_bob_per_l": o.local}),
        "supply": s.model_copy(update={"buffer_days": s.buffer_days + o.spec.extra_stock_days, "local_cost_bob_per_l": Decimal(str(o.local))})})


def summary(g: Geo, options: Sequence[Option]) -> list[dict[str, Any]]:
    """Prices with nothing happening, split into what each line changes."""
    b, start, vat = g.plan.baseline, g.risk.plan.start, float(g.risk.plan.tax_rule.vat_rate)
    fx, first = start.fx_bob_per_usd, options[0]
    net = lambda o: (b.crude + b.crack + o.logistics) * fx + o.local
    rows = []
    for o in options:
        held = float(o.stock["net_bob_per_l"]) if o.stock else 0.0
        rows.append({"option_id": o.spec.option_id, "title": o.spec.title, "suppliers": {x.name: x.share for x in o.exposure.suppliers},
                     "routes": {x.name: x.share for x in o.exposure.routes}, "premium_bob": (o.premium - first.premium) * fx, "freight_bob": (o.freight - first.freight) * fx,
                     "import_bob": (o.import_costs - first.import_costs) * fx, "margin_bob": o.local - held - first.local, "stock_bob": held,
                     "net_bob_per_l": net(o), "net_change_bob_per_l": net(o) - net(first), "gross_bob_per_l": net(o) / (1 - vat), "gross_change_bob_per_l": (net(o) - net(first)) / (1 - vat),
                     "stock": o.stock, "saving_status": "NONE" if o is first else "REPORTED_NOT_VERIFIED" if o.spec.kind is OptionKind.REPORTED else "ASSUMED_COST" if o.spec.limit_tenths is None else "INVENTED_OFFERS",
                     "note": o.spec.note})
    return rows


# --------------------------------------------------------------------------- ordinary paths and overlays


def option_paths(g: Geo, ov: Overlay, p: Paths, months: int, o: Option) -> Paths:
    """Today's overlay with this option's logistics cost. Diesel, exchange rate and dollar limit are untouched."""
    q, _ = overlay_paths(g, ov, p, months)
    start = g.risk.plan.start
    dates = days(start.start, g.world(months).end)
    first = [i for i, d in enumerate(dates) if d.day == 1]
    t = compose(Case(ov.overlay_id, DriverMode.DIRECT, ov.events, 0, 0), o.exposure, dates)
    at = lambda c, s=ALL: t.get(c, s)[first]
    b = g.plan.baseline
    factor = p.logistics / (b.premium + b.freight + b.import_costs)  # the path's common move in logistics costs
    freight = sum(r.share * at(Channel.FREIGHT, r.name) for r in o.exposure.routes)
    insurance = sum(r.share * at(Channel.INSURANCE, r.name) for r in o.exposure.routes)
    lg = factor * (o.premium * (1 + at(Channel.PREMIUM)) + o.freight * (1 + freight) + insurance + o.import_costs)
    return Paths(q.diesel, q.fx, q.quota, np.round(lg, USD_DECIMALS), q.regime)


def run_batch(g: Geo, spec: PurchasingSpec, months: int, option: Option, overlay_id: str, batch: int) -> dict[str, Any]:
    """One option, one overlay, one batch of paths, every rule."""
    ctx = g.risk
    ov = next(x for x in g.plan.overlays if x.overlay_id == overlay_id)
    p = sample(ctx.plan.condition(g.plan.overlay_condition), ctx.plan.start, ctx.history, ctx.book, ctx.plan.namespace, batch, ctx.plan.monte_carlo.batch)
    p = p.take(np.arange(len(p)), months + 1)
    plan = risk_plan(g, option)
    fr = exact.frame(exact.world(plan, months + 1))
    q = option_paths(g, ov, p, months + 1, option)
    out = {}
    for a in plan.arms:
        if a.arm_id in spec.rules:
            m = simulate(q, fr, a, [months])[0][months]
            out[a.arm_id] = {k: f(m) for k, f in SHOWN.items()}
    return {"digest": p.digest(), "rules": out}


# --------------------------------------------------------------------------- physical cases


def option_lines(g: Geo, case: Case, o: Option) -> Lines:
    """The case's costs for this option, with today's daily dollar limit."""
    w, start, b = g.world(g.plan.months), g.risk.plan.start, g.plan.baseline
    now = g.lines(case, w)
    t = compose(case, o.exposure, days(start.start, w.end))
    mine = Baseline(crude=b.crude, crack=b.crack, premium=o.premium, freight=o.freight, import_costs=o.import_costs, embedded=b.embedded,
                    evidence_class=b.evidence_class, source_ref=b.source_ref)
    ln = lines(t, mine, o.exposure, start.fx_bob_per_usd, np.array(w.litres, dtype=float), g.base_map, g.plan.reserves.opening_musd)
    limit = np.nan_to_num(now.quota, nan=-1)
    change = np.r_[True, limit[1:] != limit[:-1]] | np.isin(np.arange(len(limit)), ln.starts)
    return replace(ln, quota=now.quota, reserves=now.reserves, starts=tuple(int(i) for i in np.flatnonzero(change)), segment=np.cumsum(change) - 1)


def shifted(case: Case, by: int) -> Case:
    """The same events, ``by`` days later. Cargoes keep their order dates, so others are hit."""
    return replace(case, events=tuple(e.model_copy(update={"onset": e.onset + timedelta(days=by)}) for e in case.events))


def run_physical(g: Geo, option: Option, case: Case, rule: str, shift: int = 0) -> dict[str, Any]:
    """One case through the unmodified S04 and S06 engines. S08-GEO's middle case also goes through the S03 books and every identity."""
    books = (case.severity, case.duration) == g.plan.traced and shift == 0
    case = shifted(case, shift)
    plan = risk_plan(g, option)
    w = exact.world(plan, g.plan.months)
    arm = next(a for a in plan.arms if a.arm_id == rule)
    ln = option_lines(g, case, option)
    t, env, run, prog = physical.settle(w, ln, arm, option.exposure, books=books)
    first = min((on for on, _ in ln.tape.onsets), default=plan.start.start)
    got = physical.outcome(run, prog, plan.monte_carlo.material_arrears_bob, first, 1 - float(plan.tax_rule.vat_rate))
    keep = ("unserved_l", "unserved_share", "short_days", "first_short_day", "supply_restored_day", "fund_missed_payment", "largest_rise_bob_per_l",
            "highest_price_bob_per_l", "usd_blocked_days", "supplier_claims_open_usd", "litres_not_eligible", "litres_substituted", "litres_defaulted")
    return {"option_id": option.spec.option_id, "case_id": case.case_id, "rule": rule, "start_shift_days": shift, **{k: got[k] for k in keep},
            "requested_l": float(sum(d.requested_l for d in run.supply.days)),
            "failed_checks": [c["id"] for c in arm_report(t, env, run)["checks"] if not c["passed"]] if books else None}


__all__ = ["Option", "PurchasingError", "build", "option_lines", "option_paths", "risk_plan", "run_batch", "run_physical", "shifted", "stock_cost", "summary", "today"]
