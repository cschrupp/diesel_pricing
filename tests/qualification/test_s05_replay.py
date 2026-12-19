"""S05 qualification on the committed plan and tapes: E27–E31 against the independent oracle and hand values."""

import inspect
import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from s05_oracle import load, replay_policy

from bdpl.__main__ import main
from bdpl.policies import rules
from bdpl.policies.contracts import Quote, ReplayTape
from bdpl.policies.reports import ALL_CHECKS, retroactive_changes
from bdpl.policies.runner import DEFAULT_PLAN, load_tape, run_plan, run_tape

D = Decimal
EVIDENCE = Path("docs/slices/S05/evidence")
TAPES = Path("experiments/s05/tapes")
INVALID = Path("experiments/s05/invalid")
FILES = {"S05_BASELINE": "baseline.json", "E28_LEAP_CALENDAR": "e28_leap_calendar.json",
         "E29_STALE_DATA": "e29_stale_data.json", "E30_TRIGGER": "e30_trigger.json"}


@pytest.fixture(scope="module")
def report():
    return run_plan(DEFAULT_PLAN)


def _book(rep, tid):
    return next(b for b in rep["books"] if b["tape_id"] == tid)


def _pol(book, pid):
    return next(p for p in book["policies"] if p["policy_id"] == pid)


def _dec(pol, eff):
    return next(d for d in pol["decisions"] if d["effective_from"] == eff)


def test_every_book_passes_every_identity(report):
    assert report["status"] == "PASS"
    for b in report["books"]:
        assert [c["id"] for c in b["checks"]] == list(ALL_CHECKS)
        assert all(c["passed"] for c in b["checks"]), b["tape_id"]


@pytest.mark.parametrize("tid", list(FILES))
def test_independent_replay(report, tid):
    """Every epoch's cutoff, notice days, status and price equal the no-bdpl oracle."""
    raw = load(TAPES / FILES[tid])
    book = _book(report, tid)
    for p in book["policies"]:
        if p["status"] != "REPLAYED":
            continue
        want = replay_policy(raw, p["policy_id"])
        got = p["decisions"]
        assert len(got) == len(want), p["policy_id"]
        for g, w in zip(got, want, strict=True):
            for k in ("effective_from", "cutoff_date", "notice_days", "status", "price_after"):
                assert g[k] == w[k], (p["policy_id"], g["effective_from"], k, g[k], w[k])
            if "window" in w:
                assert [q["period"] for q in g["benchmark_window"]] == w["window"]


# --- E27 no leakage ----------------------------------------------------------------------


def _perturbed(tape: ReplayTape, cutoff: datetime) -> ReplayTape:
    """Every quote released after ``cutoff`` scaled by 1.5, plus a late revision of every earlier period."""
    qs = [q.model_copy(update={"value": q.value * D("1.5")}) if q.available_at > cutoff else q for q in tape.quotes]
    late = datetime(2099, 1, 1, tzinfo=UTC)
    qs += [q.model_copy(update={"value": q.value * 2, "vintage": "LATE", "available_at": late})
           for q in tape.quotes if q.available_at <= cutoff and q.vintage == "v1"]
    return tape.model_copy(update={"quotes": tuple(qs)})


