"""S08-GEO qualification: GEO-01 to GEO-12 on a reduced plan, and custody of the full evidence.

CI runs the full plan once and sets ``BDPL_S08_GEO_RUN`` to its folder; the comparison with the
committed evidence then runs field by field. Without it, the run identity is still checked.
"""

import csv
import hashlib
import json
import os
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import numpy as np
import pytest
import s08_geo_oracle as oracle

from bdpl.__main__ import main
from bdpl.geo import physical
from bdpl.geo.contracts import Channel, DriverMode, Effect, GeoEventSpec, Overlap, Substitute
from bdpl.geo.experiment import LikelihoodError, likelihood, overlay_paths
from bdpl.geo.indicators import ablation, crude, issue
from bdpl.geo.reports import atlas_markdown
from bdpl.geo.runner import DEFAULT_PLAN, GeoRunError, commitment, geo, identity, load_plan, run_plan, unseen, write_run
from bdpl.geo.shocks import Case, ShockError, compose, expand, reserve_path
from bdpl.ledger.supply.contracts import Order
from bdpl.policies.calendar import days
from bdpl.policies.stabilize.engine import supply_tape, _walk
from bdpl.risk.exact import scenario_environment
from bdpl.scenarios.sampler import sample

EVIDENCE = Path("docs/slices/S08-GEO/evidence")
S08 = Path("docs/slices/S08/evidence/607308893d6bc770/conditions.csv")
OVERLAYS = ("S08_AS_ACCEPTED", "ORDINARY", "WAR_ONLY", "WAR_UNLINKED", "SHORTAGE_ONLY", "LINKED")


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    """The most severe, longest case of every family; 2,500 paths; six overlays."""
    d = json.loads(DEFAULT_PLAN.read_text())
    for f in d["families"]:
        f["severity_labels"], f["duration_labels"] = f["severity_labels"][-1:], f["duration_labels"][-1:]
        for e in f["events"]:
            e["durations_days"] = e["durations_days"][-1:]
            if e.get("onset_step_days"):
                e["onset_step_days"] = e["onset_step_days"][-1:]
            for x in e["effects"]:
                x["magnitudes"] = x["magnitudes"][-1:]
                if x.get("residuals"):
                    x["residuals"] = x["residuals"][-1:]
    d["traced"], d["overlay_paths"] = [0, 0], 2500
    d["overlays"] = [o for o in d["overlays"] if o["overlay_id"] in OVERLAYS]
    p = tmp_path_factory.mktemp("geo") / "geo.json"
    p.write_text(json.dumps(d))
    return p


@pytest.fixture(scope="module")
def report(small):
    return run_plan(small)


@pytest.fixture(scope="module")
def g():
    return geo(load_plan(DEFAULT_PLAN))[0]


@pytest.fixture(scope="module")
def dates(g):
    return days(g.risk.plan.start.start, g.world(g.plan.months).end)


def event(g, dates, eid, *effects, at=90, length=60, **kw):
    return GeoEventSpec(event_id=eid, title="t", geography="g", exposure="x", evidence_ids=("T",), evidence_class=g.plan.baseline.evidence_class,
                        onset=dates[at], durations_days=(length,), effects=effects, **kw)


def fx(channel, *m, driver="D1", **kw):
    return Effect(channel=channel, driver=driver, magnitudes=m, **kw)


def case(*events, mode=DriverMode.DIRECT, subs=()):
    return Case("TEST_CASE", mode, events, 0, 0, subs)


def run(g, c, arm="PASS_THROUGH", books=False):
    w = g.world(g.plan.months)
    ln = g.lines(c, w)
    a = next(x for x in g.risk.plan.arms if x.arm_id == arm)
    t, env, r, prog = physical.settle(w, ln, a, g.plan.exposure, books=books)
    return ln, r, prog


# --------------------------------------------------------------------------- the run


def test_every_run_check_passes(report):
    assert report["status"] == "PASS", [c for c in report["checks"] if not c["passed"]]
    assert "No event has a probability" in atlas_markdown(report)


def test_geo01_windows_state_what_is_missing(report):
    ws = {w["window_id"]: w for w in report["evidence"]["windows"]}
    assert set(ws) == {"W2008", "W2014", "W2020", "W2022", "W2026"} and all("freight" in w["missing"] for w in ws.values())
    assert ws["W2022"]["diesel_change"] == pytest.approx(0.95, abs=0.01) and "not the effect" in ws["W2022"]["claim"]


