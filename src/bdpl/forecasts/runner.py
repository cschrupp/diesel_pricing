"""S07 plan: backtest, anchors, forward adapter, corridor bands and anchor ablation → immutable run record.

Outputs in a digest-named directory that is never overwritten: ``report.json`` (scores, verdicts,
checks), ``FORECASTS.md`` (readable, with the model card), ``forecasts.csv`` (every forecast
issued), ``anchors.csv``, ``bands.csv``, ``ablation.csv`` (one row per decision) and ``SHA256SUMS``.
"""

from __future__ import annotations

import csv
import io
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from bdpl import __version__
from bdpl.baseline.custody import canonical_json, sha256_bytes, sha256_file, write_immutable
from bdpl.data.catalogue import CatalogueError, Loaded, load
from bdpl.forecasts import ablation, anchors, backtest, bands
from bdpl.forecasts.contracts import AblationTape, ForecastPlan, ForwardCurve
from bdpl.forecasts.curves import forward_term
from bdpl.forecasts.reports import checks, forecasts_markdown
from bdpl.forecasts.vintage import with_assumed_release
from bdpl.policies.stabilize.runner import code_digests as s06_code

DEFAULT_PLAN = Path("experiments/s07/forecast.json")
REPORT_SCHEMA = 1


class ForecastRunError(ValueError):
    pass


def _parse(model, path: Path):
    try:
        return model.model_validate_json(path.read_bytes())
    except FileNotFoundError as exc:
        raise ForecastRunError(f"input missing: {path}") from exc
    except ValueError as exc:
        raise ForecastRunError(f"{path}: {exc}") from exc


def load_plan(path: Path) -> ForecastPlan:
    return _parse(ForecastPlan, path)


def load_tape(path: Path) -> AblationTape:
    return _parse(AblationTape, path)


def load_curve(path: Path) -> ForwardCurve:
    return _parse(ForwardCurve, path)


def observations(plan: ForecastPlan):
    """The tracked series with its assumed release times. Tracked snapshots only: the run is offline."""
    try:
        got: Loaded = load(Path(plan.catalogue))
    except CatalogueError as exc:
        raise ForecastRunError(str(exc)) from exc
    series = got.series.get(plan.forecast.series_id)
    if series is None:
        raise ForecastRunError(f"series {plan.forecast.series_id} is not in the S01 catalogue")
    rows = [o for o in got.observations if o.series_id == series.series_id]
    if not rows:
        raise ForecastRunError(f"series {series.series_id} has no tracked snapshot")
    digests = sorted(r["sha256"] for r in got.snapshot_records if r["series_id"] == series.series_id)
    return with_assumed_release(rows, series, plan.forecast.release), series, digests


def code_digests() -> dict[str, str]:
    """This package, the S06 controllers it drives and the S01 readers."""
    src = Path(__file__).parents[1]
    code = s06_code() | {f"forecasts/{p.name}": sha256_file(p) for p in sorted((src / "forecasts").glob("*.py"))}
    for rel in ("data/asof.py", "data/normalize.py"):
        code[rel] = sha256_file(src / rel)
    return code


def forward_report(plan: ForecastPlan, root: Path) -> dict[str, Any]:
    rows = []
    for c in plan.curve_checks:
        t = forward_term(load_curve(root / c.curve) if c.curve else None, plan.ablation.basis if c.with_basis else None,
                         plan.forward, cutoff=c.cutoff, effective_from=c.effective_from)
        rows.append({"check_id": c.check_id, "cutoff": c.cutoff.isoformat(), "effective_from": c.effective_from.isoformat(),
                     "status": t.status, "usd_per_l": t.usd_per_l and f"{t.usd_per_l:.10f}",
                     "settled_on": t.settled_on and t.settled_on.isoformat(),
                     "contracts": [[m.isoformat(), str(q)] for m, q in t.contracts],
                     "basis_usd_per_gal": t.basis_usd_per_gal and str(t.basis_usd_per_gal),
                     "measured_claim": t.measured_claim, "reasons": list(t.reasons)})
    return {"measured_curve": "NOT_HELD", "measured_claim_enabled": False, "note": plan.measured_curve_note,
            "tenor_months": list(plan.forward.tenor_months), "checks": rows}


def _rounded(v: Any) -> Any:
    """Floats to 10 decimals, so records do not depend on the last bits of a platform's maths library."""
    if isinstance(v, float):
        return round(v, 10)
    if isinstance(v, dict):
        return {k: _rounded(x) for k, x in v.items()}
    return [_rounded(x) for x in v] if isinstance(v, (list, tuple)) else v


