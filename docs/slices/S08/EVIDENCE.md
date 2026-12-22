# S08 evidence

| Run | How produced | Contents |
|---|---|---|
| [`607308893d6bc770`](evidence/607308893d6bc770/RISK.md) | `uv run python -m bdpl risk run --out docs/slices/S08/evidence` on 2026-12-22, offline, tracked inputs only | 15 conditions × 10,000 paths × 8 arms × 120 months; 10 stress tapes; 152 exact replays |

The run ID is a digest of the plan, the S01 catalogue, the tracked price file and the code. CI (`.github/workflows/s08.yml`)
runs the full plan again and compares the report field by field, including the digest of every batch of paths.

**What changed after the first full run.** The plan was committed before it (`dc7db14`); only trial runs of up to 1,000 paths
had been seen. That first run, `57937e5fa4c65abb`, is not committed. It said the launch arm missed a payment on 100% of paths.
The cause was rounding: the first price is 0.2 centavos below cost, so an empty fund owes about BOB 12,000 on day one. A
missed payment now means more than BOB 10M unpaid. The launch arm went from 100% to 85%; no other arm moved by more than 0.4
points at 36 months. The stricter count is kept as `fund_arrears_any`. Paths, assumptions and all other measures are the same.

## Headline results

**First 36 months, 10,000 paths, fund seeded with BOB 1.5 billion (launch: zero)**

| Arm | Fund misses a payment, `BASE` | Lowest and highest over 15 conditions | Some litres not served, `BASE` | Lowest and highest |
|---|---:|---|---:|---|
| Full pass-through | 51% | 25% to 63% | 33% | 10% to 64% |
| Fixed cap 0.60 | 68% | 47% to 77% | 60% | 38% to 78% |
| Fixed cap 0.60 with levy | 69% | 49% to 78% | 60% | 39% to 78% |
| Adaptive cap | 58% | 36% to 69% | 44% | 27% to 70% |
| Adaptive cap with emergency band | 58% | 35% to 69% | 40% | 22% to 68% |
| Wide corridor | 56% | 29% to 65% | 53% | 27% to 74% |
| Wide corridor and cap | 68% | 46% to 76% | 60% | 38% to 78% |
| Launch from an empty fund | 85% | 74% to 90% | 47% | 29% to 72% |

The sampling error is about one point. The spread across models is 16 to 54 points: the model matters far more than the
number of paths.

What it shows, without ranking:

- No arm comes near the candidate limit of 1% over 36 months (D05, not approved) under any condition.
- Full pass-through also runs out of money. It always prices last month's cost, and nothing later recovers the difference
  when costs climb. In `BASE` it needed BOB 1.6 billion at the median and 6.8 billion at the 95th percentile.
- On the same paths, the 0.60 cap misses a payment 17.5 points more often than pass-through and leaves litres unserved 26.9
  points more often. In exchange, its largest monthly rise is 0.60 BOB/L, against 4.84 on average with pass-through.
- In `BASE`, litres go unserved under every arm in 33% of paths. With the same exchange rates but USD always available,
  pass-through drops from 33% to 19%: a pricing rule does not fix a shortage of dollars.
- If diesel tends to return to its historical level, missed payments fall by a third to a half (launch arm: an eighth). No
  other assumption lowers them as much.
- Block length (3, 6 or 12 months) moves the fund results by at most 4 points.

**Ten years (CHV-05).** In `BASE`, between 75% and 95% of funds miss a payment at some point, and between 8% and 43% of those
clear it by the end. With diesel up 40% for five years and then back, the 0.60 cap serves 39% of the litres asked; the
adaptive cap serves all of them, with increases of up to 1.50 BOB/L a month. That is one stress path without a probability.

Unpaid claims alone mislead: a rule that sells less fuel also owes less. Read them with the litres not served.