def test_geo02_hand_fixture(report, g, dates):
    net, gross, gaps, total = oracle.gs11_fixture()
    got = report["arithmetic"]["GEO-02"]
    assert float(net) == pytest.approx(float(got["net_bob_per_l"]), abs=1e-15) and total == int(float(got["fund_gap_bob"])) == 4_939_830_000
    assert [float(x) for x in gaps] == [float(x) for x in got["net_gaps_bob_per_l"]]
    # The daily shock tape reaches the same cost, with inputs rounded to six decimals.
    ln = g.lines(case(event(g, dates, "EV", fx(Channel.DIESEL, 0.3), fx(Channel.PREMIUM, 0.25), fx(Channel.FREIGHT, 0.5), fx(Channel.FX, 0.2))),
                 g.world(g.plan.months))
    assert (ln.costs.landed * ln.costs.fx + 0.80).max() == pytest.approx(float(net), abs=2e-5)


def test_geo03_crude_stays_flat_and_mixtures_are_refused(g, dates):
    c = case(event(g, dates, "EV", fx(Channel.CRACK, 0.25)), mode=DriverMode.DECOMPOSED)
    ln = g.lines(c, g.world(g.plan.months))
    assert not ln.tape.get(Channel.CRUDE).any() and np.ptp(ln.costs.diesel) == pytest.approx(0.25)
    with pytest.raises(ValueError, match="already contains"):
        event(g, dates, "EV", fx(Channel.CRUDE, 0.1), fx(Channel.DIESEL, 0.1))
    d = json.loads(DEFAULT_PLAN.read_text())
    d["baseline"]["embedded"] = ["FREIGHT"]
    with pytest.raises(ValueError, match="already inside the benchmark"):
        type(g.plan).model_validate_json(json.dumps(d))


# --------------------------------------------------------------------------- physical channels


def test_geo04_only_mapped_cargoes_are_hit(g, dates):
    ln, r, prog = run(g, case(event(g, dates, "EV", fx(Channel.ROUTE_CAPACITY, 1.0, scope="ROUTE_A"), fx(Channel.FREIGHT, 1.0, scope="ROUTE_A"),
                                    fx(Channel.LEAD_TIME, 7, scope="ROUTE_A"), length=60)), books=False)
    lo, hi = dates[90], dates[90] + timedelta(days=60)
    held = {k: v for k, v in r.supply.lots.items() if v.wait_days.get("ROUTE_OUTAGE")}
    assert held and all(v.spec.route.startswith("ROUTE_A") for v in held.values())
    delayed = [v for v in r.supply.lots.values() if v.delays]
    assert delayed and all(v.spec.route.startswith("ROUTE_A") for v in delayed)
    for v in r.supply.lots.values():
        moved = [d for d in (v.departed_on, v.arrived_on) if d]
        assert not (v.spec.route.startswith("ROUTE_A") and any(lo <= d < hi for d in moved)), v.spec.lot_id
    # Freight: the cargo on the affected route pays it all, others none; the national cost carries half.
    base = g.plan.baseline.freight
    price = {k: float(v.spec.usd_per_l) for k, v in r.supply.lots.items() if lo <= v.spec.on < hi}
    on_a = {k: r.supply.lots[k].spec.route.startswith("ROUTE_A") for k in price}
    normal = g.plan.baseline.crude + g.plan.baseline.crack + g.plan.baseline.premium + base + g.plan.baseline.import_costs
    assert all(p == pytest.approx(normal + (base if on_a[k] else 0), abs=3e-6) for k, p in price.items())
    assert ln.costs.logistics.max() - ln.costs.logistics.min() == pytest.approx(base * 0.5)
    # Conservation and visible shortage.
    d = r.supply.days
    assert all(x.close_l == x.open_l + x.discharged_l - x.sold_l for x in d) and sum(x.requested_l - x.sold_l for x in d) > 0


def test_geo04_partial_closure_scales(g, dates):
    late = []
    for share in (0.2, 0.5, 1.0):
        _, r, _ = run(g, case(event(g, dates, "EV", fx(Channel.ROUTE_CAPACITY, share, scope="ROUTE_A"), length=120)))
        late.append(sum(1 for v in r.supply.lots.values() if v.wait_days.get("ROUTE_OUTAGE")))
    assert 0 < late[0] < late[1] < late[2]


