# S11 trials before the plan was fixed

All on the `TUNING` stream (root 20261223), 2,500 to 5,000 paths, 36 months. The evaluation uses the `DESIGN` stream of the same root,
which was not drawn before the plan was committed. One exception: `FX_OBSERVED` reuses the accepted paths of the S08 follow-up (new
paths can fall below 1 BOB per dollar, which the sampler refuses), and those paths were seen here. Treat that case as a check, not as held-out evidence.

What was tried and what it changed:

| Trial | Seen | Choice |
|---|---|---|
| Existing rules with BOB 0 to 6 billion | Pass-through misses a payment in 45% of paths at 1.5 and 2.4% at 6; cap 0.60 in 65% and about 40% | Keep all of them, unchanged, as comparators |
| A larger monthly charge under pass-through (0.25, 0.50, 1.00) | 37%, 34%, 33% at 1.5: the charge alone does not repair a jump inside the month | Keep 0.25, and one variant with 0.50 |
| Valve that opens only on the monthly date | 25% at 1.5 | Kept as a variant; the main form may also open seven days after a cost jump |
| Valve that opens by at most 2.00 or 4.00 | 22% and 9% at 1.5 | Kept as variants |
| Money kept for bills: 0.25, 0.50, 0.75, 1.00, 1.25, 1.50 billion | Ordinary: 4.2%, 1.1%, 0.2%, 0.1%. Observed exchange rate: 0.9% at 1.00, 0.5% at 1.25, 0.2% at 1.50 | 1.25, the smallest that stayed well under 1% in the four hardest cases; 0.75 kept as a variant |
| Surcharge 0.50, 1.00, 2.00 | Little difference | 1.00 |
| Seven or five days of notice | Five is a little safer (0.2% against 0.9% with the observed exchange rate) | Seven, as in decision D04 |
| Half or all of the fund in dollars | Almost no fewer shortages: those dollars come out of the same reserves | One variant with half |
| "Largest rise" as the 95th percentile | About Bs 14 for every rule that follows cost: it measures the price model, not the rule | Jumps above Bs 1 a year and the average largest rise are used instead |

The numbers in this table are trial results. Quote the evidence run, not these.
