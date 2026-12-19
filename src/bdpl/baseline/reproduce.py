"""S00 reproduction of the frozen v0.1 experiment with a machine-readable diff.

Evaluations: E01 (legacy tests + saved outputs within declared tolerance),
E02 (duplicate policy ID rejected) and E03 (digest custody, immutable runs,
missing manifest rejected). See docs/slices/S00/README.md.
"""

from __future__ import annotations

import csv
import importlib.metadata as md
import json
import math
import platform
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bdpl import __version__
from bdpl.baseline.custody import (
    ArchiveManifest,
    CustodyError,
    canonical_json,
    extract_verified,
    load_manifest,
    sha256_bytes,
    sha256_file,
    verify_archive,
    write_immutable,
)
from bdpl.baseline.registry import LEGACY_V01, DuplicatePolicyError, PolicyRegistry, duplicates

RUNNER = Path(__file__).with_name("_legacy_runner.py")
LEGACY_SUBDIR = "diesel_lab"

# (saved output, row key columns)
ARTIFACTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("baseline_metrics.csv", ("policy",)),
    ("policy_grid.csv", ("policy", "cap", "levy", "capital")),
    ("forecast_scores.csv", ("model",)),
)


class Expected(BaseModel):
    """Counts the S00 acceptance criteria require (SLICES.md S00, E01)."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    legacy_tests_passed: int = 9
    unique_policies: int = 8
    registry_entries: int = 9
    grid_rows: int = 90
    pareto_rows: int = 64
    forecast_origins: int = 183
    observations: int = 243


class ReproduceSpec(BaseModel):
    """Everything that defines the experiment. Changing any field changes the run digest."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    experiment: str = "v0.1-default-export"
    paths: int = Field(default=3000, gt=0)
    months: int = Field(default=36, gt=0)
    seed: int = 42
    forecast_min_train: int = Field(default=60, gt=1)
    atol: float = Field(default=1e-9, ge=0)
    rtol: float = Field(default=1e-9, ge=0)
    expected: Expected = Expected()


def environment_fingerprint() -> dict[str, Any]:
    def ver(dist: str) -> str | None:
        try:
            return md.version(dist)
        except md.PackageNotFoundError:
            return None

    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "packages": {d: ver(d) for d in ("bdpl", "numpy", "pandas", "pydantic", "pytest")},
    }


def input_digest(manifest: ArchiveManifest, spec: ReproduceSpec) -> str:
    """Digest of every input that defines the run: archive, experiment spec and runner code."""
    return sha256_bytes(
        canonical_json(
            {
                "archive_sha256": manifest.sha256,
                "manifest": manifest.model_dump(mode="json"),
                "spec": spec.model_dump(mode="json"),
                "runner_sha256": sha256_file(RUNNER),
                "bdpl_version": __version__,
            }
        )
    )


def _tree_digests(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): sha256_file(p) for p in sorted(root.rglob("*")) if p.is_file()}


def _run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=900, check=False)


