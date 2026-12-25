"""Plan -> immutable run record: ``report.json``, ``TODAY_DOLLAR.md``, ``rules.csv`` and ``SHA256SUMS``."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from bdpl import __version__
from bdpl.baseline.custody import (
    canonical_json,
    sha256_bytes,
    sha256_file,
    write_immutable,
)
from bdpl.dollar import kernel as dollar_kernel
from bdpl.dollar import runner as dollar_runner
from bdpl.frontier.kernel import Fund
from bdpl.planning import experiment as planning
from bdpl.planning.kernel import Around
from bdpl.risk.runner import _csv, _rounded
from bdpl.today import runner as today_runner
from bdpl.today.experiment import case_ids, judge
from bdpl.today.link import Link
from bdpl.today.paths import monthly_costs
from bdpl.today.reports import rule_rows
from bdpl.today_dollar import experiment as e
from bdpl.today_dollar.contracts import HeldRule, Plan
from bdpl.today_dollar.kernel import simulate
from bdpl.today_dollar.reports import markdown

DEFAULT_PLAN = Path("experiments/today_dollar/today_dollar.json")


class TodayDollarError(ValueError):
    pass


def load_plan(path: Path) -> Plan:
    try:
        return Plan.model_validate_json(path.read_bytes())
    except (OSError, ValueError) as exc:
        raise TodayDollarError(f"{path}: {exc}") from exc


def bench(plan: Plan, **change: Any) -> tuple[e.Bench, dict[str, str]]:
    """``change``: fields of the plan of today's rule, for tests and trials on other futures."""
    old = today_runner.load_plan(Path(plan.today_plan)).model_copy(update=change)
    like = {r.rule_id: r for r in old.rules}
    held = tuple(HeldRule(**(like[f.like].model_dump() | {"rule_id": f.rule_id, "title": f.title, "holding": f.holding})) for f in plan.funds)
    b, digests = today_runner.bench(old.model_copy(update={"rules": (like[old.comparator], *held)}))
    holdings = {h.holding_id: h for h in dollar_runner.load_plan(Path(plan.dollar_plan)).holdings}
    if missing := {f.holding for f in plan.funds} - set(holdings):
        raise TodayDollarError(f"unknown holding {sorted(missing)}")
    files = {f"{k}:{p}": sha256_file(Path(p)) for k, p in (("today", plan.today_plan), ("dollar", plan.dollar_plan), ("recorded", plan.recorded))}
    return e.Bench(plan, b, holdings), digests | files


def code_digests() -> dict[str, str]:
    here = Path(__file__).parent
    return today_runner.code_digests() | {f"dollar/{n}": sha256_file(here.parent / "dollar" / n) for n in ("contracts.py", "kernel.py")} | {f"today_dollar/{p.name}": sha256_file(p) for p in sorted(here.glob("*.py")) if p.name != "__main__.py"}


def identity(plan: Plan, digests: dict[str, str]) -> tuple[str, dict[str, str]]:
    code = code_digests()
    return sha256_bytes(canonical_json({"code": code, "plan": plan.model_dump(mode="json"), "inputs": digests, "bdpl": __version__}))[:16], code


def equals_the_dollar_study(b: e.Bench, rows: int = 100) -> dict[str, float]:
    """Monthly costs, a monthly valve and the recorded limit must give the numbers of the study of the fund in dollars, day by day."""
    t = b.today
    planning._start(t.base)
    p, drain, _ = planning._paths("BASE", "LINKED", False)
    p, drain = p.take(np.arange(rows), None), drain[:rows]
    lab, r, gaps = t.base.lab, t.base.lab.geo.plan.reserves.maps[0], {}
    link = Link(link_id="RECORDED", title="-", comfort_musd=r.comfort_musd, floor_musd=r.floor_musd, full_usd=r.full_quota_usd)
    around, k, months = Around.usual(p.diesel.shape), monthly_costs(p, t.clock, float(lab.frame.supply.local_cost_bob_per_l)), lab.plan.months
    for rule in (x for x in t.plan.rules if isinstance(x, HeldRule)):
        policy, h, fund = t.base.plan.policy(rule.policy), b.holdings[rule.holding], Fund(rule.contribution_bob, max(rule.contribution_bob, lab.plan.base_target_bob))
        _, _, new = simulate(p, lab.frame, policy, fund, t.base.plan.setting, lab.dollars(drain), link, around, h, k, t.clock, months, trace=True)
        _, _, old = dollar_kernel.simulate(p, lab.frame, policy, fund, t.base.plan.setting, lab.dollars(drain), around, h, months, trace=True)
        gaps[rule.rule_id] = max(float(np.abs(np.where(new[x] == old[x], 0, new[x] - np.where(np.isinf(old[x]), 1e18, old[x]))).max()) for x in old)  # no limit is infinite in both
    return gaps


