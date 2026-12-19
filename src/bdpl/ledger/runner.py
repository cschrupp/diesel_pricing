"""S03 ledger plan: S02 prices + realized event tapes → immutable run record.

Outputs (R2 §S03 "Out"): cash ladder, NAV, outstanding claims, fiscal bridge and the full
per-event audit, as ``report.json`` (exact decimals as strings), ``LEDGER.md``,
``journal.csv`` and ``SHA256SUMS`` in a digest-named directory that is never overwritten.
"""

from __future__ import annotations

import csv
import io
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
from bdpl.ledger.contracts import EventTape, Sale
from bdpl.ledger.engine import SettlementError, settle
from bdpl.ledger.reports import report
from bdpl.pricing.contracts import _Frozen
from bdpl.pricing.engine import calculate_reference, observation_index
from bdpl.pricing.worksheet import load_sheet

DEFAULT_PLAN = Path("experiments/s03/ledger.json")
REPORT_SCHEMA = 1


class LedgerPlan(_Frozen):
    schema_version: int = 1
    plan_id: Ident
    title: str
    price_sheets: tuple[str, ...] = ()  # S02 CostSheet files, referenced by sheet_id in SALE.cost_ref
    tapes: tuple[str, ...] = Field(min_length=1)


class LedgerError(ValueError):
    pass


def load_tape(path: Path) -> EventTape:
    try:
        return EventTape.model_validate_json(path.read_bytes())
    except FileNotFoundError as exc:
        raise LedgerError(f"tape missing: {path}") from exc
    except ValueError as exc:
        raise LedgerError(f"{path}: {exc}") from exc


def _prices(paths: list[Path], loaded: Loaded) -> tuple[dict, dict, dict, list[str], list[str]]:
    kw = {"instruments": loaded.instruments, "observations": observation_index(loaded.observations),
          "series": loaded.series}
    prices, vat, sheets = {}, {}, {}
    for p in paths:
        s = load_sheet(p)
        if s.sheet_id in sheets:
            raise LedgerError(f"duplicate sheet_id {s.sheet_id}")
        sheets[s.sheet_id] = s
        prices[s.sheet_id] = calculate_reference(s, **kw)
        vat[s.sheet_id] = s.tax_rule.vat_rate
    instruments = sorted({i for s in sheets.values() for i in s.tax_rule.instruments})
    obs = sorted({ln.observation for r in prices.values() for ln in r.lines if ln.observation})
    return prices, vat, sheets, instruments, obs


def run_tape(tape: EventTape, prices: dict | None = None, vat: dict | None = None) -> dict[str, Any]:
    missing = sorted({e.cost_ref for e in tape.events if isinstance(e, Sale) and e.cost_ref
                      and e.cost_ref not in (prices or {})})
    if missing:
        raise SettlementError([f"{tape.tape_id}: unknown S02 cost_ref {missing}"])
    return report(settle(tape, prices, vat))


def run_plan(plan_path: Path, loaded: Loaded) -> dict[str, Any]:
    """Evaluate a plan. Every input is validated before anything is settled or written."""
    try:
        plan = LedgerPlan.model_validate_json(plan_path.read_bytes())
    except FileNotFoundError as exc:
        raise LedgerError(f"plan missing: {plan_path}") from exc
    except ValueError as exc:
        raise LedgerError(f"{plan_path}: {exc}") from exc
    root = plan_path.parent
    inputs: dict[str, str] = {}
    for rel in (*plan.price_sheets, *plan.tapes):
        if not (root / rel).is_file():
            raise LedgerError(f"input missing: {rel}")
        inputs[rel] = sha256_file(root / rel)
    prices, vat, _, instruments, obs = _prices([root / r for r in plan.price_sheets], loaded)
    tapes = [load_tape(root / r) for r in plan.tapes]
    if len({t.tape_id for t in tapes}) != len(tapes):
        raise LedgerError("duplicate tape_id")
    books = [run_tape(t, prices, vat) for t in tapes]
    pkg = Path(__file__).parent
    code = {f"ledger/{p.name}": sha256_file(p) for p in sorted(pkg.glob("*.py"))}
    code |= {f"pricing/{p.name}": sha256_file(p) for p in sorted((pkg.parent / "pricing").glob("*.py"))}
    payload = {
        "code": code, "plan": plan.model_dump(mode="json"), "inputs": inputs, "bdpl": __version__,
        "report_schema": REPORT_SCHEMA,
        "instruments": {i: loaded.instruments[i].model_dump(mode="json") for i in instruments if i in loaded.instruments},
        "observations_used": obs,
    }
    run_id = sha256_bytes(canonical_json(payload))[:16]
    return {
        "run_id": run_id, "plan_id": plan.plan_id, "title": plan.title, "bdpl_version": __version__,
        "status": "PASS" if all(b["status"] == "PASS" for b in books) else "FAIL",
        "inputs": inputs, "code": code, "observations_used": obs,
        "prices": {sid: {"net_bob_per_l": str(r.net_bob_per_l), "vat_rate": str(vat[sid]), "claim": r.claim.value,
                         "basis": r.basis} for sid, r in prices.items()},
        "books": books,
    }


