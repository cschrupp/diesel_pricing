"""S01 qualification on the committed catalogue: E04–E08 and CHV-01 end to end, offline."""

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bdpl.__main__ import main
from bdpl.data.acquire import AcquisitionError, acquire_fred
from bdpl.data.catalogue import CatalogueError, build_report, load, load_catalogue, report_digest, write_report
from bdpl.data.contracts import Acquisition, EvidenceClass, VintageMode
from bdpl.data.store import RawStore

ROOT = Path(__file__).resolve().parents[2]
CAT = ROOT / "data/catalogue/catalogue.json"
FIXTURE = ROOT / "data/fixtures/v01_diesel_monthly_proxy.csv"


@pytest.fixture
def loaded():
    return load(CAT, repo_root=ROOT)


def test_catalogue_integrity_and_labels(loaded):
    cat = loaded.catalogue
    v01 = loaded.series["V01_EIA_GULF_ULSD_M_TRANSCRIBED"]
    assert v01.evidence_class is EvidenceClass.PROXY and v01.vintage_mode is VintageMode.RETROSPECTIVE
    assert "ARGUS" in v01.proxy_for
    assert len(loaded.observations) == 243  # v0.1 documented count, June 2006 – August 2026
    assert {s.source_id for s in cat.sources if s.acquisition is Acquisition.ARCHIVED} == {"V01_TRANSCRIPTION"}


def test_fixture_is_the_frozen_archive_member():
    manifest = json.loads((ROOT / "legacy/v0.1/MANIFEST.json").read_text())
    member = next(m for m in manifest["members"] if m["path"] == "diesel_lab/diesel_monthly.csv")
    snap = load_catalogue(CAT).snapshots[0]
    assert snap.sha256 == member["sha256"]


def test_tampered_fixture_refused(tmp_path):
    shutil.copytree(ROOT / "data", tmp_path / "data")
    f = tmp_path / "data/fixtures/v01_diesel_monthly_proxy.csv"
    f.write_bytes(f.read_bytes().replace(b"4.208", b"4.209"))
    with pytest.raises(CatalogueError, match="digest"):
        load(tmp_path / "data/catalogue/catalogue.json", repo_root=tmp_path)


@pytest.mark.parametrize("mutation, message", [
    (lambda c: c["sources"].append(dict(c["sources"][0])), "duplicate source"),
    (lambda c: c["series"][0].update(source_id="NOPE"), "unknown source"),
    (lambda c: c["targets"][0]["requirements"][0]["needs_instruments"].append("DS_9999"), "unknown instrument"),
    (lambda c: c["instruments"][0].update(acquisition="ARCHIVED"), "raw_sha256"),
])
def test_inconsistent_catalogue_rejected(tmp_path, mutation, message):
    c = json.loads(CAT.read_text())
    mutation(c)
    p = tmp_path / "c.json"
    p.write_text(json.dumps(c))
    with pytest.raises(CatalogueError, match=message):
        load_catalogue(p)


def test_e08_chv01_exact_replay_blocked(loaded):
    legal = {t["target_id"]: t for t in build_report(loaded)["legal_completeness"]}
    assert (legal["P01_ANH_REPLAY"]["status"], legal["P01_ANH_REPLAY"]["label"]) == ("BLOCKED", "ANH_PROXY")
    gaps = " ".join(g for r in legal["P01_ANH_REPLAY"]["requirements"] for g in r["gaps"])
    assert "RAN_0050_2026: REPORTED_ONLY" in gaps and "ARGUS_ULSD_COLONIAL_62 MISSING" in gaps
    assert (legal["P06_CHV_REPLAY"]["status"], legal["P06_CHV_REPLAY"]["label"]) == ("BLOCKED", "CHV_PROXY")


def test_e04_blocked_offline(loaded):
    (rec,) = build_report(loaded)["reconciliation"]
    assert rec["status"] == "BLOCKED" and "REFERENCED" in rec["blocked_reason"]


def fake_fred(change: dict[str, str] | None = None, missing: tuple[str, ...] = (), series_id="MDFUELUSGULF",
              units="Dollars per Gallon", drop_tail=0):
    """A FRED-table-shaped HTML page built from the fixture, with chosen synthetic edits."""
    rows = FIXTURE.read_text().splitlines()[1:]
    meta = (f'<table><tbody><tr><th scope="row">Series ID</th><td>{series_id}</td></tr>'
            f'<tr><th scope="row">Units</th><td>{units}</td></tr>'
            '<tr><th scope="row">Date Range</th><td>2006-06-01 to 2026-09-01</td></tr>'
            '<tr><th scope="row">Last Updated</th><td>2026-09-02 12:17 PM CDT</td></tr></tbody></table>')
    body = ['<table><thead><tr><th scope="col">DATE</th><th scope="col">VALUE</th></tr></thead><tbody>']
    extra = []
    for i, r in enumerate([*rows, "2026-09-01,4.000"][:drop_tail or None]):
        d, v = r.split(",")
        v = "" if d in missing else (change or {}).get(d, v)
        if i < 200:
            body.append(f'<tr><th scope="row" class="pe-5">{d}</th><td class="pe-5">{v}</td></tr>')
        else:  # like FRED: rows past the first page in a hidden div
            extra.append(f"#{d}|{v}")
    body.append('</tbody></table><div id="extra-rows" style="display:none">' + "\n".join(extra) + "</div>")
    return f"<html><body>{meta}{''.join(body)}</body></html>".encode()