def test_exposure_shares_hold_over_the_programme(g):
    ln, r, prog = run(g, case())
    n = len(prog.lots) // 10 * 10
    for group, key in ((g.plan.exposure.routes, "route"), (g.plan.exposure.suppliers, "supplier")):
        for x in group:
            assert sum(1 for v in prog.lots[:n] if v[key] == x.name) == round(x.share * n)
    assert sum(v["litres"] for v in prog.lots) == sum(v.spec.litres for v in r.supply.lots.values())


def test_geo05_eligibility_default_and_declared_substitute(g, dates):
    e = event(g, dates, "BAN", fx(Channel.SUPPLIER_CAPACITY, 1.0, scope="SUPPLIER_B"), length=120, default_in_transit=True)
    lo, hi = dates[90], dates[210]
    _, r, none = run(g, case(e))
    assert not [v for v in r.supply.lots.values() if v.spec.supplier == "SUPPLIER_B" and lo <= v.spec.on < hi]
    assert not [x for x in none.lots if x["status"] == "SUBSTITUTED"]  # nothing is invented
    gone = [x for x in none.lots if x["status"] == "DEFAULTED"]
    assert gone and all(x["supplier"] == "SUPPLIER_B" and x["on"] < lo for x in gone)
    claims = sum(v.receivable_open for v in r.supply.lots.values())
    assert claims == sum(v.value_usd for v in r.supply.lots.values() if v.state == "DEFAULTED") > 0
    sub = Substitute(supplier="SUPPLIER_C", replaces="SUPPLIER_B", max_share=0.5, premium=0.1, extra_days=10)
    _, r2, some = run(g, case(e, subs=(sub,)))
    lost, back = (sum(1 for x in some.lots if x["status"] == s) for s in ("NOT_ELIGIBLE", "SUBSTITUTED"))
    assert back and back <= lost + back and back == (lost + back) // 2
    lot = next(r2.supply.lots[x["lot"]].spec for x in some.lots if x["status"] == "SUBSTITUTED")
    assert lot.supplier == "SUPPLIER_C" and lot.lead_time_days == 30


def test_supply_events_leave_the_programme_untouched_without_shocks(g):
    w, c = g.world(g.plan.months), case()
    ln = g.lines(c, w)
    a = g.risk.plan.arms[0]
    t = physical.control_tape(w, ln, a)
    env = scenario_environment(w, t)
    sold = tuple(w.litres)
    from decimal import Decimal
    _, rows = _walk(env, a, tuple(Decimal(q) for q in sold))
    st, _ = supply_tape(env, t.tape_id, a, t.supply, rows)
    p = physical.programme(st, ln.tape, ln, g.plan.exposure).supply
    key = lambda x: [(o.lot_id, o.on, o.litres, o.usd_per_l, o.lead_time_days) for o in x.events if isinstance(o, Order)]
    assert key(p) == key(st)


# --------------------------------------------------------------------------- time


def test_geo06_continuations(report):
    c = report["continuations"]
    pair = {tuple(p["pair"]): p for p in c["pairs"]}
    assert pair[("PERMANENT", "ESCALATION")]["differ_from"] == "2027-06-01" and pair[("TEMPORARY", "PERMANENT")]["shared_decisions"] >= 5
    by = {(r["case_id"], r["arm_id"]): r["outcome"] for r in c["runs"]}
    order = [by[(v, "CAP_060")]["max_arrears_bob"] for v in ("TEMPORARY", "SLOW_RECOVERY", "PERMANENT", "ESCALATION")]
    assert order == sorted(order) and order[0] < order[-1]


def test_demand_fall_is_not_known_in_advance(g, dates):
    """Same cost, demand falls from day 90: no decision with an earlier cutoff may move, and later ones only through the fund."""
    ln, r, _ = run(g, case(event(g, dates, "EV", fx(Channel.DEMAND, -0.3), length=200)), arm="ADAPTIVE")
    _, calm, _ = run(g, case(), arm="ADAPTIVE")
    early = lambda x: [(d.cutoff_date, d.price_after, d.projected_position) for d in x.decisions if d.cutoff_date <= dates[90].isoformat()]
    assert early(r) == early(calm)
    assert r.supply.days[100].requested_l == 4_900_000 and r.supply.days[80].requested_l == 7_000_000


def test_mid_month_shock_is_known_only_on_its_day(g, dates):
    ln = g.lines(case(event(g, dates, "EV", fx(Channel.DIESEL, 0.3), at=100)), g.world(g.plan.months))
    assert dates[100].day != 1 and 100 in ln.starts and ln.costs.diesel[99] < ln.costs.diesel[100]
    pts = physical.control_tape(g.world(g.plan.months), ln, g.risk.plan.arms[0]).path.points
    assert all(p.available_at.date() == p.effective_on for p in pts)


