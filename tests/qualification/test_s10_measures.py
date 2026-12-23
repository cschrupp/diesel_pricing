"""S10 qualification: E55 to E60 on a reduced plan, and custody of the full evidence.

CI runs the full plan once and sets ``BDPL_S10_RUN`` to its folder; the comparison with the committed
evidence then runs field by field. Without it, the run identity is still checked.
"""

import hashlib
import json
import os
import subprocess
import sys
from decimal import Decimal as D
from fractions import Fraction as F
from pathlib import Path

import numpy as np
import pytest
import s10_oracle as oracle
from pydantic import ValidationError

from bdpl.__main__ import main
from bdpl.geo.shocks import expand
from bdpl.measures import purchasing, sourcing, tax
from bdpl.measures.bridge import BridgeError, bridge
from bdpl.measures.contracts import MeasuresPlan, TaxPlanSpec
from bdpl.measures.reports import markdown
from bdpl.measures.runner import DEFAULT_PLAN, MeasuresError, bridge_part, context, identity, load_plan, load_sheet, run_plan, write_run
from bdpl.pricing.contracts import CostCategory
from bdpl.social import incidence
from bdpl.social.contracts import ProgrammeCase
from bdpl.social.ledger import settle

EVIDENCE = Path("docs/slices/S10/evidence")
GEO = Path("docs/slices/S08-GEO/evidence/d1790b544ec1cfca/report.json")
near = lambda x, **kw: pytest.approx(float(x), **({"rel": 1e-9} | kw))


@pytest.fixture(scope="module")
def plan():
    return load_plan(DEFAULT_PLAN)


@pytest.fixture(scope="module")
def g(plan):
    return context(plan)[0]


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    """2,500 paths, four options, two overlays and one physical family."""
    d = json.loads(DEFAULT_PLAN.read_text())
    d["paths"] = 2500
    p = d["purchasing"]
    p["options"] = [o for o in p["options"] if o["option_id"] in ("TODAY", "CHEAPEST", "TODAY_STOCK_30", "GOVERNOR_LOW")]
    p["overlays"], p["physical_families"], p["physical_rules"] = ["ORDINARY", "LINKED"], ["GS08"], ["PASS_THROUGH"]
    p["physical_start_shifts_days"] = [0, 5]
    f = tmp_path_factory.mktemp("s10") / "measures.json"
    f.write_text(json.dumps(d))
    return f


@pytest.fixture(scope="module")
def report(small):
    return run_plan(small)


def edited(change):
    d = json.loads(DEFAULT_PLAN.read_text())
    change(d)
    return MeasuresPlan.model_validate_json(json.dumps(d))


def test_every_run_check_passes(report):
    assert report["status"] == "PASS", [c for c in report["checks"] if not c["passed"]]
    text = markdown(report)
    assert "never probabilities for Bolivia" in text and "are invented" in text


# --------------------------------------------------------------------------- E55


@pytest.mark.parametrize("row, margin", [(0, "0.40"), (1, "0.90")])
def test_e55_same_benchmark_leaves_only_cost_lines(plan, row, margin):
    b = bridge_part(plan)[row]
    net, gross = oracle.normalized(margin)
    assert F(b["normalized_net"]) == net and float(b["normalized_gross"]) == near(gross)
    assert b["benchmark_part"] == D("-0.35") and b["lines"]["BENCHMARK"]["kind"] == "NOT_A_SAVING"
    assert b["benchmark_part"] + b["of_which_cost_lines"] + b["of_which_margin"] == b["reported_net_gap"]
    assert b["of_which_cost_lines"] == D("-0.36") and b["saving_status"] == "REPORTED_NOT_VERIFIED"


def test_e55_lower_exchange_rate_reading(plan):
    x = bridge_part(plan)[0]["if_the_benchmark_gap_is_exchange_rate"]
    k = oracle.GOVERNOR["BENCHMARK"] / oracle.GOV["BENCHMARK"]
    assert float(x["implied_bob_per_usd"]) == near(F("11.75") * k)
    assert float(x["added_to_premium_and_freight"]) == near((oracle.GOVERNOR["PREMIUM"] + oracle.GOVERNOR["FREIGHT"]) * (1 / k - 1))


