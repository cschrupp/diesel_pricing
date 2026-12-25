"""BDPL command line: ``status`` (default), ``reproduce`` (S00), ``data`` (S01), ``price`` (S02), ``ledger`` (S03), ``supply`` (S04), ``replay`` (S05), ``control`` (S06), ``forecast`` (S07), ``risk`` (S08), ``geo`` (S08-GEO), ``hedge`` (S09), ``measures`` (S10), ``frontier`` (S11) and ``ui`` (S13)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from bdpl.status import ProjectStatus

DEFAULT_ARCHIVE = Path("legacy/v0.1/Bolivia_Diesel_Lab_v0.1.zip")
DEFAULT_OUT = Path("experiments/runs")

EXIT_FAIL = 1
EXIT_USAGE = 2
EXIT_CUSTODY = 3


def _reproduce(args: argparse.Namespace) -> int:
    from bdpl.baseline.custody import CustodyError
    from bdpl.baseline.reproduce import reproduce

    manifest = args.manifest or args.archive.with_name("MANIFEST.json")
    try:
        run_dir, report = reproduce(args.archive, manifest, args.out)
    except CustodyError as exc:
        print(json.dumps({"status": "CUSTODY_ERROR", "error": str(exc)}), file=sys.stderr)
        return EXIT_CUSTODY
    summary = {
        "status": report["status"],
        "run_dir": str(run_dir),
        "failed_checks": [c["id"] for c in report["checks"] if not c["passed"]],
        "max_abs_diff": {k: v["max_abs_diff"] for k, v in report["diffs"].items()},
    }
    print(json.dumps(summary, indent=2))
    return 0 if report["status"] == "PASS" else EXIT_FAIL


def _utc_arg(text: str):
    from datetime import UTC, datetime

    dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise argparse.ArgumentTypeError("timestamp needs a UTC offset, e.g. 2026-12-19T15:00:00Z")
    return dt.astimezone(UTC)


def _data(args: argparse.Namespace) -> int:
    from bdpl.data import cli

    return cli.run(args)


def _add_data(sub: argparse._SubParsersAction) -> None:
    from bdpl.data.catalogue import DEFAULT_CATALOGUE, DEFAULT_STORE

    data = sub.add_parser("data", help="S01: evidence catalogue, raw snapshots, as-of queries and reports")
    data.add_argument("--catalogue", type=Path, default=DEFAULT_CATALOGUE)
    data.add_argument("--store", type=Path, default=DEFAULT_STORE, help="local raw snapshot store (git-ignored)")
    dsub = data.add_subparsers(dest="data_command", required=True)
    rep = dsub.add_parser("report", help="inventory, quality, reconciliation and legal completeness")
    rep.add_argument("--out", type=Path, default=Path("experiments/runs/s01"), help="report root (never overwritten)")
    acq = dsub.add_parser("acquire", help="download a FRED series into the raw store")
    acq.add_argument("fred_id")
    ing = dsub.add_parser("ingest", help="record a local CSV snapshot in the raw store")
    ing.add_argument("file", type=Path)
    ing.add_argument("--source", required=True)
    ing.add_argument("--series", required=True)
    ing.add_argument("--date-column", required=True)
    ing.add_argument("--value-column", required=True)
    ing.add_argument("--unit", required=True)
    ing.add_argument("--retrieved-from", required=True)
    ing.add_argument("--retrieved-at", type=_utc_arg, required=True)
    ing.add_argument("--available-at", type=_utc_arg, required=True)
    ing.add_argument("--vintage", required=True)
    asof = dsub.add_parser("asof", help="what a series showed at a decision time")
    asof.add_argument("--series", required=True)
    asof.add_argument("--at", type=_utc_arg, required=True)
    asof.add_argument("--allow-retrospective", action="store_true")
    exp = dsub.add_parser("export", help="license-gated CSV export (restricted values redacted)")
    exp.add_argument("--series", action="append", default=None)
    exp.add_argument("--strict", action="store_true", help="fail instead of redacting")


def _add_price(sub: argparse._SubParsersAction) -> None:
    from bdpl.data.catalogue import DEFAULT_CATALOGUE, DEFAULT_STORE
    from bdpl.pricing.worksheet import DEFAULT_PLAN

    price = sub.add_parser("price", help="S02: auditable cost build-up, tax boundary and comparisons")
    price.add_argument("--catalogue", type=Path, default=DEFAULT_CATALOGUE)
    price.add_argument("--store", type=Path, default=DEFAULT_STORE, help="local raw snapshot store (git-ignored)")
    psub = price.add_subparsers(dest="price_command", required=True)
    one = psub.add_parser("sheet", help="price one cost sheet (JSON on stdout, nothing written)")
    one.add_argument("file", type=Path)
    ws = psub.add_parser("worksheet", help="run a worksheet plan: waterfall, sources, comparisons, shocks, mix")
    ws.add_argument("plan", type=Path, nargs="?", default=DEFAULT_PLAN)
    ws.add_argument("--out", type=Path, default=Path("experiments/runs/s02"), help="run root (never overwritten)")
    ws.add_argument("--dry-run", action="store_true", help="print the report instead of writing a run")


def _add_ledger(sub: argparse._SubParsersAction) -> None:
    from bdpl.data.catalogue import DEFAULT_CATALOGUE, DEFAULT_STORE
    from bdpl.ledger.runner import DEFAULT_PLAN

    led = sub.add_parser("ledger", help="S03: fund settlement, BOB/USD cash, claims, fiscal bridge and audit")
    led.add_argument("--catalogue", type=Path, default=DEFAULT_CATALOGUE)
    led.add_argument("--store", type=Path, default=DEFAULT_STORE, help="local raw snapshot store (git-ignored)")
    lsub = led.add_subparsers(dest="ledger_command", required=True)
    one = lsub.add_parser("tape", help="settle one tape with explicit costs (JSON on stdout, nothing written)")
    one.add_argument("file", type=Path)
    one.add_argument("--full", action="store_true", help="print the full book instead of a summary")
    rn = lsub.add_parser("run", help="run a ledger plan: S02 prices + tapes -> cash ladder, NAV, claims, fiscal bridge")
    rn.add_argument("plan", type=Path, nargs="?", default=DEFAULT_PLAN)
    rn.add_argument("--out", type=Path, default=Path("experiments/runs/s03"), help="run root (never overwritten)")
    rn.add_argument("--dry-run", action="store_true", help="print the report instead of writing a run")


def _add_supply(sub: argparse._SubParsersAction) -> None:
    from bdpl.ledger.supply.runner import DEFAULT_PLAN

    sup = sub.add_parser("supply", help="S04: cargo lots, inventory, unmet demand and USD availability")
    ssub = sup.add_subparsers(dest="supply_command", required=True)
    one = ssub.add_parser("tape", help="simulate one supply tape (JSON on stdout, nothing written)")
    one.add_argument("file", type=Path)
    one.add_argument("--full", action="store_true", help="print the full book instead of a summary")
    rn = ssub.add_parser("run", help="run a supply plan: tapes -> supply, unmet demand and cash failure causes")
    rn.add_argument("plan", type=Path, nargs="?", default=DEFAULT_PLAN)
    rn.add_argument("--out", type=Path, default=Path("experiments/runs/s04"), help="run root (never overwritten)")
    rn.add_argument("--dry-run", action="store_true", help="print the report instead of writing a run")


def _add_replay(sub: argparse._SubParsersAction) -> None:
    from bdpl.data.catalogue import DEFAULT_CATALOGUE
    from bdpl.policies.runner import DEFAULT_PLAN

    rep = sub.add_parser("replay", help="S05: decision calendar, price notices and baseline comparator replay")
    rsub = rep.add_subparsers(dest="replay_command", required=True)
    one = rsub.add_parser("tape", help="replay one tape (JSON on stdout, nothing written)")
    one.add_argument("file", type=Path)
    one.add_argument("--catalogue", type=Path, default=DEFAULT_CATALOGUE, help="S01 catalogue for the legal gate")
    one.add_argument("--full", action="store_true", help="print the full report instead of a summary")
    rn = rsub.add_parser("run", help="run a replay plan: tapes -> dated notices, explanations, daily prices")
    rn.add_argument("plan", type=Path, nargs="?", default=DEFAULT_PLAN)
    rn.add_argument("--out", type=Path, default=Path("experiments/runs/s05"), help="run root (never overwritten)")
    rn.add_argument("--dry-run", action="store_true", help="print the report instead of writing a run")


def _add_control(sub: argparse._SubParsersAction) -> None:
    from bdpl.policies.stabilize.runner import DEFAULT_PLAN

    ctl = sub.add_parser("control", help="S06: capped, adaptive, corridor and launch controllers with fund and supply")
    csub = ctl.add_subparsers(dest="control_command", required=True)
    one = csub.add_parser("tape", help="run one control tape (JSON on stdout, nothing written)")
    one.add_argument("file", type=Path)
    one.add_argument("--full", action="store_true", help="print the full report instead of a summary")
    rn = csub.add_parser("run", help="run a control plan: tapes -> decisions, settlement traces, closure reports")
    rn.add_argument("plan", type=Path, nargs="?", default=DEFAULT_PLAN)
    rn.add_argument("--out", type=Path, default=Path("experiments/runs/s06"), help="run root (never overwritten)")
    rn.add_argument("--dry-run", action="store_true", help="print the report instead of writing a run")


def _add_forecast(sub: argparse._SubParsersAction) -> None:
    from bdpl.forecasts.runner import DEFAULT_PLAN

    fc = sub.add_parser("forecast", help="S07: rolling-origin forecasts, anchors, forward curve and anchor ablation")
    fsub = fc.add_subparsers(dest="forecast_command", required=True)
    for name, text in (("scores", "backtest scores and retention only (JSON on stdout, nothing written)"),
                       ("curve", "forward-curve adapter cases (JSON on stdout, nothing written)"),
                       ("run", "run the full plan and record it")):
        one = fsub.add_parser(name, help=text)
        one.add_argument("plan", type=Path, nargs="?", default=DEFAULT_PLAN)
    one.add_argument("--out", type=Path, default=Path("experiments/runs/s07"), help="run root (never overwritten)")
    one.add_argument("--dry-run", action="store_true", help="print the report instead of writing a run")


def _add_risk(sub: argparse._SubParsersAction) -> None:
    from bdpl.risk.runner import DEFAULT_PLAN

    rk = sub.add_parser("risk", help="S08: joint scenarios, paired Monte Carlo, stress atlas and path drilldown")
    rsub = rk.add_subparsers(dest="risk_command", required=True)
    one = rsub.add_parser("path", help="regenerate one path and show one arm month by month (JSON, nothing written)")
    one.add_argument("condition")
    one.add_argument("path", type=int)
    one.add_argument("--arm", required=True)
    one.add_argument("--exact", action="store_true", help="also settle its first months with the accepted engines")
    one.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    ch = rsub.add_parser("challenge", help="reviewer: make a secret challenge seed and its public commitment (nothing stored)")
    ch.add_argument("plan", type=Path, nargs="?", default=DEFAULT_PLAN)
    rn = rsub.add_parser("run", help="run the full plan and record it (several minutes)")
    rn.add_argument("plan", type=Path, nargs="?", default=DEFAULT_PLAN)
    rn.add_argument("--out", type=Path, default=Path("experiments/runs/s08"), help="run root (never overwritten)")
    rn.add_argument("--dry-run", action="store_true", help="print the report instead of writing a run")
    rn.add_argument("--release", type=Path, default=None, help="reviewer's release file for a CHALLENGE plan; the secret is read from stdin")


def _add_geo(sub: argparse._SubParsersAction) -> None:
    from bdpl.geo.runner import DEFAULT_PLAN

    ge = sub.add_parser("geo", help="S08-GEO: external crises, dollar shortage, reverse stress and stress atlas")
    gsub = ge.add_subparsers(dest="geo_command", required=True)
    one = gsub.add_parser("case", help="one atlas case and one rule, month by month (JSON, nothing written)")
    one.add_argument("case")
    one.add_argument("--arm", required=True)
    one.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    cm = gsub.add_parser("commit", help="reviewer: digest of a file of unseen cases (nothing stored)")
    cm.add_argument("file", type=Path)
    un = gsub.add_parser("unseen", help="run the reviewer's committed cases, all of them")
    un.add_argument("file", type=Path)
    un.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    rn = gsub.add_parser("run", help="run the full plan and record it (several minutes)")
    rn.add_argument("plan", type=Path, nargs="?", default=DEFAULT_PLAN)
    rn.add_argument("--out", type=Path, default=Path("experiments/runs/s08_geo"), help="run root (never overwritten)")


def _add_hedge(sub: argparse._SubParsersAction) -> None:
    from bdpl.hedge.runner import DEFAULT_PLAN

    he = sub.add_parser("hedge", help="S09: hedge account, dollar reserve and the equal-money comparison (no trading)")
    hsub = he.add_subparsers(dest="hedge_command", required=True)
    one = hsub.add_parser("tape", help="settle one hedge account tape exactly (JSON on stdout, nothing written)")
    one.add_argument("file", type=Path)
    one.add_argument("--full", action="store_true", help="print the journal too")
    pa = hsub.add_parser("path", help="one stress tape or path number, month by month, settled by the exact engines")
    pa.add_argument("name")
    pa.add_argument("--arm", required=True)
    pa.add_argument("--programme", required=True)
    pa.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    rn = hsub.add_parser("run", help="run the full plan and record it (several minutes)")
    rn.add_argument("plan", type=Path, nargs="?", default=DEFAULT_PLAN)
    rn.add_argument("--out", type=Path, default=Path("experiments/runs/s09"), help="run root (never overwritten)")


def _add_measures(sub: argparse._SubParsersAction) -> None:
    from bdpl.measures.runner import DEFAULT_PLAN

    ms = sub.add_parser("measures", help="S10: purchasing options, VAT holiday, vouchers and cash support compared")
    msub = ms.add_subparsers(dest="measures_command", required=True)
    for name, text in (("bridge", "stated costs on one benchmark (JSON, nothing written)"), ("tax", "VAT holiday per litre and by who keeps it (JSON, nothing written)"),
                       ("support", "voucher ledger and equal-budget comparison (JSON, nothing written)"), ("run", "run the full plan and record it (several minutes)")):
        one = msub.add_parser(name, help=text)
        one.add_argument("plan", type=Path, nargs="?", default=DEFAULT_PLAN)
    one.add_argument("--out", type=Path, default=Path("experiments/runs/s10"), help="run root (never overwritten)")


def _add_frontier(sub: argparse._SubParsersAction) -> None:
    from bdpl.frontier.runner import DEFAULT_PLAN

    fr = sub.add_parser("frontier", help="S11: pricing rules on one self-sustaining fund, its size, and when it breaks")
    fsub = fr.add_subparsers(dest="frontier_command", required=True)
    st = fsub.add_parser("story", help="war and dollar shortage under one rule, month by month (JSON, nothing written)")
    st.add_argument("policy")
    st.add_argument("--contribution", type=float, default=None, help="BOB billions")
    st.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    ch = fsub.add_parser("challenge", help="reviewer: make a secret seed and its public commitment (nothing stored)")
    ch.add_argument("plan", type=Path, nargs="?", default=DEFAULT_PLAN)
    rn = fsub.add_parser("run", help="run the full plan and record it (about 15 minutes)")
    rn.add_argument("plan", type=Path, nargs="?", default=DEFAULT_PLAN)
    rn.add_argument("--out", type=Path, default=Path("experiments/runs/s11"), help="run root (never overwritten)")
    rn.add_argument("--release", type=Path, default=None, help="reviewer's release file for a CHALLENGE plan; the secret is read from stdin")


def _add_ui(sub: argparse._SubParsersAction) -> None:
    ui = sub.add_parser("ui", help="S13: the Spanish dashboard")
    usub = ui.add_subparsers(dest="ui_command", required=True)
    sv = usub.add_parser("serve", help="open the dashboard on this computer, with scenarios")
    sv.add_argument("--port", type=int, default=8713)
    bd = usub.add_parser("build", help="write the read-only dashboard as one HTML file (never overwritten)")
    bd.add_argument("--out", type=Path, default=Path("outputs/panel.html"))
    sc = usub.add_parser("scenario", help="run a scenario file downloaded from the dashboard (JSON, nothing written)")
    sc.add_argument("file", type=Path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bdpl", description=__doc__)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("status", help="print gate status (default)")
    rep = sub.add_parser("reproduce", help="S00: verify and re-run the frozen v0.1 prototype")
    rep.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    rep.add_argument("--manifest", type=Path, default=None, help="default: MANIFEST.json beside the archive")
    rep.add_argument("--out", type=Path, default=DEFAULT_OUT, help="run records root (never overwritten)")
    _add_data(sub)
    _add_price(sub)
    _add_ledger(sub)
    _add_supply(sub)
    _add_replay(sub)
    _add_control(sub)
    _add_forecast(sub)
    _add_risk(sub)
    _add_geo(sub)
    _add_hedge(sub)
    _add_measures(sub)
    _add_frontier(sub)
    _add_ui(sub)
    args = parser.parse_args(argv)
    if args.command == "reproduce":
        return _reproduce(args)
    if args.command == "data":
        return _data(args)
    if args.command == "price":
        from bdpl.pricing import cli as price_cli

        return price_cli.run(args)
    if args.command == "ledger":
        from bdpl.ledger import cli as ledger_cli

        return ledger_cli.run(args)
    if args.command == "supply":
        from bdpl.ledger.supply import cli as supply_cli

        return supply_cli.run(args)
    if args.command == "replay":
        from bdpl.policies import cli as replay_cli

        return replay_cli.run(args)
    if args.command == "control":
        from bdpl.policies.stabilize import cli as control_cli

        return control_cli.run(args)
    if args.command == "forecast":
        from bdpl.forecasts import cli as forecast_cli

        return forecast_cli.run(args)
    if args.command == "risk":
        from bdpl.risk import cli as risk_cli

        return risk_cli.run(args)
    if args.command == "geo":
        from bdpl.geo import cli as geo_cli

        return geo_cli.run(args)
    if args.command == "hedge":
        from bdpl.hedge import cli as hedge_cli

        return hedge_cli.run(args)
    if args.command == "measures":
        from bdpl.measures import cli as measures_cli

        return measures_cli.run(args)
    if args.command == "frontier":
        from bdpl.frontier import cli as frontier_cli

        return frontier_cli.run(args)
    if args.command == "ui":
        from bdpl.ui import cli as ui_cli

        return ui_cli.run(args)
    print(ProjectStatus().model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
