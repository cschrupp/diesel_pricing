# S05 evidence

| Run | How produced | Contents |
|---|---|---|
| [`e38b67e6aec44111`](evidence/e38b67e6aec44111/NOTICES.md) | `uv run python -m bdpl replay run --out docs/slices/S05/evidence` on 2026-12-19, offline, tracked tapes and S01 catalogue only | 4 tapes, 17 policies (14 replayed, 2 `EXACT` requests blocked, 1 oracle) |

Files: `report.json` (every decision with the quotes it used, notices, daily prices and the oracle; compact JSON,
exact decimals as strings), `NOTICES.md` (readable notices and explanations), `decisions.csv` (one row per epoch),
`daily.csv` (price in force and oracle per day) and `SHA256SUMS`. The run ID is a digest of the plan, every tape,
the S01 catalogue and the `bdpl.policies`, `bdpl.pricing` contracts/engine and `bdpl.data` contracts/legal/catalogue
source. CI (`.github/workflows/s05.yml`) recomputes it and checks `SHA256SUMS`; `test_committed_evidence_matches`
compares the committed `report.json` with a fresh run field by field.

## Identity checks (all 4 tapes PASS)

`INFORMATION_BEFORE_CUTOFF`, `WINDOW_AS_DECLARED`, `STATISTIC_RECOMPUTES`, `CALENDAR_RULE`, `VERSION_IN_FORCE`,
`FALLBACK_BOUNDED`, `PRICE_CHAIN`, `SCHEDULE_FROM_NOTICES`, `EXACT_GATED`, `ORACLE_ISOLATED`.

## Headline results (synthetic quotes; every price is claim `SYNTHETIC`)

Baseline tape: Dec 2026 to Jun 2027, start price 18.86 BOB/L, benchmark +25% from 15 Feb to 31 Mar then +10%, FX
11.75 → 12.40 on 1 Mar. Gap = price in force minus the P00 oracle (infeasible same-day cost), over 212 days.

| Policy | Changes | Largest rise / fall (BOB/L) | Last price | Mean gap | Mean abs gap | Days below oracle |
|---|---:|---|---:|---:|---:|---:|
| P01 ANH proxy (MA7, ≥5% daily trigger) | 4 | +0.98 / −0.09 | 21.63 | −0.06 | 0.63 | 84 |
| P02 monthly pass-through (prior month) | 4 | +2.48 / −2.12 | 21.02 | −0.49 | 1.26 | 94 |
| P03 MA7 monthly | 6 | +2.36 / −2.09 | 21.00 | −0.21 | 0.86 | 109 |
| P03 MA30 monthly | 4 | +3.47 / −0.99 | 21.02 | −0.36 | 1.23 | 94 |
| P03 MA60 monthly | 4 | +2.11 / −0.13 | 21.80 | −0.53 | 1.13 | 84 |
| P03 MA90 monthly | 4 | +1.66 / 0 | 21.50 | −0.78 | 1.00 | 116 |

What it shows, without ranking:

- The daily-trigger proxy tracks cost most closely but moved the pump price three times in six days during the shock
  (18.86 → 19.81 → 20.74 → 21.72, 17–23 Feb), each with one day's notice. Monthly rules give 7–8 days' notice and lag
  cost: every monthly comparator sits below the oracle on average in a rising market (under-recovery that S06's fund
  would have to finance).
- Longer windows smooth the fall but keep prices high after the shock ends (MA60/MA90 still above MA7 in June).
- The window choice changes the path materially, which is why the window is a fixed, dated version (E31).

Other tapes: E28 (leap February 2028, Navidad and Carnaval cutoffs, one short-notice block), E29 (feed outage: holds
and blocks as declared, no price change on stale data), E30 (trigger exactly at ±5%: inclusive 18.86 → 20.43 on
10 Feb and → 19.68 on 3 Mar; exclusive 18.86 → 20.44 on 11 Feb and → 19.68 on 3 Mar).

The `P01_ANH_REPLAY` target remains `BLOCKED` (S01): RAN 0048/0050, DS 5729/5740/5764 not archived, Argus quotes,
BCB FX and ANH calculation worksheets missing. No result here is an exact replay of any announced price.