def run_plan(plan_path: Path) -> dict[str, Any]:
    """Evaluate a plan. Every input is validated before anything runs or is written."""
    plan, root = load_plan(plan_path), plan_path.parent
    ab = plan.ablation
    tapes = [load_tape(root / r) for r in ab.tapes]
    if len({t.tape_id for t in tapes}) != len(tapes):
        raise ForecastRunError("duplicate tape_id")
    if ab.rule.persistent_tape not in {t.tape_id for t in tapes if t.values}:
        raise ForecastRunError(f"persistent tape {ab.rule.persistent_tape} is not a synthetic tape of the plan")
    curves = {rel: load_curve(root / rel) for rel in
              sorted({t.curve for t in tapes if t.curve} | {c.curve for c in plan.curve_checks if c.curve})}
    if any(c.evidence_class.value == "OBSERVATION" for c in curves.values()):
        raise ForecastRunError("a curve in this plan claims to be measured, but none is archived in the S01 catalogue")
    obs, series, snapshots = observations(plan)
    inputs = {rel: sha256_file(root / rel) for rel in (*ab.tapes, *curves)}
    inputs[f"catalogue:{plan.catalogue}"] = sha256_file(Path(plan.catalogue))
    inputs |= {f"snapshot:{series.series_id}": d for d in snapshots}
    code = code_digests()
    payload = {"code": code, "plan": plan.model_dump(mode="json"), "inputs": inputs, "bdpl": __version__,
               "report_schema": REPORT_SCHEMA}

    spec = plan.forecast
    try:
        books = [ablation.run_tape(t, ab, spec.release, obs, series, curves.get(t.curve), spec.ew_lambda) for t in tapes]
    except ablation.AblationError as exc:
        raise ForecastRunError(str(exc)) from exc
    rep = {
        "run_id": sha256_bytes(canonical_json(payload))[:16], "plan_id": plan.plan_id, "title": plan.title,
        "bdpl_version": __version__, "inputs": inputs, "code": code, "spec": spec.model_dump(mode="json"),
        "backtest": backtest.report(obs, series, spec),
        "anchors": anchors.decomposition(obs, series, spec, months=plan.anchor_history_months, model=plan.anchor_model,
                                         targets=plan.anchor_targets_months),
        "forward": forward_report(plan, root),
        "bands": bands.report(obs, series, spec, plan.bands, plan.late_origins),
        "ablation": {"rule": ab.rule.model_dump(mode="json"), "fx_bob_per_usd": str(ab.fx_bob_per_usd),
                     "other_net_bob_per_l": str(ab.other_net_bob_per_l),
                     "arms": {a.arm_id: {"title": a.title, "anchor": a.anchor and a.anchor.model_dump(mode="json")}
                              for a in ab.arms},
                     "chassis": {c.chassis_id: c.title for c in ab.chassis},
                     "books": books, "verdicts": ablation.verdicts(ab, books)},
    }
    rep["checks"] = checks(rep)
    rep["status"] = "PASS" if all(c["passed"] for c in rep["checks"]) else "FAIL"
    return _rounded(rep)


# --------------------------------------------------------------------------- record


def _csv(rows: list[dict[str, Any]]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows({k: f"{v:.6f}" if isinstance(v, float) else v for k, v in r.items()} for r in rows)
    return buf.getvalue().encode()


def ablation_rows(rep: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for b in rep["ablation"]["books"]:
        for a in b["arms"]:
            if a["status"] == "BLOCKED":
                continue
            for i, (eff, price, status) in enumerate(a["prices"]):
                s = a["anchor"][i] if a["anchor"] else {}
                out.append({"tape_id": b["tape_id"], "chassis_id": a["chassis_id"], "arm_id": a["arm_id"],
                            "effective_from": eff, "price": price, "decision": status,
                            **{k: s.get(k) for k in ("status", "known", "history", "model", "forward", "forward_status",
                                                     "anchor", "priced")}})
    return out


def stored(rep: dict[str, Any]) -> dict[str, Any]:
    """The report as written: row-level data lives in the CSV files only."""
    trim = lambda d, *keys: {k: v for k, v in d.items() if k not in keys}
    books = [b | {"arms": [trim(a, "daily", "anchor", "prices") for a in b["arms"]]} for b in rep["ablation"]["books"]]
    return rep | {k: trim(rep[k], "rows") for k in ("backtest", "anchors", "bands")} | {
        "ablation": rep["ablation"] | {"books": books}}


def write_run(rep: dict[str, Any], out_root: Path) -> Path:
    run_dir = out_root / rep["run_id"]
    if run_dir.exists():
        raise ForecastRunError(f"forecast run {rep['run_id']} already recorded at {run_dir}")
    full = stored(rep) | {"generated_at": datetime.now(UTC).isoformat(timespec="seconds")}
    files = {
        "report.json": (json.dumps(full, sort_keys=True, indent=1) + "\n").encode(),
        "FORECASTS.md": forecasts_markdown(rep).encode(),
        "forecasts.csv": _csv(rep["backtest"]["rows"]), "anchors.csv": _csv(rep["anchors"]["rows"]),
        "bands.csv": _csv(rep["bands"]["rows"]), "ablation.csv": _csv(ablation_rows(rep)),
    }
    sums = "".join(f"{sha256_bytes(b)}  {n}\n" for n, b in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir


__all__ = ["DEFAULT_PLAN", "ForecastRunError", "ablation_rows", "load_curve", "load_plan", "load_tape", "observations",
           "run_plan", "stored", "write_run"]