def run_legacy_tests(legacy_dir: Path, work: Path) -> dict[str, Any]:
    junit = work / "legacy_junit.xml"
    proc = _run(
        [sys.executable, "-I", "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "-o", "addopts=", f"--rootdir={legacy_dir}", f"--junitxml={junit}", "test_engine.py"],
        legacy_dir,
    )
    result: dict[str, Any] = {"returncode": proc.returncode, "stdout_tail": proc.stdout[-2000:], "stderr_tail": proc.stderr[-2000:]}
    if junit.is_file():
        suite = ET.parse(junit).getroot()
        suite = suite if suite.tag == "testsuite" else suite.find("testsuite")
        if suite is not None:
            total, fail, err, skip = (int(suite.get(k, "0")) for k in ("tests", "failures", "errors", "skipped"))
            result |= {"tests": total, "failures": fail, "errors": err, "skipped": skip, "passed": total - fail - err - skip}
    return result


def _num(s: str) -> float | None:
    try:
        return float(s)
    except ValueError:
        return None


def compare_csv(expected: Path, observed: Path, keys: tuple[str, ...], atol: float, rtol: float) -> dict[str, Any]:
    def read(p: Path) -> tuple[list[str], list[dict[str, str]]]:
        with p.open(newline="", encoding="utf8") as f:
            r = csv.DictReader(f)
            return list(r.fieldnames or []), list(r)

    ecols, erows = read(expected)
    ocols, orows = read(observed)
    out: dict[str, Any] = {"rows_expected": len(erows), "rows_observed": len(orows), "columns_match": ecols == ocols}
    problems: list[str] = []
    if ecols != ocols:
        problems.append(f"columns differ: {ecols} vs {ocols}")

    def index(rows: list[dict[str, str]], label: str) -> dict[tuple[str, ...], dict[str, str]]:
        idx: dict[tuple[str, ...], dict[str, str]] = {}
        for row in rows:
            k = tuple(row[c] for c in keys)
            if k in idx:
                problems.append(f"duplicate key in {label}: {k}")
            idx[k] = row
        return idx

    ei, oi = index(erows, "expected"), index(orows, "observed")
    missing, extra = sorted(set(ei) - set(oi)), sorted(set(oi) - set(ei))
    problems += [f"missing row {k}" for k in missing] + [f"unexpected row {k}" for k in extra]
    max_abs = max_rel = 0.0
    worst: dict[str, Any] | None = None
    compared = 0
    for k in sorted(set(ei) & set(oi)):
        for col in ecols:
            if col in keys or col not in oi[k]:
                continue
            ev, ov = ei[k][col], oi[k][col]
            fe, fo = _num(ev), _num(ov)
            compared += 1
            if fe is None or fo is None:
                if ev != ov:
                    problems.append(f"{k} {col}: {ev!r} != {ov!r}")
                continue
            if math.isnan(fe) and math.isnan(fo):
                continue
            a = abs(fe - fo)
            rel = a / abs(fe) if fe else (0.0 if a == 0 else math.inf)
            if a > max_abs:
                max_abs, worst = a, {"key": list(k), "column": col, "expected": fe, "observed": fo}
            max_rel = max(max_rel, rel)
            if not math.isclose(fe, fo, rel_tol=rtol, abs_tol=atol):
                problems.append(f"{k} {col}: {fe!r} vs {fo!r} (abs {a:.3e})")
    out |= {
        "values_compared": compared,
        "max_abs_diff": max_abs,
        "max_rel_diff": max_rel,
        "worst": worst,
        "problems": problems[:50],
        "problem_count": len(problems),
        "passed": not problems and len(erows) == len(orows),
    }
    return out


def _check(cid: str, what: str, expected: Any, observed: Any, passed: bool | None = None) -> dict[str, Any]:
    return {"id": cid, "check": what, "expected": expected, "observed": observed,
            "passed": bool(expected == observed if passed is None else passed)}


def reproduce(archive: Path, manifest_path: Path, out_root: Path, spec: ReproduceSpec | None = None) -> tuple[Path, dict[str, Any]]:
    """Verify custody, re-run v0.1 and record an immutable run. Returns (run_dir, report)."""
    spec = spec or ReproduceSpec()
    manifest = load_manifest(manifest_path)
    verify_archive(archive, manifest)
    digest = input_digest(manifest, spec)
    run_dir = out_root / digest[:16]
    if run_dir.exists():
        raise CustodyError(f"run already recorded, refusing to overwrite: {run_dir}")

    with tempfile.TemporaryDirectory(prefix="bdpl-s00-") as tmp:
        work = Path(tmp)
        root = extract_verified(archive, manifest, work / "legacy")
        legacy_dir = root / LEGACY_SUBDIR
        before = _tree_digests(root)
        tests = run_legacy_tests(legacy_dir, work)
        produced = work / "reproduced"
        proc = _run([sys.executable, "-I", "-B", str(RUNNER), str(legacy_dir), str(produced), spec.model_dump_json()], work)
        if proc.returncode != 0:
            raise RuntimeError(f"legacy runner failed:\n{proc.stderr[-4000:]}")
        after = _tree_digests(root)
        counts = json.loads((produced / "counts.json").read_text())
        diffs = {name: compare_csv(legacy_dir / name, produced / name, keys, spec.atol, spec.rtol) for name, keys in ARTIFACTS}
        outputs = {p.name: p.read_bytes() for p in sorted(produced.iterdir())}

    e = spec.expected
    entries, unique = counts["registry_entries"], counts["unique_policies"]
    try:
        PolicyRegistry.from_ids(entries, counts["labels"])
        successor_rejects = False
    except DuplicatePolicyError:
        successor_rejects = True
    checks = [
        _check("E01.tests", "legacy v0.1 tests pass", e.legacy_tests_passed,
               tests.get("passed"), tests.get("passed") == e.legacy_tests_passed and tests["returncode"] == 0),
        _check("E01.policies", "unique policies reproduced", e.unique_policies, len(unique)),
        _check("E01.grid", "policy grid rows", e.grid_rows, counts["grid_rows"]),
        _check("E01.pareto", "nondominated grid rows (audit)", e.pareto_rows, counts["pareto_rows"]),
        _check("E01.forecast", "forecast evaluation origins", e.forecast_origins, counts["forecast_origins"]),
        _check("E01.observations", "monthly observations", e.observations, counts["observations"]),
        *[_check(f"E01.diff.{name}", f"{name} within atol={spec.atol:g}, rtol={spec.rtol:g}", True, d["passed"]) for name, d in diffs.items()],
        _check("E01.inputs_unchanged", "legacy tree unchanged by test and run", True, before == after),
        _check("E02.legacy_duplicates", "v0.1 registry duplicates (finding A01)", ["risk_guard"], duplicates(entries)),
        _check("E02.successor_rejects", "successor registry rejects v0.1 duplicate", True, successor_rejects),
        _check("E02.successor_ids", "successor registry matches unique v0.1 policies", sorted(LEGACY_V01), sorted(unique)),
    ]
    status = "PASS" if all(c["passed"] for c in checks) else "FAIL"
    record = {
        "schema_version": 1,
        "slice": "S00",
        "run_id": digest[:16],
        "input_digest": digest,
        "created_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "archive": {"file": manifest.archive, "sha256": manifest.sha256, "members": len(manifest.members)},
        "spec": spec.model_dump(mode="json"),
        "runner_sha256": sha256_file(RUNNER),
        "environment": environment_fingerprint(),
    }
    report = {
        "run_id": record["run_id"],
        "status": status,
        "claim": "Reproduction of v0.1 against its own saved outputs; not independent validation or policy qualification.",
        "checks": checks,
        "legacy_tests": tests,
        "counts": counts,
        "diffs": diffs,
    }
    files = {
        "manifest.json": json.dumps(record, indent=2, sort_keys=True).encode() + b"\n",
        "report.json": json.dumps(report, indent=2, sort_keys=True, default=str).encode() + b"\n",
        **{f"reproduced/{n}": b for n, b in outputs.items()},
    }
    run_dir.mkdir(parents=True)
    for name, data in files.items():
        write_immutable(run_dir / name, data)
    sums = "".join(f"{sha256_bytes(b)}  {n}\n" for n, b in sorted(files.items()))
    write_immutable(run_dir / "SHA256SUMS", sums.encode())
    return run_dir, report
