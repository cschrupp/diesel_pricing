"""S05 replay plan: replay tapes + S01 legal gate → immutable run record.

Outputs (R2 §S05 "Out": dated price notice and decision explanation): ``report.json`` (exact
decimals as strings), ``NOTICES.md`` (every notice with its explanation), ``decisions.csv``,
``daily.csv`` (price in force and the oracle bound per day) and ``SHA256SUMS`` in a digest-named
directory that is never overwritten.
"""

from __future__ import annotations

import csv
import io
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import Field

from bdpl import __version__
from bdpl.baseline.custody import canonical_json, sha256_bytes, sha256_file, write_immutable
from bdpl.data.catalogue import DEFAULT_CATALOGUE, CatalogueError, load_catalogue
from bdpl.data.contracts import Ident
from bdpl.data.legal import completeness
from bdpl.policies.contracts import ReplayTape
from bdpl.policies.engine import Gate, ReplayError, replay
from bdpl.policies.reports import report
from bdpl.pricing.contracts import _Frozen

DEFAULT_PLAN = Path("experiments/s05/replay.json")
REPORT_SCHEMA = 1


class ReplayPlan(_Frozen):
    schema_version: int = 1
    plan_id: Ident
    title: str
    catalogue: str = str(DEFAULT_CATALOGUE)  # relative to the repository root (the working directory)
    tapes: tuple[str, ...] = Field(min_length=1)


class ReplayRunError(ValueError):
    pass


def load_tape(path: Path) -> ReplayTape:
    try:
        return ReplayTape.model_validate_json(path.read_bytes())
    except FileNotFoundError as exc:
        raise ReplayRunError(f"tape missing: {path}") from exc
    except ValueError as exc:
        raise ReplayRunError(f"{path}: {exc}") from exc


def gates(catalogue_path: Path = DEFAULT_CATALOGUE) -> dict[str, Gate]:
    try:
        cat = load_catalogue(catalogue_path)
    except CatalogueError as exc:
        raise ReplayRunError(str(exc)) from exc
    inst = {i.instrument_id: i for i in cat.instruments}
    ser = {s.series_id: s for s in cat.series}
    src = {s.source_id: s for s in cat.sources}
    return {t.target_id: Gate(t, completeness(t, instruments=inst, series=ser, sources=src)) for t in cat.targets}


def run_tape(tape: ReplayTape, catalogue_path: Path = DEFAULT_CATALOGUE) -> dict[str, Any]:
    try:
        return report(replay(tape, gates(catalogue_path)))
    except ReplayError as exc:
        raise ReplayRunError(f"{tape.tape_id}: {exc}") from exc


def code_digests() -> dict[str, str]:
    pkg = Path(__file__).parent
    code = {f"policies/{p.name}": sha256_file(p) for p in sorted(pkg.glob("*.py"))}
    for sub, name in (("pricing", "contracts.py"), ("pricing", "engine.py"), ("data", "contracts.py"),
                      ("data", "legal.py"), ("data", "catalogue.py")):
        code[f"{sub}/{name}"] = sha256_file(pkg.parent / sub / name)
    return code