# --------------------------------------------------------------------------- rendering


def _q(v: str | Decimal | None, places: str = "0.01") -> str:
    if v is None:
        return "—"
    return f"{Decimal(v).quantize(Decimal(places)):,}"


def _book_md(b: dict[str, Any]) -> list[str]:
    out = [f"## `{b['tape_id']}` — {b['title']}", "",
           f"Status **{b['status']}** · claim **{b['claim']}** · {b['start']} to {b['end']}", "",
           "**Identity checks**", "", "| Check | Result | Detail |", "|---|---|---|"]
    out += [f"| {c['id']} | {'PASS' if c['passed'] else 'FAIL'} | {c['detail']} |" for c in b["checks"]]
    out += ["", "**Per-event audit**", "", "| Event | Date | Type | Status | Entries | Reasons / detail |",
            "|---|---|---|---|---|---|"]
    for a in b["audit"]:
        extra = "; ".join(a["reasons"]) or ", ".join(f"{k}={v}" for k, v in a["detail"].items())
        out.append(f"| {a['event_id']} | {a['on']} | {a['type']} | {a['status']} | {' '.join(a['entries'])} | {extra} |")
    if b["sales"]:
        out += ["", "**Sales and claims** (J = q × (P − T − C); + owed to the fund)", "",
                "| Sale | Litres | P | T | C | Levy (inside J) | J | Cost source |", "|---|---:|---:|---:|---:|---:|---:|---|"]
        out += [f"| {s['event_id']} | {_q(s['litres'], '1')} | {s['pump_price']} | {_q(s['vat_per_l'], '0.0001')} | "
                f"{_q(s['compensated_cost'], '0.0001')} | {_q(s['levy_part'])} | {_q(s['claim_j'])} | {s['cost_source']} |"
                for s in b["sales"]]
    out += ["", "**Obligations** (state and days outstanding at tape end; shortfall history kept)", "",
            "| Obligation | Debtor → creditor | Ccy | Amount | Paid | Outstanding | Due | State | Days past due | "
            "Shortfall days (first) | Max shortfall |", "|---|---|---|---:|---:|---:|---|---|---:|---|---:|"]
    for o in b["obligations"]:
        out.append(f"| {o['obligation_id']} | {o['debtor']} → {o['creditor']} | {o['currency']} | {_q(o['amount'])} | "
                   f"{_q(o['paid'])} | {_q(o['outstanding'])} | {o['due_on']} | {o['state']} | {o['days_outstanding']} | "
                   f"{o['shortfall_days']} ({o['first_shortfall_on'] or '—'}) | {_q(o['max_shortfall'])} |")
    out += ["", "**Daily cash ladder, fund** (days with movement)", "",
            "| Day | Ccy | Open | Receipts | Payments | Conv in | Conv out | External | Encumber | Release | Close | "
            "Collateral | Arrears | Credit |", "|---|---|" + "---:|" * 12]
    for r in b["cash_ladder"]:
        moved = any(Decimal(r[k]) for k in ("receipt", "payment", "conversion_in", "conversion_out", "external_funding",
                                            "encumber", "release")) or Decimal(r["arrears"])
        if r["entity"] == "FUND" and moved:
            out.append(f"| {r['on']} | {r['currency']} | {_q(r['open'])} | {_q(r['receipt'])} | {_q(r['payment'])} | "
                       f"{_q(r['conversion_in'])} | {_q(r['conversion_out'])} | {_q(r['external_funding'])} | "
                       f"{_q(r['encumber'])} | {_q(r['release'])} | {_q(r['close'])} | {_q(r['collateral'])} | "
                       f"{_q(r['arrears'])} | {_q(r['credit_drawn'])} |")
    out += ["", "**Month-end versus intramonth** (a positive month end must not hide a day in arrears)", "",
            "| Month | Entity | Month-end NAV (BOB) | Min cash BOB | Min cash USD | Days in arrears (first) | "
            "Max arrears BOB | Max arrears USD | Month end alone hides it |", "|---|---|---:|---:|---:|---|---:|---:|---|"]
    for m in b["monthly"]:
        for e, r in m["entities"].items():
            out.append(f"| {m['month']} | {e} | {_q(r['month_end_nav_bob'])} | {_q(r['min_cash_bob'])} | "
                       f"{_q(r['min_cash_usd'])} | {r['days_with_arrears']} ({r['first_arrears_day'] or '—'}) | "
                       f"{_q(r['max_arrears_bob'])} | {_q(r['max_arrears_usd'])} | "
                       f"{'**yes**' if r['hidden_by_month_end'] else 'no'} |")
    out += ["", "**Fund USD ladder**", "", "| As of | Unrestricted | Encumbered | Credit headroom | Past due | Due ≤30d "
            "(gap) | Due ≤90d (gap) |", "|---|---:|---:|---:|---:|---:|---:|"]
    for u in b["usd_ladder"]:
        out.append(f"| {u['on']} | {_q(u['unrestricted_usd'])} | {_q(u['encumbered_usd'])} | "
                   f"{_q(u['credit_headroom_usd'])} | {_q(u['past_due']['due_usd'])} | {_q(u['next_30d']['due_usd'])} "
                   f"({_q(u['next_30d']['gap_usd'])}) | {_q(u['next_90d']['due_usd'])} ({_q(u['next_90d']['gap_usd'])}) |")
    if b["valuations"]:
        out += ["", "**Valuation memos** (not cash)", "", "| Day | Entity | USD position | Rate | Unrealized BOB |",
                "|---|---|---:|---|---:|"]
        out += [f"| {v['on']} | {v['entity']} | {_q(v['usd_net_position'])} | {v['old_rate']} → {v['new_rate']} | "
                f"{_q(v['unrealized_gain_bob'])} |" for v in b["valuations"]]
    fb = b["fiscal_bridge"]
    vat, fund = fb["vat"], fb["fund"]
    out += ["", "**Fiscal bridge**", "", "| Line | BOB |", "|---|---:|",
            f"| Gross output VAT (model) | {_q(vat['gross_output_vat_model'])} |",
            f"| − input credits accrued | {_q(vat['input_credits_accrued'])} |",
            f"| = net VAT accrued (treasury) | {_q(vat['net_vat_accrued_treasury'])} |",
            f"| net VAT declared | {_q(vat['net_vat_declared'])} |",
            f"| credit carried forward | {_q(vat['credit_carried_forward'])} |",
            f"| output VAT not yet declared | {_q(vat['undeclared_output_vat'])} |",
            f"| **cash collected by treasury** | **{_q(vat['cash_collected_by_treasury'])}** |",
            f"| tax receivable outstanding | {_q(vat['receivable_outstanding'])} |",
            f"| Fund net settlement Σ J | {_q(fund['net_settlement_sum_j'])} |",
            f"| of which levy (inside J, not received twice) | {_q(fund['levy_inside_j'])} |",
            f"| Fund interest cost | {_q(fund['interest_cost'])} |",
            f"| Fund FX fees | {_q(fund['fx_fees_bob'])} |", ""]
    if fund["closure"]:
        out += [f"Reserve closed {fund['closure']['on']}: " + ", ".join(
            f"{k}={v}" for k, v in fund["closure"].items() if k not in ("on", "event_id")), ""]
    bs = b["balance_sheet"]
    out += [f"NAV at mark {bs['mark']}: " + ", ".join(f"{e} {_q(bs[e]['nav_bob_at_mark'])}" for e in
                                                       ("FUND", "IMPORTER", "TREASURY"))
            + f"; consolidated {_q(bs['CONSOLIDATED_NAV_BOB'])} BOB.", ""]
    return out