@pytest.mark.parametrize("pid", ["P01_ANH_PROXY", "P02_MONTHLY", "P03_MA7", "P03_MA90"])
def test_e27_future_perturbation_leaves_earlier_decisions_unchanged(report, pid):
    tape = load_tape(TAPES / "baseline.json")
    base = _pol(_book(report, "S05_BASELINE"), pid)["decisions"]
    for k in (1, len(base) // 2, len(base) - 2):
        cut = datetime.fromisoformat(base[k]["cutoff_at"])
        new = _pol(run_tape(_perturbed(tape, cut)), pid)["decisions"]
        assert [d["decision_id"] for d in new[:k + 1]] == [d["decision_id"] for d in base[:k + 1]], (pid, k)
        assert any(a["decision_id"] != b["decision_id"] for a, b in zip(new[k + 1:], base[k + 1:], strict=True)), \
            "perturbation must matter after the cutoff, or the test proves nothing"


def test_e27_late_revision_used_only_after_release(report):
    """15 Jan 2027 is revised (v2) on 10 Feb: the Feb decision (cutoff 25 Jan) uses v1, March uses v2."""
    ma30 = _pol(_book(report, "S05_BASELINE"), "P03_MA30")
    feb, mar = _dec(ma30, "2027-02-01"), _dec(ma30, "2027-03-01")
    jan15 = {d["effective_from"]: [q for q in d["benchmark_window"] if q["period"] == "2027-01-15"]
             for d in (feb, mar)}
    assert [q["vintage"] for q in jan15["2027-02-01"]] == ["v1"]
    assert [q["vintage"] for q in jan15["2027-03-01"]] == ["v2"]
    for d in ma30["decisions"]:
        assert all(datetime.fromisoformat(q["available_at"]) <= datetime.fromisoformat(d["cutoff_at"])
                   for q in d["benchmark_window"] + d["fx_window"])


# --- E28 calendar ------------------------------------------------------------------------


def test_e28_leap_february_and_holiday_cutoffs(report):
    book = _book(report, "E28_LEAP_CALENDAR")
    ma7 = _pol(book, "P03_MA7")
    got = [(d["effective_from"], d["cutoff_date"], d["notice_days"], d["rolled_because"]) for d in ma7["decisions"]]
    assert got == [("2028-01-01", "2027-12-24", 8, "weekend"), ("2028-02-01", "2028-01-25", 7, None),
                   ("2028-03-01", "2028-02-23", 7, None), ("2028-04-01", "2028-03-24", 8, "weekend")]
    jan = _dec(ma7, "2028-01-01")
    assert jan["cutoff_at"] == "2027-12-24T16:00:00+00:00" and jan["published_at"] == "2027-12-24T22:00:00+00:00"
    days = [d["on"] for d in ma7["daily"]]
    assert "2028-02-29" in days and len([x for x in days if x.startswith("2028-02")]) == 29
    assert len(days) == 152  # 1 Dec 2027 .. 30 Apr 2028
    p02 = _dec(_pol(book, "P02_MONTHLY"), "2028-04-01")
    periods = [q["period"] for q in p02["benchmark_window"]]
    assert periods[0] == "2028-02-01" and periods[-1] == "2028-02-29" and len(periods) == 21


def test_e28_holiday_roll_named(report):
    """1 Jan 2027: nominal cutoff 25 Dec 2026 is Christmas (a Friday) and rolls back to 24 Dec."""
    d = _dec(_pol(_book(report, "S05_BASELINE"), "P03_MA7"), "2027-01-01")
    assert (d["nominal_cutoff"], d["cutoff_date"], d["rolled_because"]) == ("2026-12-25", "2026-12-24",
                                                                         "holiday (Navidad)")
    assert d["notice_days"] == 8


def test_e28_short_notice_is_blocked_not_published_as_a_change(report):
    pol = _pol(_book(report, "E28_LEAP_CALENDAR"), "P03_MA7_SHORT_NOTICE")
    mar = _dec(pol, "2028-03-01")
    assert (mar["nominal_cutoff"], mar["cutoff_date"], mar["notice_days"]) == ("2028-02-28", "2028-03-01", 0)
    assert mar["status"] == "BLOCKED_NOTICE" and mar["price_after"] == mar["price_before"]
    assert mar["rolled_because"] == "holiday (Carnaval)"
    feb = _dec(pol, "2028-02-01")
    assert (feb["cutoff_date"], feb["notice_days"], feb["status"]) == ("2028-01-31", 1, "CHANGE")


# --- E29 stale data ----------------------------------------------------------------------


def test_e29_monthly_hold_then_block(report):
    book = _book(report, "E29_STALE_DATA")
    hold = [(d["effective_from"], d["status"]) for d in _pol(book, "P03_MA7_HOLD")["decisions"]]
    block = [(d["effective_from"], d["status"]) for d in _pol(book, "P03_MA7_BLOCK")["decisions"]]
    assert hold == [("2027-03-01", "CHANGE"), ("2027-04-01", "FALLBACK_HOLD"), ("2027-05-01", "BLOCKED_DATA"),
                    ("2027-06-01", "CHANGE")]
    assert block == [("2027-03-01", "CHANGE"), ("2027-04-01", "BLOCKED_DATA"), ("2027-05-01", "BLOCKED_DATA"),
                     ("2027-06-01", "CHANGE")]
    apr = _dec(_pol(book, "P03_MA7_HOLD"), "2027-04-01")
    assert any("16 days old" in r for r in apr["reasons"]) and any("fallback 1 of 1" in r for r in apr["reasons"])
    may = _dec(_pol(book, "P03_MA7_HOLD"), "2027-05-01")
    assert any("fallback limit reached" in r for r in may["reasons"])
    assert may["candidate_unrounded"] is None and may["price_after"] == may["price_before"]


def test_e29_daily_rule_holds_three_days_then_blocks(report):
    pol = _pol(_book(report, "E29_STALE_DATA"), "P01_ANH_PROXY")
    st = {d["cutoff_date"]: d["status"] for d in pol["decisions"]}
    assert [st[x] for x in ("2027-03-12", "2027-03-15", "2027-03-16", "2027-03-17", "2027-03-18")] == \
        ["NO_CHANGE", "FALLBACK_HOLD", "FALLBACK_HOLD", "FALLBACK_HOLD", "BLOCKED_DATA"]
    # Quotes resume 3 May, but a full 7-quote window inside the lookback exists only from 12 May.
    assert st["2027-05-04"] == "BLOCKED_DATA" and st["2027-05-11"] == "BLOCKED_DATA" and st["2027-05-12"] == "NO_CHANGE"
    assert pol["summary"]["by_status"] == {"BLOCKED_DATA": 38, "FALLBACK_HOLD": 3, "NO_CHANGE": 61}
    notices = {n["status"] for n in pol["notices"]}
    assert notices == {"FALLBACK_HOLD", "BLOCKED_DATA"}  # problems are published, quiet days are not


# --- E30 legal replay --------------------------------------------------------------------


def test_e30_trigger_exactly_at_and_beyond(report):
    book = _book(report, "E30_TRIGGER")
    inc = [d for d in _pol(book, "P01_TRIGGER_INCLUSIVE")["decisions"] if d["status"] == "CHANGE"]
    exc = [d for d in _pol(book, "P01_TRIGGER_EXCLUSIVE")["decisions"] if d["status"] == "CHANGE"]
    assert [(d["cutoff_date"], D(d["trigger_change"])) for d in inc] == [("2027-02-10", D("0.05")),
                                                                          ("2027-03-03", D("-0.05"))]
    assert D(inc[0]["benchmark_stat_usd_per_gal"]) == D("4.2")
    # The exclusive reading waits for the first move beyond 5%: one 4.2042 quote in the window.
    assert exc[0]["cutoff_date"] == "2027-02-11" and D(exc[0]["trigger_change"]) > D("0.05")
    feb10 = next(d for d in _pol(book, "P01_TRIGGER_EXCLUSIVE")["decisions"] if d["cutoff_date"] == "2027-02-10")
    assert feb10["status"] == "NO_CHANGE" and D(feb10["trigger_change"]) == D("0.05")
    # Notice and rounding: published at 18:00 the cutoff day, effective the next day, rounded half-up (assumed).
    assert inc[0]["effective_from"] == "2027-02-11" and inc[0]["rounding_status"] == "ASSUMED"
    assert inc[0]["price_after"] == str(D(inc[0]["candidate_unrounded"]).quantize(D("0.01")))
    # No cap: the full move passes through, well beyond a 0.60 BOB/L monthly limit.
    assert inc[0]["price_after"] == inc[0]["candidate_rounded"]
    assert D(inc[0]["price_after"]) - D(inc[0]["price_before"]) > D("0.60")


def test_e30_carnival_days_are_not_evaluated(report):
    dates = {d["cutoff_date"] for d in _pol(_book(report, "E30_TRIGGER"), "P01_TRIGGER_INCLUSIVE")["decisions"]}
    assert "2027-02-08" not in dates and "2027-02-09" not in dates and "2027-02-10" in dates


@pytest.mark.parametrize("tid,pid", [("E30_TRIGGER", "P01_EXACT_REQUEST"), ("S05_BASELINE", "P01_ANH_EXACT")])
def test_e30_exact_rule_blocked_while_incomplete(report, tid, pid):
    p = _pol(_book(report, tid), pid)
    assert p["status"] == "BLOCKED_LEGAL" and p["label"] == "ANH_PROXY"
    assert "decisions" not in p and "daily" not in p
    gaps = " ".join(p["legal_gate"]["gaps"])
    for missing in ("RAN_0050_2026", "ARGUS_ULSD_COLONIAL_62_D", "ANH_CALCULATION_TAPE", "BCB_OFFICIAL_FX_D"):
        assert missing in gaps


def test_e30_proxy_label_on_every_p01_decision(report):
    for b in report["books"]:
        for p in b["policies"]:
            if p["family"] == "P01_ANH" and p["status"] == "REPLAYED":
                assert p["label"] == "ANH_PROXY" and {d["label"] for d in p["decisions"]} == {"ANH_PROXY"}


def test_e30_version_change_is_prospective(report):
    pol = _pol(_book(report, "S05_BASELINE"), "P01_ANH_PROXY")
    for d in pol["decisions"]:
        want = "P01_ANH_PROXY.V2" if d["cutoff_date"] >= "2027-04-15" else "P01_ANH_PROXY.V1"
        assert d["version_id"] == want
        assert len(d["fx_window"]) == (1 if want.endswith("V2") else 7)


# --- E31 manipulation and oracle isolation --------------------------------------------------


@pytest.mark.parametrize("name,needle", [("retroactive_version.json", "retroactive"),
                                         ("unfixed_window.json", "fixed 7, 30, 60 or 90"),
                                         ("oracle_with_calendar.json", "not a decision rule")])
def test_e31_invalid_tapes_rejected(name, needle, capsys):
    assert main(["replay", "tape", str(INVALID / name)]) == 2
    assert needle in capsys.readouterr().err


def test_e31_retroactive_edit_detected_prospective_change_not(report):
    raw = json.loads((TAPES / "baseline.json").read_text())
    pol = next(p for p in raw["policies"] if p["policy_id"] == "P03_MA7")
    edited = json.loads(json.dumps(raw))
    epol = next(p for p in edited["policies"] if p["policy_id"] == "P03_MA7")
    epol["versions"][0]["n_quotes"] = 30  # silently rewrite the window of a version already used
    new = run_tape(ReplayTape.model_validate_json(json.dumps(edited)))
    found = retroactive_changes(_book(report, "S05_BASELINE"), new, datetime(2027, 7, 1, tzinfo=UTC))
    assert found and all(f.startswith("P03_MA7 ") for f in found)
    added = json.loads(json.dumps(raw))
    apol = next(p for p in added["policies"] if p["policy_id"] == "P03_MA7")
    v2 = dict(pol["versions"][0], version_id="P03_MA7.V2", adopted_at="2027-04-01T15:00:00Z",
              effective_from="2027-05-01", n_quotes=30)
    apol["versions"].append(v2)
    new2 = run_tape(ReplayTape.model_validate_json(json.dumps(added)))
    assert retroactive_changes(_book(report, "S05_BASELINE"), new2, datetime(2027, 4, 1, 15, tzinfo=UTC)) == []
    assert retroactive_changes(_book(report, "S05_BASELINE"), new2, datetime(2027, 7, 1, tzinfo=UTC))


def test_e31_oracle_isolated(report):
    from bdpl.policies import calendar, costing, information

    for mod in (rules, information, calendar, costing):
        imports = [ln for ln in inspect.getsource(mod).splitlines() if ln.startswith(("import ", "from "))]
        assert not [ln for ln in imports if "oracle" in ln or "engine import" in ln and "policies" in ln], mod
    assert list(inspect.signature(rules.decide).parameters) == ["state", "info", "cfg"]
    book = _book(report, "S05_BASELINE")
    p00 = _pol(book, "P00_ORACLE")
    assert p00["status"] == "ORACLE" and "notices" not in p00 and "decisions" not in p00
    assert {o["label"] for o in book["oracle"]["days"]} == {"ORACLE"}
    for p in book["policies"]:
        assert all(d["label"] != "ORACLE" for d in p.get("decisions", []))


def test_oracle_uses_final_vintage_and_same_day(report):
    o = {x["on"]: x for x in _book(report, "S05_BASELINE")["oracle"]["days"]}
    assert o["2027-01-15"]["benchmark_period"] == "2027-01-15"
    assert o["2027-01-16"]["benchmark_period"] == "2027-01-15"  # Saturday carries Friday's realized quote
    raw = load(TAPES / "baseline.json")
    v2 = next(q for q in raw["quotes"] if q["period"] == "2027-01-15" and q["vintage"] == "v2")
    assert o["2027-01-15"]["benchmark_usd_per_gal"] == v2["value"]


def test_no_discretionary_parameter_grid():
    """A version holds one value per parameter; a list of windows is rejected outright."""
    raw = json.loads((TAPES / "e30_trigger.json").read_text())
    raw["policies"][0]["versions"][0]["n_quotes"] = [7, 30]
    with pytest.raises(ValueError):
        ReplayTape.model_validate_json(json.dumps(raw))


# --- run record ------------------------------------------------------------------------------


def test_run_record_and_custody(tmp_path, capsys):
    assert main(["replay", "run", "--out", str(tmp_path)]) == 0
    out = json.loads(capsys.readouterr().out)
    run_dir = Path(out["run_dir"])
    assert {p.name for p in run_dir.iterdir()} == {"report.json", "NOTICES.md", "decisions.csv", "daily.csv",
                                                   "SHA256SUMS"}
    assert main(["replay", "run", "--out", str(tmp_path)]) == 3
    assert (EVIDENCE / out["run_id"]).is_dir(), "committed evidence must match the current plan, tapes and code"


def test_tapes_regenerate_identically(tmp_path):
    """make_tapes.py is deterministic: the committed tapes are what it writes."""
    import runpy
    import shutil

    work = tmp_path / "s05"
    shutil.copytree(Path("experiments/s05"), work)
    (tmp_path / "s02").symlink_to(Path("experiments/s02").resolve())
    runpy.run_path(str(work / "make_tapes.py"), run_name="__main__")
    for f in [*FILES.values()]:
        assert (work / "tapes" / f).read_bytes() == (TAPES / f).read_bytes(), f


def test_quote_type_is_strict():
    with pytest.raises(ValueError):
        Quote.model_validate({"role": "BENCHMARK", "period": "2027-01-05", "value": "-1",
                              "available_at": "2027-01-06T12:00:00Z"})


def test_committed_evidence_matches(report):
    """The committed report.json is this plan's report, field by field (only generated_at differs)."""
    committed = json.loads((EVIDENCE / report["run_id"] / "report.json").read_text())
    committed.pop("generated_at")
    assert committed == json.loads(json.dumps(report, sort_keys=True))
