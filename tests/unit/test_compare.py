"""E01 diff engine: declared tolerance, row keys and non-numeric fields."""

import pytest

from bdpl.baseline.reproduce import ReproduceSpec, compare_csv, input_digest
from bdpl.baseline.custody import ArchiveManifest, MemberDigest


def write(p, text):
    p.write_text(text)
    return p


@pytest.fixture
def expected(tmp_path):
    return write(tmp_path / "e.csv", "policy,x,flag\na,1.0,True\nb,2.0,False\n")


def cmp(expected, tmp_path, text, atol=1e-9, rtol=1e-9):
    return compare_csv(expected, write(tmp_path / "o.csv", text), ("policy",), atol, rtol)


def test_identical_passes(expected, tmp_path):
    r = cmp(expected, tmp_path, "policy,x,flag\nb,2.0,False\na,1.0,True\n")
    assert r["passed"] and r["max_abs_diff"] == 0 and r["values_compared"] == 4


def test_within_tolerance_passes_and_reports_diff(expected, tmp_path):
    r = cmp(expected, tmp_path, "policy,x,flag\na,1.0000000000001,True\nb,2.0,False\n")
    assert r["passed"] and 0 < r["max_abs_diff"] < 1e-12
    assert r["worst"]["key"] == ["a"]


def test_outside_tolerance_fails(expected, tmp_path):
    r = cmp(expected, tmp_path, "policy,x,flag\na,1.001,True\nb,2.0,False\n")
    assert not r["passed"] and r["problem_count"] == 1


def test_missing_row_fails(expected, tmp_path):
    r = cmp(expected, tmp_path, "policy,x,flag\na,1.0,True\n")
    assert not r["passed"] and any("missing row" in p for p in r["problems"])


def test_flag_change_fails(expected, tmp_path):
    assert not cmp(expected, tmp_path, "policy,x,flag\na,1.0,False\nb,2.0,False\n")["passed"]


def test_column_change_fails(expected, tmp_path):
    r = cmp(expected, tmp_path, "policy,x,flag,extra\na,1.0,True,0\nb,2.0,False,0\n")
    assert not r["passed"] and not r["columns_match"]


def _manifest(sha="a" * 64):
    return ArchiveManifest(name="n", archive="a.zip", sha256=sha, bytes=1,
                           members=(MemberDigest(path="p", sha256="b" * 64, bytes=1),), provenance="t")


def test_input_digest_changes_with_config_and_archive():
    base = input_digest(_manifest(), ReproduceSpec())
    assert base == input_digest(_manifest(), ReproduceSpec())
    assert base != input_digest(_manifest(), ReproduceSpec(seed=43))
    assert base != input_digest(_manifest(), ReproduceSpec(atol=1e-8))
    assert base != input_digest(_manifest("c" * 64), ReproduceSpec())
