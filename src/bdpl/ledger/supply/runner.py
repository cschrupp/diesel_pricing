"""S04 supply plan: supply tapes → immutable run record.

Outputs (R2 §S04 "Out"): supply availability and unmet demand with cash failure causes, as
``report.json`` (exact decimals as strings), ``SUPPLY.md``, ``days.csv`` and ``SHA256SUMS`` in a
digest-named directory that is never overwritten.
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
from bdpl.data.contracts import Ident
from bdpl.ledger.supply.contracts import SupplyTape
from bdpl.ledger.supply.engine import simulate
from bdpl.ledger.supply.reports import report
from bdpl.pricing.contracts import _Frozen

DEFAULT_PLAN = Path("experiments/s04/supply.json")
REPORT_SCHEMA = 1


class SupplyPlan(_Frozen):
    schema_version: int = 1
    plan_id: Ident
    title: str
    tapes: tuple[str, ...] = Field(min_length=1)


class SupplyRunError(ValueError):
    pass


def load_tape(path: Path) -> SupplyTape:
    try:
        return SupplyTape.model_validate_json(path.read_bytes())
    except FileNotFoundError as exc:
        raise SupplyRunError(f"tape missing: {path}") from exc
    except ValueError as exc:
        raise SupplyRunError(f"{path}: {exc}") from exc


def run_tape(tape: SupplyTape) -> dict[str, Any]:
    return report(simulate(tape))


def code_digests() -> dict[str, str]:
    pkg = Path(__file__).parent
    code = {f"ledger/supply/{p.name}": sha256_file(p) for p in sorted(pkg.glob("*.py"))}
    for sub, name in (("pricing", "contracts.py"), ("pricing", "engine.py"), ("data", "contracts.py")):
        p = pkg.parent.parent / sub / name
        code[f"{sub}/{name}"] = sha256_file(p)
    return code


def run_plan(plan_path: Path) -> dict[str, Any]:
    """Evaluate a plan. Every tape is validated before anything is simulated or written."""
    try:
        plan = SupplyPlan.model_validate_json(plan_path.read_bytes())
    except FileNotFoundError as exc:
        raise SupplyRunError(f"plan missing: {plan_path}") from exc
    except ValueError as exc:
        raise SupplyRunError(f"{plan_path}: {exc}") from exc
    root = plan_path.parent
    inputs: dict[str, str] = {}
    for rel in plan.tapes:
        if not (root / rel).is_file():
            raise SupplyRunError(f"input missing: {rel}")
        inputs[rel] = sha256_file(root / rel)
    tapes = [load_tape(root / r) for r in plan.tapes]
    if len({t.tape_id for t in tapes}) != len(tapes):
        raise SupplyRunError("duplicate tape_id")
    books = [run_tape(t) for t in tapes]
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


def _q(v: str | Decimal | None, places: str = "1") -> str:
    if v is None:
        return "—"
    return f"{Decimal(v).quantize(Decimal(places)):,}"


def _book_md(b: dict[str, Any]) -> list[str]:
    s = b["summary"]
    sv, vol, fx, ca, cash = s["service"], s["volumes"], s["fx"], s["causes"], s["cash"]
    out = [f"## `{b['tape_id']}` — {b['title']}", "",
           f"Status **{b['status']}** · claim **{b['claim']}** · {b['start']} to {b['end']} · storage "
           f"{_q(b['storage_capacity_l'])} L · rationing {b['rationing']}", "",
           "**Identity checks**", "", "| Check | Result | Detail |", "|---|---|---|"]
    out += [f"| {c['id']} | {'PASS' if c['passed'] else 'FAIL'} | {c['detail']} |" for c in b["checks"]]
    out += ["", "**Service** (national aggregate)", "", "| Measure | Value |", "|---|---:|",
            f"| Requested litres | {_q(sv['requested_l'])} |", f"| Sold | {_q(sv['sold_l'])} |",
            f"| **Unserved** | **{_q(sv['unserved_l'])}** |", f"| Service ratio | {sv['service_ratio'] or '— (no demand)'} |",
            f"| Eligible requested / sold / unserved | {_q(sv['eligible_requested_l'])} / {_q(sv['eligible_sold_l'])} / "
            f"{_q(sv['eligible_unserved_l'])} |",
            f"| Stockout days (first, longest run) | {sv['stockout_days']} ({sv['first_stockout'] or '—'}, "
            f"{sv['longest_stockout_run_days']}) |", f"| Zero-demand days | {sv['zero_demand_days']} |", "",
            "**Volumes**", "", "| Line | Litres |", "|---|---:|",
            f"| Opening stock | {_q(vol['opening_stock_l'])} |",
            f"| Imports ordered | {_q(vol['imports_ordered_l'])} |",
            f"| accepted on arrival | {_q(vol['imports_arrived_accepted_l'])} |",
            f"| discharged into storage | {_q(vol['imports_discharged_l'])} |",
            f"| waiting for storage | {_q(vol['imports_awaiting_discharge_l'])} |",
            f"| rejected / defaulted / not arrived | {_q(vol['imports_rejected_l'])} / "
            f"{_q(vol['imports_defaulted_l'])} / {_q(vol['imports_not_arrived_l'])} |",
            f"| Domestic output (curtailed) | {_q(vol['domestic_output_l'])} ({_q(vol['domestic_curtailed_l'])}) |",
            f"| Losses | {_q(vol['losses_l'])} |", f"| Closing stock | {_q(vol['closing_stock_l'])} |",
            f"| Sold imported / domestic | {_q(vol['sold_by_origin_l']['IMPORTED'])} / "
            f"{_q(vol['sold_by_origin_l']['DOMESTIC'])} |",
            f"| Eligible sold imported / domestic | {_q(vol['eligible_sold_by_origin_l']['IMPORTED'])} / "
            f"{_q(vol['eligible_sold_by_origin_l']['DOMESTIC'])} |", "",
            "**USD availability and cash failure causes**", "", "| Measure | Value |", "|---|---:|",
            f"| Days FX frozen | {fx['days_frozen']} |", f"| USD bought | {_q(fx['usd_bought'], '0.01')} |",
            f"| Days with a USD gap (max gap) | {fx['days_with_usd_gap']} ({_q(fx['max_usd_gap'], '0.01')}) |",
            f"| Gap days when BOB on hand would have bought the gap | {fx['days_usd_gap_with_bob_to_cover']} |",
            f"| Largest BOB balance on a gap day | {_q(fx['max_bob_on_a_gap_day'], '0.01')} |"]
    out += [f"| Obligation-days short: {k} | {v} |" for k, v in ca["obligation_days_short_by_cause"].items()]
    out += [f"| Lot wait days: {k} | {v} |" for k, v in ca["lot_wait_days_by_cause"].items()]
    out += [f"| Stockout days with a late lot: {k} | {v} |" for k, v in ca["stockout_days_with_late_lot_by_cause"].items()]
    out += ["", f"_{ca['note']}_", "", "**Cargo lots**", "",
            "| Lot | Route | Term | Litres | USD | Planned arrival | Arrived | Delay d | State | Paid | Claim open | "
            "Wait days |", "|---|---|---|---:|---:|---|---|---:|---|---:|---:|---|"]
    for x in b["lots"]:
        out.append(f"| {x['lot_id']} | {x['route']} | {x['term']} | {_q(x['litres'])} | {_q(x['value_usd'], '0.01')} | "
                   f"{x['planned_arrival']} | {x['arrived_on'] or '—'} | "
                   f"{'—' if x['arrival_delay_days'] is None else x['arrival_delay_days']} | {x['state']} | "
                   f"{_q(x['paid_usd'], '0.01')} | {_q(x['claim_open_usd'], '0.01')} | "
                   f"{', '.join(f'{k} {v}' for k, v in x['wait_days'].items()) or '—'} |")
    out += ["", "**Daily supply** (litres)", "",
            "| Day | Open | Discharged | Domestic | Lost | Requested | Sold | Unserved | Eligible unserved | Close | "
            "Cover d | USD gap | BOB cash | Late lots |", "|---|" + "---:|" * 12 + "---|"]
    for d in b["days"]:
        late = ", ".join(f"{x['lot_id']} ({'/'.join(x['causes']) or 'on plan'})" for x in d["late_lots"]) or "—"
        out.append(f"| {d['on']} | {_q(d['open_l'])} | {_q(d['discharged_l'])} | {_q(d['domestic_l'])} | "
                   f"{_q(d['lost_l'])} | {_q(d['requested_l'])} | {_q(d['sold_l'])} | {_q(d['unserved_l'])} | "
                   f"{_q(d['eligible_unserved_l'])} | {_q(d['close_l'])} | {d['days_of_cover'] or '—'} | "
                   f"{_q(d['usd_gap'], '0.01')} | {_q(d['cash_bob'], '0.01')} | {late} |")
    out += ["", f"End cash: {_q(cash['cash_bob'], '0.01')} BOB, {_q(cash['cash_usd'], '0.01')} USD; open supplier "
            f"claims {_q(cash['supplier_claims_open_usd'], '0.01')} USD; import invoices outstanding "
            f"{_q(cash['import_invoices_outstanding_usd'], '0.01')} USD; domestic payable "
            f"{_q(cash['domestic_payable_outstanding_bob'], '0.01')} BOB; unpaid prepayments "
            f"{_q(cash['prepayments_unpaid_usd'], '0.01')} USD.", ""]
    rej = [a for a in b["audit"] if a["status"] != "POSTED"]
    if rej:
        out += ["**Rejected events**", ""] + [f"- `{a['event_id']}` {a['on']} {a['type']}: {'; '.join(a['reasons'])}"
                                              for a in rej] + [""]
    return out


def supply_markdown(rep: dict[str, Any]) -> str:
    lines = [f"# S04 supply and FX constraint `{rep['run_id']}`", "", rep["title"], "",
             f"Overall status **{rep['status']}**. National aggregate research model on synthetic or scenario "
             "inputs, not an operational supply plan. Litres and amounts are exact decimals, shown rounded.", ""]
    for b in rep["books"]:
        lines += _book_md(b)
    return "\n".join(lines) + "\n"


_DAY_COLS = ["on", "open_l", "arrived_l", "discharged_l", "domestic_l", "domestic_curtailed_l", "lost_l", "requested_l",
             "sold_l", "unserved_l", "eligible_requested_l", "eligible_sold_l", "eligible_unserved_l", "close_l",
             "awaiting_discharge_l", "imported_sold_l", "domestic_sold_l", "receipts_bob", "cash_bob", "cash_usd",
             "fx_rate", "fx_quota_usd", "fx_frozen", "usd_due", "usd_bought", "usd_gap", "bob_covers_usd_gap"]


def days_csv(rep: dict[str, Any]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["tape_id", *_DAY_COLS])
    for b in rep["books"]:
        for d in b["days"]:
            w.writerow([b["tape_id"], *("" if d[c] is None else d[c] for c in _DAY_COLS)])
    return buf.getvalue()


def write_run(rep: dict[str, Any], out_root: Path) -> Path:
    run_dir = out_root / rep["run_id"]
    if run_dir.exists():
        raise SupplyRunError(f"supply run {rep['run_id']} already recorded at {run_dir}")
    full = rep | {"generated_at": datetime.now(UTC).isoformat(timespec="seconds")}
    files = {
        "report.json": (json.dumps(full, indent=2, sort_keys=True) + "\n").encode(),
        "SUPPLY.md": supply_markdown(rep).encode(),
        "days.csv": days_csv(rep).encode(),
    }
    sums = "".join(f"{sha256_bytes(b)}  {n}\n" for n, b in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir


__all__ = ["DEFAULT_PLAN", "SupplyPlan", "SupplyRunError", "days_csv", "load_tape", "run_plan", "run_tape",
           "supply_markdown", "write_run"]
