"""S06 qualification on the committed plan: E32–E37, CHV-02 and CHV-03 against hand values and the oracle."""

import csv
import inspect
import json
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from s06_oracle import audit_fund, cost, load, replay_fixed

from bdpl.__main__ import main
from bdpl.policies.stabilize import controllers
from bdpl.policies.stabilize.engine import ControlError, environment, run_arm
from bdpl.policies.stabilize.reports import ALL_CHECKS, arm_report
from bdpl.policies.stabilize.runner import DEFAULT_PLAN, ControlRunError, load_control, run_control, run_plan, stored

D = Decimal
EVIDENCE = Path("docs/slices/S06/evidence")
ROOT = DEFAULT_PLAN.parent
TAPES = {json.loads(p.read_text())["tape_id"]: p for p in sorted((ROOT / "tapes").glob("*.json"))}
DECLARED = [t for t in TAPES if t != "S05_BASELINE_CONTROLLED"]


@pytest.fixture(scope="module")
def report():
    return run_plan(DEFAULT_PLAN)


def _arm(rep, tid, aid):
    book = next(b for b in rep["books"] if b["tape_id"] == tid)
    return next(a for a in book["arms"] if a["arm_id"] == aid)


def _fund(rep, tid, aid):
    return {k: D(v) for k, v in _arm(rep, tid, aid)["summary"]["fund"].items() if k.endswith("_bob")}


def _prices(arm):
    return [D(d["price_after"]) for d in arm["decisions"]]


def test_every_arm_passes_every_identity(report):
    assert report["status"] == "PASS" and {b["tape_id"] for b in report["books"]} == set(TAPES)
    for b in report["books"]:
        for a in b["arms"]:
            assert [c["id"] for c in a["checks"]] == list(ALL_CHECKS)
            assert all(c["passed"] for c in a["checks"]), (b["tape_id"], a["arm_id"])


# --------------------------------------------------------------------------- independent oracle


@pytest.mark.parametrize("tid", DECLARED)
def test_independent_price_replay(report, tid):
    raw = load(TAPES[tid])
    n = 0
    for a in raw["arms"]:
        if "reserve" in a["controller"] or "emergency" in a["controller"]:
            continue
        got = {d["effective_from"]: D(d["price_after"]) for d in _arm(report, tid, a["arm_id"])["decisions"]}
        assert got == replay_fixed(raw, a), a["arm_id"]
        n += 1
    assert n or tid in ("E34_CAPS", "P11_LAUNCH")  # every arm there has a levy


def _s05_net_costs():
    """Realized net cost per day from the committed S05 evidence (its oracle column), at six decimals."""
    path = next(Path("docs/slices/S05/evidence").glob("*/daily.csv"))
    with path.open() as f:
        return {date.fromisoformat(r["on"]): (D(r["oracle_gross_unrounded"]) * D("0.87")).quantize(D("0.000001"))
                for r in csv.DictReader(f) if r["tape_id"] == "S05_BASELINE"}


@pytest.mark.parametrize("tid", list(TAPES))
def test_independent_fund_audit(report, tid):
    raw = load(TAPES[tid])
    if tid in DECLARED:
        keep, net = 1 - D(raw["path"]["tax_rule"]["vat_rate"]), lambda d: cost(raw["path"]["points"], d)[2]
    else:
        keep, net = D("0.87"), _s05_net_costs().__getitem__
    for a in raw["arms"]:
        daily = _arm(report, tid, a["arm_id"])["daily"]
        for (on, cash, owed), row in zip(audit_fund(a, daily, keep, net), daily, strict=True):
            assert (D(row["fund_cash_bob"]), D(row["fund_arrears_bob"])) == (cash, owed), (a["arm_id"], on)


# --------------------------------------------------------------------------- E32, E33: analytic bounds


