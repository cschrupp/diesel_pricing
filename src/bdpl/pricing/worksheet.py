"""S02 cost worksheet: a plan of sheets, books, comparisons and shocks → immutable run record.

Outputs (R2 §S02 "Out"): waterfall, source-to-component table and standardized comparison,
as ``report.json`` (exact decimals as strings), ``WORKSHEET.md`` and ``SHA256SUMS`` in a
digest-named directory that is never overwritten.
"""

from __future__ import annotations

import decimal
import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from pydantic import Field

from bdpl import __version__
from bdpl.baseline.custody import canonical_json, sha256_bytes, sha256_file, write_immutable
from bdpl.data.catalogue import Loaded
from bdpl.data.contracts import Ident
from bdpl.pricing.contracts import ActualCostBook, CostCategory, CostSheet, PricingBasis, _Frozen
from bdpl.pricing.engine import (
    CONTEXT,
    Comparison,
    MixResult,
    PriceResult,
    PricingError,
    calculate_reference,
    compare,
    observation_index,
    shock,
    weakest,
    weighted_actual_cost,
)

DEFAULT_PLAN = Path("experiments/s02/worksheet.json")
REPORT_SCHEMA = 1


class ComparisonSpec(_Frozen):
    comparison_id: Ident
    sheet_ids: tuple[Ident, ...] = Field(min_length=2)
    note: str = ""


class ShockSpec(_Frozen):
    shock_id: Ident
    sheet_id: Ident
    commodity: Decimal
    fx: Decimal
    note: str = ""


class ParityVsActualSpec(_Frozen):
    """Import parity (reference FX) against weighted actual acquisition cost (executable FX), margins excluded."""

    pair_id: Ident
    sheet_id: Ident
    book_id: Ident
    note: str = ""


class WorksheetPlan(_Frozen):
    schema_version: int = 1
    plan_id: Ident
    title: str
    sheets: tuple[str, ...] = ()
    books: tuple[str, ...] = ()
    comparisons: tuple[ComparisonSpec, ...] = ()
    shocks: tuple[ShockSpec, ...] = ()
    parity_vs_actual: tuple[ParityVsActualSpec, ...] = ()


class WorksheetError(ValueError):
    pass


def load_sheet(path: Path) -> CostSheet:
    try:
        return CostSheet.model_validate_json(path.read_bytes())
    except ValueError as exc:
        raise WorksheetError(f"{path}: {exc}") from exc


def load_book(path: Path) -> ActualCostBook:
    try:
        return ActualCostBook.model_validate_json(path.read_bytes())
    except ValueError as exc:
        raise WorksheetError(f"{path}: {exc}") from exc


def _s(v: Decimal | None) -> str | None:
    return None if v is None else str(v)


def _q(v: Decimal | None, places: str = "0.0001") -> str:
    return "—" if v is None else str(v.quantize(Decimal(places), rounding=decimal.ROUND_HALF_EVEN))


def _pct(new: Decimal, old: Decimal) -> Decimal:
    with decimal.localcontext(CONTEXT):
        return (new / old - 1) * 100


def result_json(r: PriceResult) -> dict[str, Any]:
    return {
        "sheet_id": r.sheet_id, "title": r.title, "basis": r.basis, "claim": r.claim.value, "input_claim": r.input_claim.value, "reasons": list(r.reasons),
        "fx": None if r.fx is None else r.fx.model_dump(mode="json"),
        "tax_rule_id": r.tax_rule_id,
        "lines": [{
            "component_id": ln.component_id, "category": ln.category.value, "unit": ln.unit.value,
            "amount_in": str(ln.amount_in), "fx_applied": _s(ln.fx_applied), "bob_per_l": str(ln.bob_per_l),
            "evidence_class": ln.evidence_class.value, "source_ref": ln.source_ref,
            "includes": [i.value for i in ln.includes], "excluded_reason": ln.excluded_reason,
            "observation": ln.observation,
        } for ln in r.lines],
        "by_category": {k.value: str(v) for k, v in r.by_category().items()},
        "net_bob_per_l": str(r.net_bob_per_l), "iehd_bob_per_l": _s(r.iehd_bob_per_l),
        "vat_bob_per_l": str(r.vat_bob_per_l), "gross_unrounded": str(r.gross_unrounded),
        "gross_rounded": _s(r.gross_rounded), "rounding_status": r.rounding_status.value,
        "rounding_candidates": {k: str(v) for k, v in r.rounding_candidates.items()},
        "waterfall": [{"step": s, "delta": str(d), "cumulative": str(c)} for s, d, c in waterfall(r)],
    }