def test_e55_unlike_build_ups_are_refused(plan):
    a, b = load_sheet(plan.bridge.base_sheet), load_sheet(plan.bridge.other_sheets[0])
    swap = lambda **kw: b.model_copy(update=kw)
    with pytest.raises(BridgeError, match="different grade"):
        bridge(a, swap(grade="diesel S-500"), plan.bridge)
    with pytest.raises(BridgeError, match="tax change is a separate measure"):
        bridge(a, swap(tax_rule=b.tax_rule.model_copy(update={"vat_rate": D(0)})), plan.bridge)
    with pytest.raises(BridgeError, match="not a zero cost"):
        bridge(a, swap(components=b.components[:-1]), plan.bridge)
    inside = lambda s: s.model_copy(update={"components": tuple(c.model_copy(update={"includes": (CostCategory.MARGIN,)}) if c.category is CostCategory.PREMIUM else c
                                                                for c in s.components)})
    with pytest.raises(BridgeError, match="double count"):  # a margin already inside the premium
        bridge(inside(a), inside(b), plan.bridge)


# --------------------------------------------------------------------------- E56


def test_e56_month_13_rise(report, plan):
    rows = {r["credit"]: r for r in report["tax"]["per_litre"]}
    assert rows["REFUNDED"]["rise_when_it_ends"] == near(F(100, 87) - 1) and round(rows["REFUNDED"]["rise_when_it_ends"], 6) == 0.149425
    for c in plan.tax.credits:
        assert rows[c.case_id]["rise_when_it_ends"] == near(oracle.exit_rise(str(c.taxed_input_share)), rel=1e-10)


def test_e56_holiday_lasts_twelve_months_then_ends():
    cliff = tax.rates(TaxPlanSpec(plan_id="AA", title="t", zero_from=1, zero_months=12), 0.13, 37)
    assert cliff[0] == 0.13 and not cliff[1:13].any() and (cliff[13:] == 0.13).all()
    slow = tax.rates(TaxPlanSpec(plan_id="BB", title="t", zero_from=1, zero_months=12, return_months=12), 0.13, 37)
    assert slow[13] == pytest.approx(0.13 / 12) and slow[24] == slow[36] == 0.13 and (np.diff(slow[12:25]) > 0).all()


def test_e56_cap_makes_the_fund_pay_the_returning_tax(report):
    k, total = oracle.cliff(F("16.41"), F("0.60"))
    got = report["tax"]["through_a_cap"]
    assert got["months_to_catch_up"] == k == 5
    assert got["sum_of_net_gaps"] == near(total) and got["fund_pays_bob"] == near(total * 7_000_000 * 365 / 12)


def test_e56_walk_against_a_plain_loop():
    rng = np.random.default_rng(5)
    cost = np.round(16.41 * np.exp(np.cumsum(rng.normal(0, 0.06, (20, 30)), axis=1)), 6)
    litres = np.full(30, 210e6)
    r = tax.rates(TaxPlanSpec(plan_id="AA", title="t", zero_from=1, zero_months=12, return_months=3), 0.13, 30)
    for rule, cap in (("PASS_THROUGH", None), ("CAP_TOTAL", 0.60)):
        w = tax.walk(cost, litres, r, 18.86, rule, 0.60)
        for i in range(20):
            prices, end, low = oracle.monthly_fund(list(cost[i]), list(litres), list(r), 18.86, cap)
            assert w["price"][i] == pytest.approx(prices, abs=1e-9)
            assert w["balance"][i, -1] == pytest.approx(end, abs=1) and min(w["balance"][i].min(), 0) == pytest.approx(low, abs=1)


def test_e56_tax_outside_the_cap_moves_at_once():
    cost, litres = np.full((1, 20), 16.41), np.full(20, 1.0)
    r = tax.rates(TaxPlanSpec(plan_id="AA", title="t", zero_from=1, zero_months=12), 0.13, 20)
    p = tax.walk(cost, litres, r, 18.86, "CAP_NET_OF_TAX", 0.60)["price"][0]
    assert p[1] == p[12] == 16.41 and p[13] == 18.86


