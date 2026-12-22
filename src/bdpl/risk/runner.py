"""S08 plan → immutable run record.

Outputs in a digest-named directory that is never overwritten: ``report.json``, ``RISK.md``
(readable), ``conditions.csv`` (one row per condition, horizon and arm), ``drilldown.csv`` (every
replayed path by month), ``seed_manifest.json`` and ``SHA256SUMS``.
"""

from __future__ import annotations

import csv
import io
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from bdpl import __version__
from bdpl.baseline.custody import canonical_json, sha256_bytes, sha256_file, write_immutable
from bdpl.data.catalogue import CatalogueError, load
from bdpl.data.normalize import LITRES_PER_US_GALLON
from bdpl.policies.stabilize.runner import code_digests as s06_code
from bdpl.risk import experiment
from bdpl.risk.custody import rehearsal
from bdpl.risk.kernel import KernelError, supported
from bdpl.risk.reports import checks, condition_rows, risk_markdown
from bdpl.scenarios import fixtures
from bdpl.scenarios.contracts import Namespace, RiskPlan
from bdpl.scenarios.sampler import DieselHistory, ScenarioError, stress_paths
from bdpl.scenarios.seeds import HoldoutError, HoldoutRelease, SeedBook

DEFAULT_PLAN = Path("experiments/s08/risk.json")
REPORT_SCHEMA = 1


class RiskRunError(ValueError):
    pass


def load_plan(path: Path) -> RiskPlan:
    try:
        return RiskPlan.model_validate_json(path.read_bytes())
    except FileNotFoundError as exc:
        raise RiskRunError(f"input missing: {path}") from exc
    except ValueError as exc:
        raise RiskRunError(f"{path}: {exc}") from exc


def diesel_history(plan: RiskPlan) -> tuple[DieselHistory, dict[str, str]]:
    """The tracked monthly proxy. A gap is an error, never filled."""
    try:
        got = load(Path(plan.catalogue))
    except CatalogueError as exc:
        raise RiskRunError(str(exc)) from exc
    rows = sorted((o for o in got.observations if o.series_id == plan.series_id), key=lambda o: o.period)
    if not rows or any(o.value is None for o in rows):
        raise RiskRunError(f"series {plan.series_id} is absent or has missing months")
    months = [o.period for o in rows]
    if any((b.year - a.year) * 12 + b.month - a.month != 1 for a, b in zip(months, months[1:])):
        raise RiskRunError(f"series {plan.series_id} has a gap or a repeated month")
    if got.series[plan.series_id].unit != "USD/gal":
        raise RiskRunError(f"series {plan.series_id}: expected USD/gal")
    digests = {f"snapshot:{plan.series_id}": r["sha256"] for r in got.snapshot_records if r["series_id"] == plan.series_id}
    return DieselHistory.fit(months, [float(o.value) / float(LITRES_PER_US_GALLON) for o in rows]), digests


def code_digests() -> dict[str, str]:
    """This package, the samplers and every accepted module it computes with."""
    src = Path(__file__).parents[1]
    code = s06_code() | {"data/normalize.py": sha256_file(src / "data/normalize.py")}
    for sub in ("scenarios", "risk"):
        code |= {f"{sub}/{p.name}": sha256_file(p) for p in sorted((src / sub).glob("*.py"))}
    return code


def candidate_digest(plan: RiskPlan, code: dict[str, str]) -> str:
    """What a reviewer freezes: the arms, the world they run in and the code. Seeds are not part of it."""
    body = plan.model_dump(mode="json", exclude={"seeds", "namespace", "title", "plan_id"})
    return sha256_bytes(canonical_json({"plan": body, "code": code}))


def context(plan: RiskPlan, *, secret: str | None = None, release: HoldoutRelease | None = None
            ) -> tuple[experiment.Context, dict[str, str]]:
    """Validate everything that can be validated before anything runs."""
    try:
        for a in plan.arms:
            supported(a)
        history, digests = diesel_history(plan)
        for t in plan.stress:
            stress_paths(t, plan.start, history)
        book = SeedBook(plan.seeds)
        if plan.namespace is Namespace.CHALLENGE:
            if secret is None or release is None:
                raise HoldoutError("a CHALLENGE plan needs the reviewer's secret and release")
            book.open_challenge(secret, release, candidate_digest(plan, code_digests()))
        elif plan.namespace is Namespace.FIXTURE:
            raise HoldoutError("the FIXTURE namespace is for sampler tests only")
    except (KernelError, ScenarioError, HoldoutError) as exc:
        raise RiskRunError(str(exc)) from exc
    return experiment.Context(plan, history, book), digests


