"""One bounded scenario on the locked simulator, asked for from the page or from a file.

The paths, seeds, rules and settings are those of the planning study; the visitor chooses rules, the size of the fund, the largest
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
from bdpl.frontier.contracts import Policy
from bdpl.planning import experiment as e
from bdpl.planning import unseen
from bdpl.planning.kernel import Around
from bdpl.planning.runner import DEFAULT_PLAN, bench, identity, load_plan
from bdpl.ui import texts as t

SCHEMA = 1
OWN_CAP = "OWN_CAP_SAFE"
CHUNK = 1000  # paths at a time, so that memory stays small
MAX_EVENTS, MAX_RULES = 3, 4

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

    schema_version: Literal[1] = 1
    fund_bn: Annotated[float, Field(ge=0.5, le=6)] = 3.0
    rules: Annotated[list[Literal[(*t.RULES, OWN_CAP)]], Field(min_length=1, max_length=MAX_RULES)] = list(t.PROPOSALS)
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

    bench: e.Bench
    locked_run_id: str

    @classmethod
    def open(cls, plan_path: Path = DEFAULT_PLAN) -> Desk:
        plan = load_plan(plan_path)
        b, digests = bench(plan)
        return cls(b, identity(plan, digests)[0])

    def run_id(self, s: Scenario) -> str:
        payload = {"scenario": s.model_dump(mode="json"), "locked_run_id": self.locked_run_id, "code": sha256_file(Path(__file__)), "bdpl": __version__, "schema": SCHEMA}
        return sha256_bytes(canonical_json(payload))[:16]


def _policy(b: e.Bench, rule: str, s: Scenario) -> Policy:
    p = b.plan.policy("CAP_100_SAFE" if rule == OWN_CAP else rule)
    c = p.controller
    if rule == OWN_CAP:
        step = Decimal(str(s.own_cap))
        c = c.model_copy(update={"cap": c.cap.model_copy(update={"up_abs": step, "down_abs": step})})
    if c.reserve is not None:
        most = Decimal(str(s.levy_max))
        c = c.model_copy(update={"reserve": c.reserve.model_copy(update={"levy_max": most, "levy_min": min(c.reserve.levy_min, most)})})
    return Policy.model_validate(p.model_dump() | {"policy_id": rule, "controller": c.model_dump()})


def _one(b: e.Bench, rule: str, amount: float, world: tuple[Any, np.ndarray, Around]) -> dict[str, Any]:
    q, outflow, around = world
    month = np.array(b.lab.frame.month)
    per_path, per_month, unserved, asked = [], [], [], []
    for i in range(0, len(q), CHUNK):
        rows = np.arange(i, min(i + CHUNK, len(q)))
        here = Around(around.need[rows], around.neighbour_usd[rows], around.lost[rows], around.delay_days[rows], around.border)
        a, m, tr = e.run(b, q.take(rows, None), outflow[rows], here, rule, amount, trace=True)
        first = np.flatnonzero(np.diff(month[: tr["ask"].shape[1]], prepend=-1))
        asked.append(np.add.reduceat(tr["ask"], first, axis=1).sum(axis=0))
        unserved.append(np.add.reduceat(tr["ask"] - tr["sold"], first, axis=1).sum(axis=0))
        per_path.append(a)
        per_month.append(m)
    a, m = ({k: np.concatenate([x[k] for x in xs]) for k in xs[0]} for xs in (per_path, per_month))
    out = e.summarize(b, a, amount)
    hit = a["first_break"] >= 0
    mid = lambda x: float(np.median(x)) if len(x) else None
    q3 = lambda x: {f"p{p}": np.quantile(x, p / 100, axis=0).tolist() for p in (10, 50, 90)}
    coef = e.fit(b, rule, amount)
    return {"rule": rule, **out, "pays": out["broken"]["high"] < b.plan.limits.broken_share_max, "peak_price": float(np.median(a["peak_price"])),
            "first_missed_month": mid(month[a["first_break"][hit].astype(int)]), "missed_days": mid(a["broken_days"][hit]), "owed_most": mid(a["max_arrears"][hit]),
            "owing_at_the_end": float((a["end_arrears"] > b.lab.frame.material_bob).mean()),
            "months": {"price": q3(m["price"]), "cost": q3(m["cost"]), "fund_bn": q3(m["position"] / 1e9), "imports_unserved": (sum(unserved) / sum(asked)).tolist()},
            "planning": [{"months_ahead": x["months_ahead"], **{k: x["informed"][k] for k in ("p10", "p90", "over_10")}} for x in e.planning(b, m, q.fx, coef, amount) if x["what"] == "average"]}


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
    b = replace(desk.bench, plan=desk.bench.plan.model_copy(update={"policies": tuple(policies.values())}))
    last = e._bench
    if last is None or last.lab is not b.lab or last.tuning is not b.tuning:
        e._paths.cache_clear()  # the simulator remembers paths by case only, so another study in this process would lend us its own
    e._start(b)
    p, _, _ = e._paths(b.plan.cases[0].condition, "ORDINARY", False)
    world = unseen.apply(b, [x.model_dump() for x in s.events], p)
    return {"schema": SCHEMA, "run_id": desk.run_id(s), "status": "EXPLORATORY", "locked_run_id": desk.locked_run_id, "bdpl_version": __version__, "paths": len(p), "seed": b.plan.seeds.root,
            "scenario": s.model_dump(mode="json"), "rows": _rounded([_one(b, r, s.fund_bn * 1e9, world) for r in s.rules])}


__all__ = ["Desk", "OWN_CAP", "Scenario", "ScenarioError", "read", "run"]