def test_e56_money_is_conserved_on_paths(report):
    """What buyers no longer pay is lost by the treasury or by the fund, on average and in every plan."""
    for r in report["tax"]["on_paths"]:
        if r["plan"] != "NO_HOLIDAY":
            assert r["mean_paid_at_pump_less_bob"] == pytest.approx(r["mean_vat_lost_bob"] + r["mean_fund_worse_off_bob"], abs=5)


# --------------------------------------------------------------------------- E57


def test_e57_every_boliviano_is_assigned(report):
    rows = {(r["credit"], r["scope"], r["captured_by_price"]): r for r in report["tax"]["capture"]}
    assert len(rows) == 27
    full = F("16.41") * F(13, 87) * 7_000_000 * 365
    a = rows["REFUNDED", "EVERYONE", 0.5]
    assert a["treasury_loses_bob"] == near(full) and a["buyers_gain_bob"] == a["sellers_gain_bob"] == near(full / 2)
    none = rows["REFUNDED", "PRIVATE_ONLY", 0.0]
    assert none["buyers_gain_bob"] == 0 and none["exempt_share"] == 0.2 and none["sellers_gain_bob"] == near(full / 5)
    moved = rows["REFUNDED", "PRIVATE_ONLY", 1.0]
    assert moved["exempt_share"] == 0.6 and moved["treasury_loses_bob"] == near(full * F(3, 5)) and moved["price_gap_between_sellers"] == near(F("16.41") * F(13, 87))
    for c, s in (("REFUNDED", "0"), ("HALF_LOST", "0.5")):
        assert rows[c, "EVERYONE", 0.5]["rise_when_it_ends"] == near(oracle.exit_rise(s, F(1, 2)), rel=1e-10)


# --------------------------------------------------------------------------- E58


def case(claims, *, money="1000.00", admin="100.00", holders=3, **kw):
    prog = {"programme_id": "PROG", "appropriation_bob": money, "administration_bob": admin, "benefit_bob_per_l": "2.0000", "eligible_categories": ["TRANSIT"],
            "fully_reserved": False, "rule": "FIRST_COME", "reimbursement_lag_days": 30} | kw
    rights = [{"voucher_id": f"V{h}", "holder": f"H{h}", "category": "TRANSIT", "month": "2027-01-01", "max_litres": "100"} for h in range(1, holders + 1)]
    rows = [{"claim_id": f"C{i}", "voucher_id": v, "on": f"2027-01-{d:02d}", "litres": q, "provider": "SHOP", "receipt": r} for i, (v, d, q, r) in enumerate(claims)]
    return settle(ProgrammeCase.model_validate_json(json.dumps({"case_id": "TEST", "title": "t", "programme": prog, "entitlements": rights, "claims": rows, "closes_on": "2027-01-31"})))


def test_e58_duplicates_limits_and_expiry(report):
    c = next(x for x in report["programmes"] if x["case_id"] == "MISUSE")
    assert [r["outcome"] for r in c["claims"]] == ["PAID", "DUPLICATE", "PAID", "LIMIT_USED", "WRONG_MONTH", "PAID", "NOT_ISSUED", "PAID", "NOT_ISSUED"]
    assert c["benefits_paid_bob"] == 120 + 80 + 200 + 199.98 and c["leakage_bob"] == 200 and c["litres_over_limit"] == 30


def test_e58_oversubscription_never_becomes_debt(report):
    by = {c["case_id"]: c for c in report["programmes"]}
    q, s, r = by["OVERSUBSCRIBED_QUEUE"], by["OVERSUBSCRIBED_SHARED"], by["FULLY_RESERVED"]
    assert [x["paid_bob"] for x in q["claims"]] == [200, 200, 200, 200, 100, 0, 0, 0, 0]
    assert [x["paid_bob"] for x in s["claims"]] == [100] * 9
    assert q["unmet_bob"] == s["unmet_bob"] == 900 and q["promised_beyond_budget_bob"] == 900
    assert r["promised_beyond_budget_bob"] == 0 and r["waiting_list"] == 5 and r["unspent_bob"] == 100
    assert all(c["owed_beyond_appropriation_bob"] == 0 for c in by.values())


