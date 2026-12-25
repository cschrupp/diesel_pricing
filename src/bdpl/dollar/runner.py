"""Plan -> immutable run record: ``report.json``, ``DOLLAR_FUND.md``, ``rows.csv`` and ``SHA256SUMS``."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from bdpl import __version__
from bdpl.baseline.custody import canonical_json, sha256_bytes, sha256_file, write_immutable
from bdpl.dollar import experiment as e
from bdpl.dollar.contracts import DollarPlan
from bdpl.dollar.reports import csv_rows, markdown
from bdpl.planning import runner as planning
from bdpl.planning.unseen import FormError
from bdpl.risk.runner import _csv, _rounded
from bdpl.scenarios.contracts import Namespace

DEFAULT_PLAN = Path("experiments/dollar/dollar.json")
REPORT_SCHEMA = 1


class DollarError(ValueError):
    pass


def load_plan(path: Path) -> DollarPlan:
    try:
        return DollarPlan.model_validate_json(path.read_bytes())
    except (OSError, ValueError) as exc:
        raise DollarError(f"{path}: {exc}") from exc


def bench(plan: DollarPlan) -> tuple[e.Bench, dict[str, str]]:
    if plan.namespace is Namespace.CHALLENGE:
        raise DollarError("this study has no challenge set of paths")
    try:
        old = planning.load_plan(Path(plan.planning_plan))
        old = old.model_copy(update={"seeds": plan.seeds, "namespace": plan.namespace, "paths": plan.paths})
        inner, digests = planning.bench(old)
        for p in {j[0] for j in plan.jobs()} | set(plan.reverse_policies):
            old.policy(p)
        crises = e.load_crises(plan.crises_file)
    except (planning.PlanningError, FormError, StopIteration) as exc:
        raise DollarError(f"{type(exc).__name__}: {exc}") from exc
    known = {c.case_id for c in old.cases} | set(crises) | {c.case_id for c in plan.long_shortages}
    if set(plan.surrounding_cases) - known:
        raise DollarError(f"unknown cases {sorted(set(plan.surrounding_cases) - known)}")
    return e.Bench(plan, inner, crises), digests


def code_digests() -> dict[str, str]:
    return planning.code_digests() | {f"dollar/{p.name}": sha256_file(p) for p in sorted(Path(__file__).parent.glob("*.py")) if p.name != "__main__.py"}


def identity(plan: DollarPlan, digests: dict[str, str]) -> tuple[str, dict[str, str], dict[str, str]]:
    code = code_digests()
    old = planning.load_plan(Path(plan.planning_plan))
    inputs = digests | {f"plan:{p}": sha256_file(Path(p)) for p in (plan.planning_plan, old.base_plan)} | {f"crises:{plan.crises_file}": sha256_file(Path(plan.crises_file))}
    payload = {"code": code, "plan": plan.model_dump(mode="json"), "inputs": inputs, "bdpl": __version__, "report_schema": REPORT_SCHEMA}
    return sha256_bytes(canonical_json(payload))[:16], inputs, code


def run_plan(path: Path, workers: int | None = None) -> dict[str, Any]:
    plan = load_plan(path)
    b, digests = bench(plan)
    run_id, inputs, code = identity(plan, digests)
    rep: dict[str, Any] = {"run_id": run_id, "plan_id": plan.plan_id, "title": plan.title, "bdpl_version": __version__, "inputs": inputs, "code": code,
                           "plan": plan.model_dump(mode="json"), "case_titles": {c.case_id: c.title for c in (*b.old.plan.cases, *plan.long_shortages)} | {k: k for k in b.crises},
                           "policy_titles": {p: b.old.plan.policy(p).title for p in dict.fromkeys(j[0] for j in plan.jobs())}, "start_fx": b.old.lab.geo.risk.plan.start.fx_bob_per_usd}
    gaps = e.equals_locked(b)
    rep |= e.run_all(b, workers)
    want = len(b.cases) * len(plan.jobs())
    checks = [{"id": "EQUALS_LOCKED_SIMULATOR", "passed": max(gaps.values()) == 0, "detail": gaps}, {"id": "NOTHING_DROPPED", "passed": len(rep["rows"]) == want, "detail": f"{len(rep['rows'])} of {want}"},
              {"id": "ONE_BREAKING_POINT", "passed": all(r["all_larger_break"] for r in rep["reverse"]), "detail": "a larger rise of diesel never saves a fund that a smaller one breaks"}]
    return _rounded(rep | {"checks": checks, "status": "PASS" if all(c["passed"] for c in checks) else "FAIL"})


def write_run(rep: dict[str, Any], out_root: Path) -> Path:
    run_dir = out_root / rep["run_id"]
    if run_dir.exists():
        raise DollarError(f"run {rep['run_id']} already recorded at {run_dir}")
    stored = rep | {"generated_at": datetime.now(UTC).isoformat(timespec="seconds")}
    files = {"report.json": (json.dumps(stored, sort_keys=True, ensure_ascii=False) + "\n").encode(), "DOLLAR_FUND.md": markdown(rep).encode(), "rows.csv": _csv(csv_rows(rep))}
    sums = "".join(f"{sha256_bytes(x)}  {n}\n" for n, x in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir


__all__ = ["DEFAULT_PLAN", "DollarError", "bench", "code_digests", "identity", "load_plan", "run_plan", "write_run"]
