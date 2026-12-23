"""S09 plan → immutable run record.

A digest-named directory, never overwritten: ``report.json``, ``HEDGE.md`` (readable), ``programmes.csv``
(one row per condition or crisis, rule and programme), ``traces.csv`` (stress tapes month by month),
``quotes.csv`` and ``SHA256SUMS``.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from bdpl import __version__
from bdpl.baseline.custody import canonical_json, sha256_bytes, sha256_file, write_immutable
from bdpl.geo.runner import GeoRunError, code_digests as geo_code, geo, load_plan as load_geo
from bdpl.hedge import quotes as hq
from bdpl.hedge.account import AccountError, balance, peak_need, run_tape
from bdpl.hedge.contracts import Fund, HedgePlan, HedgeTape, Transfer
from bdpl.hedge.experiment import Lab, run_all
from bdpl.hedge.reports import checks, hedge_markdown, programme_rows
from bdpl.risk.runner import RiskRunError, _csv, _rounded, context, load_plan as load_risk

DEFAULT_PLAN = Path("experiments/s09/hedge.json")
REPORT_SCHEMA = 1


class HedgeRunError(ValueError):
    pass


def load_plan(path: Path) -> HedgePlan:
    try:
        return HedgePlan.model_validate_json(path.read_bytes())
    except (OSError, ValueError) as exc:
        raise HedgeRunError(f"{path}: {exc}") from exc


def load_tape(path: Path) -> HedgeTape:
    try:
        return HedgeTape.model_validate_json(path.read_bytes())
    except (OSError, ValueError) as exc:
        raise HedgeRunError(f"{path}: {exc}") from exc


def lab(plan: HedgePlan) -> tuple[Lab, dict[str, str]]:
    """Validate every input before anything runs."""
    file = Path(plan.benchmark_file)
    try:
        if sha256_file(file) != plan.benchmark_sha256:
            raise HedgeRunError(f"{file}: SHA-256 differs from the plan")
        risk, digests = context(load_risk(Path(plan.base_plan)))
        g, _ = geo(load_geo(Path(plan.geo_plan)))
        b = hq.basis(file, risk.history)
        longest = max((p.mandate.months_ahead for p in plan.programmes if p.mandate), default=1)
        q = hq.build(risk.plan.condition(plan.base_condition), risk.plan.start, risk.history, b, risk.book, plan.quotes.paths, plan.quotes.windows, longest)
        out = Lab(plan, risk, g, b, q)
        out.arms
        for c in plan.conditions:
            risk.plan.condition(c)
    except (OSError, RiskRunError, GeoRunError, hq.QuoteError, KeyError, StopIteration) as exc:
        raise HedgeRunError(f"{type(exc).__name__}: {exc}") from exc
    return out, digests


def code_digests() -> dict[str, str]:
    src = Path(__file__).parents[1]
    return geo_code() | {f"hedge/{p.name}": sha256_file(p) for p in sorted((src / "hedge").glob("*.py"))}


def identity(plan_path: Path) -> tuple[str, dict[str, str], dict[str, str]]:
    plan = load_plan(plan_path)
    _, digests = lab(plan)
    g = load_geo(Path(plan.geo_plan))
    code = code_digests()
    inputs = digests | {f"base:{plan.base_plan}": sha256_file(Path(plan.base_plan)), f"geo:{plan.geo_plan}": sha256_file(Path(plan.geo_plan)),
                        f"crude:{g.crude_file}": g.crude_sha256, f"benchmark:{plan.benchmark_file}": plan.benchmark_sha256}
    inputs |= {f"tape:{t}": sha256_file(Path(t)) for t in plan.hand_tapes}
    payload = {"code": code, "plan": plan.model_dump(mode="json"), "inputs": inputs, "bdpl": __version__, "report_schema": REPORT_SCHEMA}
    return sha256_bytes(canonical_json(payload))[:16], inputs, code


def tape_report(tape: HedgeTape, *, full: bool = False) -> dict[str, Any]:
    """One account tape, settled exactly."""
    try:
        a = run_tape(tape)
        trial = balance(a)
    except AccountError as exc:
        raise HedgeRunError(f"{tape.tape_id}: {exc}") from exc
    s = lambda x: format(Decimal(x), "f")
    last = a.days[-1]
    asked = [(e.on, e.usd if isinstance(e, Fund) else -e.usd) for e in tape.events if isinstance(e, (Fund, Transfer))]
    out: dict[str, Any] = {"tape_id": tape.tape_id, "title": tape.title, "capital_and_transfers_net_usd": s(sum(x for _, x in asked)),
                           "opening_usd_that_transfers_needed": s(peak_need(asked)), "final": {k: s(getattr(last, k)) for k in ("cash", "collateral", "receivable", "unpaid", "debt",
                                                                                                             "interest_due")},
                           "lowest_cash_usd": s(min(d.cash for d in a.days)), "highest_collateral_usd": s(max(d.collateral for d in a.days)),
                           "highest_unpaid_usd": s(max(d.unpaid for d in a.days)), "highest_debt_usd": s(max(d.debt for d in a.days)),
                           "trial_balance": {f"{acc.value}.{cur}": s(x) for (acc, cur), x in sorted(trial.items()) if x},
                           "settlements": [{"trade_id": x.trade_id, "covers": x.covers.isoformat(), "litres": s(x.litres), "benchmark": s(x.benchmark),
                                            "payoff_usd": s(x.payoff_usd), "paid_on": x.paid_on.isoformat(), "how": x.how} for x in a.settlements],
                           "notes": a.notes, "journal_entries": len(a.journal)}
    if full:
        out["journal"] = [{"on": e.on.isoformat(), "ref": e.ref, "what": e.what, "legs": [[acc.value, cur, s(x)] for acc, cur, x in e.legs]} for e in a.journal]
    return out


def run_plan(plan_path: Path) -> dict[str, Any]:
    plan = load_plan(plan_path)
    x, _ = lab(plan)
    run_id, inputs, code = identity(plan_path)
    start = x.risk.plan.start
    above = max((p.mandate.call_above for p in plan.programmes if p.mandate), default=0.0)
    loading = max((p.mandate.loading for p in plan.programmes if p.mandate and p.programme_id == "CALL_6M"), default=0.0)
    rep: dict[str, Any] = {"run_id": run_id, "plan_id": plan.plan_id, "title": plan.title, "bdpl_version": __version__, "inputs": inputs, "code": code,
                           "plan": plan.model_dump(mode="json"), "arms": {a.arm_id: a.title for a in x.arms},
                           "programmes": {p.programme_id: p.title for p in plan.programmes}, "capital_bob": float(x.capital_bob),
                           "basis": {"now": x.basis.now, "mean": float(x.basis.ratio.mean()), "lowest": float(x.basis.ratio.min()), "highest": float(x.basis.ratio.max()),
                                     "lowest_month": x.basis.months[int(x.basis.ratio.argmin())].isoformat(),
                                     "highest_month": x.basis.months[int(x.basis.ratio.argmax())].isoformat(), "months": len(x.basis.months),
                                     "effectiveness": hq.effectiveness(x.basis, x.risk.history)},
                           "quotes": hq.table(x.quotes, start.diesel_usd_per_l, loading, above),
                           "levy_that_raises_the_same_bob_per_l": float(x.capital_bob) / (start.litres_per_day * 30.4375 * plan.months * (1 - float(x.risk.plan.tax_rule.vat_rate))),
                           "hand_tapes": [tape_report(load_tape(Path(t))) for t in plan.hand_tapes]}
    rep |= run_all(x)
    rep["checks"] = checks(rep)
    rep["status"] = "PASS" if all(c["passed"] for c in rep["checks"]) else "FAIL"
    return _rounded(rep)


def write_run(rep: dict[str, Any], out_root: Path) -> Path:
    run_dir = out_root / rep["run_id"]
    if run_dir.exists():
        raise HedgeRunError(f"hedge run {rep['run_id']} already recorded at {run_dir}")
    groups = ("stress", "paths", "geo_checks")
    traces = [{"source": k, "name": r.get("name") or r["case_id"], "arm_id": r["arm_id"], "programme_id": r["programme_id"]} | m for k in ("stress", "geo_checks") for r in rep[k]
              for m in r["monthly"]]
    stored = rep | {k: [{a: b for a, b in r.items() if a != "monthly"} for r in rep[k]] for k in groups}
    files = {"report.json": (json.dumps(stored | {"generated_at": datetime.now(UTC).isoformat(timespec="seconds")}, sort_keys=True, indent=1) + "\n").encode(),
             "HEDGE.md": hedge_markdown(rep).encode(), "programmes.csv": _csv(programme_rows(rep)), "traces.csv": _csv(traces), "quotes.csv": _csv(rep["quotes"])}
    sums = "".join(f"{sha256_bytes(b)}  {n}\n" for n, b in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir


__all__ = ["DEFAULT_PLAN", "HedgeRunError", "code_digests", "identity", "lab", "load_plan", "load_tape", "run_plan", "tape_report", "write_run"]