def test_e32_persistent_step_matches_the_analytic_bound(report):
    q, keep = D(210_000_000), D("0.87")
    for aid, a in (("CAP_060_EXACT_SEED", D("0.60")), ("CAP_030", D("0.30")), ("CAP_100", D("1.00"))):
        gaps = sum(max(4 - k * a, D(0)) for k in range(1, 40))
        f = _fund(report, "E32_PERSISTENT", aid)
        assert f["prefunding_needed_bob"] == q * gaps * keep == f["external_funding_bob"]
        assert f["closing_cash_bob"] == 0 and f["max_arrears_bob"] == 0
    gross = q * sum(max(4 - k * D("0.6"), D(0)) for k in range(1, 40))
    assert gross == D("2394000000") and gross * keep == D("2082780000")


def test_e32_one_centavo_short_is_visible(report):
    a = _arm(report, "E32_PERSISTENT", "CAP_060_ONE_CENT_SHORT")
    assert D(a["summary"]["fund"]["max_arrears_bob"]) == D("0.01")
    assert a["summary"]["decisions"]["by_status"]["INFEASIBLE"] > 0


def test_e32_late_information_adds_exposure(report):
    extra = D(0)
    base, rest = divmod(210_000_000, 31)
    for day in range(16, 32):
        extra += (base + (day <= rest)) * D("3.48")
    f = _fund(report, "E32_MIDMONTH_SURPRISE", "CAP_060")
    assert f["prefunding_needed_bob"] == D("2082780000") + extra
    assert _fund(report, "E32_MIDMONTH_SURPRISE", "PASS_THROUGH")["prefunding_needed_bob"] == extra


def test_e33_temporary_step_and_recovery(report):
    sym, levy = (_fund(report, "E33_TEMPORARY", a) for a in ("CAP_060_SYMMETRIC", "CAP_060_RECOVERY_LEVY"))
    assert sym["prefunding_needed_bob"] == D("1534680000") == D("1764000000") * D("0.87")
    # Falling back 0.60 a month recovers only 1.20 + 0.60 gross: a symmetric cap does not finance itself.
    assert sym["closing_cash_bob"] == D("1.8") * 210_000_000 * D("0.87") == D("328860000")
    assert levy["closing_cash_bob"] == D("1534680000")
    assert _arm(report, "E33_TEMPORARY", "CAP_060_RECOVERY_LEVY")["summary"]["price"]["at_cost_since"] == "2029-09-01"


# --------------------------------------------------------------------------- E34: caps on whole runs


@pytest.mark.parametrize(("aid", "up", "down", "rel"), [
    ("ABSOLUTE_060", "0.60", "0.60", None), ("RELATIVE_3", None, None, "0.03"), ("TIGHTER_OF_BOTH", "0.60", "0.60", "0.03"),
    ("SLOWER_DOWN", "0.60", "0.30", None), ("BIMONTHLY_120", "1.20", "1.20", None)])
def test_e34_every_daily_move_respects_the_cap(report, aid, up, down, rel):
    prices = [D(d["price"]) for d in _arm(report, "E34_CAPS", aid)["daily"]]
    moves = [(a, b - a) for a, b in zip(prices, prices[1:]) if a != b]
    assert any(m > 0 for _, m in moves) and any(m < 0 for _, m in moves)
    for before, m in moves:
        bound = [D(x) for x in ((up if m > 0 else down),) if x] + ([before * D(rel)] if rel else [])
        assert abs(m) <= min(bound)


# --------------------------------------------------------------------------- E35: empty fund


def test_e35_no_hidden_bailout_and_shortage_is_explicit(report):
    a = _arm(report, "E35_EMPTY_FUND", "CAP_060_NO_MONEY")
    s = a["summary"]
    assert D(s["fund"]["external_funding_bob"]) == 0 and D(s["fund"]["closing_arrears_bob"]) > 2 * 10**9
    assert s["decisions"]["by_status"] == {"INFEASIBLE": 10}
    assert s["supply"]["stockout_days"] == 30 and D(s["supply"]["service_ratio"]) < 1
    assert set(s["supply"]["lot_wait_days_by_cause"]) == {"BOB_INSUFFICIENT"}
    seeded = _arm(report, "E35_EMPTY_FUND", "CAP_060_SEEDED")["summary"]
    assert seeded["supply"]["stockout_days"] == 0 and D(seeded["fund"]["max_arrears_bob"]) == 0