# --------------------------------------------------------------------------- overlap (GEO-07)


def two(g, dates, a, b, channel=Channel.FREIGHT, second=100):
    return case(event(g, dates, "E1", a), event(g, dates, "E2", b, at=second))


def test_geo07_shared_driver_counts_once_and_separate_ones_compound(g, dates):
    S, C, ex = Overlap.SHARED, Overlap.COMPOUND, g.plan.exposure
    f = lambda m, **kw: fx(Channel.FREIGHT, m, **kw)
    get = lambda c: compose(c, ex, dates).get(Channel.FREIGHT, "ROUTE_A")[120]
    assert get(two(g, dates, f(0.5, overlap=S), f(0.75, overlap=S))) == pytest.approx(0.75)
    assert get(two(g, dates, f(0.5, overlap=C), f(0.75, driver="D2", overlap=C))) == pytest.approx(1.5 * 1.75 - 1)
    closed = lambda m, **kw: fx(Channel.ROUTE_CAPACITY, m, scope="ROUTE_A", overlap=C, **kw)
    t = compose(two(g, dates, closed(0.5), closed(0.5, driver="D2")), ex, dates)
    assert t.get(Channel.ROUTE_CAPACITY, "ROUTE_A")[120] == pytest.approx(0.75)


@pytest.mark.parametrize("a,b", [
    (dict(), dict()),  # nothing declared
    (dict(overlap=Overlap.SHARED), dict()),  # only one side
    (dict(overlap=Overlap.COMPOUND), dict(overlap=Overlap.COMPOUND)),  # same driver may not compound
    (dict(overlap=Overlap.SHARED), dict(overlap=Overlap.SHARED, driver="D2")),  # different drivers are not shared
])
def test_geo07_ambiguous_overlap_is_refused(g, dates, a, b):
    with pytest.raises(ShockError, match="both must declare"):
        compose(two(g, dates, fx(Channel.FREIGHT, 0.5, **a), fx(Channel.FREIGHT, 0.7, **b)), g.plan.exposure, dates)
    # The same pair is fine when the events never meet.
    compose(two(g, dates, fx(Channel.FREIGHT, 0.5, **a), fx(Channel.FREIGHT, 0.7, **b), second=300), g.plan.exposure, dates)


def test_geo07_opposite_moves_of_one_driver_are_refused(g, dates):
    S = Overlap.SHARED
    with pytest.raises(ShockError, match="opposite"):
        compose(two(g, dates, fx(Channel.DIESEL, 0.5, overlap=S), fx(Channel.DIESEL, -0.2, overlap=S)), g.plan.exposure, dates)


# --------------------------------------------------------------------------- dollars


def test_reserve_link_matches_hand_recursion(g):
    m = g.plan.reserves.maps[0]
    rng = np.random.default_rng(5)
    n = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
    litres, cost = 7e6 * n, 1.33 * np.exp(np.cumsum(rng.normal(0.03, 0.1, (40, 12)), axis=1))
    out, cap = rng.uniform(0, 200, 12), np.where(rng.random((40, 12)) < 0.2, 5e6 * n, np.nan)
    start, limit = reserve_path(cost, litres, 1.33, n, out, cap, m, 776.0)
    hit = 0
    for i in range(40):
        s, q = oracle.reserves(776.0, [(int(d), v, 1.33, c, o, None if np.isnan(k) else k) for d, v, c, o, k in zip(n, litres, cost[i], out, cap[i])],
                               m.comfort_musd, m.floor_musd, m.full_quota_usd, m.fuel_share)
        assert start[i] == pytest.approx(s, abs=1e-6)
        got = [None if np.isnan(v) else v for v in limit[i]]
        assert [v is None for v in got] == [v is None for v in q] and all(a is None or abs(a - b) <= 1 for a, b in zip(got, q))
        hit += any(v is not None for v in q)
    assert hit > 20


def test_no_shock_leaves_reserves_flat_and_dollars_free(g):
    ln = g.lines(case(), g.world(g.plan.months))
    assert np.allclose(ln.reserves, 776.0) and np.isnan(ln.quota).all()