def test_e58_same_sale_twice_even_with_another_voucher():
    c = case([("V1", 5, "50", "R1"), ("V2", 6, "50", "R1")])
    assert [r["outcome"].value for r in c["claims"]] == ["PAID", "DUPLICATE"] and c["benefits_paid_bob"] == D("100.00")


def test_e58_shared_cut_rounds_down_and_stays_inside():
    c = case([("V1", 5, "100", "R1"), ("V2", 6, "100", "R2"), ("V3", 7, "100", "R3")], money="200.00", rule="PRO_RATA", monthly_ceiling_bob="100.00")
    assert [r["paid_bob"] for r in c["claims"]] == [D("33.33")] * 3 and c["unspent_bob"] == D("0.01") and all(c["checks"].values())


def test_e58_random_programmes_hold_every_identity():
    rng = np.random.default_rng(11)
    for _ in range(200):
        n = int(rng.integers(1, 25))
        days_ = np.sort(rng.integers(1, 32, n))
        claims = [(f"V{rng.integers(1, 7)}", int(d), f"{rng.integers(1, 15000) / 100:.2f}", f"R{rng.integers(1, 20)}") for d in days_]
        kw = {"rule": "PRO_RATA", "monthly_ceiling_bob": "250.00"} if rng.random() < 0.5 else {}
        c = case(claims, money=f"{rng.integers(100, 900)}.00", fully_reserved=bool(rng.random() < 0.5), holders=5, **kw)
        assert all(c["checks"].values()), c["checks"]


def test_e58_shared_rule_needs_a_ceiling():
    with pytest.raises(ValidationError, match="monthly ceiling"):
        case([], rule="PRO_RATA")


# --------------------------------------------------------------------------- E59


def test_e59_shares_by_hand(report, plan):
    gs = plan.incidence.groups
    mid = sum(F(str(x.litres_share)) * oracle.group_reach(str(x.passed_on.mid), str(x.vulnerable_users.mid), str(x.vulnerable_customers.mid)) for x in gs)
    assert mid == F("0.184") and report["incidence"]["vulnerable_share_of_fuel_cost"]["mid"] == near(mid)
    rows = {r["instrument"]: r for r in report["incidence"]["instruments"]}
    assert rows["CASH"]["split"]["vulnerable"] == near(F("0.92") * F("0.8") * F("0.8")) and rows["VAT_CUT"]["split"]["vulnerable"] == near(mid)
    assert rows["TRANSIT"]["split"]["vulnerable"] == near(F("0.95") * F("0.9") * F("0.9") * F("0.7") * F("0.45"))
    assert rows["CASH"]["split"]["unspent"] == near(F("0.92") * F("0.2"))


def test_e59_ranges_contain_random_interior_points(plan):
    s, rng = plan.incidence, np.random.default_rng(3)
    lo, hi = map(float, incidence.extremes(s))
    for _ in range(500):
        at = lambda r: float(r.low) + rng.random() * float(r.high - r.low)
        v = 0.0
        for x in s.groups:
            t = at(x.passed_on)
            v += float(x.litres_share) * ((1 - t) * at(x.vulnerable_users) + t * at(x.vulnerable_customers))
        assert lo - 1e-12 <= v <= hi + 1e-12


def test_e59_break_even_is_a_real_tie(report, plan):
    cash = next(i for i in plan.incidence.instruments if i.kind.value == "CASH")
    for e in report["incidence"]["break_even"].values():
        u, l = D(str(e["smallest_uptake_for_cash_to_match"])), D(str(e["largest_leakage_for_cash_to_match"]))
        got = lambda uptake, leak: float(incidence.split(plan.incidence, cash, cash.administration.mid, uptake, leak, D(1), D(1))["vulnerable"])
        assert got(u, cash.leakage.mid) == pytest.approx(e["vulnerable_share_of_vat_cut"]) == got(cash.uptake.mid, l)