def identity(plan_path: Path) -> tuple[str, dict[str, str], dict[str, str]]:
    """(run ID, input digests, code digests), without running anything."""
    plan = load_plan(plan_path)
    code = code_digests()
    inputs = diesel_history(plan)[1] | {f"catalogue:{plan.catalogue}": sha256_file(Path(plan.catalogue))}
    payload = {"code": code, "plan": plan.model_dump(mode="json"), "inputs": inputs, "bdpl": __version__, "report_schema": REPORT_SCHEMA}
    return sha256_bytes(canonical_json(payload))[:16], inputs, code


def run_plan(plan_path: Path, *, secret: str | None = None, release: HoldoutRelease | None = None) -> dict[str, Any]:
    plan = load_plan(plan_path)
    ctx, _ = context(plan, secret=secret, release=release)
    run_id, inputs, code = identity(plan_path)
    h = ctx.history
    rep: dict[str, Any] = {
        "run_id": run_id, "plan_id": plan.plan_id, "title": plan.title, "bdpl_version": __version__,
        "inputs": inputs, "code": code, "candidate_digest": candidate_digest(plan, code), "namespace": plan.namespace.value,
        "plan": plan.model_dump(mode="json", exclude={"calendar"}),
        "history": {"series_id": plan.series_id, "first": h.months[0].isoformat(), "last": h.months[-1].isoformat(), "months": len(h.months),
                    "min_usd_per_l": min(h.values), "max_usd_per_l": max(h.values), "monthly_log_return_mean": h.mean,
                    "monthly_log_return_sd": h.sd, "ar1_level_usd_per_l": float(np.exp(h.ar_mean)), "ar1_slope": h.ar_slope},
        "seeds": ctx.book.manifest(), "order": experiment.order_check(ctx), "fixtures": fixtures.run(plan, h, ctx.book),
        "holdout": rehearsal(plan.seeds),
    }
    rep |= experiment.run_all(ctx)
    rep["checks"] = checks(rep)
    rep["status"] = "PASS" if all(c["passed"] for c in rep["checks"]) else "FAIL"
    return _rounded(rep)


def _rounded(v: Any) -> Any:
    """Floats to twelve significant digits, so records do not depend on the last bits of a platform's maths library."""
    if isinstance(v, float):
        return float(f"{v:.12g}")
    if isinstance(v, dict):
        return {k: _rounded(x) for k, x in v.items()}
    return [_rounded(x) for x in v] if isinstance(v, (list, tuple)) else v


# --------------------------------------------------------------------------- record


def _csv(rows: list[dict[str, Any]]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().encode()


def drilldown_rows(rep: dict[str, Any]) -> list[dict[str, Any]]:
    """Stress tapes and the replayed paths of the base condition; any other path: ``bdpl risk path``."""
    full, base = {r["name"] for r in rep["stress_full"]}, rep["plan"]["base_condition"]
    return [{"source": r["source"], "name": r["name"], "arm_id": r["arm_id"], **m} for r in [*(x for x in rep["exact"] if x["source"] != "STRESS"), *rep["stress_full"]]
            if r["name"] in full or r["name"].startswith(f"{base}_") for m in r["monthly"]]


def stored(rep: dict[str, Any]) -> dict[str, Any]:
    """The report as written: monthly rows live in the CSV only."""
    trim = lambda rows: [{k: v for k, v in r.items() if k != "monthly"} for r in rows]
    return rep | {"exact": trim(rep["exact"]), "stress_full": trim(rep["stress_full"])}


def write_run(rep: dict[str, Any], out_root: Path) -> Path:
    run_dir = out_root / rep["run_id"]
    if run_dir.exists():
        raise RiskRunError(f"risk run {rep['run_id']} already recorded at {run_dir}")
    dump = lambda x: (json.dumps(x, sort_keys=True, indent=1) + "\n").encode()
    manifest = rep["seeds"] | {"run_id": rep["run_id"], "namespace": rep["namespace"], "scenario_digests": {
        c["condition_id"]: c["scenario_digests"] for c in rep["conditions"]}}
    files = {"report.json": dump(stored(rep) | {"generated_at": datetime.now(UTC).isoformat(timespec="seconds")}),
             "RISK.md": risk_markdown(rep).encode(), "conditions.csv": _csv(condition_rows(rep)),
             "drilldown.csv": _csv(drilldown_rows(rep)), "seed_manifest.json": dump(manifest)}
    sums = "".join(f"{sha256_bytes(b)}  {n}\n" for n, b in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir


__all__ = ["DEFAULT_PLAN", "RiskRunError", "candidate_digest", "code_digests", "context", "diesel_history", "identity", "load_plan", "run_plan",
           "stored", "write_run"]
