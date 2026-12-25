"""``bdpl ui serve|build|scenario``. Exit 0 ok, 2 invalid input or missing evidence, 3 the output file already exists."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from bdpl.planning.runner import PlanningError
from bdpl.ui import scenario, server
from bdpl.ui.evidence import EvidenceError, bundle


def run(args: argparse.Namespace) -> int:
    try:
        if args.ui_command == "build":
            html, _ = server.page(live=False)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("xb") as f:
                f.write(html)
            print(json.dumps({"panel_id": bundle()["id"], "file": str(args.out), "bytes": len(html)}, indent=2))
        elif args.ui_command == "scenario":
            print(json.dumps(scenario.run(scenario.Desk.open(), scenario.read(args.file.read_bytes())), indent=2, ensure_ascii=False))
        else:
            with server.Server(args.port, scenario.Desk.open()) as s:
                print(f"Panel {bundle()['id']}: http://{server.HOST}:{s.server_address[1]}/  (Ctrl+C para cerrar)", flush=True)
                try:
                    s.serve_forever()
                except KeyboardInterrupt:
                    pass
    except FileExistsError as exc:
        print(json.dumps({"status": "CUSTODY_ERROR", "error": f"ya existe {exc.filename}"}, ensure_ascii=False), file=sys.stderr)
        return 3
    except scenario.ScenarioError as exc:
        print(json.dumps({"status": "INVALID_INPUT", "problems": exc.problems}, indent=2, ensure_ascii=False), file=sys.stderr)
        return 2
    except (EvidenceError, PlanningError, OSError) as exc:
        print(json.dumps({"status": "INVALID_INPUT", "error": str(exc)}, indent=2, ensure_ascii=False), file=sys.stderr)
        return 2
    return 0