def ledger_markdown(rep: dict[str, Any]) -> str:
    lines = [f"# S03 settlement ledger `{rep['run_id']}`", "", rep["title"], "",
             f"Overall status **{rep['status']}**. Research bookkeeping on synthetic or reported inputs, not an "
             "official fiscal account. Amounts are exact decimals, displayed to two places; nothing is rounded to "
             "cents in the books.", "", "S02 prices used:", ""]
    lines += [f"- `{k}`: net {v['net_bob_per_l']} BOB/L, VAT rate {v['vat_rate']}, {v['basis']}, claim {v['claim']}"
              for k, v in rep["prices"].items()] + [""]
    for b in rep["books"]:
        lines += _book_md(b)
    return "\n".join(lines) + "\n"


def journal_csv(rep: dict[str, Any]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["tape_id", "entry_id", "on", "event_id", "kind", "entity", "account", "currency", "amount", "flow"])
    for b in rep["books"]:
        for je in b["journal"]:
            for p in je["postings"]:
                w.writerow([b["tape_id"], je["entry_id"], je["on"], je["event_id"], je["kind"], p["entity"],
                            p["account"], p["currency"], p["amount"], p["flow"] or ""])
    return buf.getvalue()


def write_run(rep: dict[str, Any], out_root: Path) -> Path:
    run_dir = out_root / rep["run_id"]
    if run_dir.exists():
        raise LedgerError(f"ledger run {rep['run_id']} already recorded at {run_dir}")
    full = rep | {"generated_at": datetime.now(UTC).isoformat(timespec="seconds")}
    files = {
        "report.json": (json.dumps(full, indent=2, sort_keys=True) + "\n").encode(),
        "LEDGER.md": ledger_markdown(rep).encode(),
        "journal.csv": journal_csv(rep).encode(),
    }
    sums = "".join(f"{sha256_bytes(b)}  {n}\n" for n, b in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir


__all__ = ["DEFAULT_PLAN", "LedgerError", "LedgerPlan", "journal_csv", "ledger_markdown", "load_tape", "run_plan",
           "run_tape", "write_run"]
