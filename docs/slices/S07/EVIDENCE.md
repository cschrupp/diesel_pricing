# S07 evidence

| Run | How produced | Contents |
|---|---|---|
| [`c84668ae7a1998b2`](evidence/c84668ae7a1998b2/FORECASTS.md) | `uv run python -m bdpl forecast run --out docs/slices/S07/evidence` on 2026-12-22, offline, tracked inputs only | 6,336 forecasts, 6 corridor bands, 7 tapes, 74 controller runs |

The run ID is a digest of the plan, tapes, curves, the S01 catalogue, the tracked price file and the code S07 computes
with (S01 readers and S02 to S07). CI (`.github/workflows/s07.yml`) recomputes it; `test_committed_evidence_matches`
compares the committed report field by field (numbers to 1e-8).

An earlier run, `cd0b9a1559aad4ca`, was the first with this plan and is not committed. After it, two things changed: the
runs became parallel, and the other baselines were added to the comparison table for information. Its other tables and its
decision file are identical to the ones here. No setting, threshold or verdict changed.

## Headline results

**Forecasts, average miss in USD per litre (183 origins, June 2006 to August 2026)**

| Model | 1 month | 2 months | 12 months | 24 months | Verdict |
|---|---:|---:|---:|---:|---|
| No change | 0.040 | 0.060 | 0.155 | 0.220 | in use |
| AR(1) on changes (challenger) | 0.041 | 0.063 | 0.156 | 0.221 | not retained |
| Volatility-scaled spread (challenger) | 0.040 | 0.060 | 0.155 | 0.220 | not retained: CRPS better at every horizon, but t is −1.49 at two months |
| Log AR(1) (baseline) | 0.040 | 0.060 | 0.143 | 0.188 | would pass; found after the fact |

At two months, the horizon of the monthly price decision, the average miss is 0.060 USD/L. At 12 BOB/USD with VAT that is
about 0.83 BOB/L, more than the 0.60 cap. The 80% interval contained the price 79% of the time at two months and 73% at
24 months.

**Anchors on the S06 controllers (five 36-month windows of real USD prices)**

| Variant | Steadier price | Not costlier for the fund | Verdict, both controllers |
|---|---:|---:|---|
| 12-month median, 35% weight | 5 of 5 | 2 of 5 | rejected |
| 24-month median, 35% weight | 5 of 5 | 2 of 5 | rejected |
| AR(1) level, 35% weight | 4 of 5 | 2 of 5 (cap), 3 of 5 (adaptive) | rejected |
| Two-month forecast | 0 of 5 | 5 of 5 | rejected |

What it shows, without ranking:

- An anchor to past prices does make the tariff steadier. The fund pays for it whenever prices rise for long. In
  2020–2023 the fixed cap needed BOB 7.0 billion up front without an anchor and 8.1 billion with the 12-month one.
- It can also go the other way: in 2023–2026 the same anchor lowered the need from BOB 3.3 to 2.2 billion.
- The last known price predicted the next 12 months better than the 6, 12 or 24-month median did.
- Adding a synthetic forward curve that expects a return to normal gave the adaptive controller nothing beyond the
  12-month median when it was right, and raised its funding need by BOB 2.4 billion against no anchor when it was wrong
  (0.8 billion with the median alone). That curve is invented for the test: it says nothing about a real one.
- Corridors set only from past prices cost the fund more than they collected with every estimator, from 0.06 to 1.27 USD
  per litre of monthly volume over the 182 months.
