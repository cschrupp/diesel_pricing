"""One bounded scenario on the simulator of the fund in dollars, asked for from the page or from a file.

The paths, seeds and settings are those of the dollar fund study, with the owner's design (all dollars, from the central bank); the visitor chooses rules, the size of the fund, the largest
charge and up to three events. A recorded crisis asked for with the recorded settings gives the recorded numbers. Nothing the
visitor sends is a formula, a path or code: every field is a number or a choice with fixed limits.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, replace
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, ValidationError, create_model, model_validator

from bdpl import __version__
from bdpl.baseline.custody import canonical_json, sha256_bytes, sha256_file
from bdpl.dollar import experiment as d
from bdpl.dollar.runner import DEFAULT_PLAN, bench, identity, load_plan
from bdpl.frontier.contracts import Policy
from bdpl.planning import experiment as e
from bdpl.planning import unseen
from bdpl.planning.kernel import Around
from bdpl.ui import texts as t

SCHEMA = 2  # 1 ran a fund in bolivianos
HOLDING = "USD_BCB"
OWN_CAP = "OWN_CAP_SAFE"
CHUNK = 1000  # paths at a time, so that memory stays small
MAX_EVENTS, MAX_RULES = 3, 4

RULES = tuple(k for k in t.RULES if k != "CORRIDOR_SAFE")  # the dollar simulator has no corridor

_CLOSED = ConfigDict(extra="forbid", frozen=True, strict=True, allow_inf_nan=False)
_LIMITS = {key: (low, high) for key, low, high in unseen.NUMBERS.values()}
_CHANGES = tuple(k for k in _LIMITS if k not in ("start", "lasts"))


class _EventBase(BaseModel):
    model_config = _CLOSED

    @model_validator(mode="after")
    def _something(self):
        if not any(getattr(self, k) for k in _CHANGES):
            raise ValueError("el evento no cambia nada: escribe al menos un cambio")
        return self


Share = Literal[0, 0.5, 1]
Event = create_model(
    "Event", __base__=_EventBase,
    start=(Annotated[int, Field(ge=_LIMITS["start"][0], le=_LIMITS["start"][1])], ...), lasts=(Annotated[int, Field(ge=_LIMITS["lasts"][0], le=_LIMITS["lasts"][1])], ...),
    stays=(Share, 0), fx_stays=(Share, 0),
    **{k: (Annotated[float, Field(ge=_LIMITS[k][0], le=_LIMITS[k][1])], 0.0) for k in _CHANGES},
)


class Scenario(BaseModel):
    model_config = _CLOSED

    schema_version: Literal[2] = 2
    fund_bn: Annotated[float, Field(ge=0.5, le=6)] = 3.0
    rules: Annotated[list[Literal[(*RULES, OWN_CAP)]], Field(min_length=1, max_length=MAX_RULES)] = list(t.PROPOSALS)
    own_cap: Annotated[float, Field(ge=0.1, le=5)] | None = None
    levy_max: Annotated[float, Field(ge=0, le=1)] = 0.25
    events: Annotated[list[Event], Field(max_length=MAX_EVENTS)] = []

    @model_validator(mode="after")
    def _whole(self) -> Scenario:
        if len(set(self.rules)) != len(self.rules):
            raise ValueError("una regla está repetida")
        if (OWN_CAP in self.rules) != (self.own_cap is not None):
            raise ValueError("el tope propio necesita su monto, y el monto necesita que la regla esté elegida")
        return self


class ScenarioError(ValueError):
    """What is wrong, field by field, in Spanish."""

    def __init__(self, problems: list[dict[str, str]]):
        super().__init__("; ".join(f"{p['field']}: {p['message']}" for p in problems))
        self.problems = problems


def _number(x: Any) -> str:
    return f"{x:g}".replace(".", ",")


def _spanish(err: dict[str, Any]) -> str:
    kind, ctx = err["type"], err.get("ctx", {})
    if kind == "greater_than_equal":
        return f"debe ser {_number(ctx['ge'])} o más"
    if kind == "less_than_equal":
        return f"debe ser {_number(ctx['le'])} o menos"
    if kind == "value_error":
        return str(ctx["error"])
    return {"missing": "falta este dato", "extra_forbidden": "este campo no existe", "finite_number": "debe ser un número finito", "float_type": "debe ser un número", "int_type": "debe ser un número entero",
            "literal_error": "no es una de las opciones", "too_long": f"son demasiados (máximo {ctx.get('max_length')})", "too_short": "elige al menos uno"}.get(kind, "no es válido")


def _no_constant(name: str) -> None:
    raise ValueError(name)


def read(data: bytes | str) -> Scenario:
    """Strict JSON -> scenario. NaN, infinities, unknown fields and anything out of range are refused; nothing is corrected silently."""
    try:
        raw = json.loads(data, parse_constant=_no_constant)
    except (ValueError, RecursionError) as exc:
        raise ScenarioError([{"field": "", "message": "el archivo no es JSON válido"}]) from exc
    try:
        return Scenario.model_validate(raw)
    except ValidationError as exc:
        raise ScenarioError([{"field": ".".join(map(str, x["loc"])), "message": _spanish(x)} for x in exc.errors(include_url=False)]) from exc


@dataclass(frozen=True)
class Desk:
    """The locked study, loaded once."""

    bench: d.Bench
    locked_run_id: str

    @classmethod
    def open(cls, plan_path: Path = DEFAULT_PLAN) -> Desk:
        plan = load_plan(plan_path)
        b, digests = bench(plan)
        return cls(b, identity(plan, digests)[0])

    def run_id(self, s: Scenario) -> str:
        payload = {"scenario": s.model_dump(mode="json"), "locked_run_id": self.locked_run_id, "code": sha256_file(Path(__file__)), "bdpl": __version__, "schema": SCHEMA}
        return sha256_bytes(canonical_json(payload))[:16]


def _policy(b: d.Bench, rule: str, s: Scenario) -> Policy:
    p = b.old.plan.policy("CAP_100_SAFE" if rule == OWN_CAP else rule)
    c = p.controller
    if rule == OWN_CAP:
        step = Decimal(str(s.own_cap))
        c = c.model_copy(update={"cap": c.cap.model_copy(update={"up_abs": step, "down_abs": step})})
    if c.reserve is not None:
        most = Decimal(str(s.levy_max))
        c = c.model_copy(update={"reserve": c.reserve.model_copy(update={"levy_max": most, "levy_min": min(c.reserve.levy_min, most)})})
    return Policy.model_validate(p.model_dump() | {"policy_id": rule, "controller": c.model_dump()})


def _one(b: d.Bench, rule: str, amount: float, world: tuple[Any, np.ndarray, Around]) -> dict[str, Any]:
    q, outflow, around = world
    month, h = np.array(b.old.lab.frame.month), b.plan.holding(HOLDING)
    per_path, per_month, unserved, asked = [], [], [], []
    for i in range(0, len(q), CHUNK):
        rows = np.arange(i, min(i + CHUNK, len(q)))
        here = Around(around.need[rows], around.neighbour_usd[rows], around.lost[rows], around.delay_days[rows], around.border)
        a, m, tr = d.run(b, q.take(rows, None), outflow[rows], here, rule, h, amount, trace=True)
        first = np.flatnonzero(np.diff(month[: tr["ask"].shape[1]], prepend=-1))
        asked.append(np.add.reduceat(tr["ask"], first, axis=1).sum(axis=0))
        unserved.append(np.add.reduceat(tr["ask"] - tr["sold"], first, axis=1).sum(axis=0))
        per_path.append(a)
        per_month.append(m)
    a, m = ({k: np.concatenate([x[k] for x in xs]) for k in xs[0]} for xs in (per_path, per_month))
    full = d.summarize(b, a, m, amount)
    out = {k: full[k] for k in ("broken", "unserved_share", "big_rises", "largest_rise_p50", "average_price", "end_position_usd_p50", "end_fund_usd_p50", "filled_time")}
    q3 = lambda x: {f"p{p}": np.quantile(x, p / 100, axis=0).tolist() for p in (10, 50, 90)}
    ahead = d.ahead(b, m, q.fx, d.fit(b, rule, h, amount), amount)
    return {"rule": rule, **out, "pays": out["broken"]["high"] < b.old.plan.limits.broken_share_max, "peak_price": full["peak_price_p50"],
            "first_missed_month": full["first_break_month_p50"], "missed_days": full["broken_days_p50"], "owed_most": full["owed_most_p50"], "owing_at_the_end": full["owing_at_the_end"],
            "months": {"price": q3(m["price"]), "cost": q3(m["cost"]), "fund_musd": q3(m["fund_usd"] / 1e6), "waiting_mbob": q3(m["waiting"] / 1e6), "imports_unserved": (sum(unserved) / sum(asked)).tolist()},
            "planning": [{"months_ahead": int(k), **{q: x[q] for q in ("p10", "p90", "over_10")}} for k, x in ahead.items()]}


def _rounded(x: Any) -> Any:
    if isinstance(x, dict):
        return {k: _rounded(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_rounded(v) for v in x]
    if isinstance(x, float):
        if not math.isfinite(x):
            raise ScenarioError([{"field": "", "message": "el escenario es tan extremo que el simulador no da un resultado válido"}])
        return float(f"{x:.9g}")
    return x


def run(desk: Desk, s: Scenario) -> dict[str, Any]:
    """Every rule of the scenario on the same paths."""
    policies = {r: _policy(desk.bench, r, s) for r in s.rules}
    old = replace(desk.bench.old, plan=desk.bench.old.plan.model_copy(update={"policies": tuple(policies.values())}))
    b = replace(desk.bench, old=old)
    last = e._bench
    if last is None or last.lab is not old.lab or last.tuning is not old.tuning:
        e._paths.cache_clear()  # the simulator remembers paths by case only, so another study in this process would lend us its own
    e._start(old)
    p, _, _ = e._paths(old.plan.cases[0].condition, "ORDINARY", False)
    world = unseen.apply(old, [x.model_dump() for x in s.events], p)
    return {"schema": SCHEMA, "run_id": desk.run_id(s), "status": "EXPLORATORY", "locked_run_id": desk.locked_run_id, "bdpl_version": __version__, "paths": len(p), "seed": b.plan.seeds.root, "held": HOLDING,
            "scenario": s.model_dump(mode="json"), "rows": _rounded([_one(b, r, s.fund_bn * 1e9, world) for r in s.rules])}


__all__ = ["Desk", "OWN_CAP", "Scenario", "ScenarioError", "read", "run"]