def waterfall(r: PriceResult) -> list[tuple[str, Decimal, Decimal]]:
    steps: list[tuple[str, Decimal, Decimal]] = []
    cum = Decimal(0)
    with decimal.localcontext(CONTEXT):
        for cat, v in r.by_category().items():
            cum += v
            steps.append((cat.value, v, cum))
        steps.append(("NET (pre-tax)", Decimal(0), cum))
        if r.iehd_bob_per_l is not None:
            cum += r.iehd_bob_per_l
            steps.append(("IEHD", r.iehd_bob_per_l, cum))
        cum += r.vat_bob_per_l
        steps.append(("VAT (IVA)", r.vat_bob_per_l, cum))
    steps.append(("GROSS (unrounded)", Decimal(0), r.gross_unrounded))
    return steps


def mix_json(m: MixResult) -> dict[str, Any]:
    return {
        "book_id": m.book_id, "title": m.title, "claim": m.claim.value,
        "lots": {k: {"volume_l": str(m.lot_volume_l[k]), "net_bob_per_l": str(v)} for k, v in m.lot_net_bob_per_l.items()},
        "domestic": None if m.domestic_bob_per_l is None else {"volume_l": str(m.domestic_volume_l),
                                                               "cost_bob_per_l": str(m.domestic_bob_per_l)},
        "losses_l": str(m.losses_l), "delivered_l": str(m.delivered_l), "total_cost_bob": str(m.total_cost_bob),
        "mix_net_bob_per_l": str(m.mix_net_bob_per_l),
    }


def comparison_json(cid: str, c: Comparison) -> dict[str, Any]:
    return {
        "comparison_id": cid, "baseline": c.baseline, "sheet_ids": list(c.sheet_ids),
        "assumptions": dict(c.assumptions), "claims": {k: v.value for k, v in c.claims.items()},
        "table": {row: {k: str(v) for k, v in vals.items()} for row, vals in c.table.items()},
        "delta_vs_baseline": {row: {k: str(v) for k, v in vals.items()} for row, vals in c.delta_vs_baseline.items()},
    }


def parity_vs_actual(spec: ParityVsActualSpec, r: PriceResult, sheet: CostSheet, book: ActualCostBook,
                     m: MixResult) -> dict[str, Any]:
    if sheet.basis is not PricingBasis.IMPORT_PARITY:
        raise WorksheetError(f"{spec.pair_id}: {sheet.sheet_id} is {sheet.basis.value}, not IMPORT_PARITY")
    with decimal.localcontext(CONTEXT):
        margin = r.by_category().get(CostCategory.MARGIN, Decimal(0))
        parity_acq = r.net_bob_per_l - margin
        gap = m.mix_net_bob_per_l - parity_acq
    exec_fx = sorted({str(lot.sheet.fx.bob_per_usd) for lot in book.lots if lot.sheet.fx is not None})
    return {
        "pair_id": spec.pair_id, "sheet_id": sheet.sheet_id, "book_id": book.book_id, "note": spec.note,
        "parity_fx": None if sheet.fx is None else f"{sheet.fx.kind.value} {sheet.fx.bob_per_usd}",
        "actual_fx": [f"EXECUTABLE {x}" for x in exec_fx],
        "parity_ex_margin_bob_per_l": str(parity_acq), "actual_mix_bob_per_l": str(m.mix_net_bob_per_l),
        "actual_minus_parity_bob_per_l": str(gap), "claim": weakest([r.claim, m.claim]).value,
    }