def test_geo09_dollars_are_never_invented(g):
    c = next(x for f in g.plan.families if f.family == "GS10" for x in expand(f) if x.case_id == "GS10_HIGH_90D")
    ln, r, _ = run(g, c)
    frozen = [d for d in r.supply.days if d.fx_frozen]
    assert len(frozen) == 90 and all(d.usd_bought == 0 for d in frozen) and any(d.usd_gap > 0 and d.bob_covers_usd_gap for d in frozen)
    for d in r.supply.days:
        assert d.fx_quota is None or d.usd_bought <= d.fx_quota
        assert all(v >= 0 for v in d.cash.values())


def test_overlay_without_events_or_link_is_s08(report, g):
    """The control overlay reproduces accepted S08 paths; the full run reproduces its published shares."""
    o = next(x for x in g.plan.overlays if x.overlay_id == "S08_AS_ACCEPTED")
    ctx = g.risk
    p = sample(ctx.plan.condition("BASE"), ctx.plan.start, ctx.history, ctx.book, ctx.plan.namespace, 0, 2500).take(np.arange(2500), 37)
    assert overlay_paths(g, o, p, 37)[0].digest() == p.digest()
    kept = json.loads((EVIDENCE / identity(DEFAULT_PLAN)[0] / "report.json").read_text())
    got = next(x for x in kept["overlays"] if x["overlay_id"] == "S08_AS_ACCEPTED")["arms"]
    for row in csv.DictReader(S08.open()):
        if (row["condition_id"], row["months"]) == ("BASE", "36"):
            for k in ("fund_arrears", "stockout"):
                assert got[row["arm_id"]][k]["share"] == pytest.approx(float(row[f"{k}_share"]), abs=1e-12)


# --------------------------------------------------------------------------- evidence, ambiguity, interfaces