def run_plan(plan_path: Path) -> dict[str, Any]:
    """Evaluate a plan. Every tape is validated before anything is replayed or written."""
    try:
        plan = ReplayPlan.model_validate_json(plan_path.read_bytes())
    except FileNotFoundError as exc:
        raise ReplayRunError(f"plan missing: {plan_path}") from exc
    except ValueError as exc:
        raise ReplayRunError(f"{plan_path}: {exc}") from exc
    root = plan_path.parent
    inputs: dict[str, str] = {}
    for rel in plan.tapes:
        if not (root / rel).is_file():
            raise ReplayRunError(f"input missing: {rel}")
        inputs[rel] = sha256_file(root / rel)
    cat_path = Path(plan.catalogue)
    if not cat_path.is_file():
        raise ReplayRunError(f"catalogue missing: {cat_path}")
    inputs[f"catalogue:{plan.catalogue}"] = sha256_file(cat_path)
    tapes = [load_tape(root / r) for r in plan.tapes]
    if len({t.tape_id for t in tapes}) != len(tapes):
        raise ReplayRunError("duplicate tape_id")
    books = [run_tape(t, cat_path) for t in tapes]
    code = code_digests()
    payload = {"code": code, "plan": plan.model_dump(mode="json"), "inputs": inputs, "bdpl": __version__,
               "report_schema": REPORT_SCHEMA}
    run_id = sha256_bytes(canonical_json(payload))[:16]
    return {
        "run_id": run_id, "plan_id": plan.plan_id, "title": plan.title, "bdpl_version": __version__,
        "status": "PASS" if all(b["status"] == "PASS" for b in books) else "FAIL",
        "inputs": inputs, "code": code, "books": books,
    }


# --------------------------------------------------------------------------- rendering


def _decision_md(d: dict[str, Any]) -> list[str]:
    win = d["benchmark_window"]
    out = [f"- **{d['effective_from']}** `{d['status']}` {d['price_before']} → **{d['price_after']}** BOB/L · "
           f"cutoff {d['cutoff_at']} ({d['cutoff_date']}"
           + (f", rolled from {d['nominal_cutoff']}: {d['rolled_because']}" if d["rolled_because"] else "")
           + f") · published {d['published_at']} · notice {d['notice_days']} d · version `{d['version_id']}` "
           f"({d['version_digest']}) · decision `{d['decision_id']}`"]
    if win:
        out.append(f"  - benchmark window: {len(win)} quotes {win[0]['period']}..{win[-1]['period']}"
                   + (f", mean {d['benchmark_stat_usd_per_gal'][:12]} USD/gal" if d["benchmark_stat_usd_per_gal"] else "")
                   + (f"; FX {d['fx_stat_bob_per_usd'][:10]} BOB/USD" if d["fx_stat_bob_per_usd"] else "")
                   + (f"; S02 gross {d['candidate_unrounded'][:10]} → {d['candidate_rounded']} "
                      f"({d['rounding_status']}, claim {d['claim']})" if d["candidate_unrounded"] else ""))
    out += [f"  - {r}" for r in d["reasons"]]
    return out


