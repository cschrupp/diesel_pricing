# S06 evidence

| Run | How produced | Contents |
|---|---|---|
| [`12284bebadfccfcc`](evidence/12284bebadfccfcc/CONTROLLERS.md) | `uv run python -m bdpl control run --out docs/slices/S06/evidence` on 2026-12-22, offline, tracked inputs only | 10 tapes, 40 arms, the CHV-02 benchmark |

Files: `report.json` (decisions, checks, consequences), `CONTROLLERS.md` (readable), `decisions.csv`, `settlement.csv`
(one row per arm and day) and `SHA256SUMS`. The run ID is a digest of the plan, every tape, the S05 baseline tape, the
S01 catalogue and the code S06 computes with (S02 to S06). CI (`.github/workflows/s06.yml`) recomputes it;
`test_committed_evidence_matches` compares the committed report field by field.

All 14 identity checks pass for all 40 arms. That says the books are right, not that a policy works.

## Headline results (synthetic; BOB millions)

**Persistent +4.00 BOB/L with an empty fund and no credit (E35, Dec 2026 to Oct 2027, 7M L/day)**

| Arm | Largest rise | Outside money | Max arrears | Demand served | Stockout days |
|---|---:|---:|---:|---:|---:|
| Pass-through | +4.00 | 0 | 0 | 100% | 0 |
| Cap 0.60 | +0.60 | 0 | 2,045 | 91.0% | 30 |
| Cap 0.60, levy and emergency +10% | +1.98 | 0 | 453 | 100% | 0 |
| Adaptive cap | +1.50 | 0 | 642 | 100% | 0 |
| Cap 0.60 with a seed | +0.60 | 2,200 | 0 | 100% | 0 |

**Phased launch (P11: ten quiet months, then +4.00)**

| Arm | Largest rise | Outside money | Max arrears |
|---|---:|---:|---:|
| Wide cap first, tighten with reserve | +2.00 | 0 | 166 |
| The same with a BOB 400M seed | +1.60 | 400 | 0 |
| Cap 0.60 from day one, same levy | +0.60 | 0 | 1,429 |

**S05 baseline quotes (+25% benchmark, FX 11.75 → 12.40; BOB 600M seed for every arm)**

| Arm | Largest rise / fall | Prefunding needed | Max arrears |
|---|---|---:|---:|
| Pass-through | +2.36 / −2.09 | 664 | 64 |
| Cap 0.60 | +0.60 / −0.02 | 1,231 | 631 |
| Adaptive | +1.50 / −0.60 | 827 | 226 |
| Corridor 0.581–1.274 | +2.36 / −2.09 | 664 | 64 |
| Corridor 0.65–1.10 with cap | +0.60 / −0.02 | 1,231 | 631 |
| Phased launch | +2.00 / −1.85 | 595 | 0 |

What it shows, without ranking:

- A calm price is not free. A 0.60 cap against a lasting +4.00 needs about BOB 2.1 billion from somewhere. Without it, the
  debt lands on importers and, in this scenario, turns into missing diesel about four months later.
- A symmetric cap does not pay for itself: after a three-month shock it recovers 21% of what it spent.
- Returning a surplus can hurt later. In E36 the arm that refunded down to a BOB 600M target was BOB 461M short in the
  next rises; the arm that kept the surplus was not. The reserve target matters as much as the cap.
- On the S05 path the wide corridor never acted (the reference stayed inside it), and the narrower one changed nothing
  once the 0.60 cap was binding.
- Even full pass-through runs short (BOB 64M) because it announces the price before it knows the cost.