def test_e35_emergency_is_bounded(report):
    a = _arm(report, "E35_EMPTY_FUND", "CAP_060_EMERGENCY")
    used = [d for d in a["decisions"] if d["emergency_used"]]
    assert [d["effective_from"] for d in used] == ["2027-01-01", "2027-02-01"]
    assert all(D(d["price_after"]) <= D(d["price_before"]) * D("1.1") for d in used)
    assert max(_prices(a)) == D("22.25")  # cost plus the published levy, never a catch-up spike
    assert D(a["summary"]["fund"]["max_arrears_bob"]) > 0  # and still honest about the unpaid part


# --------------------------------------------------------------------------- E36, E37


def test_e36_collection_stops_and_surplus_returns(report):
    for aid in ("WITH_RESERVE_RULE", "ADAPTIVE"):
        a = _arm(report, "E36_CYCLES", aid)
        assert {"COLLECT", "REFUND", "OFF"} <= {d["reserve_mode"] for d in a["decisions"]}
        assert abs(D(a["summary"]["fund"]["closing_position_bob"]) - 600_000_000) <= 60_000_000  # back to target
    sym = _arm(report, "E36_CYCLES", "SYMMETRIC_ONLY")["summary"]
    assert D(sym["fund"]["closing_position_bob"]) > 800_000_000  # nothing returns what consumers overpaid


def test_e37_closure_settles_or_says_what_is_unmet(report):
    c = {a: _arm(report, "E37_CLOSURE", a)["summary"]["closure"]
         for a in ("SEEDED", "SEEDED_REFUND", "UNDER_SEEDED", "EMPTY_NO_RECOVERY")}
    assert [c[a]["status"] for a in c] == ["CLOSED", "CLOSED", "CLOSED", "BLOCKED"]
    assert D(c["SEEDED"]["unmet_liabilities_bob"]) == 0 and all(x["price_at_cost"] for x in c.values())
    for a, funded in (("SEEDED", D(2_500_000_000)), ("SEEDED_REFUND", D(2_500_000_000)), ("UNDER_SEEDED", D(1_200_000_000))):
        assert D(c[a]["returned_to_treasury_bob"]) + D(c[a]["net_fiscal_cost_bob"]) == funded
    assert D(c["SEEDED"]["returned_to_treasury_bob"]) > 400_000_000 > D(c["SEEDED_REFUND"]["returned_to_treasury_bob"])
    assert D(c["EMPTY_NO_RECOVERY"]["unmet_liabilities_bob"]) == D("2088870000")
    assert c["EMPTY_NO_RECOVERY"]["written_off_bob"] == "0.00" and c["EMPTY_NO_RECOVERY"]["oldest_days_past_due"] == 731


# --------------------------------------------------------------------------- P11, CHV-02, CHV-03


def test_launch_tightens_only_with_reserve(report):
    a = _arm(report, "P11_LAUNCH", "LAUNCH_PHASED")
    for prev, d in zip(a["decisions"], a["decisions"][1:]):
        if d["band"] > prev["band"]:
            assert D(d["fund_position"]) > 0 and any("reaches" in r for r in d["reasons"])
    tight = _fund(report, "P11_LAUNCH", "TIGHT_FROM_DAY_ONE")
    assert tight["max_arrears_bob"] > 5 * _fund(report, "P11_LAUNCH", "LAUNCH_PHASED")["max_arrears_bob"]


