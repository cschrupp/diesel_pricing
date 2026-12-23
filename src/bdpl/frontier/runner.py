"""S11 plan → immutable run record.

A digest-named directory, never overwritten: ``report.json``, ``FRONTIER.md`` (readable), ``rules.csv`` (every rule, amount
and world), ``required.csv`` (smallest contribution), ``breaks.csv`` (when and how a fund breaks), ``stories.csv`` and ``SHA256SUMS``.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from bdpl import __version__
from bdpl.baseline.custody import canonical_json, sha256_bytes, sha256_file, write_immutable
from bdpl.frontier import experiment
from bdpl.frontier.audit import audit
from bdpl.frontier.contracts import FrontierPlan
from bdpl.frontier.reports import break_rows, checks, frontier_markdown, required_rows, rule_rows
from bdpl.frontier.worlds import Lab, make_frame
from bdpl.geo.runner import GeoRunError, code_digests as geo_code, geo, load_plan as load_geo
from bdpl.risk.runner import RiskRunError, _csv, _rounded, load_plan as load_risk
from bdpl.scenarios.contracts import Namespace
from bdpl.scenarios.seeds import HoldoutError, HoldoutRelease, SeedBook

DEFAULT_PLAN = Path("experiments/s11/frontier.json")
REPORT_SCHEMA = 1


class FrontierRunError(ValueError):
    pass


def load_plan(path: Path) -> FrontierPlan:
    try:
        return FrontierPlan.model_validate_json(path.read_bytes())
    except (OSError, ValueError) as exc:
        raise FrontierRunError(f"{path}: {exc}") from exc


def code_digests() -> dict[str, str]:
    src = Path(__file__).parents[1]
    return geo_code() | {f"frontier/{p.name}": sha256_file(p) for p in sorted((src / "frontier").glob("*.py"))}


def candidate_digest(plan: FrontierPlan, code: dict[str, str]) -> str:
    """What a reviewer freezes: rules, amounts, limits, worlds and code. Seeds are not part of it."""
    return sha256_bytes(canonical_json({"plan": plan.model_dump(mode="json", exclude={"seeds", "namespace", "title", "plan_id"}), "code": code}))


def lab(plan: FrontierPlan, *, secret: str | None = None, release: HoldoutRelease | None = None) -> tuple[Lab, dict[str, str]]:
    """Validate every input before anything runs."""
    try:
        g_plan = load_geo(Path(plan.geo_plan))
        if g_plan.base_plan != plan.risk_plan:
            raise FrontierRunError("the crisis plan rests on another S08 plan")
        g, digests = geo(g_plan)
        book = SeedBook(plan.seeds)
        if plan.namespace is Namespace.CHALLENGE:
            if secret is None or release is None:
                raise HoldoutError("a CHALLENGE plan needs the reviewer's secret and release")
            book.open_challenge(secret, release, candidate_digest(plan, code_digests()))
        elif plan.namespace is Namespace.FIXTURE:
            raise HoldoutError("the FIXTURE namespace is for sampler tests only")
        out = Lab(plan, g, load_risk(Path(plan.fx_plan)), book, make_frame(g, plan.months + 1, plan.material_bob))
        for w in plan.worlds:
            out.condition(w.condition)
            out.overlay(w.overlay)
    except (RiskRunError, GeoRunError, HoldoutError, KeyError, StopIteration) as exc:
        raise FrontierRunError(f"{type(exc).__name__}: {exc}") from exc
    return out, digests


def identity(plan_path: Path) -> tuple[str, dict[str, str], dict[str, str]]:
    plan = load_plan(plan_path)
    g = load_geo(Path(plan.geo_plan))
    _, digests = lab(plan) if plan.namespace is not Namespace.CHALLENGE else (None, {})
    code = code_digests()
    inputs = digests | {f"plan:{p}": sha256_file(Path(p)) for p in (plan.risk_plan, plan.fx_plan, plan.geo_plan)} | {f"crude:{g.crude_file}": g.crude_sha256}
    payload = {"code": code, "plan": plan.model_dump(mode="json"), "inputs": inputs, "bdpl": __version__, "report_schema": REPORT_SCHEMA}
    return sha256_bytes(canonical_json(payload))[:16], inputs, code


def run_plan(plan_path: Path, *, secret: str | None = None, release: HoldoutRelease | None = None) -> dict[str, Any]:
    plan = load_plan(plan_path)
    x, _ = lab(plan, secret=secret, release=release)
    run_id, inputs, code = identity(plan_path)
    rep: dict[str, Any] = {"run_id": run_id, "plan_id": plan.plan_id, "title": plan.title, "bdpl_version": __version__, "inputs": inputs, "code": code,
                           "plan": plan.model_dump(mode="json"), "candidate_digest": candidate_digest(plan, code), "namespace": plan.namespace.value,
                           "seeds": x.book.manifest(), "initial_price": x.frame.initial_price, "start_fx": x.geo.risk.plan.start.fx_bob_per_usd}
    rep |= experiment.run_all(x)
    rep["audit"] = audit(x)
    rep["checks"] = checks(rep)
    rep["status"] = "PASS" if all(c["passed"] for c in rep["checks"]) else "FAIL"
    return _rounded(rep)


def write_run(rep: dict[str, Any], out_root: Path) -> Path:
    run_dir = out_root / rep["run_id"]
    if run_dir.exists():
        raise FrontierRunError(f"frontier run {rep['run_id']} already recorded at {run_dir}")
    stored = rep | {"stories": [{k: v for k, v in s.items() if k != "monthly"} for s in rep["stories"]], "generated_at": datetime.now(UTC).isoformat(timespec="seconds")}
    files = {"report.json": (json.dumps(stored, sort_keys=True, indent=1, ensure_ascii=False) + "\n").encode(), "FRONTIER.md": frontier_markdown(rep).encode(),
             "rules.csv": _csv(rule_rows(rep)), "required.csv": _csv(required_rows(rep)), "breaks.csv": _csv(break_rows(rep)),
             "stories.csv": _csv([m for s in rep["stories"] for m in s["monthly"]])}
    sums = "".join(f"{sha256_bytes(b)}  {n}\n" for n, b in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir


__all__ = ["DEFAULT_PLAN", "FrontierRunError", "candidate_digest", "code_digests", "identity", "lab", "load_plan", "run_plan", "write_run"]
