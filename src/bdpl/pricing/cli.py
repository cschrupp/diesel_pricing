"""``bdpl price`` subcommands. JSON on stdout; exit 0 ok, 2 invalid input or unpriceable sheet, 3 custody."""

from __future__ import annotations

import argparse
import json
import sys

from bdpl.data.catalogue import CatalogueError, load
from bdpl.data.store import StoreError
from bdpl.pricing.engine import PricingError, calculate_reference, observation_index
from bdpl.pricing.worksheet import WorksheetError, load_sheet, result_json, run_plan, write_run


def _err(status: str, payload: dict, code: int) -> int:
    print(json.dumps({"status": status, **payload}, indent=2), file=sys.stderr)
    return code


def run(args: argparse.Namespace) -> int:
    try:
        loaded = load(args.catalogue, store=args.store)
        if args.price_command == "sheet":
            sheet = load_sheet(args.file)
            r = calculate_reference(sheet, instruments=loaded.instruments,
                                    observations=observation_index(loaded.observations), series=loaded.series)
            print(json.dumps(result_json(r), indent=2))
            return 0
        rep = run_plan(args.plan, loaded)
        if args.dry_run:
            print(json.dumps(rep, indent=2))
            return 0
        run_dir = write_run(rep, args.out)
    except PricingError as exc:
        return _err("UNPRICEABLE", {"problems": exc.problems}, 2)
    except WorksheetError as exc:
        msg = str(exc)
        return _err("CUSTODY_ERROR" if "already recorded" in msg else "INVALID_INPUT", {"error": msg},
                    3 if "already recorded" in msg else 2)
    except (CatalogueError, StoreError) as exc:
        return _err("CUSTODY_ERROR", {"error": str(exc)}, 3)
    print(json.dumps({
        "run_id": rep["run_id"], "run_dir": str(run_dir),
        "sheets": {s["sheet_id"]: {"gross": s["gross_rounded"], "claim": s["claim"], "rounding": s["rounding_status"]}
                   for s in rep["sheets"]},
        "books": {b["book_id"]: b["mix_net_bob_per_l"] for b in rep["books"]},
    }, indent=2))
    return 0