def test_e59_budget_buys_the_stated_vat_rate(report):
    year = 7_000_000 * 365
    for r in report["incidence"]["equal_budget"]:
        if r["instrument"] == "VAT_CUT":
            v = F(str(r["vat_rate_it_buys"]))
            assert float(year * (F("16.41") * F(13, 87) - F("16.41") * v / (1 - v))) == pytest.approx(r["budget_bob"], rel=1e-9)
            assert r["spent_if_demand_runs_over_bob"] == near(F("1.1") * int(r["budget_bob"]))
        else:
            assert r["spent_if_demand_runs_over_bob"] == r["budget_bob"]


def test_e59_groups_must_stay_synthetic():
    with pytest.raises(ValidationError):
        edited(lambda d: d["incidence"].update(evidence_class="OBSERVATION"))


def test_e59_war_case(report):
    net = (F("0.993191") * F("0.3") + F("0.166809") * F("0.25") + F("0.137872") * F("0.5")) * F("11.75")
    k = report["incidence"]["crisis"]
    assert k["net_rise_bob_per_l"] == near(net) and k["hold_price_for_everyone_bob"] == near(net * 7_000_000 * 184)
    assert k["extra_paid_by_vulnerable_bob"]["mid"] == near(net * F(100, 87) * 7_000_000 * 184 * F("0.184"), abs=0.01)


# --------------------------------------------------------------------------- E60


def test_e60_search_against_brute_force(plan):
    s = plan.purchasing
    for offers, field in ((s.suppliers, "supplier_tenths"), (s.routes, "route_tenths")):
        for stress in s.stresses:
            for limit in s.limits_tenths:
                left = getattr(stress, field)
                caps = [min(o.max_tenths, limit, left.get(o.name, 10)) for o in offers]
                m, want = sourcing.cheapest(offers, limit, left), oracle.cheapest([str(o.usd_per_l) for o in offers], caps)
                assert (m is None) == (want is None) and (m is None or (F(m.usd_per_l) == want and sum(m.tenths.values()) == 10))


def test_e60_volume_that_cannot_be_bought_is_said(report):
    rows = {(r["stress_id"], r["limit_percent"]): r for r in report["purchasing"]["sourcing"]}
    r = rows["ROUTE_A_LOST", 100]
    assert not r["feasible"] and r["deliverable_percent"] == 90 and "net_change_bob_per_l" not in r


def test_e60_today_reproduces_the_accepted_overlays(report, g, plan):
    """Today's option must give the S08-GEO results on the paths both runs share."""
    from bdpl.geo.experiment import run_overlay_batch

    today = purchasing.build(plan.purchasing, g)[0]
    for name in ("ORDINARY", "LINKED"):
        o = next(x for x in g.plan.overlays if x.overlay_id == name)
        a, b = run_overlay_batch(g, o, 0), purchasing.run_batch(g, plan.purchasing, plan.months, today, name, 0)
        assert a["digest"] == b["digest"]
        for rule in plan.purchasing.rules:
            assert np.allclose(a["arms"][rule]["unserved_share"], b["rules"][rule]["unserved_share"], atol=1e-9)


def test_e60_today_reproduces_the_accepted_physical_cases(report):
    kept = {(r["case_id"], r["arm_id"]): r["outcome"] for r in json.loads(GEO.read_text())["atlas"]}
    rows = [r for r in report["purchasing"]["physical"] if r["option_id"] == "TODAY" and r["start_shift_days"] == 0]
    assert len(rows) == 9 and all(r["unserved_l"] == kept[r["case_id"], r["rule"]]["unserved_l"] for r in rows)