def equals_the_recorded(plan: Plan, rows: list[dict[str, Any]]) -> tuple[float, int]:
    """Today's rule and the funds in bolivianos are in both studies, on the same futures: (largest relative gap, rows compared)."""
    old = {(r["case"], r["link"], r["rule"]): r for r in json.loads(Path(plan.recorded).read_text(encoding="utf-8"))["rows"]}
    like, gap, n = {f.rule_id: f.like for f in plan.funds}, 0.0, 0

    def flat(x: Any) -> list[float]:
        return [z for v in ([x[k] for k in sorted(x)] if isinstance(x, dict) else x) for z in flat(v)] if isinstance(x, (dict, list)) else [float(x)] if isinstance(x, (int, float)) else []

    for r in rows:
        if "dollars" not in r:
            a, b = (np.array(flat({k: x[k] for k in sorted(x) if k not in ("case", "link", "rule")})) for x in (_rounded(r), old[r["case"], r["link"], like.get(r["rule"], r["rule"])]))
            gap, n = max(gap, float((np.abs(a - b) / np.maximum(np.abs(b), 1e-3)).max())), n + 1
    return gap, n


def run_plan(path: Path = DEFAULT_PLAN, *, workers: int | None = None) -> dict[str, Any]:
    plan = load_plan(path)
    b, digests = bench(plan)
    run_id, code = identity(plan, digests)
    gaps = equals_the_dollar_study(b)
    t = b.today.plan
    rows = e.run_all(b, workers)
    want, (gap, same) = len(case_ids(b.today)) * len(t.links) * len(t.rules), equals_the_recorded(plan, rows)
    checks = [{"id": "EQUALS_THE_DOLLAR_STUDY", "passed": max(gaps.values()) < 1e-3, "detail": gaps}, {"id": "EQUALS_THE_STUDY_OF_TODAYS_RULE", "passed": same > 0 and gap < 1e-5, "detail": f"{same} rows, largest gap {gap:.1e}"},
              {"id": "NOTHING_DROPPED", "passed": len(rows) == want, "detail": f"{len(rows)} of {want}"}]
    verdicts = judge(t, rows)
    return _rounded({"run_id": run_id, "plan_id": plan.plan_id, "title": plan.title, "bdpl_version": __version__, "inputs": digests, "code": code, "plan": plan.model_dump(mode="json"), "today": t.model_dump(mode="json"),
                     "rows": rows, "verdicts": verdicts, "differences": e.compare(plan, verdicts), "checks": checks, "status": "PASS" if all(c["passed"] for c in checks) else "FAIL"})


def write_run(rep: dict[str, Any], out_root: Path) -> Path:
    run_dir = out_root / rep["run_id"]
    if run_dir.exists():
        raise TodayDollarError(f"run {rep['run_id']} already recorded at {run_dir}")
    stored = rep | {"generated_at": datetime.now(UTC).isoformat(timespec="seconds")}
    table = [{k: v for k, v in r.items() if k != "dollars"} | {f"dollars_{k}": r.get("dollars", {}).get(k) for k in ("filled_time", "empty_ever", "lent_musd", "refilled_musd")} for r in rule_rows(rep)]
    files = {"report.json": (json.dumps(stored, sort_keys=True, ensure_ascii=False) + "\n").encode(), "TODAY_DOLLAR.md": markdown(rep).encode(), "rules.csv": _csv(table)}
    sums = "".join(f"{sha256_bytes(x)}  {n}\n" for n, x in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir


__all__ = ["DEFAULT_PLAN", "TodayDollarError", "bench", "code_digests", "equals_the_dollar_study", "equals_the_recorded", "identity", "load_plan", "run_plan", "write_run"]
