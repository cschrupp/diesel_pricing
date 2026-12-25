"""Why the dollar fund loses its protection when dollars are always scarce: does lending to the importer do it, or not refilling?

Same use as ``dollar_fund_links.py``: from a checkout of cb826fb, ``uv run python .../dollar_fund_lending.py OUT.json``. Asked after the results were seen.
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import dollar_fund_links as links

CASES = (("OWNER", "S13"), ("OWNER", "H01 1973 oil embargo"), ("OWNER", "H08 Sri Lanka FX crisis"), ("STUDY", "BOTH"))
READINGS = {"STEADY": {"free": False, "least": 4.9e6, "most": 4.9e6}, "FITTED": {"free": False, "least": 4.5e6, "most": float("inf")}}


def job(wanted):
    experiment, kernel, b = links.setup()
    name = next(x for x in b.cases if x[0] == wanted[0] and (x[1] == wanted[1] or wanted[0] == "OWNER" and x[1].startswith(wanted[1])))
    p, drain, around = experiment.world(b, *name)
    rows = []
    for reading, link in READINGS.items():
        kernel.LINK = link
        for policy in links.POLICIES:
            for lends in (True, False):
                for refills in (False, True):
                    h = b.plan.holding("USD_BCB").model_copy(update={"lends_dollars": lends, "refill_in_shortage": refills})
                    a, m, _ = experiment.run(b, p, drain, around, policy, h, b.plan.main_bob)
                    x = experiment.summarize(b, a, m, b.plan.main_bob)
                    rows.append({"case": name[1], "link": reading, "policy": policy, "lends_dollars": lends, "refill_in_shortage": refills, "broken": x["broken"], "unserved_share": x["unserved_share"]})
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as ex:
        rows = [r for got in ex.map(job, CASES) for r in got]
    Path(sys.argv[1]).write_text(json.dumps(rows, indent=1) + "\n")
