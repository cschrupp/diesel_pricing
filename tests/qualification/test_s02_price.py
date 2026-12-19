"""S02 qualification on the committed plan, sheets and S01 catalogue: E09–E14 and run custody."""

import json
import shutil
from decimal import Decimal
from pathlib import Path

import pytest

from bdpl.__main__ import main
from bdpl.data.catalogue import load
from bdpl.pricing.worksheet import DEFAULT_PLAN, run_plan

D = Decimal
EVIDENCE = Path("docs/slices/S02/evidence")


@pytest.fixture(scope="module")
def report():
    return run_plan(DEFAULT_PLAN, load())


def _sheet(rep, sid):
    return next(s for s in rep["sheets"] if s["sheet_id"] == sid)


def test_e09_government_sheet(report):
    g = _sheet(report, "GOV_2026_11_30")
    assert g["net_bob_per_l"] == "16.41"
    assert D(g["gross_unrounded"]).quantize(D("1e-10")) == D("18.8620689655")
    assert g["gross_rounded"] == "18.86" and g["rounding_status"] == "ASSUMED"
    assert g["claim"] == "SCENARIO" and g["input_claim"] == "REPORTED"


def test_e10_governor_range(report):
    lo, hi = _sheet(report, "GOVERNOR_LOW"), _sheet(report, "GOVERNOR_HIGH")
    assert (D(lo["net_bob_per_l"]), D(hi["net_bob_per_l"])) == (D("15.30"), D("15.80"))
    q = D("0.0001")
    assert (D(lo["gross_unrounded"]).quantize(q), D(hi["gross_unrounded"]).quantize(q)) == (D("17.5862"), D("18.1609"))
    cmp_ = report["comparisons"][0]
    assert cmp_["assumptions"]["tax_rule"].startswith("TAX_IVA13_INCL_ASSUMED")
    assert D(cmp_["delta_vs_baseline"]["NET"]["GOVERNOR_LOW"]) == D("-1.11")


def test_e11_proxy_benchmark_from_s01_observation(report):
    p = _sheet(report, "PPI_PROXY_2026_08")
    b = next(ln for ln in p["lines"] if ln["category"] == "BENCHMARK")
    assert (b["amount_in"], b["unit"], b["evidence_class"]) == ("4.208", "USD/gal", "PROXY")
    assert b["observation"].startswith("V01_EIA_GULF_ULSD_M_TRANSCRIBED@2026-08-01 raw 5a77055d70da")
    assert D(b["bob_per_l"]).quantize(D("0.0001")) == D("13.0617")
    assert _sheet(report, "GOV_PREM_FREIGHT_USD100")["gross_rounded"] == "17.45"


def test_e13_shock_and_mix(report):
    s = report["shocks"][0]
    assert D(s["by_category_pct"]["BENCHMARK"]) == 56
    assert D(s["by_category_pct"]["PREMIUM"]) == 20 and D(s["by_category_pct"]["MARGIN"]) == 0
    assert D(s["net_pct"]) < 56
    b = report["books"][0]
    total = sum(D(v["volume_l"]) * D(v["net_bob_per_l"]) for v in b["lots"].values())
    total += D(b["domestic"]["volume_l"]) * D(b["domestic"]["cost_bob_per_l"])
    assert total == D(b["total_cost_bob"])
    assert D(report["parity_vs_actual"][0]["actual_minus_parity_bob_per_l"]) > 0


def test_e14_no_sheet_claims_exact_or_authoritative(report):
    assert {s["claim"] for s in report["sheets"]} <= {"SCENARIO", "SYNTHETIC"}
    assert {s["rounding_status"] for s in report["sheets"]} == {"ASSUMED"}
    assert all(any("IEHD UNAVAILABLE" in r for r in s["reasons"]) for s in report["sheets"])


def test_committed_evidence_matches_current_run(report):
    assert (EVIDENCE / report["run_id"] / "report.json").is_file(), \
        f"evidence for run {report['run_id']} not committed; regenerate docs/slices/S02/evidence"
    committed = json.loads((EVIDENCE / report["run_id"] / "report.json").read_text())
    committed.pop("generated_at")
    assert committed == json.loads(json.dumps(report))


def test_cli_worksheet_writes_once(tmp_path, capsys):
    assert main(["price", "worksheet", "--out", str(tmp_path)]) == 0
    out = json.loads(capsys.readouterr().out)
    run_dir = Path(out["run_dir"])
    assert {p.name for p in run_dir.iterdir()} == {"report.json", "WORKSHEET.md", "SHA256SUMS"}
    assert out["sheets"]["GOV_2026_11_30"]["gross"] == "18.86"
    assert main(["price", "worksheet", "--out", str(tmp_path)]) == 3


def test_cli_sheet_and_invalid_inputs(tmp_path, capsys):
    assert main(["price", "sheet", "experiments/s02/sheets/gov_2026_11_30.json"]) == 0
    assert json.loads(capsys.readouterr().out)["gross_rounded"] == "18.86"
    src = json.loads(Path("experiments/s02/sheets/gov_2026_11_30.json").read_text())
    src["components"].append({"component_id": "GOV_STORAGE", "category": "STORAGE", "amount": "0.05",
                              "unit": "BOB/L", "evidence_class": "ASSUMPTION", "source_ref": "test"})
    bad = tmp_path / "double.json"
    bad.write_text(json.dumps(src))
    assert main(["price", "sheet", str(bad)]) == 2
    assert "double count" in capsys.readouterr().err
    src["fx"] = {"fx_id": "FX_INV", "kind": "REFERENCE", "bob_per_usd": "0.0851", "evidence_class": "ASSUMPTION",
                 "source_ref": "inverted"}
    bad.write_text(json.dumps(src))
    assert main(["price", "sheet", str(bad)]) == 2
    assert "looks inverted" in capsys.readouterr().err


def test_cli_plan_with_unknown_sheet(tmp_path):
    shutil.copytree("experiments/s02", tmp_path / "s02")
    plan = tmp_path / "s02" / "worksheet.json"
    w = json.loads(plan.read_text())
    w["comparisons"][0]["sheet_ids"].append("NOPE")
    plan.write_text(json.dumps(w))
    assert main(["price", "worksheet", str(plan), "--dry-run"]) == 2