def _book_md(b: dict[str, Any]) -> list[str]:
    out = [f"## `{b['tape_id']}` — {b['title']}", "", f"Status **{b['status']}** · {b['start']} to {b['end']} · "
           f"calendar {b['calendar']['calendar_id']} ({b['calendar']['timezone']}, holidays "
           f"{b['calendar']['holidays_evidence']}) · initial price {b['inputs']['initial']['price_bob_per_l']} BOB/L", "",
           "**Identity checks**", "", "| Check | Result | Detail |", "|---|---|---|"]
    out += [f"| {c['id']} | {'PASS' if c['passed'] else 'FAIL'} | {c['detail']} |" for c in b["checks"]]
    out += ["", "**Comparators** (no ranking: P00 is an infeasible bound, not a target)", "",
            "| Policy | Family | Status | Label | Decisions | Changes | Last price | Mean gap vs oracle | "
            "Mean abs gap | Days below oracle |", "|---|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for p in b["policies"]:
        s = p.get("summary") or {}
        g = s.get("gap_vs_oracle") or {}
        out.append(f"| `{p['policy_id']}` | {p['family']} | {p['status']} | {p['label']} | {s.get('decisions', '—')} | "
                   f"{s.get('price_changes', '—')} | {s.get('last_price') or '—'} | {g.get('mean', '—')} | "
                   f"{g.get('mean_abs', '—')} | {g.get('days_below_oracle', '—')} |")
    out.append("")
    for p in b["policies"]:
        out += [f"### `{p['policy_id']}` — {p['title']}", ""]
        if "legal_gate" in p:
            lg = p["legal_gate"]
            out += [f"Legal gate `{lg['target_id']}`: **{lg['status']}** → label **{p['label']}**."]
            if p["status"] == "BLOCKED_LEGAL":
                out += [f"_{p['note']}_", "", "Gaps:", ""] + [f"- {g}" for g in lg["gaps"]]
            out.append("")
        if p["status"] == "ORACLE":
            out += [f"_{p['note']}_", ""]
            continue
        if p["status"] != "REPLAYED":
            continue
        out += [f"Versions: " + "; ".join(f"`{v['version_id']}` from {v['effective_from']} (adopted "
                                          f"{v['adopted_at']}, {v['legal_status']}, {v['digest']})"
                                          for v in p["versions"]), "",
                f"Notices ({len(p['notices'])} of {p['summary']['decisions']} epochs; status counts "
                f"{p['summary']['by_status']}):", ""]
        notices = {n["decision_id"] for n in p["notices"]}
        for d in p["decisions"]:
            if d["decision_id"] in notices:
                out += _decision_md(d)
        out.append("")
    return out


def notices_markdown(rep: dict[str, Any]) -> str:
    lines = [f"# S05 decision calendar and baseline replay `{rep['run_id']}`", "", rep["title"], "",
             f"Overall status **{rep['status']}**. Research replay on synthetic or labelled proxy inputs: not an "
             "official price, not the ANH calculation, and no comparator is recommended. Times are UTC; days are "
             "Bolivian (America/La_Paz, UTC-4).", ""]
    for b in rep["books"]:
        lines += _book_md(b)
    return "\n".join(lines) + "\n"


_DEC_COLS = ["epoch", "status", "label", "version_id", "nominal_cutoff", "cutoff_date", "cutoff_at", "published_at",
             "effective_from", "notice_days", "price_before", "price_after", "candidate_unrounded",
             "candidate_rounded", "benchmark_stat_usd_per_gal", "fx_stat_bob_per_usd", "trigger_change",
             "latest_available_at", "decision_id"]


def decisions_csv(rep: dict[str, Any]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["tape_id", "policy_id", *_DEC_COLS, "notice"])
    for b in rep["books"]:
        for p in b["policies"]:
            notices = {n["decision_id"] for n in p.get("notices", [])}
            for d in p.get("decisions", []):
                w.writerow([b["tape_id"], p["policy_id"], *("" if d[c] is None else d[c] for c in _DEC_COLS),
                            d["decision_id"] in notices])
    return buf.getvalue()


def daily_csv(rep: dict[str, Any]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["tape_id", "on", "policy_id", "price_bob_per_l", "oracle_gross_unrounded"])
    for b in rep["books"]:
        oracle = {o["on"]: o["gross_unrounded"] for o in b["oracle"]["days"]}
        for p in b["policies"]:
            for d in p.get("daily", []):
                w.writerow([b["tape_id"], d["on"], p["policy_id"], d["price_bob_per_l"], oracle[d["on"]]])
    return buf.getvalue()


def write_run(rep: dict[str, Any], out_root: Path) -> Path:
    run_dir = out_root / rep["run_id"]
    if run_dir.exists():
        raise ReplayRunError(f"replay run {rep['run_id']} already recorded at {run_dir}")
    full = rep | {"generated_at": datetime.now(UTC).isoformat(timespec="seconds")}
    files = {
        # Compact: the daily trigger rules record every evaluation with its quote windows.
        "report.json": (json.dumps(full, sort_keys=True, separators=(",", ":")) + "\n").encode(),
        "NOTICES.md": notices_markdown(rep).encode(),
        "decisions.csv": decisions_csv(rep).encode(),
        "daily.csv": daily_csv(rep).encode(),
    }
    sums = "".join(f"{sha256_bytes(b)}  {n}\n" for n, b in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir


__all__ = ["DEFAULT_PLAN", "ReplayPlan", "ReplayRunError", "daily_csv", "decisions_csv", "gates", "load_tape",
           "notices_markdown", "run_plan", "run_tape", "write_run"]