def run_plan(plan_path: Path, loaded: Loaded) -> dict[str, Any]:
    """Evaluate a plan. Every input is validated before anything is computed or written."""
    try:
        plan = WorksheetPlan.model_validate_json(plan_path.read_bytes())
    except FileNotFoundError as exc:
        raise WorksheetError(f"plan missing: {plan_path}") from exc
    except ValueError as exc:
        raise WorksheetError(f"{plan_path}: {exc}") from exc
    root = plan_path.parent
    sheets = {}
    inputs: dict[str, str] = {}
    for rel in plan.sheets:
        s = load_sheet(root / rel)
        if s.sheet_id in sheets:
            raise WorksheetError(f"duplicate sheet_id {s.sheet_id}")
        sheets[s.sheet_id] = s
        inputs[rel] = sha256_file(root / rel)
    books = {}
    for rel in plan.books:
        b = load_book(root / rel)
        if b.book_id in books:
            raise WorksheetError(f"duplicate book_id {b.book_id}")
        books[b.book_id] = b
        inputs[rel] = sha256_file(root / rel)
    kw = {"instruments": loaded.instruments, "observations": observation_index(loaded.observations),
          "series": loaded.series}
    results = {sid: calculate_reference(s, **kw) for sid, s in sheets.items()}
    comps = []
    for spec in plan.comparisons:
        missing = [i for i in spec.sheet_ids if i not in sheets]
        if missing:
            raise WorksheetError(f"comparison {spec.comparison_id}: unknown sheets {missing}")
        c = compare([results[i] for i in spec.sheet_ids], [sheets[i] for i in spec.sheet_ids])
        comps.append(comparison_json(spec.comparison_id, c) | {"note": spec.note})
    shocks = []
    for spec in plan.shocks:
        if spec.sheet_id not in sheets:
            raise WorksheetError(f"shock {spec.shock_id}: unknown sheet {spec.sheet_id}")
        base = results[spec.sheet_id]
        shocked = calculate_reference(shock(sheets[spec.sheet_id], commodity=spec.commodity, fx=spec.fx,
                                            suffix=spec.shock_id), **kw)
        bc, sc = base.by_category(), shocked.by_category()
        shocks.append({
            "shock_id": spec.shock_id, "sheet_id": spec.sheet_id, "commodity": str(spec.commodity),
            "fx": str(spec.fx), "note": spec.note,
            "by_category_pct": {k.value: str(_pct(sc[k], v)) for k, v in bc.items() if v},
            "net_pct": str(_pct(shocked.net_bob_per_l, base.net_bob_per_l)),
            "gross_pct": str(_pct(shocked.gross_unrounded, base.gross_unrounded)),
            "result": result_json(shocked),
        })
    mixes = {bid: weighted_actual_cost(b, **kw) for bid, b in books.items()}
    pairs = []
    for spec in plan.parity_vs_actual:
        if spec.sheet_id not in sheets or spec.book_id not in books:
            raise WorksheetError(f"parity_vs_actual {spec.pair_id}: unknown sheet or book")
        pairs.append(parity_vs_actual(spec, results[spec.sheet_id], sheets[spec.sheet_id], books[spec.book_id],
                                      mixes[spec.book_id]))
    code = {p.name: sha256_file(p) for p in sorted(Path(__file__).parent.glob("*.py"))}
    instruments_used = sorted({i for s in sheets.values() for i in s.tax_rule.instruments})
    payload = {
        "code": code, "plan": plan.model_dump(mode="json"), "inputs": inputs, "bdpl": __version__,
        "report_schema": REPORT_SCHEMA,
        "instruments": {i: loaded.instruments[i].model_dump(mode="json") for i in instruments_used
                        if i in loaded.instruments},
        # Only the S01 observations actually used (with raw digest and row), so unrelated
        # snapshots in a local raw store do not change the run ID.
        "observations_used": sorted({ln.observation for r in results.values() for ln in r.lines if ln.observation}),
    }
    run_id = sha256_bytes(canonical_json(payload))[:16]
    return {
        "run_id": run_id, "plan_id": plan.plan_id, "title": plan.title, "bdpl_version": __version__,
        "inputs": inputs, "code": code, "observations_used": payload["observations_used"],
        "sheets": [result_json(r) for r in results.values()],
        "books": [mix_json(m) for m in mixes.values()],
        "comparisons": comps, "shocks": shocks, "parity_vs_actual": pairs,
    }


def _md_sheet(r: dict[str, Any]) -> list[str]:
    d = Decimal
    out = [f"### `{r['sheet_id']}` — {r['title']}", "",
           f"Basis **{r['basis']}** · claim **{r['claim']}** (inputs {r['input_claim']}) · rounding **{r['rounding_status']}** · "
           f"tax rule `{r['tax_rule_id']}`", ""]
    if r["fx"]:
        fx = r["fx"]
        out += [f"FX: {fx['kind']} {fx['bob_per_usd']} BOB/USD ({fx['evidence_class']}; {fx['source_ref']})", ""]
    out += ["**Source-to-component table**", "",
            "| Component | Category | As given | Unit | FX | BOB/L | Evidence | Source | Includes / excluded |",
            "|---|---|---:|---|---:|---:|---|---|---|"]
    for ln in r["lines"]:
        extra = ", ".join(ln["includes"]) if ln["includes"] else ""
        if ln["excluded_reason"]:
            extra = f"excluded: {ln['excluded_reason']}"
        src = ln["source_ref"] + (f" ({ln['observation']})" if ln["observation"] else "")
        out.append(f"| {ln['component_id']} | {ln['category']} | {ln['amount_in']} | {ln['unit']} | "
                   f"{ln['fx_applied'] or '—'} | {_q(d(ln['bob_per_l']))} | {ln['evidence_class']} | {src} | {extra} |")
    out += ["", "**Waterfall (BOB/L)**", "", "| Step | Δ | Cumulative |", "|---|---:|---:|"]
    for w in r["waterfall"]:
        delta = "" if d(w["delta"]) == 0 and w["step"].startswith(("NET", "GROSS")) else _q(d(w["delta"]))
        out.append(f"| {w['step']} | {delta} | {_q(d(w['cumulative']))} |")
    rounded = r["gross_rounded"] or "withheld"
    out += ["", f"Gross unrounded {_q(d(r['gross_unrounded']), '0.0000000001')} → rounded **{rounded}** ({r['rounding_status']}).", ""]
    out += [f"- {reason}" for reason in r["reasons"]] + [""]
    return out


