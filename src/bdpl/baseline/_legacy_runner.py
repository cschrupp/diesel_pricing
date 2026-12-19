"""Re-run the v0.1 default experiment from a verified extraction.

Executed as ``python -I _legacy_runner.py <legacy_dir> <out_dir> <spec_json>`` in a
separate process so that the legacy ``engine`` module never shares state with
BDPL. It mirrors ``app.render`` / ``app.py --export`` without importing ``app``
(which needs plotly); the dashboard labels are read from ``app.py`` as a literal.
"""

import ast
import json
import sys
from pathlib import Path


def _labels(app_py: Path) -> dict:
    tree = ast.parse(app_py.read_text(encoding="utf8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "LABELS" for t in node.targets):
            return ast.literal_eval(node.value)
    raise SystemExit("LABELS not found in app.py")


def main() -> None:
    legacy_dir, out_dir, spec = Path(sys.argv[1]), Path(sys.argv[2]), json.loads(sys.argv[3])
    sys.path.insert(0, str(legacy_dir))
    import engine  # noqa: PLC0415  (legacy module, resolved from legacy_dir only)
    import pandas as pd  # noqa: PLC0415

    if Path(engine.__file__).resolve().parent != legacy_dir.resolve():
        raise SystemExit(f"engine resolved outside legacy dir: {engine.__file__}")
    labels = _labels(legacy_dir / "app.py")
    c = engine.Config()
    data = engine.load_data()
    d, f = engine.scenarios(data, c, spec["paths"], spec["months"], spec["seed"])
    # Same semantics as app.render: the dict comprehension collapses duplicate IDs.
    outs = {p: engine.simulate(d, f, c, p) for p in engine.POLICIES}
    results = pd.DataFrame([{"policy": labels[p], **engine.metrics(o, c)} for p, o in outs.items()])
    grid = engine.search(d, f, c)
    frame, scores, _ = engine.forecast(data, spec["forecast_min_train"])

    out_dir.mkdir(parents=True, exist_ok=False)
    results.to_csv(out_dir / "baseline_metrics.csv", index=False)
    grid.to_csv(out_dir / "policy_grid.csv", index=False)
    scores.to_csv(out_dir / "forecast_scores.csv", index=False)
    counts = {
        "registry_entries": list(engine.POLICIES),
        "unique_policies": list(outs),
        "labels": labels,
        "observations": int(len(data)),
        "first_observation": data.index[0].strftime("%Y-%m"),
        "last_observation": data.index[-1].strftime("%Y-%m"),
        "forecast_origins": int(len(frame)),
        "grid_rows": int(len(grid)),
        "pareto_rows": int(grid["pareto"].sum()),
        "scenario_shape": [int(x) for x in d.shape],
    }
    (out_dir / "counts.json").write_text(json.dumps(counts, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
