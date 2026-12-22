"""S06 plan: control tapes + corridor benchmark → immutable run record.

Outputs: ``report.json`` (decisions, checks and consequences; compact), ``CONTROLLERS.md`` (readable),
``decisions.csv``, ``settlement.csv`` (one row per arm and day) and ``SHA256SUMS`` in a digest-named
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
from bdpl.data.catalogue import DEFAULT_CATALOGUE
from bdpl.data.contracts import Ident
from bdpl.policies.runner import ReplayRunError, gates, load_tape
from bdpl.policies.stabilize.benchmark import CorridorBenchmark, evaluate
from bdpl.policies.stabilize.contracts import ControlTape, ReplayPath
from bdpl.policies.stabilize.engine import ControlError, environment, run_arm
from bdpl.policies.stabilize.reports import tape_report
from bdpl.pricing.contracts import _Frozen

DEFAULT_PLAN = Path("experiments/s06/control.json")
REPORT_SCHEMA = 1


class ControlPlan(_Frozen):
    schema_version: int = 1
    plan_id: Ident
    title: str
    catalogue: str = str(DEFAULT_CATALOGUE)  # relative to the repository root (the working directory)
    tapes: tuple[str, ...] = Field(min_length=1)
    benchmark: str | None = None


class ControlRunError(ValueError):
    pass


def _parse(model, path: Path):
    try:
        return model.model_validate_json(path.read_bytes())
    except FileNotFoundError as exc:
        raise ControlRunError(f"input missing: {path}") from exc
    except ValueError as exc:
        raise ControlRunError(f"{path}: {exc}") from exc


def load_control(path: Path) -> ControlTape:
    return _parse(ControlTape, path)


def run_control(tape: ControlTape, root: Path) -> dict[str, Any]:
    """Run every arm of a tape. ``root`` is the directory S05 replay paths are relative to."""
    try:
        replay = load_tape(root / tape.path.tape) if isinstance(tape.path, ReplayPath) else None
        env = environment(tape, replay)
        return tape_report(tape, env, [run_arm(tape, env, a) for a in tape.arms])
    except (ControlError, ReplayRunError) as exc:
        raise ControlRunError(f"{tape.tape_id}: {exc}") from exc


def code_digests() -> dict[str, str]:
    """This package and every module it computes with."""
    src = Path(__file__).parents[2]
    code = {}
    for sub in ("policies/stabilize", "policies", "ledger", "ledger/supply"):
        code |= {f"{sub}/{p.name}": sha256_file(p) for p in sorted((src / sub).glob("*.py"))}
    for rel in ("pricing/contracts.py", "pricing/engine.py", "data/contracts.py", "data/legal.py", "data/catalogue.py"):
        code[rel] = sha256_file(src / rel)
    return code


def run_plan(plan_path: Path) -> dict[str, Any]:
    """Evaluate a plan. Every input is validated before anything runs or is written."""
    plan: ControlPlan = _parse(ControlPlan, plan_path)
    root = plan_path.parent
    tapes = [load_control(root / r) for r in plan.tapes]
    if len({t.tape_id for t in tapes}) != len(tapes):
        raise ControlRunError("duplicate tape_id")
    bench = _parse(CorridorBenchmark, root / plan.benchmark) if plan.benchmark else None
    files = [*plan.tapes, *([plan.benchmark] if plan.benchmark else []),
             *sorted({t.path.tape for t in tapes if isinstance(t.path, ReplayPath)})]
    for rel in files:
        if not (root / rel).is_file():
            raise ControlRunError(f"input missing: {root / rel}")
    inputs = {rel: sha256_file(root / rel) for rel in files}
    cat = Path(plan.catalogue)
    if not cat.is_file():
        raise ControlRunError(f"input missing: {cat}")
    inputs[f"catalogue:{plan.catalogue}"] = sha256_file(cat)
    corridor = None
    if bench is not None:
        gate = gates(cat).get(bench.replay_target)
        if gate is None:
            raise ControlRunError(f"replay target {bench.replay_target} is not in the S01 catalogue")
        corridor = evaluate(bench, gate)
    books = [run_control(t, root) for t in tapes]
    code = code_digests()
    payload = {"code": code, "plan": plan.model_dump(mode="json"), "inputs": inputs, "bdpl": __version__,
               "report_schema": REPORT_SCHEMA}
    ok = all(b["status"] == "PASS" for b in books) and (corridor is None or corridor["status"] == "PASS")
    return {"run_id": sha256_bytes(canonical_json(payload))[:16], "plan_id": plan.plan_id, "title": plan.title,
            "bdpl_version": __version__, "status": "PASS" if ok else "FAIL", "inputs": inputs, "code": code,
            "corridor_benchmark": corridor, "books": books}


# --------------------------------------------------------------------------- rendering


def _m(v: str) -> str:
    """BOB millions for tables."""
    return f"{float(v) / 1e6:,.1f}"


def _tape_md(b: dict[str, Any]) -> list[str]:
    out = [f"## `{b['tape_id']}` — {b['title']}", "", f"Status **{b['status']}** · {b['start']} to {b['end']} · start "
           f"price {b['initial_price']} BOB/L · evidence {b['evidence_class']} · supply "
           f"{'run through S04' if b['supply_modelled'] else 'not modelled (demand served in full by assumption)'}", ""]
    if b["source_note"]:
        out += [b["source_note"], ""]
    out += ["Fund amounts in BOB millions. No ranking: an arm that looks calm can be unfunded.", "",
            "| Arm | End price | Largest rise / fall | At cost since | Outside money | Prefunding needed | Max arrears | "
            "Days in arrears | Infeasible / emergency | Service | Stockout days |",
            "|---|---:|---|---|---:|---:|---:|---:|---|---:|---:|"]
    for a in b["arms"]:
        s = a["summary"]
        p, f, d, u = s["price"], s["fund"], s["decisions"], s["supply"]
        out.append(f"| `{a['arm_id']}` | {p['end']} | +{p['largest_rise']} / {p['largest_fall']} | "
                   f"{p['at_cost_since'] or 'not reached'} | {_m(f['external_funding_bob'])} | "
                   f"{_m(f['prefunding_needed_bob'])} | {_m(f['max_arrears_bob'])} | {f['days_in_arrears']} | "
                   f"{d['by_status'].get('INFEASIBLE', 0)} / {d['emergencies_used']} | "
                   f"{u['service_ratio'] if u else '—'} | {u['stockout_days'] if u else '—'} |")
    out.append("")
    closures = [(a["arm_id"], a["summary"]["closure"]) for a in b["arms"] if "closure" in a["summary"]]
    if closures:
        out += ["**Fund closure**", "", "| Arm | Status | Unmet liabilities | Oldest, days late | Returned to treasury | "
                "Net fiscal cost | Price at cost |", "|---|---|---:|---:|---:|---:|---|"]
        out += [f"| `{i}` | {c['status']} | {_m(c['unmet_liabilities_bob'])} | {c['oldest_days_past_due']} | "
                f"{_m(c['returned_to_treasury_bob'])} | {_m(c['net_fiscal_cost_bob'])} | "
                f"{'yes' if c['price_at_cost'] else 'no'} |" for i, c in closures]
        out.append("")
    for a in b["arms"]:
        failed = [f"{c['id']}: {c['detail']}" for c in a["checks"] if not c["passed"]]
        out += [f"### `{a['arm_id']}` — {a['title']}", "",
                f"{a['family']} · {len(a['checks'])} identity checks: {'all PASS' if not failed else 'FAIL ' + '; '.join(failed)}",
                "", "| Effective | Status | Price | Target | Ordinary band | Band / phase | Levy − refund | Fund position | "
                "Extra tariff or appropriation needed | Range in 3 / 6 months |", "|---|---|---|---:|---|---|---:|---:|---|---|"]
        for d in a["decisions"]:
            need = f"{d['extra_tariff_needed']} BOB/L or {_m(d['appropriation_needed_bob'])} M" \
                if d["extra_tariff_needed"] else "—"
            rng = " / ".join(f"{lo}–{hi}" for m, lo, hi in d["outlook"] if m > 1) or "no limit"
            band = f"{d['ordinary_low']}–{d['ordinary_high']}" if d["ordinary_low"] else "—"
            out.append(f"| {d['effective_from']} | {d['status']}{' (emergency)' if d['emergency_used'] else ''} | "
                       f"{d['price_before']} → {d['price_after']} | {d['target'] or '—'} | {band} | {d['band'] or '—'} | "
                       f"{float(d['levy']) - float(d['refund']):+.3f} | {_m(d['fund_position'])} | {need} | {rng} |")
        out.append("")
    return out


def _corridor_md(c: dict[str, Any]) -> list[str]:
    out = [f"## CHV-02 — {c['title']}", "", f"Status **{c['status']}** · label `{c['label']}` · exact replay "
           f"**{c['exact_replay']['status']}** · quotes {c['quotes_evidence']} · {c['source_ref']}", "",
           "| Check | Result | Detail |", "|---|---|---|"]
    out += [f"| {k['id']} | {'PASS' if k['passed'] else 'FAIL'} | {k['detail']} |" for k in c["checks"]]
    out += ["", "USD millions. The synthetic columns test the settlement arithmetic; they do not reproduce the article.", "",
            "| Corridor | USD/L | Coverage | Payment | Collection | Net | Peak outlay | Published net |",
            "|---|---|---:|---:|---:|---:|---:|---:|"]
    out += [f"| `{r['corridor_id']}` | {r['lower']}–{r['upper']} | {r['coverage']} | {r['payment_musd']} | "
            f"{r['collection_musd']} | {r['net_musd']} | {r['peak_outlay_musd']} | {r['published_net_musd'] or '—'} |"
            for r in c["rows"]]
    out += ["", c["note"], "", "Published figures against each other:", ""]
    out += [f"- `{p['corridor_id']}`: {p['status']}" + (f": {p['implied_net_musd']} implied, {p['published_net_musd']} "
            f"published; {p['note']}" if "note" in p else "") for p in c["published_consistency"]]
    return [*out, ""]


def controllers_markdown(rep: dict[str, Any]) -> str:
    lines = [f"# S06 stabilization controllers `{rep['run_id']}`", "", rep["title"], "",
             f"Overall status **{rep['status']}** (identity checks; not a verdict on any policy). Synthetic scenarios with "
             "assumed tax and rounding: not an official price, not a recommendation, and no arm is ranked. "
             "An `INFEASIBLE` decision means the fund cannot meet its known obligations within the permitted price.", ""]
    for b in rep["books"]:
        lines += _tape_md(b)
    if rep["corridor_benchmark"]:
        lines += _corridor_md(rep["corridor_benchmark"])
    return "\n".join(lines) + "\n"


_DEC_COLS = ["epoch", "status", "cutoff_date", "effective_from", "covers_to", "notice_days", "price_before", "price_after",
             "reference_gross", "levy", "refund", "target", "band", "ordinary_low", "ordinary_high", "emergency_high",
             "emergency_used", "reserve_mode", "health", "fund_position", "fund_arrears", "projected_position",
             "extra_tariff_needed", "appropriation_needed_bob", "decision_id"]


def _csv(rep: dict[str, Any], key: str, cols: list[str]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["tape_id", "arm_id", *cols])
    for b in rep["books"]:
        for a in b["arms"]:
            for row in a[key]:
                w.writerow([b["tape_id"], a["arm_id"], *("" if row[c] is None else row[c] for c in cols)])
    return buf.getvalue()


def settlement_csv(rep: dict[str, Any]) -> str:
    return _csv(rep, "daily", list(rep["books"][0]["arms"][0]["daily"][0]))


def stored(rep: dict[str, Any]) -> dict[str, Any]:
    """The report as written: daily rows live in ``settlement.csv`` only."""
    return rep | {"books": [b | {"arms": [{k: v for k, v in a.items() if k != "daily"} for a in b["arms"]]}
                            for b in rep["books"]]}


def write_run(rep: dict[str, Any], out_root: Path) -> Path:
    run_dir = out_root / rep["run_id"]
    if run_dir.exists():
        raise ControlRunError(f"control run {rep['run_id']} already recorded at {run_dir}")
    full = stored(rep) | {"generated_at": datetime.now(UTC).isoformat(timespec="seconds")}
    files = {
        "report.json": (json.dumps(full, sort_keys=True, separators=(",", ":")) + "\n").encode(),
        "CONTROLLERS.md": controllers_markdown(rep).encode(),
        "decisions.csv": _csv(rep, "decisions", _DEC_COLS).encode(),
        "settlement.csv": settlement_csv(rep).encode(),
    }
    sums = "".join(f"{sha256_bytes(b)}  {n}\n" for n, b in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir


__all__ = ["DEFAULT_PLAN", "ControlPlan", "ControlRunError", "controllers_markdown", "load_control", "run_control",
           "run_plan", "settlement_csv", "stored", "write_run"]
