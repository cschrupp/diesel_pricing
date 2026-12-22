"""S08-GEO plan → immutable run record.

A digest-named directory, never overwritten: ``report.json``, ``ATLAS.md`` (readable), ``atlas.csv``
(one row per case and rule), ``traces.csv`` (month by month, middle case of each family),
``channel_tapes.csv`` (for S09 to S11), ``reverse.csv`` and ``SHA256SUMS``.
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
from bdpl.data.normalize import LITRES_PER_US_GALLON
from bdpl.geo import arithmetic, indicators
from bdpl.geo.contracts import GeoPlan, UnseenSet
from bdpl.geo.experiment import Geo, run_all, run_case
from bdpl.geo.reports import atlas_markdown, checks
from bdpl.geo.shocks import Case, ShockError, compose, expand
from bdpl.policies.calendar import days
from bdpl.risk.runner import RiskRunError, _rounded, context, load_plan as load_risk, code_digests as s08_code

DEFAULT_PLAN = Path("experiments/s08_geo/geo.json")
REPORT_SCHEMA = 1


class GeoRunError(ValueError):
    pass


def load_plan(path: Path) -> GeoPlan:
    try:
        return GeoPlan.model_validate_json(path.read_bytes())
    except (OSError, ValueError) as exc:
        raise GeoRunError(f"{path}: {exc}") from exc


def geo(plan: GeoPlan) -> tuple[Geo, dict[str, str]]:
    """Validate everything, every overlap included, before anything runs."""
    try:
        risk, digests = context(load_risk(Path(plan.base_plan)))
        g = Geo(plan, risk)
        start = risk.plan.start
        parts = plan.baseline
        if abs(parts.crude + parts.crack - start.diesel_usd_per_l) > 1e-9 or \
                abs(parts.premium + parts.freight + parts.import_costs - start.logistics_usd_per_l) > 1e-9:
            raise GeoRunError("the baseline parts do not add up to the S08 starting cost")
        dates = days(start.start, g.world(plan.months).end)
        for f in plan.families:
            for c in expand(f):
                compose(c, plan.exposure, dates)
        indicators.crude(plan)
    except (RiskRunError, ShockError, indicators.IndicatorError) as exc:
        raise GeoRunError(str(exc)) from exc
    return g, digests


def code_digests() -> dict[str, str]:
    src = Path(__file__).parents[1]
    code = s08_code() | {f"forecasts/{n}": sha256_file(src / "forecasts" / n) for n in ("scoring.py",)}
    return code | {f"geo/{p.name}": sha256_file(p) for p in sorted((src / "geo").glob("*.py"))}


def identity(plan_path: Path) -> tuple[str, dict[str, str], dict[str, str]]:
    plan = load_plan(plan_path)
    _, digests = geo(plan)
    code = code_digests()
    inputs = digests | {f"base:{plan.base_plan}": sha256_file(Path(plan.base_plan)), f"crude:{plan.crude_file}": plan.crude_sha256,
                        f"sheet:{arithmetic.SHEET}": sha256_file(Path(arithmetic.SHEET))}
    payload = {"code": code, "plan": plan.model_dump(mode="json"), "inputs": inputs, "bdpl": __version__, "report_schema": REPORT_SCHEMA}
    return sha256_bytes(canonical_json(payload))[:16], inputs, code


def evidence(g: Geo) -> dict[str, Any]:
    """GEO-01 and GEO-10: observed prices only."""
    h, brent = g.risk.history, indicators.crude(g.plan)
    diesel = dict(zip(h.months, h.values))
    series = [brent[m] for m in h.months]
    return {"windows": [indicators.replay_window(w, diesel, brent) for w in g.plan.windows],
            "indicators": [i.model_dump(mode="json") for i in g.plan.indicators],
            "ablation": indicators.ablation(h.values, series, g.plan.indicator_rule),
            "units": f"USD/L; {float(LITRES_PER_US_GALLON)} L per US gallon, 42 gallons per barrel"}


def commitment(path: Path) -> str:
    return sha256_file(path)


def unseen(plan: GeoPlan, path: Path) -> dict[str, Any]:
    """GEO-12: run the reviewer's cases, all of them, once their digest matches the plan's commitment."""
    if plan.unseen_commitment is None:
        raise GeoRunError("no unseen set was committed: the reviewer's SHA-256 must be in the plan before the file is opened")
    if commitment(path) != plan.unseen_commitment:
        raise GeoRunError("this file is not the one the reviewer committed")
    try:
        got = UnseenSet.model_validate_json(path.read_bytes())
    except ValueError as exc:
        raise GeoRunError(f"{path}: {exc}") from exc
    g, _ = geo(plan)
    try:
        rows = [run_case(g, Case(c.case_id, c.mode, c.events, 0, 0, c.substitutes), a.arm_id, True) for c in got.cases for a in g.risk.plan.arms]
    except ShockError as exc:
        raise GeoRunError(str(exc)) from exc
    return _rounded({"set_id": got.set_id, "author": got.author, "commitment": plan.unseen_commitment, "cases": len(got.cases), "rows": rows})


def run_plan(plan_path: Path) -> dict[str, Any]:
    plan = load_plan(plan_path)
    g, _ = geo(plan)
    run_id, inputs, code = identity(plan_path)
    start = g.risk.plan.start
    rep: dict[str, Any] = {"run_id": run_id, "plan_id": plan.plan_id, "title": plan.title, "bdpl_version": __version__, "inputs": inputs, "code": code,
                           "plan": plan.model_dump(mode="json"), "arms": {a.arm_id: a.title for a in g.risk.plan.arms},
                           "arithmetic": arithmetic.run(plan.baseline, plan.exposure, days(start.start, g.world(plan.months).end), start.fx_bob_per_usd),
                           "evidence": evidence(g)}
    rep |= run_all(g)
    rep["unseen"] = {"commitment": plan.unseen_commitment, "status": "NOT_COMMITTED" if plan.unseen_commitment is None else "COMMITTED"}
    rep["checks"] = checks(rep)
    rep["status"] = "PASS" if all(c["passed"] for c in rep["checks"]) else "FAIL"
    return _rounded(rep)


def _csv(rows: list[dict[str, Any]]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().encode()


def atlas_rows(rep: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"case_id": r["case_id"], "arm_id": r["arm_id"]} | r["outcome"] for r in [*rep["no_event"], *rep["atlas"], *rep["continuations"]["runs"]]]


def write_run(rep: dict[str, Any], out_root: Path) -> Path:
    run_dir = out_root / rep["run_id"]
    if run_dir.exists():
        raise GeoRunError(f"geo run {rep['run_id']} already recorded at {run_dir}")
    traces = [{"case_id": r["case_id"], "arm_id": r["arm_id"]} | m for r in [*rep["no_event"], *rep["atlas"]] for m in r.get("monthly", ())]
    trim = lambda rows: [{k: v for k, v in r.items() if k not in ("monthly", "decisions")} for r in rows]
    stored = {k: v for k, v in rep.items() if k != "channel_tapes"} | {
        "no_event": trim(rep["no_event"]), "atlas": trim(rep["atlas"]), "continuations": rep["continuations"] | {"runs": trim(rep["continuations"]["runs"])}}
    reverse = [r | {"passes_above_it": " ".join(map(str, r["passes_above_it"]))} for x in rep["reverse"] for r in x["rows"]]
    files = {"report.json": (json.dumps(stored | {"generated_at": datetime.now(UTC).isoformat(timespec="seconds")}, sort_keys=True, indent=1) + "\n").encode(),
             "ATLAS.md": atlas_markdown(rep).encode(), "atlas.csv": _csv(atlas_rows(rep)), "traces.csv": _csv(traces),
             "channel_tapes.csv": _csv(rep["channel_tapes"]), "reverse.csv": _csv(reverse)}
    sums = "".join(f"{sha256_bytes(b)}  {n}\n" for n, b in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir


__all__ = ["DEFAULT_PLAN", "GeoRunError", "commitment", "geo", "identity", "load_plan", "run_plan", "unseen", "write_run"]