def test_e60_only_the_start_date_moves(g, plan):
    c = next(c for f in g.plan.families if f.family == "GS08" for c in expand(f) if c.case_id == "GS08_MID_30D")
    moved = purchasing.shifted(c, 15)
    assert [(b.onset - a.onset).days for a, b in zip(c.events, moved.events)] == [15] * len(c.events)
    assert all(a.model_copy(update={"onset": b.onset}) == b for a, b in zip(c.events, moved.events)) and purchasing.shifted(c, 0) == c
    with pytest.raises(ValidationError, match="accepted S08-GEO date first"):
        edited(lambda d: d["purchasing"].update(physical_start_shifts_days=[5, 10]))


def test_e60_every_option_faces_the_same_dollar_limit(plan, g):
    c = next(c for f in g.plan.families if f.family == "GS11" for c in expand(f) if c.case_id == "GS11_HIGH_6M")
    ls = [purchasing.option_lines(g, c, o) for o in purchasing.build(plan.purchasing, g)]
    assert all(np.array_equal(ls[0].quota, x.quota, equal_nan=True) for x in ls) and (ls[0].quota == 0).any()
    for x in ls:  # each cost segment carries one limit only
        q = np.nan_to_num(x.quota, nan=-1)
        assert all(len(set(q[x.segment == k])) == 1 for k in range(len(x.starts)))


def test_e60_stock_cost_by_hand(report, g):
    s = next(x for x in report["purchasing"]["stock_cost_range"] if x["level"] == "MID")
    litres = 20 * 7_000_000
    usd = litres * F("1.328510")
    a_year = usd * F("0.10") * F("11.75") + F(litres, 1000) * 5 * 12 * F("11.75")
    assert s["usd_to_buy_it"] == near(usd) and s["net_bob_per_l"] == near(a_year / (7_000_000 * 365))


def test_e60_price_parts_add_up(report):
    for o in report["purchasing"]["options"]:
        parts = sum(o[k] for k in ("premium_bob", "freight_bob", "import_bob", "margin_bob", "stock_bob"))
        assert parts == pytest.approx(o["net_change_bob_per_l"], abs=1e-9)


def test_e60_offer_book_must_match_the_accepted_cost(tmp_path):
    d = json.loads(DEFAULT_PLAN.read_text())
    d["purchasing"]["suppliers"][0]["usd_per_l"] = "0.100"
    f = tmp_path / "m.json"
    f.write_text(json.dumps(d))
    with pytest.raises(MeasuresError, match="accepted baseline"):
        context(load_plan(f))
    with pytest.raises(ValidationError, match="invented"):
        edited(lambda d: d["purchasing"].update(evidence_class="OBSERVATION"))


# --------------------------------------------------------------------------- custody and evidence


def test_commands(capsys, tmp_path):
    assert main(["measures", "bridge"]) == 0
    assert len(json.loads(capsys.readouterr().out)) == 2
    assert main(["measures", "support"]) == 0
    assert set(json.loads(capsys.readouterr().out)) == {"programmes", "incidence"}
    assert main(["measures", "run", str(tmp_path / "absent.json")]) == 2


def test_record_is_never_overwritten(report, tmp_path):
    d = write_run(report, tmp_path)
    for line in (d / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ")
        assert hashlib.sha256((d / name).read_bytes()).hexdigest() == digest
    with pytest.raises(MeasuresError, match="already recorded"):
        write_run(report, tmp_path)


def test_inputs_are_deterministic():
    before = DEFAULT_PLAN.read_bytes()
    subprocess.run([sys.executable, "experiments/s10/make_inputs.py"], check=True)
    assert DEFAULT_PLAN.read_bytes() == before


def _same(a, b, at="report"):
    if isinstance(a, dict):
        assert a.keys() == b.keys(), at
        for k in a:
            _same(a[k], b[k], f"{at}.{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), at
        for n, (x, y) in enumerate(zip(a, b)):
            _same(x, y, f"{at}[{n}]")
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
    fresh = os.environ.get("BDPL_S10_RUN")
    if fresh:
        new = json.loads((Path(fresh) / run_id / "report.json").read_text())
        _same({k: v for k, v in rep.items() if k != "generated_at"}, {k: v for k, v in new.items() if k != "generated_at"})