def test_chv02_corridor_arithmetic(report):
    c = report["corridor_benchmark"]
    assert c["label"] == "CHV_PROXY" and c["exact_replay"]["status"] == "BLOCKED"
    xs = [D(x) for x in c["quotes"]]
    q = D(2_000_000_000) * 23 / 12 / 22
    for r in c["rows"]:
        lo, hi, share = D(r["lower"]), D(r["upper"]), D(r["coverage"])
        pay = sum(max(x - hi, D(0)) for x in xs) * q * share / 10**6
        coll = sum(max(lo - x, D(0)) for x in xs) * q * share / 10**6
        assert (D(r["payment_musd"]), D(r["collection_musd"])) == (round(pay, 3), round(coll, 3))
        assert D(r["net_musd"]) == round(pay - coll, 3) < D(r["peak_outlay_musd"])
        assert r["comparison"].startswith("NOT_COMPARABLE")
    wide = c["published_consistency"][0]
    assert (wide["implied_net_musd"], wide["status"]) == ("17.5", "WITHIN_ROUNDING")


def test_chv03_corridor_alone_does_not_limit_the_tariff(report):
    arms = {a: _arm(report, "CHV03_CORRIDOR_AND_CAP", a) for a in ("CORRIDOR_ONLY", "CAP_ONLY", "CORRIDOR_AND_CAP")}
    rise = {k: D(a["summary"]["price"]["largest_rise"]) for k, a in arms.items()}
    assert rise["CORRIDOR_ONLY"] > D("0.60") == rise["CAP_ONLY"] == rise["CORRIDOR_AND_CAP"]
    # One claim per litre: the corridor is a split of price − VAT − cost, never a second payment.
    for a in arms.values():
        for r in a["daily"]:
            assert D(r["claim_bob"]) == D(r["sold_l"]) * (D(r["price"]) * D("0.87") - D(r["cost_net"]))
    # Without a cap the corridor transfer is the whole claim, up to tariff rounding (half a centavo a litre).
    only = arms["CORRIDOR_ONLY"]["daily"]
    assert all(abs(D(r["claim_bob"]) - D(r["corridor_part_bob"])) <= D("0.005") * D(r["sold_l"]) for r in only)


def test_s05_baseline_consumes_the_s05_decisions(report):
    a = _arm(report, "S05_BASELINE_CONTROLLED", "PASS_THROUGH")
    s05 = json.loads(next(Path("docs/slices/S05/evidence").glob("*/report.json")).read_text())
    base = next(b for b in s05["books"] if b["tape_id"] == "S05_BASELINE")
    ma7 = next(p for p in base["policies"] if p["policy_id"] == "P03_MA7")
    assert [d["price_after"] for d in a["decisions"]] == [d["price_after"] for d in ma7["decisions"]]
    assert all(m["decision_id"] in d["signal"] for d, m in zip(a["decisions"], ma7["decisions"], strict=True))


# --------------------------------------------------------------------------- tampering, leakage, custody


def _run(tid, aid):
    tape = load_control(TAPES[tid])
    env = environment(tape)
    arm = next(a for a in tape.arms if a.arm_id == aid)
    return tape, env, run_arm(tape, env, arm)


def _failed(tape, env, run):
    return {c["id"] for c in arm_report(tape, env, run)["checks"] if not c["passed"]}


def test_checks_catch_tampering():
    tape, env, run = _run("E32_PERSISTENT", "CAP_060_ONE_CENT_SHORT")
    assert not _failed(tape, env, run)
    d, i = run.decisions, 1
    swap = lambda **kw: replace(run, decisions=(*d[:i], replace(d[i], **kw), *d[i + 1:]))
    assert {"CAP_RESPECTED", "PRICE_CHAIN"} <= _failed(tape, env, swap(price_after="19.90"))
    assert "INFORMATION_BEFORE_CUTOFF" in _failed(tape, env, swap(latest_available_at="2027-12-31T00:00:00+00:00"))
    assert "LEVY_BOUNDED" in _failed(tape, env, swap(levy="0.10"))
    k = next(j for j, x in enumerate(d) if x.status == "INFEASIBLE")
    hidden = replace(run, decisions=(*d[:k], replace(d[k], status="ORDINARY"), *d[k + 1:]))
    assert "INFEASIBLE_DECLARED" in _failed(tape, env, hidden)
    last = run.rows[-1]
    assert {"PLANNER_EQUALS_S03"} <= _failed(tape, env, replace(run, rows=(*run.rows[:-1], replace(last, arrears=D(0)))))
    assert {"SETTLED_ONCE"} <= _failed(tape, env, replace(run, rows=(*run.rows[:-1], replace(last, claim=last.claim * 2 + 1))))


