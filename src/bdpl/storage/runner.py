"""Storage plan → immutable run record: ``report.json``, ``STORAGE.md``, ``rules.csv`` and ``SHA256SUMS``."""

from __future__ import annotations

import csv
import io
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from bdpl import __version__
from bdpl.baseline.custody import canonical_json, sha256_bytes, sha256_file, write_immutable
from bdpl.geo.runner import GeoRunError, code_digests as geo_code, geo, load_plan as load_geo
from bdpl.risk.runner import _rounded
from bdpl.storage.contracts import StoragePlan
from bdpl.storage.experiment import GRID_DAYS, Study, run_all
from bdpl.storage.reports import checks, markdown

DEFAULT_PLAN = Path("experiments/storage/storage.json")
REPORT_SCHEMA = 1


class StorageError(ValueError):
    pass


def load_plan(path: Path) -> StoragePlan:
    try:
        return StoragePlan.model_validate_json(path.read_bytes())
    except (OSError, ValueError) as exc:
        raise StorageError(f"{path}: {exc}") from exc


def study(plan: StoragePlan) -> tuple[Study, dict[str, str]]:
    """Every reference checked before anything runs."""
    try:
        g, inputs = geo(load_geo(Path(plan.geo_plan)))
    except GeoRunError as exc:
        raise StorageError(str(exc)) from exc
    r = g.risk.plan
    known = {"pricing rule": ({a.arm_id for a in r.arms}, {plan.pricing_rule, *(v.pricing_rule for v in plan.variants if v.pricing_rule)}),
             "condition": ({c.condition_id for c in r.conditions}, {plan.condition, *(v.condition for v in plan.variants if v.condition)}),
             "overlay": ({o.overlay_id for o in g.plan.overlays}, {s.overlay_id for s in plan.scenarios}),
             "reserve map": ({m.map_id for m in g.plan.reserves.maps}, {v.reserve_map for v in plan.variants if v.reserve_map})}
    for what, (have, want) in known.items():
        if not want <= have:
            raise StorageError(f"unknown {what}: {sorted(want - have)}")
    if plan.paths % r.monte_carlo.batch or plan.months >= r.start.months:
        raise StorageError(f"paths must be a multiple of {r.monte_carlo.batch}, and the horizon shorter than the S08 plan")
    if any(k % GRID_DAYS for k in (*plan.sizes, plan.terms.floor_days)):
        raise StorageError(f"sizes and floor must be multiples of {GRID_DAYS} days")
    return Study(plan, g), inputs


def code_digests() -> dict[str, str]:
    here = Path(__file__).parent
    return geo_code() | {f"storage/{p.name}": sha256_file(p) for p in sorted(here.glob("*.py"))}


def identity(path: Path) -> tuple[str, dict[str, str], dict[str, str]]:
    plan = load_plan(path)
    st, inputs = study(plan)
    inputs = inputs | {f"plan:{p}": sha256_file(Path(p)) for p in (plan.geo_plan, st.geo.plan.base_plan)}
    code = code_digests()
    body = {"code": code, "plan": plan.model_dump(mode="json"), "inputs": inputs, "bdpl": __version__, "report_schema": REPORT_SCHEMA}
    return sha256_bytes(canonical_json(body))[:16], inputs, code


def run_plan(path: Path) -> dict[str, Any]:
    plan = load_plan(path)
    st, _ = study(plan)
    run_id, inputs, code = identity(path)
    rep: dict[str, Any] = {"run_id": run_id, "plan_id": plan.plan_id, "title": plan.title, "bdpl_version": __version__, "inputs": inputs, "code": code,
                           "plan": plan.model_dump(mode="json")}
    rep |= run_all(st)
    rep["checks"] = checks(rep)
    rep["status"] = "PASS" if all(c["passed"] for c in rep["checks"]) else "FAIL"
    return _rounded(rep)


def table(rep: dict[str, Any]) -> bytes:
    rows = [{k: r[k] for k in ("variant", "scenario", "size_days", "rule")} | {"unserved_share": r["unserved_share"]["mean"], "stockout": r["stockout"], "missed_payment": r["missed_payment"],
            "yearly_cost_usd": r["yearly_cost_usd"]["mean"], "yearly_trade_usd": r["yearly_trade_usd"], "average_extra_stock_usd": r["average_extra_stock_usd"],
            "months_with_usd_limit": r["months_with_usd_limit"]} for r in rep["rows"]]
    buf = io.StringIO()
    w = csv.DictWriter(buf, list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().encode()


def write_run(rep: dict[str, Any], out_root: Path) -> Path:
    run_dir = out_root / rep["run_id"]
    if run_dir.exists():
        raise StorageError(f"storage run {rep['run_id']} already recorded at {run_dir}")
    files = {"report.json": (json.dumps(rep | {"generated_at": datetime.now(UTC).isoformat(timespec="seconds")}, sort_keys=True, indent=1) + "\n").encode(),
             "STORAGE.md": markdown(rep).encode(), "rules.csv": table(rep)}
    sums = "".join(f"{sha256_bytes(b)}  {n}\n" for n, b in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir


__all__ = ["DEFAULT_PLAN", "StorageError", "code_digests", "identity", "load_plan", "run_plan", "study", "write_run"]
