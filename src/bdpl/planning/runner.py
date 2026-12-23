"""Plan -> immutable run record: ``report.json``, ``PLANNING.md``, ``rules.csv``, ``planning.csv`` and ``SHA256SUMS``."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from bdpl import __version__
from bdpl.baseline.custody import canonical_json, sha256_bytes, sha256_file, write_immutable
from bdpl.frontier import experiment as s11
from bdpl.frontier import runner as s11_runner
from bdpl.planning import experiment as e
from bdpl.planning.contracts import PlanningPlan
from bdpl.planning.kernel import Around
from bdpl.planning.reports import markdown, planning_rows, rule_rows
from bdpl.risk.runner import _csv, _rounded
from bdpl.scenarios.contracts import Namespace

DEFAULT_PLAN = Path("experiments/planning/planning.json")
REPORT_SCHEMA = 1


class PlanningError(ValueError):
    pass


def load_plan(path: Path) -> PlanningPlan:
    try:
        return PlanningPlan.model_validate_json(path.read_bytes())
    except (OSError, ValueError) as exc:
        raise PlanningError(f"{path}: {exc}") from exc


def bench(plan: PlanningPlan) -> tuple[e.Bench, dict[str, str]]:
    if plan.namespace is Namespace.CHALLENGE:
        raise PlanningError("this study has no challenge set of paths; unseen crises come through the form")
    try:
        base = s11_runner.load_plan(Path(plan.base_plan))
        on = lambda ns: s11_runner.lab(base.model_copy(update={"namespace": ns, "seeds": plan.seeds, "setting": plan.setting, "batch": plan.paths}))
        (judged, digests), (tuning, _) = on(plan.namespace), on(Namespace.TUNING)
        for c in plan.cases:
            judged.condition(c.condition)
            judged.overlay(c.overlay)
    except (s11_runner.FrontierRunError, KeyError, StopIteration) as exc:
        raise PlanningError(f"{type(exc).__name__}: {exc}") from exc
    return e.Bench(plan, judged, tuning), digests


def code_digests() -> dict[str, str]:
    here = Path(__file__).parent
    return s11_runner.code_digests() | {f"planning/{p.name}": sha256_file(p) for p in sorted(here.glob("*.py")) if p.name != "__main__.py"}


def identity(plan: PlanningPlan, digests: dict[str, str]) -> tuple[str, dict[str, str], dict[str, str]]:
    code = code_digests()
    inputs = digests | {f"plan:{plan.base_plan}": sha256_file(Path(plan.base_plan))}
    payload = {"code": code, "plan": plan.model_dump(mode="json"), "inputs": inputs, "bdpl": __version__, "report_schema": REPORT_SCHEMA}
    return sha256_bytes(canonical_json(payload))[:16], inputs, code


def equals_s11(b: e.Bench, rows: int = 200) -> dict[str, Any]:
    """With nothing around the fund, this simulator and the accepted S11 one give the same numbers."""
    e._start(b)
    p, drain, _ = e._paths("BASE", "LINKED", False)
    p, drain = p.take(np.arange(rows), None), drain[:rows]
    gaps = {}
    for r in b.plan.policies:
        a, _, _ = e.run(b, p, drain, Around.usual(p.diesel.shape), r.policy_id, b.plan.suggested_bob)
        o, _ = s11.run(b.lab, p, drain, r, b.plan.suggested_bob, None)
        gaps[r.policy_id] = max(float(np.abs(a[k] - o[k]).max()) for k in ("unserved_l", "largest_rise", "end_position", "max_arrears", "usd_bought", "paid_bob"))
    return gaps


def run_plan(path: Path, workers: int | None = None) -> dict[str, Any]:
    plan = load_plan(path)
    b, digests = bench(plan)
    run_id, inputs, code = identity(plan, digests)
    rep: dict[str, Any] = {"run_id": run_id, "plan_id": plan.plan_id, "title": plan.title, "bdpl_version": __version__, "inputs": inputs, "code": code,
                           "plan": plan.model_dump(mode="json"), "initial_price": b.lab.frame.initial_price}
    gaps = equals_s11(b)
    rep |= e.run_all(b, workers)
    want = len(plan.cases) * len(plan.policies) * len(plan.contributions_bob)
    checks = [{"id": "EQUALS_S11", "passed": max(gaps.values()) == 0, "detail": gaps}, {"id": "NOTHING_DROPPED", "passed": len(rep["rows"]) == want, "detail": f"{len(rep['rows'])} of {want}"},
              {"id": "NO_BORDER_NO_LEAK", "passed": all(r["leaked_ml"] == 0 for r in rep["rows"] if next(c for c in plan.cases if c.case_id == r["case"]).border is None), "detail": ""}]
    return _rounded(rep | {"checks": checks, "status": "PASS" if all(c["passed"] for c in checks) else "FAIL"})


def write_run(rep: dict[str, Any], out_root: Path) -> Path:
    run_dir = out_root / rep["run_id"]
    if run_dir.exists():
        raise PlanningError(f"run {rep['run_id']} already recorded at {run_dir}")
    stored = rep | {"generated_at": datetime.now(UTC).isoformat(timespec="seconds")}
    files = {"report.json": (json.dumps(stored, sort_keys=True, ensure_ascii=False) + "\n").encode(), "PLANNING.md": markdown(rep).encode(),
             "rules.csv": _csv(rule_rows(rep)), "planning.csv": _csv(planning_rows(rep))}
    sums = "".join(f"{sha256_bytes(x)}  {n}\n" for n, x in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir


__all__ = ["DEFAULT_PLAN", "PlanningError", "bench", "code_digests", "equals_s11", "identity", "load_plan", "run_plan", "write_run"]