def test_future_costs_do_not_change_earlier_decisions():
    tape = load_control(TAPES["E36_CYCLES"])
    pts = tape.path.points
    changed = [p.model_copy(update={"reference_usd_per_l": p.reference_usd_per_l * 2}) if i == len(pts) - 1 else p
               for i, p in enumerate(pts)]
    other = tape.model_copy(update={"path": tape.path.model_copy(update={"points": tuple(changed)})})
    for arm in tape.arms:
        a, b = (run_arm(t, environment(t), arm).decisions for t in (tape, other))
        known = pts[-1].available_at.isoformat()
        early = [x.decision_id for x in a if x.cutoff_at < known]
        assert early and early == [x.decision_id for x in b][:len(early)]
        assert a[-1].decision_id != b[-1].decision_id


def test_rule_adopted_after_the_start_is_refused():
    tape = load_control(TAPES["E32_MIDMONTH_SURPRISE"])
    arm = tape.arms[1]
    late = arm.controller.model_copy(update={"adopted_at": tape.path.points[1].available_at})
    with pytest.raises(ControlError, match="not before the start"):
        run_arm(tape, environment(tape), arm.model_copy(update={"controller": late}))


def test_rules_do_not_see_realized_costs():
    src = inspect.getsource(controllers)
    assert "oracle" not in src and "realized(" not in src and "Environment" not in src


@pytest.mark.parametrize(("name", "why"), [("unlimited_emergency.json", "unlimited price floor"),
                                           ("cap_without_down_limit.json", "downward limit"),
                                           ("cost_known_late.json", "known only later")])
def test_invalid_tapes_rejected(name, why, capsys):
    path = ROOT / "invalid" / name
    with pytest.raises(ControlRunError, match=why):
        load_control(path)
    assert main(["control", "tape", str(path)]) == 2
    assert "INVALID_INPUT" in capsys.readouterr().err


def test_cli_run_is_immutable(tmp_path, capsys):
    plan = json.loads(DEFAULT_PLAN.read_text()) | {"tapes": [str(TAPES["E32_MIDMONTH_SURPRISE"].resolve())],
                                                   "benchmark": str((ROOT / "chv02_benchmark.json").resolve())}
    (tmp_path / "plan.json").write_text(json.dumps(plan))
    argv = ["control", "run", str(tmp_path / "plan.json"), "--out", str(tmp_path / "out")]
    assert main(argv) == 0
    run_dir = Path(json.loads(capsys.readouterr().out)["run_dir"])
    assert {p.name for p in run_dir.iterdir()} == {"report.json", "CONTROLLERS.md", "decisions.csv", "settlement.csv",
                                                   "SHA256SUMS"}
    assert main(argv) == 3


def test_tape_command(capsys):
    assert main(["control", "tape", str(TAPES["E32_MIDMONTH_SURPRISE"])]) == 0
    assert json.loads(capsys.readouterr().out)["arms"]["CAP_060"]["failed_checks"] == []


def test_committed_evidence_matches(report):
    committed = json.loads((EVIDENCE / report["run_id"] / "report.json").read_text())
    committed.pop("generated_at")
    assert committed == json.loads(json.dumps(stored(report)))


def test_single_tape_equals_plan(report):
    one = run_control(load_control(TAPES["E37_CLOSURE"]), ROOT)
    assert one == next(b for b in report["books"] if b["tape_id"] == "E37_CLOSURE")