def worksheet_markdown(rep: dict[str, Any]) -> str:
    d = Decimal
    lines = [f"# S02 cost worksheet `{rep['run_id']}`", "", rep["title"], "",
             "Research arithmetic, not an official price. Every figure carries its weakest-evidence claim label; "
             "no rounding is an exact regulatory figure unless its status is AUTHORITATIVE.", "",
             "## Sheets", ""]
    for r in rep["sheets"]:
        lines += _md_sheet(r)
    if rep["comparisons"]:
        lines += ["## Standardized comparisons", ""]
    for c in rep["comparisons"]:
        ids = c["sheet_ids"]
        lines += [f"### `{c['comparison_id']}`", "", c["note"], "",
                  f"Identical assumptions: tax `{c['assumptions']['tax_rule']}`, FX {c['assumptions']['fx']}.", "",
                  "| Row (BOB/L) | " + " | ".join(ids) + " | " + " | ".join(f"Δ {i}" for i in ids[1:]) + " |",
                  "|---|" + "---:|" * (2 * len(ids) - 1)]
        for row, vals in c["table"].items():
            cells = [_q(d(vals[i])) for i in ids] + [_q(d(c["delta_vs_baseline"][row][i])) for i in ids[1:]]
            lines.append(f"| {row} | " + " | ".join(cells) + " |")
        lines += ["", "Claims: " + ", ".join(f"{k} {v}" for k, v in c["claims"].items()), ""]
    if rep["shocks"]:
        lines += ["## Shocks", ""]
    for s in rep["shocks"]:
        lines += [f"### `{s['shock_id']}` on `{s['sheet_id']}`: commodity {s['commodity']}, FX {s['fx']}", "", s["note"], "",
                  "| Category | Change % |", "|---|---:|"]
        lines += [f"| {k} | {_q(d(v))} |" for k, v in s["by_category_pct"].items()]
        lines += [f"| NET | {_q(d(s['net_pct']))} |", f"| GROSS | {_q(d(s['gross_pct']))} |", ""]
    if rep["books"]:
        lines += ["## Weighted actual cost", ""]
    for b in rep["books"]:
        lines += [f"### `{b['book_id']}` — {b['title']} (claim {b['claim']})", "",
                  "| Lot | Volume L | Net BOB/L |", "|---|---:|---:|"]
        lines += [f"| {k} | {v['volume_l']} | {_q(d(v['net_bob_per_l']))} |" for k, v in b["lots"].items()]
        if b["domestic"]:
            lines.append(f"| domestic | {b['domestic']['volume_l']} | {_q(d(b['domestic']['cost_bob_per_l']))} |")
        lines += ["", f"Losses {b['losses_l']} L; delivered {b['delivered_l']} L; total {_q(d(b['total_cost_bob']), '0.01')} BOB; "
                  f"**C_mix {_q(d(b['mix_net_bob_per_l']))} BOB/L** (net, pre-tax).", ""]
    if rep["parity_vs_actual"]:
        lines += ["## Import parity versus weighted actual cost", "",
                  "| Pair | Parity ex-margin (FX) | Actual mix (FX) | Actual − parity | Claim |", "|---|---:|---:|---:|---|"]
    for p in rep["parity_vs_actual"]:
        lines.append(f"| {p['pair_id']} | {_q(d(p['parity_ex_margin_bob_per_l']))} ({p['parity_fx']}) | "
                     f"{_q(d(p['actual_mix_bob_per_l']))} ({', '.join(p['actual_fx'])}) | "
                     f"{_q(d(p['actual_minus_parity_bob_per_l']))} | {p['claim']} |")
    if rep["parity_vs_actual"]:
        lines += ["", "Parity is a marginal reference at reference FX; the mix is what the lots cost at executable FX "
                  "plus independently costed domestic supply. Neither is cash paid (S03).", ""]
    return "\n".join(lines) + "\n"


def write_run(rep: dict[str, Any], out_root: Path) -> Path:
    run_dir = out_root / rep["run_id"]
    if run_dir.exists():
        raise WorksheetError(f"worksheet {rep['run_id']} already recorded at {run_dir}")
    full = rep | {"generated_at": datetime.now(UTC).isoformat(timespec="seconds")}
    files = {
        "report.json": (json.dumps(full, indent=2, sort_keys=True) + "\n").encode(),
        "WORKSHEET.md": worksheet_markdown(rep).encode(),
    }
    sums = "".join(f"{sha256_bytes(b)}  {n}\n" for n, b in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir


__all__ = ["DEFAULT_PLAN", "PricingError", "WorksheetError", "WorksheetPlan", "run_plan", "worksheet_markdown",
           "write_run", "load_sheet", "load_book", "result_json"]
