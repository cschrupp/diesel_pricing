"""Fit the observed BOB/USD history. Needs the raw files, which are not in this repository.

    uv run python experiments/s08/fx_history/fit_fx.py RAW_DIR

RAW_DIR holds ``compra.csv`` and ``venta.csv`` from https://github.com/mauforonda/dolares (folder
``datos/binance``) at the commit below. That repository states no licence, so only the monthly averages
computed here are kept. The files are checked by SHA-256 before use. Deterministic.

Every rule here (monthly averages, the 5% threshold, no smoothing of counts) was fixed before the first
risk run with these conditions.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
COMMIT = "3e0355de3fbc0199b57ef598c40698e3107433f6"
SHA256 = {"compra.csv": "646195d4d9a7ce8b37662323c76863390973f222f6dd85830501902322606318",
          "venta.csv": "20ebe2f88f2bb6e5cfcc68feb13b603a466dc9db37c2495a69f1465bd4694dd4"}
THRESHOLD = 0.05  # a month is RISE or FALL when its log change is beyond this
STATES = ("CALM", "FALL", "RISE")


def daily_median(path: Path) -> dict[str, float]:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256[path.name]:
        raise SystemExit(f"{path}: not the file this fit was made from")
    days = defaultdict(list)
    for row in csv.DictReader(raw.decode().splitlines()):
        if row["median"]:
            days[row["timestamp"][:10]].append(float(row["median"]))
    return {d: st.median(v) for d, v in days.items()}


def fit(raw: Path) -> dict:
    buy, sell = daily_median(raw / "compra.csv"), daily_median(raw / "venta.csv")
    days = sorted(buy.keys() & sell.keys())
    months = defaultdict(list)
    for d in days:
        months[d[:7]].append((buy[d] + sell[d]) / 2)
    level = {m: round(st.fmean(v), 4) for m, v in sorted(months.items())}
    keys = list(level)
    r = [math.log(level[b] / level[a]) for a, b in zip(keys, keys[1:])]
    state = ["RISE" if x > THRESHOLD else "FALL" if x < -THRESHOLD else "CALM" for x in r]
    counts = {a: {b: sum(p == a and q == b for p, q in zip(state, state[1:])) for b in STATES} for a in STATES}
    mean = st.fmean(r)
    lag1 = sum((a - mean) * (b - mean) for a, b in zip(r, r[1:])) / sum((x - mean) ** 2 for x in r)
    return {
        "source": f"https://github.com/mauforonda/dolares datos/binance at {COMMIT}; USDT offers on Binance P2P", "sha256": SHA256,
        "first_day": days[0], "last_day": days[-1], "days": len(days), "threshold": THRESHOLD,
        "monthly_mean_bob_per_usdt": level, "monthly_state": dict(zip(keys[1:], state)),
        "monthly_log_change": {"count": len(r), "mean": round(mean, 6), "sd": round(st.stdev(r), 6), "lag1_autocorrelation": round(lag1, 3)},
        "states": {s: {"months": len(v), "mean": round(st.fmean(v), 6), "sd": round(st.stdev(v), 6)}
                   for s in STATES if (v := [x for x, y in zip(r, state) if y == s])},
        "transition_counts": counts,
    }


if __name__ == "__main__":
    (HERE / "fx_fit.json").write_text(json.dumps(fit(Path(sys.argv[1])), indent=1) + "\n")