@pytest.mark.parametrize("kw, message", [
    ({"series_id": "DDFUELUSGULF"}, "expected 'MDFUELUSGULF'"),
    ({"units": "Dollars per Barrel"}, "units"),
    ({"drop_tail": -1}, "do not span Date Range"),  # truncated page
])
def test_acquisition_fails_closed_on_unexpected_page(tmp_path, kw, message):
    with pytest.raises(AcquisitionError, match=message):
        acquire_fred("MDFUELUSGULF", catalogue=load_catalogue(CAT), store=RawStore(tmp_path),
                     fetch=lambda url: fake_fred(**kw))
    assert RawStore(tmp_path).manifests() == []


def test_e04_acquired_reference_reconciles_and_lists_each_difference(tmp_path):
    store = RawStore(tmp_path / "raw")
    clock = lambda: datetime(2026, 12, 19, 15, tzinfo=UTC)  # noqa: E731
    m = acquire_fred("MDFUELUSGULF", catalogue=load_catalogue(CAT), store=store,
                     fetch=lambda url: fake_fred({"2022-06-01": "4.300"}, missing=("2008-01-01",)), now=clock)
    assert m.retrieved_from == "https://fred.stlouisfed.org/data/MDFUELUSGULF"
    assert m.binding.vintage == "FRED-MDFUELUSGULF-20261219T150000Z"
    page = RawStore(tmp_path / "raw").manifest(m.derived_from)
    assert page.media_type == "text/html" and page.binding is None and "2026-09-02" in page.note
    loaded = load(CAT, repo_root=ROOT, store=tmp_path / "raw")
    assert loaded.sources["FRED_MDFUELUSGULF"].acquisition is Acquisition.ARCHIVED
    report = build_report(loaded)
    (rec,) = report["reconciliation"]
    assert rec["status"] == "DIFFERENCES"
    assert [(d["period"], d["reference"], d["candidate"]) for d in rec["differences"]] == [
        ("2008-01-01", None, "2.551"), ("2022-06-01", "4.300", "4.286")]
    assert rec["only_in_reference"] == ["2026-09-01"] and rec["matched"] == 241
    assert any("kept as MISSING" in f for f in report["quality"]["flags"])
    assert FIXTURE.read_bytes().count(b"4.286") == 1  # the original transcription is untouched


def test_report_run_is_digest_named_and_never_overwritten(tmp_path, loaded):
    run_dir, report = write_report(loaded, tmp_path)
    assert run_dir.name == report_digest(load(CAT, repo_root=ROOT)) == report["run_id"]
    assert {p.name for p in run_dir.iterdir()} == {"report.json", "SUMMARY.md", "SHA256SUMS"}
    with pytest.raises(CatalogueError, match="already recorded"):
        write_report(loaded, tmp_path)


def test_cli_offline_paths(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(ROOT)
    store = ["data", "--store", str(tmp_path / "raw")]
    assert main([*store, "report", "--out", str(tmp_path / "runs")]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["legal_completeness"]["P01_ANH_REPLAY"]["label"] == "ANH_PROXY"
    asof = [*store, "asof", "--series", "V01_EIA_GULF_ULSD_M_TRANSCRIBED", "--at", "2026-12-04T00:00:00Z"]
    assert main(asof) == 1  # retrospective series refuses a silent as-of answer
    assert main([*asof, "--allow-retrospective"]) == 0
    assert json.loads(capsys.readouterr().out)["label"] == "RETROSPECTIVE"
    assert main([*store, "asof", "--series", "V01_EIA_GULF_ULSD_M_TRANSCRIBED", "--at", "2026-12-01T00:00:00Z",
                 "--allow-retrospective"]) == 0
    assert json.loads(capsys.readouterr().out)["observations"] == []  # snapshot not yet retrieved


def test_cli_ingest_rejects_invalid_before_recording(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(ROOT)
    bad = tmp_path / "bad.csv"
    bad.write_text("observation_date,MDFUELUSGULF\n2026-01-01,1\n2026-01-01,1\n")
    args = ["data", "--store", str(tmp_path / "raw"), "ingest", str(bad), "--source", "FRED_MDFUELUSGULF",
            "--series", "EIA_GULF_ULSD_M", "--date-column", "observation_date", "--value-column", "MDFUELUSGULF",
            "--unit", "USD/gal", "--retrieved-from", "manual", "--retrieved-at", "2026-12-19T15:00:00Z",
            "--available-at", "2026-12-19T15:00:00Z", "--vintage", "MANUAL-1"]
    assert main(args) == 2
    assert "duplicate period" in capsys.readouterr().err
    assert RawStore(tmp_path / "raw").manifests() == []
    bad.write_text("observation_date,MDFUELUSGULF\n2026-01-01,1\n")
    assert main(args) == 0
    assert len(RawStore(tmp_path / "raw").manifests()) == 1


def test_cli_export_has_no_restricted_values(capsys, monkeypatch, tmp_path):
    monkeypatch.chdir(ROOT)
    assert main(["data", "--store", str(tmp_path / "raw"), "export"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 244 and all(",PROXY,PUBLIC_REDISTRIBUTABLE," in ln for ln in lines[1:])
