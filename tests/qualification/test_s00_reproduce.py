"""S00 qualification: E01–E03 against the frozen v0.1 archive in legacy/v0.1/."""

import json
import shutil
from pathlib import Path

import pytest

from bdpl.__main__ import EXIT_CUSTODY, main
from bdpl.baseline.custody import CustodyError, sha256_file
from bdpl.baseline.reproduce import reproduce

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "legacy" / "v0.1" / "Bolivia_Diesel_Lab_v0.1.zip"
MANIFEST = ARCHIVE.with_name("MANIFEST.json")
AUDIT_SHA256 = "da183314821793a08504306b7097fcf8795e5eff2e9fa581bcc180ce2cb109fd"


@pytest.fixture(scope="module")
def first_run(tmp_path_factory):
    out = tmp_path_factory.mktemp("runs")
    run_dir, report = reproduce(ARCHIVE, MANIFEST, out)
    return out, run_dir, report


def test_archive_matches_r2_audit_digest():
    assert sha256_file(ARCHIVE) == AUDIT_SHA256
    assert json.loads(MANIFEST.read_text())["sha256"] == AUDIT_SHA256


def test_e01_reproduction_passes(first_run):
    _, _, report = first_run
    failed = [c for c in report["checks"] if not c["passed"]]
    assert report["status"] == "PASS", failed
    ids = {c["id"] for c in report["checks"]}
    assert {"E01.tests", "E01.policies", "E01.grid", "E01.forecast", "E02.successor_rejects"} <= ids


def test_e01_counts(first_run):
    counts = first_run[2]["counts"]
    assert len(counts["unique_policies"]) == 8 and len(counts["registry_entries"]) == 9
    assert counts["grid_rows"] == 90 and counts["forecast_origins"] == 183 and counts["observations"] == 243
    assert first_run[2]["legacy_tests"]["passed"] == 9


def test_e03_run_record_is_complete_and_read_only(first_run):
    _, run_dir, _ = first_run
    sums = dict(reversed(line.split("  ", 1)) for line in (run_dir / "SHA256SUMS").read_text().splitlines())
    assert set(sums) == {"manifest.json", "report.json", "reproduced/baseline_metrics.csv",
                         "reproduced/counts.json", "reproduced/forecast_scores.csv", "reproduced/policy_grid.csv"}
    for name, digest in sums.items():
        assert sha256_file(run_dir / name) == digest
    record = json.loads((run_dir / "manifest.json").read_text())
    assert record["archive"]["sha256"] == AUDIT_SHA256 and record["run_id"] == run_dir.name


def test_e03_rerun_refuses_to_overwrite(first_run):
    out, run_dir, _ = first_run
    before = {p: sha256_file(p) for p in run_dir.rglob("*") if p.is_file()}
    with pytest.raises(CustodyError, match="refusing to overwrite"):
        reproduce(ARCHIVE, MANIFEST, out)
    assert before == {p: sha256_file(p) for p in run_dir.rglob("*") if p.is_file()}


def test_e03_config_change_gives_new_run(first_run):
    from bdpl.baseline.reproduce import ReproduceSpec, input_digest
    from bdpl.baseline.custody import load_manifest

    m = load_manifest(MANIFEST)
    assert input_digest(m, ReproduceSpec(seed=43))[:16] != first_run[1].name


def test_e03_modified_byte_rejected(tmp_path):
    bad = tmp_path / ARCHIVE.name
    data = bytearray(ARCHIVE.read_bytes())
    data[len(data) // 2] ^= 0x01
    bad.write_bytes(bytes(data))
    shutil.copy(MANIFEST, tmp_path / "MANIFEST.json")
    with pytest.raises(CustodyError, match="digest mismatch"):
        reproduce(bad, tmp_path / "MANIFEST.json", tmp_path / "runs")
    assert not (tmp_path / "runs").exists()


def test_e03_missing_manifest_rejected_by_cli(tmp_path, capsys):
    shutil.copy(ARCHIVE, tmp_path / ARCHIVE.name)
    code = main(["reproduce", "--archive", str(tmp_path / ARCHIVE.name), "--out", str(tmp_path / "runs")])
    assert code == EXIT_CUSTODY
    assert "manifest missing" in capsys.readouterr().err
    assert not (tmp_path / "runs").exists()


def test_e01_diff_detects_a_real_change(tmp_path):
    """Non-vacuity: a different seed must FAIL the saved-output comparison."""
    from bdpl.baseline.reproduce import ReproduceSpec

    _, report = reproduce(ARCHIVE, MANIFEST, tmp_path, ReproduceSpec(seed=43))
    failed = {c["id"] for c in report["checks"] if not c["passed"]}
    assert report["status"] == "FAIL"
    assert {"E01.diff.baseline_metrics.csv", "E01.diff.policy_grid.csv"} <= failed
    assert "E01.diff.forecast_scores.csv" not in failed  # forecast does not depend on the seed
