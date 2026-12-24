"""Plan -> immutable run record: ``report.json``, ``TODAY.md``, ``rules.csv`` and ``SHA256SUMS``."""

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
from bdpl.frontier.kernel import Fund
from bdpl.planning import experiment as planning
from bdpl.planning import runner as planning_runner
from bdpl.planning.kernel import Around
from bdpl.planning.unseen import read_form
from bdpl.risk.runner import _csv, _rounded
from bdpl.today import experiment as e
from bdpl.today.contracts import TodayPlan
from bdpl.today.kernel import simulate
from bdpl.today.link import Link, score
from bdpl.today.paths import Clock, DailyHistory, monthly_costs
from bdpl.today.reports import markdown, rule_rows

DEFAULT_PLAN = Path("experiments/today/today.json")


class TodayError(ValueError):
    pass


def load_plan(path: Path) -> TodayPlan:
    try:
        return TodayPlan.model_validate_json(path.read_bytes())
    except (OSError, ValueError) as exc:
        raise TodayError(f"{path}: {exc}") from exc


def bench(plan: TodayPlan) -> tuple[e.Bench, dict[str, str]]:
    old = planning_runner.load_plan(Path(plan.base_plan))
    base, digests = planning_runner.bench(old.model_copy(update={"seeds": plan.seeds, "paths": plan.batch}))
    frame = base.lab.frame
    clock = Clock.of(base.lab.geo.risk.plan.start.start, frame.month[: frame.last_day(base.base.months) + 1])
    files = {f"{k}:{p}": sha256_file(Path(p)) for k, p in (("plan", plan.base_plan), ("crises", plan.crises), ("daily", plan.daily_prices), ("dollars", plan.past_dollars))}
    return e.Bench(plan, base, DailyHistory.read(Path(plan.daily_prices)), clock, read_form(Path(plan.crises))), digests | files


def code_digests() -> dict[str, str]:
    here = Path(__file__).parent
    return planning_runner.code_digests() | {f"today/{p.name}": sha256_file(p) for p in sorted(here.glob("*.py")) if p.name != "__main__.py"}


def identity(plan: TodayPlan, digests: dict[str, str]) -> tuple[str, dict[str, str]]:
    code = code_digests()
    return sha256_bytes(canonical_json({"code": code, "plan": plan.model_dump(mode="json"), "inputs": digests, "bdpl": __version__}))[:16], code


def equals_accepted(b: e.Bench, rows: int = 100) -> dict[str, float]:
    """Monthly costs, a monthly valve and the recorded dollar limit must give the accepted simulator's numbers, day by day."""
    planning._start(b.base)
    p, drain, _ = planning._paths("BASE", "LINKED", False)
    p, drain = p.take(np.arange(rows), None), drain[:rows]
    lab, gaps = b.base.lab, {}
    r = lab.geo.plan.reserves.maps[0]
    link = Link(link_id="RECORDED", title="-", comfort_musd=r.comfort_musd, floor_musd=r.floor_musd, full_usd=r.full_quota_usd)
    around = Around.usual(p.diesel.shape)
    for policy in ("PASS", "CAP_100_SAFE", "AVERAGE_6M_SAFE"):
        k = monthly_costs(p, b.clock, float(lab.frame.supply.local_cost_bob_per_l))
        spec = b.base.plan.policy(policy)
        _, _, new = simulate(p, lab.frame, spec, Fund(3e9, 3e9), b.base.plan.setting, lab.dollars(drain), link, around, k, b.clock, lab.plan.months, trace=True)
        _, _, old = planning.run(b.base, p, drain, around, policy, 3e9, trace=True)
        gaps[policy] = max(float(np.abs(new[x] - old[x]).max()) for x in ("price", "position", "sold", "stock", "debt", "arrears"))
    return gaps


def links(plan: TodayPlan, need: float) -> list[dict[str, Any]]:
    past = json.loads(Path(plan.past_dollars).read_text(encoding="utf-8"))["periods"]
    return [x for link in plan.links for x in score(link, past, need)]


def run_plan(path: Path = DEFAULT_PLAN, *, workers: int | None = None) -> dict[str, Any]:
    plan = load_plan(path)
    b, digests = bench(plan)
    run_id, code = identity(plan, digests)
    gaps, s = equals_accepted(b), b.base.plan.setting
    rows = e.run_all(b, workers)
    want = len(e.case_ids(b)) * len(plan.links) * len(plan.rules)
    checks = [{"id": "EQUALS_ACCEPTED", "passed": max(gaps.values()) < 1e-3, "detail": gaps}, {"id": "NOTHING_DROPPED", "passed": len(rows) == want, "detail": f"{len(rows)} of {want}"}]
    return _rounded({"run_id": run_id, "plan_id": plan.plan_id, "title": plan.title, "bdpl_version": __version__, "inputs": digests, "code": code, "plan": plan.model_dump(mode="json"),
                     "past": links(plan, s.need_l_per_day - s.home_l_per_day), "rows": rows, "verdicts": e.judge(plan, rows), "checks": checks,
                     "status": "PASS" if all(c["passed"] for c in checks) else "FAIL"})


def write_run(rep: dict[str, Any], out_root: Path) -> Path:
    run_dir = out_root / rep["run_id"]
    if run_dir.exists():
        raise TodayError(f"run {rep['run_id']} already recorded at {run_dir}")
    stored = rep | {"generated_at": datetime.now(UTC).isoformat(timespec="seconds")}
    files = {"report.json": (json.dumps(stored, sort_keys=True, ensure_ascii=False) + "\n").encode(), "TODAY.md": markdown(rep).encode(), "rules.csv": _csv(rule_rows(rep))}
    sums = "".join(f"{sha256_bytes(x)}  {n}\n" for n, x in sorted(files.items()))
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir


__all__ = ["DEFAULT_PLAN", "TodayError", "bench", "code_digests", "equals_accepted", "identity", "links", "load_plan", "run_plan", "write_run"]