def test_geo08_hedge_interface_by_hand(report):
    h = next(x for x in report["hedge_interface"] if x["case_id"] == "GS05_HIGH_6M")
    contracts = int(0.5 * 210_000_000 // 158_987.294928)
    covered = contracts * 158_987.294928
    assert h["contracts"] == contracts == 660
    assert h["extra_cost_usd"] == pytest.approx(0.60 * 210e6) and h["payout_usd"] == pytest.approx(0.50 * covered)
    assert h["residual_usd"] == pytest.approx(h["basis_loss_usd"] + h["uncovered_volume_usd"]) and h["unfunded_until_payout_usd"] == h["extra_cost_usd"]


def test_geo10_only_past_months_are_used(g):
    d = list(g.risk.history.values)
    x = [None] + [0.1 * (i % 7) for i in range(1, len(d))]
    before = issue(d, x, 100, 3)
    d2, x2 = d[:101] + [9.0] * (len(d) - 101), x[:101] + [5.0] * (len(d) - 101)
    assert issue(d2, x2, 100, 3) == before
    b = crude(g.plan)
    out = ablation(d, [b[m] for m in g.risk.history.months], g.plan.indicator_rule)
    assert out[0]["indicator"] == "NO_CHANGE" and all(r["verdict"] in ("KEPT", "NOT_KEPT") for r in out[1:])
    # A predictor that really carries the future must be kept: the rule can say yes.
    lead = [d[min(i + 3, len(d) - 1)] / d[i] for i in range(len(d))]
    assert issue(d, [np.log(v) for v in lead], 100, 3)[0] == pytest.approx(d[103], rel=1e-9)


def test_geo10_missing_vintages_are_flagged(report):
    s = {i["indicator_id"]: i for i in report["evidence"]["indicators"]}
    assert s["GPR"]["status"] == "MISSING" and s["GPR"]["reason"]


def test_geo11_unweighted_sets_have_no_average(report):
    with pytest.raises(LikelihoodError, match="unweighted"):
        likelihood([None, None], [1, 2])
    with pytest.raises(LikelihoodError, match="never rescaled"):
        likelihood([0.2, 0.2], [1, 2])
    assert likelihood([0.75, 0.25], [0.0, 1.0]) == 0.25
    d = json.loads(DEFAULT_PLAN.read_text())
    d["families"][0]["events"][0]["probability"] = 0.1
    with pytest.raises(ValueError):
        type(load_plan(DEFAULT_PLAN)).model_validate_json(json.dumps(d))
    rows = [r for x in report["reverse"] for r in x["rows"]]
    assert all("passes_above_it" in r for r in rows)


def test_geo11_reverse_threshold_against_a_plain_fund(report, g):
    """CAP_060, 12 months of dearer diesel: the breach found by a ten-line fund lies at the same tested level."""
    b, w = g.plan.baseline, g.world(g.plan.months)
    n = np.bincount([(d.year - 2026) * 12 + d.month - 12 for d in days(g.risk.plan.start.start, w.end)])
    base = b.crude + b.crack + b.premium + b.freight + b.import_costs
    found = None
    for lv in [0.05 * k for k in range(21)]:
        costs = [((base + (lv * (b.crude + b.crack) if 3 <= k < 15 else 0)) * 11.75 + 0.8) for k in range(25)]
        if oracle.capped_fund(costs, 7e6 * n, 18.86, 0.60, 0.87, 1.5e9) < -1e7:
            found = lv
            break
    got = next(r for x in report["reverse"] if x["grid_id"] == "DIESEL_RISE" for r in x["rows"]
               if (r["arm_id"], r["constraint"], r["months"]) == ("CAP_060", "fund_arrears", 12))
    assert found == pytest.approx(got["smallest_tested_breach"])


def test_geo12_reviewer_custody(small, tmp_path, capsys):
    c = {"case_id": "SURPRISE", "mode": "DIRECT", "events": [json.loads(DEFAULT_PLAN.read_text())["variants"][0]["event"]]}
    f = tmp_path / "unseen.json"
    f.write_text(json.dumps({"set_id": "REHEARSAL", "author": "test", "cases": [c]}))
    plan = load_plan(small)
    with pytest.raises(GeoRunError, match="no unseen set"):
        unseen(plan, f)
    assert main(["geo", "commit", str(f)]) == 0
    digest = json.loads(capsys.readouterr().out)["unseen_commitment"]
    assert digest == commitment(f)
    locked = plan.model_copy(update={"unseen_commitment": digest})
    got = unseen(locked, f)
    assert len(got["rows"]) == 8 and not any(r["failed_checks"] for r in got["rows"])
    f.write_text(f.read_text().replace("SURPRISE", "EDITED"))
    with pytest.raises(GeoRunError, match="not the one"):
        unseen(locked, f)


# --------------------------------------------------------------------------- custody and evidence


def test_changed_crude_file_is_refused(tmp_path):
    d = json.loads(DEFAULT_PLAN.read_text())
    d["crude_sha256"] = "0" * 64
    p = tmp_path / "geo.json"
    p.write_text(json.dumps(d))
    assert main(["geo", "run", str(p), "--out", str(tmp_path)]) == 2


def test_case_command(capsys):
    assert main(["geo", "case", "GS01_LOW_1M", "--arm", "ADAPTIVE"]) == 0
    assert len(json.loads(capsys.readouterr().out)["monthly"]) == 25
    assert main(["geo", "case", "GS99", "--arm", "ADAPTIVE"]) == 2


def test_record_is_never_overwritten(report, tmp_path):
    d = write_run(report, tmp_path)
    for line in (d / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ")
        assert hashlib.sha256((d / name).read_bytes()).hexdigest() == digest
    with pytest.raises(GeoRunError, match="already recorded"):
        write_run(report, tmp_path)


def test_inputs_are_deterministic():
    before = DEFAULT_PLAN.read_bytes()
    subprocess.run([sys.executable, "experiments/s08_geo/make_inputs.py"], check=True)
    assert DEFAULT_PLAN.read_bytes() == before


def _same(a, b, at="report"):
    if isinstance(a, dict):
        assert a.keys() == b.keys(), at
        for k in a:
            _same(a[k], b[k], f"{at}.{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), at
        for i, (x, y) in enumerate(zip(a, b)):
            _same(x, y, f"{at}[{i}]")
    elif isinstance(a, float) and isinstance(b, (int, float)):
        assert a == pytest.approx(b, rel=1e-7, abs=1e-2 if "bob" in at or "usd" in at else 1e-9), at
    elif at.endswith(".detail"):
        return  # wording holds rounding noise of the platform
    else:
        assert a == b, at


def test_committed_evidence_matches():
    run_id = identity(DEFAULT_PLAN)[0]
    kept = EVIDENCE / run_id
    assert kept.is_dir(), f"no committed evidence for run {run_id}"
    rep = json.loads((kept / "report.json").read_text())
    assert rep["status"] == "PASS" and rep["run_id"] == run_id
    assert len(list(csv.DictReader((kept / "atlas.csv").open()))) == (114 + 1 + 4) * 8
    fresh = os.environ.get("BDPL_S08_GEO_RUN")
    if fresh:
        new = json.loads((Path(fresh) / run_id / "report.json").read_text())
        _same({k: v for k, v in rep.items() if k != "generated_at"}, {k: v for k, v in new.items() if k != "generated_at"})
