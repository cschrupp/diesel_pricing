# S09 hedge and reserve report `3a1ae104ae79a422`

Status: **FAIL**. **Every option and forward price is hypothetical: no market quote is held.** Shares are conditional on their model, never probabilities for Bolivia. Nothing here authorizes a trade.

## Run checks

| Check | Result | Detail |
|---|---:|---:|
| ACCOUNT_BALANCES | PASS | 13 hand tapes: every journal balances in each currency, cash never negative |
| SIMULATOR_EQUALS_ENGINES | PASS | 135 hedged runs settled again by the exact account and the S03, S04 and S06 engines: prices and litres identical, money within 0.13 |
| FUNDING_FULLY_EXPLAINED | PASS | 540 funding tables close within 1.9e-06 BOB |
| SAME_PATHS_FOR_ALL | PASS | every programme meets the same 10,000 paths of its condition |
| FAIR_QUOTES_ARE_FAIR | PASS | calls without a seller's margin cost on average +3.2%, +2.6%, +3.1%, +3.4% of their premium in the base condition |
| BOUGHT_CALLS_NEVER_OWE | **FAIL** | a bought call never creates a debt or a margin call |
| EVERY_HEDGE_DECIDED | PASS | the rule fixed beforehand is applied to 52 pairs of pricing rule and hedge; 0 undecided because they were run in the base condition only |
| QUOTES_LABELLED | PASS | no market quote is used; USD 128M in every programme |

## 1. The same money, used in different ways

Each row adds USD 128M (BOB 1,504M) to the S08 case and uses it differently. 10,000 `BASE` paths, 36 months.

| Programme | What it is |
|---|---:|
| NONE | No extra money (S08 as accepted) |
| FUND_BOB | Bolivianos in the fund |
| IMPORTER_BOB | Bolivianos as the importer's working capital |
| USD_RESERVE | Dollars in a separate account, no hedge |
| CALL_6M | Calls, 6 months ahead, half the imports |
| CALL_6M_FAIR | The same calls at a fair price, no seller's margin |
| COLLAR_6M | Collars, 6 months ahead, half the imports, put 15% below |
| FUTURES_6M | Futures, 6 months ahead, half the imports |
| CALL_6M_QUARTER | Calls on a quarter of the imports |
| CALL_6M_ALL | Calls on all the imports |
| CALL_3M | Calls, 3 months ahead |
| CALL_12M | Calls, 12 months ahead |
| CALL_6M_HIGH | Calls that start paying 15% above the forward |
| CALL_6M_DEAR | Calls with a 50% seller's margin |
| CALL_6M_LATE | Calls paid 60 days after expiry |
| CALL_6M_SELLER_FAILS | Calls whose seller fails once it owes over USD 30M in a month |
| FUTURES_6M_QUARTER | Futures on a quarter of the imports |
| USD_RESERVE_ABROAD | Dollar reserve paid from abroad, not from the central bank |
| CALL_6M_ABROAD | Calls paid with dollars from abroad |

**The fund misses a payment, share of paths**

| Extra money | PASS_THROUGH | CAP_060 | ADAPTIVE | LAUNCH_EMPTY |
|---|---:|---:|---:|---:|
| NONE | 50.8% | 68.3% | 58.1% | 85.4% |
| FUND_BOB | 27.5% | 58.0% | 52.3% | 63.8% |
| IMPORTER_BOB | 50.8% | 68.3% | 58.1% | 85.4% |
| USD_RESERVE | 26.9% | 57.7% | 44.2% | 52.8% |
| CALL_6M | 37.5% | 65.8% | 51.7% | 70.8% |
| CALL_6M_FAIR | 28.5% | 64.0% | 47.7% | 63.3% |
| COLLAR_6M | 44.8% | 66.8% | 55.3% | 83.2% |
| FUTURES_6M | 37.4% | 67.4% | 54.7% | 82.1% |
| CALL_6M_QUARTER | 31.9% | 63.0% | 48.2% | 60.3% |
| CALL_6M_ALL | 42.5% | 66.8% | 53.6% | 84.1% |
| CALL_3M | 31.0% | 62.7% | 48.0% | 57.9% |
| CALL_12M | 44.1% | 67.7% | 55.9% | 84.5% |
| CALL_6M_HIGH | 32.5% | 64.2% | 49.4% | 62.0% |
| CALL_6M_DEAR | 43.8% | 67.1% | 54.7% | 77.6% |
| CALL_6M_LATE | 43.9% | 66.6% | 54.4% | 74.7% |
| CALL_6M_SELLER_FAILS | 43.9% | 66.2% | 54.2% | 71.9% |
| FUTURES_6M_QUARTER | 19.3% | 65.1% | 47.2% | 63.4% |

**Litres not served, mean**

| Extra money | PASS_THROUGH | CAP_060 | ADAPTIVE | LAUNCH_EMPTY |
|---|---:|---:|---:|---:|
| NONE | 2.6% | 22.1% | 10.0% | 9.0% |
| FUND_BOB | 2.1% | 18.4% | 9.4% | 8.5% |
| IMPORTER_BOB | 1.9% | 18.3% | 7.6% | 6.3% |
| USD_RESERVE | 2.1% | 18.3% | 8.2% | 7.3% |
| CALL_6M | 1.9% | 17.3% | 6.4% | 5.6% |
| CALL_6M_FAIR | 1.9% | 16.3% | 5.8% | 5.0% |
| COLLAR_6M | 1.9% | 18.5% | 7.0% | 5.8% |
| FUTURES_6M | 1.8% | 17.2% | 6.1% | 5.2% |
| CALL_6M_QUARTER | 1.9% | 17.5% | 6.8% | 5.7% |
| CALL_6M_ALL | 2.0% | 17.6% | 6.8% | 6.1% |
| CALL_3M | 2.0% | 17.6% | 7.0% | 6.0% |
| CALL_12M | 1.9% | 17.4% | 6.4% | 5.6% |
| CALL_6M_HIGH | 1.9% | 17.5% | 6.4% | 5.5% |
| CALL_6M_DEAR | 2.0% | 18.4% | 7.1% | 6.2% |
| CALL_6M_LATE | 1.9% | 17.1% | 6.2% | 5.4% |
| CALL_6M_SELLER_FAILS | 2.3% | 20.4% | 9.1% | 7.9% |
| FUTURES_6M_QUARTER | 1.9% | 16.9% | 6.2% | 5.1% |

**Litres not served, mean of the worst 5% of paths**

| Extra money | PASS_THROUGH | CAP_060 | ADAPTIVE | LAUNCH_EMPTY |
|---|---:|---:|---:|---:|
| NONE | 27.6% | 78.8% | 65.8% | 62.8% |
| FUND_BOB | 25.1% | 75.5% | 64.0% | 59.3% |
| IMPORTER_BOB | 22.8% | 75.5% | 60.1% | 53.8% |
| USD_RESERVE | 24.9% | 75.4% | 61.1% | 56.1% |
| CALL_6M | 23.6% | 68.7% | 50.5% | 45.8% |
| CALL_6M_FAIR | 23.3% | 68.1% | 49.4% | 44.2% |
| COLLAR_6M | 23.7% | 73.1% | 54.6% | 48.3% |
| FUTURES_6M | 23.2% | 70.9% | 50.6% | 44.5% |
| CALL_6M_QUARTER | 23.8% | 71.7% | 54.1% | 47.8% |
| CALL_6M_ALL | 23.9% | 67.2% | 51.6% | 47.9% |
| CALL_3M | 24.2% | 71.9% | 55.2% | 49.5% |
| CALL_12M | 23.4% | 67.0% | 50.1% | 46.0% |
| CALL_6M_HIGH | 23.8% | 70.1% | 51.5% | 46.5% |
| CALL_6M_DEAR | 24.0% | 69.5% | 52.6% | 48.2% |
| CALL_6M_LATE | 23.3% | 68.2% | 49.9% | 44.4% |
| CALL_6M_SELLER_FAILS | 25.7% | 77.1% | 62.9% | 58.2% |
| FUTURES_6M_QUARTER | 23.4% | 71.2% | 51.6% | 44.8% |

**Largest unpaid claims, mean of the worst 5% of paths, BOB million**

| Extra money | PASS_THROUGH | CAP_060 | ADAPTIVE | LAUNCH_EMPTY |
|---|---:|---:|---:|---:|
| NONE | 7,745 | 13,068 | 17,265 | 17,328 |
| FUND_BOB | 6,526 | 11,860 | 16,122 | 16,797 |
| IMPORTER_BOB | 8,033 | 13,361 | 17,060 | 17,124 |
| USD_RESERVE | 6,492 | 11,883 | 15,514 | 15,763 |
| CALL_6M | 5,052 | 11,948 | 13,428 | 13,550 |
| CALL_6M_FAIR | 4,465 | 11,743 | 13,130 | 13,410 |
| COLLAR_6M | 4,270 | 16,620 | 16,079 | 15,359 |
| FUTURES_6M | 2,965 | 19,099 | 16,540 | 15,536 |
| CALL_6M_QUARTER | 4,917 | 12,367 | 13,985 | 13,920 |
| CALL_6M_ALL | 5,598 | 11,894 | 13,770 | 13,891 |
| CALL_3M | 5,437 | 12,056 | 13,694 | 13,731 |
| CALL_12M | 4,970 | 13,231 | 14,600 | 14,276 |
| CALL_6M_HIGH | 5,113 | 12,446 | 13,462 | 13,555 |
| CALL_6M_DEAR | 5,773 | 12,213 | 13,701 | 14,044 |
| CALL_6M_LATE | 5,033 | 12,499 | 14,079 | 14,590 |
| CALL_6M_SELLER_FAILS | 7,128 | 12,943 | 16,630 | 16,547 |
| FUTURES_6M_QUARTER | 2,700 | 16,574 | 15,899 | 15,554 |

## 2. Is any hedge better than the same money held?

Rule fixed before the full run. R2 section 10: outperform the unhedged alternative at equal money, or reject. Four measures: share of paths with a missed payment, worst 5% of unpaid claims, mean litres not served, worst 5% of litres not served. Keep only if, in the base condition and against each alternative, at least one measure is better and none is worse, and none is worse in any other condition tested. A difference counts at 3 standard errors.

| Pricing rule | Hedge | Decision | First reasons |
|---|---:|---:|---:|
| PASS_THROUGH | CALL_6M | REJECT | fund_arrears worse than FUND_BOB; unserved_tail worse than IMPORTER_BOB; fund_arrears worse than USD_RESERVE |
| PASS_THROUGH | CALL_6M_FAIR | REJECT | fund_arrears worse than USD_RESERVE; fund_arrears worse than FUND_BOB in BLOCK_12; unserved_tail worse than IMPORTER_BOB in BLOCK_12 |
| PASS_THROUGH | COLLAR_6M | REJECT | fund_arrears worse than FUND_BOB; unserved_tail worse than IMPORTER_BOB; fund_arrears worse than USD_RESERVE |
| PASS_THROUGH | FUTURES_6M | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE; fund_arrears worse than FUND_BOB in BLOCK_12 |
| PASS_THROUGH | CALL_6M_QUARTER | REJECT | fund_arrears worse than FUND_BOB; unserved_tail worse than IMPORTER_BOB; fund_arrears worse than USD_RESERVE |
| PASS_THROUGH | CALL_6M_ALL | REJECT | fund_arrears worse than FUND_BOB; unserved_tail worse than IMPORTER_BOB; fund_arrears worse than USD_RESERVE |
| PASS_THROUGH | CALL_3M | REJECT | fund_arrears worse than FUND_BOB; unserved_tail worse than IMPORTER_BOB; fund_arrears worse than USD_RESERVE |
| PASS_THROUGH | CALL_12M | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| PASS_THROUGH | CALL_6M_HIGH | REJECT | fund_arrears worse than FUND_BOB; unserved_tail worse than IMPORTER_BOB; fund_arrears worse than USD_RESERVE |
| PASS_THROUGH | CALL_6M_DEAR | REJECT | fund_arrears worse than FUND_BOB; unserved_share worse than IMPORTER_BOB; unserved_tail worse than IMPORTER_BOB |
| PASS_THROUGH | CALL_6M_LATE | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| PASS_THROUGH | CALL_6M_SELLER_FAILS | REJECT | no measure better than FUND_BOB; fund_arrears worse than FUND_BOB; arrears_tail_bob worse than FUND_BOB |
| PASS_THROUGH | FUTURES_6M_QUARTER | REJECT | unserved_tail worse than IMPORTER_BOB in BLOCK_12; fund_arrears worse than FUND_BOB in MEAN_REVERTING; unserved_share worse than IMPORTER_BOB in MEAN_REVERTING |
| CAP_060 | CALL_6M | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE; fund_arrears worse than FUND_BOB in BLOCK_12 |
| CAP_060 | CALL_6M_FAIR | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE; fund_arrears worse than FUND_BOB in BLOCK_12 |
| CAP_060 | COLLAR_6M | REJECT | fund_arrears worse than FUND_BOB; arrears_tail_bob worse than FUND_BOB; arrears_tail_bob worse than IMPORTER_BOB |
| CAP_060 | FUTURES_6M | REJECT | fund_arrears worse than FUND_BOB; arrears_tail_bob worse than FUND_BOB; arrears_tail_bob worse than IMPORTER_BOB |
| CAP_060 | CALL_6M_QUARTER | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| CAP_060 | CALL_6M_ALL | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| CAP_060 | CALL_3M | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| CAP_060 | CALL_12M | REJECT | fund_arrears worse than FUND_BOB; arrears_tail_bob worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| CAP_060 | CALL_6M_HIGH | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| CAP_060 | CALL_6M_DEAR | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| CAP_060 | CALL_6M_LATE | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| CAP_060 | CALL_6M_SELLER_FAILS | REJECT | no measure better than FUND_BOB; fund_arrears worse than FUND_BOB; arrears_tail_bob worse than FUND_BOB |
| CAP_060 | FUTURES_6M_QUARTER | REJECT | fund_arrears worse than FUND_BOB; arrears_tail_bob worse than FUND_BOB; arrears_tail_bob worse than IMPORTER_BOB |
| ADAPTIVE | CALL_6M | REJECT | fund_arrears worse than USD_RESERVE; fund_arrears worse than USD_RESERVE in BLOCK_12; fund_arrears worse than FUND_BOB in MEAN_REVERTING |
| ADAPTIVE | CALL_6M_FAIR | REJECT | fund_arrears worse than USD_RESERVE; fund_arrears worse than USD_RESERVE in BLOCK_12; fund_arrears worse than USD_RESERVE in MEAN_REVERTING |
| ADAPTIVE | COLLAR_6M | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE; fund_arrears worse than FUND_BOB in BLOCK_12 |
| ADAPTIVE | FUTURES_6M | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE; fund_arrears worse than FUND_BOB in BLOCK_12 |
| ADAPTIVE | CALL_6M_QUARTER | REJECT | fund_arrears worse than USD_RESERVE |
| ADAPTIVE | CALL_6M_ALL | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| ADAPTIVE | CALL_3M | REJECT | fund_arrears worse than USD_RESERVE |
| ADAPTIVE | CALL_12M | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| ADAPTIVE | CALL_6M_HIGH | REJECT | fund_arrears worse than USD_RESERVE |
| ADAPTIVE | CALL_6M_DEAR | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| ADAPTIVE | CALL_6M_LATE | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| ADAPTIVE | CALL_6M_SELLER_FAILS | REJECT | fund_arrears worse than FUND_BOB; arrears_tail_bob worse than FUND_BOB; unserved_share worse than IMPORTER_BOB |
| ADAPTIVE | FUTURES_6M_QUARTER | REJECT | fund_arrears worse than USD_RESERVE; fund_arrears worse than USD_RESERVE in BLOCK_12; fund_arrears worse than USD_RESERVE in MEAN_REVERTING |
| LAUNCH_EMPTY | CALL_6M | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE; fund_arrears worse than FUND_BOB in BLOCK_12 |
| LAUNCH_EMPTY | CALL_6M_FAIR | REJECT | fund_arrears worse than USD_RESERVE; fund_arrears worse than USD_RESERVE in BLOCK_12; fund_arrears worse than FUND_BOB in MEAN_REVERTING |
| LAUNCH_EMPTY | COLLAR_6M | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE; fund_arrears worse than FUND_BOB in BLOCK_12 |
| LAUNCH_EMPTY | FUTURES_6M | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE; fund_arrears worse than FUND_BOB in BLOCK_12 |
| LAUNCH_EMPTY | CALL_6M_QUARTER | REJECT | fund_arrears worse than USD_RESERVE |
| LAUNCH_EMPTY | CALL_6M_ALL | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| LAUNCH_EMPTY | CALL_3M | REJECT | fund_arrears worse than USD_RESERVE |
| LAUNCH_EMPTY | CALL_12M | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| LAUNCH_EMPTY | CALL_6M_HIGH | REJECT | fund_arrears worse than USD_RESERVE |
| LAUNCH_EMPTY | CALL_6M_DEAR | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| LAUNCH_EMPTY | CALL_6M_LATE | REJECT | fund_arrears worse than FUND_BOB; fund_arrears worse than USD_RESERVE |
| LAUNCH_EMPTY | CALL_6M_SELLER_FAILS | REJECT | fund_arrears worse than FUND_BOB; unserved_share worse than IMPORTER_BOB; unserved_tail worse than IMPORTER_BOB |
| LAUNCH_EMPTY | FUTURES_6M_QUARTER | REJECT | fund_arrears worse than USD_RESERVE; fund_arrears worse than USD_RESERVE in BLOCK_12; fund_arrears worse than FUND_BOB in MEAN_REVERTING |

**Against each alternative, base condition**: + better, − worse, = no difference, in the order missed payments, worst unpaid claims, litres, worst litres.

| Rule and hedge | FUND_BOB | IMPORTER_BOB | USD_RESERVE |
|---|---:|---:|---:|
| PASS_THROUGH CALL_6M | − + + + | + + = − | − + + + |
| PASS_THROUGH CALL_6M_FAIR | = + + + | + + + = | − + + + |
| PASS_THROUGH COLLAR_6M | − + + + | + + = − | − + + + |
| PASS_THROUGH FUTURES_6M | − + + + | + + + = | − + + + |
| PASS_THROUGH CALL_6M_QUARTER | − + + + | + + = − | − + + + |
| PASS_THROUGH CALL_6M_ALL | − + + + | + + = − | − + + + |
| PASS_THROUGH CALL_3M | − + + + | + + = − | − + + + |
| PASS_THROUGH CALL_12M | − + + + | + + = = | − + + + |
| PASS_THROUGH CALL_6M_HIGH | − + + + | + + = − | − + + + |
| PASS_THROUGH CALL_6M_DEAR | − + + + | + + − − | − + + + |
| PASS_THROUGH CALL_6M_LATE | − + + + | + + = = | − + + + |
| PASS_THROUGH CALL_6M_SELLER_FAILS | − − − − | + + − − | − − − − |
| PASS_THROUGH FUTURES_6M_QUARTER | + + + + | + + + = | + + + + |
| CAP_060 CALL_6M | − = + + | + + + + | − = + + |
| CAP_060 CALL_6M_FAIR | − = + + | + + + + | − = + + |
| CAP_060 COLLAR_6M | − − = + | + − − + | − − − + |
| CAP_060 FUTURES_6M | − − + + | + − + + | − − + + |
| CAP_060 CALL_6M_QUARTER | − = + + | + + + + | − = + + |
| CAP_060 CALL_6M_ALL | − = + + | + + + + | − = + + |
| CAP_060 CALL_3M | − = + + | + + + + | − = + + |
| CAP_060 CALL_12M | − − + + | + = + + | − − + + |
| CAP_060 CALL_6M_HIGH | − = + + | + + + + | − = + + |
| CAP_060 CALL_6M_DEAR | − = = + | + + = + | − = = + |
| CAP_060 CALL_6M_LATE | − = + + | + + + + | − = + + |
| CAP_060 CALL_6M_SELLER_FAILS | − − − − | + = − − | − − − − |
| CAP_060 FUTURES_6M_QUARTER | − − + + | + − + + | − − + + |
| ADAPTIVE CALL_6M | = + + + | + + + + | − + + + |
| ADAPTIVE CALL_6M_FAIR | + + + + | + + + + | − + + + |
| ADAPTIVE COLLAR_6M | − = + + | + + + + | − = + + |
| ADAPTIVE FUTURES_6M | − = + + | + = + + | − = + + |
| ADAPTIVE CALL_6M_QUARTER | + + + + | + + + + | − + + + |
| ADAPTIVE CALL_6M_ALL | − + + + | + + + + | − + + + |
| ADAPTIVE CALL_3M | + + + + | + + + + | − + + + |
| ADAPTIVE CALL_12M | − + + + | + + + + | − = + + |
| ADAPTIVE CALL_6M_HIGH | + + + + | + + + + | − + + + |
| ADAPTIVE CALL_6M_DEAR | − + + + | + + + + | − + + + |
| ADAPTIVE CALL_6M_LATE | − + + + | + + + + | − + + + |
| ADAPTIVE CALL_6M_SELLER_FAILS | − − + + | + = − − | − − − − |
| ADAPTIVE FUTURES_6M_QUARTER | + = + + | + = + + | − = + + |
| LAUNCH_EMPTY CALL_6M | − + + + | + + + + | − + + + |
| LAUNCH_EMPTY CALL_6M_FAIR | = + + + | + + + + | − + + + |
| LAUNCH_EMPTY COLLAR_6M | − + + + | + + + + | − = + + |
| LAUNCH_EMPTY FUTURES_6M | − = + + | + + + + | − = + + |
| LAUNCH_EMPTY CALL_6M_QUARTER | + + + + | + + + + | − + + + |
| LAUNCH_EMPTY CALL_6M_ALL | − + + + | + + = + | − + + + |
| LAUNCH_EMPTY CALL_3M | + + + + | + + + + | − + + + |
| LAUNCH_EMPTY CALL_12M | − + + + | + + + + | − + + + |
| LAUNCH_EMPTY CALL_6M_HIGH | + + + + | + + + + | − + + + |
| LAUNCH_EMPTY CALL_6M_DEAR | − + + + | + + = + | − + + + |
| LAUNCH_EMPTY CALL_6M_LATE | − + + + | + + + + | − + + + |
| LAUNCH_EMPTY CALL_6M_SELLER_FAILS | − = + + | + = − − | − = − − |
| LAUNCH_EMPTY FUTURES_6M_QUARTER | = = + + | + + + + | − = + + |

## 3. What the hedge account did

USD million, mean over paths. Net cost is premium and fees minus payouts and futures results.

**PASS_THROUGH**

| Programme | Premium | Payouts | Futures and puts | Net cost | Net cost, best and worst 5% | To pay claims | For imports | Left | Margin call unmet | Collateral, 95th pct |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| USD_RESERVE | 0 | 0 | 0 | 0 | 0 to 0 | 22 | 75 | 31 | 0% | 0 |
| CALL_6M | 239 | 193 | 0 | 47 | -254 to 128 | 35 | 38 | 7 | 0% | 0 |
| CALL_6M_FAIR | 243 | 235 | 0 | 8 | -393 to 128 | 40 | 58 | 22 | 0% | 0 |
| COLLAR_6M | 113 | 120 | -44 | 37 | -189 to 135 | 57 | 16 | 18 | 28% | 85 |
| FUTURES_6M | 0 | 0 | 15 | -15 | -542 to 142 | 59 | 40 | 45 | 54% | 166 |
| CALL_6M_QUARTER | 165 | 134 | 0 | 31 | -176 to 128 | 40 | 48 | 9 | 0% | 0 |
| CALL_6M_ALL | 282 | 227 | 0 | 55 | -241 to 128 | 27 | 34 | 12 | 0% | 0 |
| CALL_3M | 196 | 158 | 0 | 38 | -148 to 128 | 33 | 50 | 7 | 0% | 0 |
| CALL_12M | 233 | 190 | 0 | 43 | -328 to 128 | 38 | 30 | 16 | 0% | 0 |
| CALL_6M_HIGH | 148 | 118 | 0 | 30 | -236 to 128 | 35 | 50 | 12 | 0% | 0 |
| CALL_6M_DEAR | 222 | 143 | 0 | 79 | -121 to 128 | 26 | 21 | 1 | 0% | 0 |
| CALL_6M_LATE | 239 | 193 | 0 | 46 | -270 to 128 | 39 | 33 | 10 | 0% | 0 |
| CALL_6M_SELLER_FAILS | 147 | 50 | 0 | 97 | 32 to 128 | 12 | 16 | 3 | 0% | 0 |
| FUTURES_6M_QUARTER | 0 | 0 | 7 | -7 | -390 to 134 | 56 | 46 | 33 | 46% | 89 |

**CAP_060**

| Programme | Premium | Payouts | Futures and puts | Net cost | Net cost, best and worst 5% | To pay claims | For imports | Left | Margin call unmet | Collateral, 95th pct |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| USD_RESERVE | 0 | 0 | 0 | 0 | 0 to 0 | 49 | 60 | 19 | 0% | 0 |
| CALL_6M | 163 | 132 | 0 | 31 | -294 to 128 | 81 | 15 | 0 | 0% | 0 |
| CALL_6M_FAIR | 162 | 158 | 0 | 4 | -343 to 128 | 100 | 23 | 1 | 0% | 0 |
| COLLAR_6M | 93 | 99 | -36 | 31 | -169 to 132 | 87 | 6 | 4 | 28% | 68 |
| FUTURES_6M | 0 | 0 | 11 | -11 | -428 to 137 | 132 | 7 | -0 | 54% | 117 |
| CALL_6M_QUARTER | 118 | 96 | 0 | 22 | -166 to 128 | 74 | 29 | 3 | 0% | 0 |
| CALL_6M_ALL | 194 | 156 | 0 | 39 | -376 to 128 | 77 | 12 | 0 | 0% | 0 |
| CALL_3M | 139 | 113 | 0 | 26 | -160 to 128 | 66 | 33 | 3 | 0% | 0 |
| CALL_12M | 165 | 134 | 0 | 32 | -368 to 128 | 90 | 7 | 0 | 0% | 0 |
| CALL_6M_HIGH | 104 | 84 | 0 | 21 | -251 to 128 | 77 | 27 | 3 | 0% | 0 |
| CALL_6M_DEAR | 162 | 105 | 0 | 57 | -230 to 128 | 61 | 9 | 0 | 0% | 0 |
| CALL_6M_LATE | 161 | 131 | 0 | 31 | -297 to 128 | 88 | 9 | 0 | 0% | 0 |
| CALL_6M_SELLER_FAILS | 143 | 49 | 0 | 94 | 29 to 128 | 22 | 11 | 1 | 0% | 0 |
| FUTURES_6M_QUARTER | 0 | 0 | 6 | -6 | -301 to 132 | 116 | 16 | 2 | 48% | 66 |

**ADAPTIVE**

| Programme | Premium | Payouts | Futures and puts | Net cost | Net cost, best and worst 5% | To pay claims | For imports | Left | Margin call unmet | Collateral, 95th pct |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| USD_RESERVE | 0 | 0 | 0 | 0 | 0 to 0 | 33 | 68 | 26 | 0% | 0 |
| CALL_6M | 193 | 155 | 0 | 38 | -317 to 128 | 67 | 22 | 1 | 0% | 0 |
| CALL_6M_FAIR | 199 | 193 | 0 | 6 | -395 to 128 | 85 | 33 | 3 | 0% | 0 |
| COLLAR_6M | 102 | 109 | -40 | 33 | -177 to 133 | 75 | 10 | 10 | 28% | 73 |
| FUTURES_6M | 0 | 0 | 13 | -13 | -497 to 140 | 117 | 15 | 9 | 55% | 141 |
| CALL_6M_QUARTER | 137 | 111 | 0 | 26 | -182 to 128 | 62 | 35 | 5 | 0% | 0 |
| CALL_6M_ALL | 235 | 188 | 0 | 47 | -334 to 128 | 61 | 19 | 0 | 0% | 0 |
| CALL_3M | 163 | 132 | 0 | 32 | -176 to 128 | 54 | 39 | 4 | 0% | 0 |
| CALL_12M | 196 | 158 | 0 | 38 | -376 to 128 | 77 | 13 | 1 | 0% | 0 |
| CALL_6M_HIGH | 121 | 96 | 0 | 25 | -275 to 128 | 67 | 33 | 4 | 0% | 0 |
| CALL_6M_DEAR | 183 | 118 | 0 | 65 | -234 to 128 | 50 | 13 | 0 | 0% | 0 |
| CALL_6M_LATE | 194 | 156 | 0 | 37 | -325 to 128 | 74 | 15 | 2 | 0% | 0 |
| CALL_6M_SELLER_FAILS | 146 | 50 | 0 | 96 | 31 to 128 | 16 | 14 | 2 | 0% | 0 |
| FUTURES_6M_QUARTER | 0 | 0 | 7 | -6 | -349 to 133 | 99 | 25 | 11 | 48% | 76 |

**LAUNCH_EMPTY**

| Programme | Premium | Payouts | Futures and puts | Net cost | Net cost, best and worst 5% | To pay claims | For imports | Left | Margin call unmet | Collateral, 95th pct |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| USD_RESERVE | 0 | 0 | 0 | 0 | 0 to 0 | 50 | 58 | 20 | 0% | 0 |
| CALL_6M | 171 | 138 | 0 | 34 | -286 to 128 | 78 | 16 | 0 | 0% | 0 |
| CALL_6M_FAIR | 181 | 175 | 0 | 6 | -359 to 128 | 95 | 25 | 1 | 0% | 0 |
| COLLAR_6M | 90 | 95 | -34 | 29 | -154 to 130 | 86 | 6 | 7 | 28% | 61 |
| FUTURES_6M | 0 | 0 | 13 | -13 | -458 to 134 | 122 | 11 | 7 | 56% | 134 |
| CALL_6M_QUARTER | 123 | 100 | 0 | 23 | -176 to 126 | 77 | 26 | 2 | 0% | 0 |
| CALL_6M_ALL | 212 | 169 | 0 | 43 | -287 to 128 | 69 | 16 | 0 | 0% | 0 |
| CALL_3M | 144 | 117 | 0 | 28 | -166 to 128 | 68 | 30 | 2 | 0% | 0 |
| CALL_12M | 176 | 142 | 0 | 33 | -329 to 128 | 83 | 11 | 1 | 0% | 0 |
| CALL_6M_HIGH | 107 | 86 | 0 | 21 | -257 to 128 | 79 | 25 | 2 | 0% | 0 |
| CALL_6M_DEAR | 160 | 102 | 0 | 58 | -193 to 128 | 61 | 10 | 0 | 0% | 0 |
| CALL_6M_LATE | 172 | 139 | 0 | 33 | -285 to 128 | 83 | 11 | 1 | 0% | 0 |
| CALL_6M_SELLER_FAILS | 136 | 48 | 0 | 88 | 27 to 128 | 29 | 9 | 1 | 0% | 0 |
| FUTURES_6M_QUARTER | 0 | 0 | 7 | -7 | -328 to 131 | 111 | 17 | 7 | 50% | 75 |

## 4. Other conditions

Mean litres not served, and share of paths with a missed payment, per condition.

**PASS_THROUGH**: missed payments / litres not served

| Condition | NONE | FUND_BOB | IMPORTER_BOB | USD_RESERVE | CALL_6M | CALL_6M_FAIR | COLLAR_6M | FUTURES_6M | FUTURES_6M_QUARTER |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BASE | 51% / 2.6% | 28% / 2.1% | 51% / 1.9% | 27% / 2.1% | 37% / 1.9% | 28% / 1.9% | 45% / 1.9% | 37% / 1.8% | 19% / 1.9% |
| BLOCK_12 | 48% / 2.6% | 25% / 2.2% | 48% / 1.9% | 24% / 2.1% | 35% / 2.0% | 27% / 1.9% | 43% / 2.0% | 34% / 1.9% | 18% / 1.9% |
| MEAN_REVERTING | 25% / 1.4% | 6% / 1.3% | 25% / 1.1% | 6% / 1.3% | 16% / 1.3% | 12% / 1.2% | 20% / 1.3% | 19% / 1.3% | 10% / 1.3% |
| FAT_TAILS | 48% / 2.4% | 24% / 2.0% | 48% / 1.9% | 23% / 2.0% | 33% / 1.8% | 24% / 1.8% | 41% / 1.8% | 35% / 1.8% | 18% / 1.8% |
| TREND_KEPT | 56% / 2.8% | 32% / 2.3% | 56% / 2.1% | 32% / 2.3% | 42% / 2.1% | 32% / 2.0% | 50% / 2.1% | 41% / 2.0% | 21% / 2.0% |
| FX_SEVERE | 63% / 11.4% | 40% / 10.8% | 64% / 10.1% | 39% / 10.8% | 49% / 10.6% | 42% / 10.5% | 56% / 10.5% | 51% / 10.3% | 37% / 10.4% |
| FX_NO_QUOTA | 51% / 1.1% | 28% / 0.4% | 51% / 0.4% | 26% / 0.3% | 43% / 0.2% | 33% / 0.1% | 47% / 0.1% | 41% / 0.1% | 23% / 0.0% |
| DEMAND_DOWN | 49% / 2.1% | 26% / 1.7% | 49% / 1.6% | 25% / 1.7% | 35% / 1.6% | 25% / 1.5% | 43% / 1.6% | 33% / 1.5% | 16% / 1.5% |

**CAP_060**: missed payments / litres not served

| Condition | NONE | FUND_BOB | IMPORTER_BOB | USD_RESERVE | CALL_6M | CALL_6M_FAIR | COLLAR_6M | FUTURES_6M | FUTURES_6M_QUARTER |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BASE | 68% / 22.1% | 58% / 18.4% | 68% / 18.3% | 58% / 18.3% | 66% / 17.3% | 64% / 16.3% | 67% / 18.5% | 67% / 17.2% | 65% / 16.9% |
| BLOCK_12 | 64% / 20.3% | 55% / 16.7% | 64% / 16.5% | 55% / 16.6% | 62% / 15.5% | 61% / 14.8% | 63% / 16.8% | 63% / 15.4% | 61% / 15.1% |
| MEAN_REVERTING | 47% / 11.9% | 34% / 9.1% | 47% / 8.9% | 34% / 9.0% | 44% / 8.7% | 42% / 8.0% | 45% / 9.9% | 46% / 10.0% | 44% / 9.2% |
| FAT_TAILS | 68% / 21.0% | 57% / 17.0% | 68% / 16.9% | 57% / 17.0% | 66% / 16.1% | 64% / 15.1% | 66% / 17.2% | 67% / 16.4% | 65% / 15.8% |
| TREND_KEPT | 72% / 24.1% | 63% / 20.4% | 72% / 20.3% | 62% / 20.3% | 70% / 19.0% | 69% / 18.0% | 71% / 20.3% | 71% / 18.7% | 69% / 18.5% |
| FX_SEVERE | 77% / 31.1% | 69% / 27.5% | 78% / 27.2% | 69% / 27.5% | 75% / 26.8% | 74% / 26.0% | 76% / 27.9% | 77% / 26.9% | 75% / 26.5% |
| FX_NO_QUOTA | 68% / 21.9% | 58% / 18.2% | 68% / 18.1% | 57% / 17.9% | 67% / 17.0% | 65% / 16.0% | 67% / 18.4% | 68% / 17.0% | 66% / 16.6% |
| DEMAND_DOWN | 68% / 21.0% | 57% / 17.3% | 68% / 17.2% | 57% / 17.3% | 65% / 16.1% | 63% / 15.1% | 66% / 17.3% | 67% / 16.0% | 64% / 15.8% |

**ADAPTIVE**: missed payments / litres not served

| Condition | NONE | FUND_BOB | IMPORTER_BOB | USD_RESERVE | CALL_6M | CALL_6M_FAIR | COLLAR_6M | FUTURES_6M | FUTURES_6M_QUARTER |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BASE | 58% / 10.0% | 52% / 9.4% | 58% / 7.6% | 44% / 8.2% | 52% / 6.4% | 48% / 5.8% | 55% / 7.0% | 55% / 6.1% | 47% / 6.2% |
| BLOCK_12 | 56% / 9.2% | 50% / 8.7% | 56% / 6.7% | 41% / 7.3% | 48% / 5.6% | 44% / 5.2% | 53% / 6.2% | 52% / 5.2% | 45% / 5.2% |
| MEAN_REVERTING | 36% / 5.9% | 30% / 4.7% | 36% / 3.4% | 24% / 3.8% | 31% / 3.2% | 29% / 2.9% | 33% / 3.7% | 34% / 3.7% | 30% / 3.3% |
| FAT_TAILS | 57% / 9.3% | 50% / 8.6% | 57% / 7.1% | 42% / 7.6% | 50% / 5.9% | 45% / 5.4% | 53% / 6.4% | 54% / 5.8% | 46% / 5.8% |
| TREND_KEPT | 62% / 11.1% | 57% / 10.5% | 63% / 8.6% | 49% / 9.1% | 56% / 7.2% | 52% / 6.5% | 60% / 7.7% | 59% / 6.6% | 51% / 6.8% |
| FX_SEVERE | 69% / 19.8% | 64% / 19.0% | 70% / 16.8% | 59% / 17.9% | 64% / 16.5% | 61% / 16.1% | 67% / 16.7% | 67% / 16.0% | 62% / 16.1% |
| FX_NO_QUOTA | 58% / 9.6% | 53% / 9.0% | 58% / 7.2% | 40% / 7.0% | 53% / 5.5% | 48% / 4.7% | 56% / 6.4% | 56% / 5.5% | 47% / 5.3% |
| DEMAND_DOWN | 57% / 9.2% | 51% / 8.6% | 57% / 7.0% | 43% / 7.4% | 50% / 5.7% | 46% / 5.1% | 54% / 6.2% | 53% / 5.4% | 45% / 5.5% |

**LAUNCH_EMPTY**: missed payments / litres not served

| Condition | NONE | FUND_BOB | IMPORTER_BOB | USD_RESERVE | CALL_6M | CALL_6M_FAIR | COLLAR_6M | FUTURES_6M | FUTURES_6M_QUARTER |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BASE | 85% / 9.0% | 64% / 8.5% | 85% / 6.3% | 53% / 7.3% | 71% / 5.6% | 63% / 5.0% | 83% / 5.8% | 82% / 5.2% | 63% / 5.1% |
| BLOCK_12 | 83% / 8.0% | 61% / 7.5% | 83% / 5.2% | 49% / 6.1% | 66% / 4.9% | 59% / 4.5% | 81% / 4.9% | 79% / 4.3% | 59% / 4.3% |
| MEAN_REVERTING | 74% / 6.2% | 44% / 5.4% | 74% / 3.3% | 34% / 4.2% | 53% / 3.3% | 46% / 3.0% | 71% / 3.4% | 69% / 3.8% | 48% / 3.3% |
| FAT_TAILS | 86% / 8.9% | 64% / 8.0% | 86% / 6.2% | 52% / 7.0% | 71% / 5.4% | 64% / 4.9% | 84% / 5.6% | 83% / 5.2% | 67% / 5.2% |
| TREND_KEPT | 88% / 9.7% | 68% / 9.3% | 88% / 7.0% | 57% / 8.0% | 75% / 6.1% | 67% / 5.5% | 86% / 6.4% | 85% / 5.5% | 67% / 5.6% |
| FX_SEVERE | 90% / 18.9% | 75% / 18.2% | 90% / 15.5% | 68% / 17.3% | 80% / 15.7% | 75% / 15.3% | 88% / 15.6% | 88% / 15.1% | 75% / 15.1% |
| FX_NO_QUOTA | 85% / 8.5% | 64% / 8.0% | 85% / 5.7% | 46% / 5.8% | 72% / 4.6% | 65% / 3.9% | 83% / 5.1% | 83% / 4.5% | 65% / 4.3% |
| DEMAND_DOWN | 85% / 8.1% | 63% / 7.6% | 85% / 5.6% | 52% / 6.5% | 69% / 4.9% | 62% / 4.4% | 83% / 5.0% | 81% / 4.4% | 61% / 4.4% |

## 5. Crises

Given the event. With the S08-GEO reserves link, dollars put aside at the start are taken from the central bank's liquid reserves, except in the `ABROAD` rows.

**PASS_THROUGH**: missed payments / litres not served

| Extra money | ORDINARY | WAR | WAR_BASIS_FAILS | SHORTAGE | BOTH |
|---|---:|---:|---:|---:|---:|
| NONE | 50% / 10.4% | 66% / 17.4% | 66% / 17.4% | 70% / 20.7% | 92% / 43.0% |
| FUND_BOB | 23% / 10.2% | 28% / 16.8% | 28% / 16.8% | 37% / 20.4% | 50% / 40.0% |
| IMPORTER_BOB | 50% / 9.4% | 66% / 14.2% | 66% / 14.2% | 70% / 17.1% | 92% / 33.3% |
| USD_RESERVE | 23% / 10.9% | 28% / 18.6% | 28% / 18.6% | 32% / 22.6% | 41% / 43.1% |
| CALL_6M | 26% / 10.4% | 14% / 15.8% | 27% / 17.0% | 39% / 22.0% | 37% / 39.8% |
| CALL_6M_FAIR | 21% / 10.3% | 11% / 15.6% | 22% / 16.9% | 33% / 21.9% | 21% / 39.5% |
| COLLAR_6M | 34% / 10.4% | 49% / 17.6% | 55% / 18.2% | 53% / 22.0% | 89% / 42.1% |
| FUTURES_6M | 21% / 10.2% | 30% / 18.1% | 43% / 18.5% | 40% / 21.9% | 48% / 42.6% |
| FUTURES_6M_QUARTER | 12% / 10.4% | 17% / 17.7% | 26% / 18.2% | 30% / 21.9% | 28% / 42.0% |
| USD_RESERVE_ABROAD | 23% / 10.1% | 28% / 16.3% | 28% / 16.3% | 33% / 20.1% | 44% / 39.0% |
| CALL_6M_ABROAD | 28% / 9.7% | 14% / 14.1% | 30% / 15.0% | 41% / 19.5% | 40% / 35.6% |

**CAP_060**: missed payments / litres not served

| Extra money | ORDINARY | WAR | WAR_BASIS_FAILS | SHORTAGE | BOTH |
|---|---:|---:|---:|---:|---:|
| NONE | 68% / 22.7% | 90% / 48.3% | 90% / 48.3% | 88% / 41.8% | 97% / 74.2% |
| FUND_BOB | 58% / 19.5% | 82% / 37.6% | 82% / 37.6% | 79% / 36.5% | 95% / 69.5% |
| IMPORTER_BOB | 68% / 19.1% | 90% / 37.0% | 90% / 37.0% | 88% / 34.7% | 97% / 68.7% |
| USD_RESERVE | 57% / 19.7% | 82% / 38.0% | 82% / 38.0% | 77% / 36.9% | 94% / 69.3% |
| CALL_6M | 64% / 18.7% | 87% / 29.6% | 89% / 36.9% | 87% / 37.4% | 97% / 68.3% |
| CALL_6M_FAIR | 62% / 17.9% | 84% / 28.5% | 88% / 35.4% | 85% / 36.5% | 97% / 67.2% |
| COLLAR_6M | 66% / 19.6% | 89% / 40.6% | 89% / 43.8% | 88% / 38.2% | 97% / 71.3% |
| FUTURES_6M | 67% / 18.5% | 89% / 40.1% | 89% / 43.0% | 88% / 37.2% | 97% / 70.9% |
| FUTURES_6M_QUARTER | 63% / 18.3% | 88% / 36.6% | 89% / 39.7% | 87% / 36.5% | 97% / 69.9% |
| USD_RESERVE_ABROAD | 57% / 19.4% | 82% / 37.5% | 82% / 37.5% | 78% / 35.6% | 94% / 68.5% |
| CALL_6M_ABROAD | 65% / 18.4% | 87% / 29.1% | 89% / 36.6% | 87% / 36.3% | 97% / 67.7% |

**ADAPTIVE**: missed payments / litres not served

| Extra money | ORDINARY | WAR | WAR_BASIS_FAILS | SHORTAGE | BOTH |
|---|---:|---:|---:|---:|---:|
| NONE | 58% / 13.7% | 84% / 28.9% | 84% / 28.9% | 79% / 26.1% | 96% / 66.4% |
| FUND_BOB | 52% / 13.2% | 68% / 25.0% | 68% / 25.0% | 69% / 24.8% | 92% / 60.3% |
| IMPORTER_BOB | 58% / 11.6% | 84% / 21.7% | 84% / 21.7% | 79% / 21.0% | 96% / 56.2% |
| USD_RESERVE | 44% / 13.1% | 62% / 24.6% | 62% / 24.6% | 62% / 25.6% | 90% / 58.1% |
| CALL_6M | 48% / 12.1% | 65% / 17.5% | 81% / 20.1% | 70% / 24.1% | 95% / 50.4% |
| CALL_6M_FAIR | 44% / 11.9% | 54% / 17.3% | 76% / 19.7% | 65% / 23.9% | 94% / 48.7% |
| COLLAR_6M | 52% / 12.2% | 82% / 23.2% | 83% / 25.0% | 75% / 24.6% | 96% / 59.2% |
| FUTURES_6M | 50% / 11.8% | 83% / 22.6% | 84% / 24.2% | 75% / 24.2% | 96% / 58.2% |
| FUTURES_6M_QUARTER | 44% / 11.9% | 71% / 21.7% | 79% / 23.2% | 68% / 24.1% | 95% / 56.6% |
| USD_RESERVE_ABROAD | 44% / 12.5% | 62% / 23.2% | 62% / 23.2% | 62% / 23.6% | 90% / 56.6% |
| CALL_6M_ABROAD | 48% / 11.5% | 67% / 16.3% | 82% / 18.7% | 72% / 22.0% | 96% / 48.7% |

**LAUNCH_EMPTY**: missed payments / litres not served

| Extra money | ORDINARY | WAR | WAR_BASIS_FAILS | SHORTAGE | BOTH |
|---|---:|---:|---:|---:|---:|
| NONE | 85% / 13.5% | 98% / 32.8% | 98% / 32.8% | 96% / 26.3% | 99% / 71.1% |
| FUND_BOB | 64% / 13.0% | 88% / 25.1% | 88% / 25.1% | 83% / 24.1% | 98% / 63.6% |
| IMPORTER_BOB | 85% / 11.1% | 98% / 21.3% | 98% / 21.3% | 96% / 20.3% | 99% / 59.8% |
| USD_RESERVE | 53% / 12.9% | 80% / 24.8% | 80% / 24.8% | 73% / 25.2% | 96% / 60.5% |
| CALL_6M | 70% / 12.0% | 96% / 17.5% | 97% / 20.2% | 93% / 23.8% | 99% / 51.0% |
| CALL_6M_FAIR | 61% / 11.8% | 92% / 17.3% | 95% / 19.7% | 90% / 23.6% | 99% / 49.3% |
| COLLAR_6M | 83% / 12.0% | 97% / 23.1% | 97% / 25.7% | 96% / 24.5% | 99% / 62.0% |
| FUTURES_6M | 82% / 11.8% | 97% / 22.9% | 97% / 24.7% | 96% / 24.2% | 99% / 60.8% |
| FUTURES_6M_QUARTER | 60% / 11.8% | 96% / 21.9% | 97% / 23.4% | 95% / 23.8% | 99% / 59.2% |
| USD_RESERVE_ABROAD | 53% / 12.3% | 80% / 23.3% | 80% / 23.3% | 73% / 23.1% | 96% / 59.1% |
| CALL_6M_ABROAD | 70% / 11.4% | 96% / 16.1% | 97% / 18.5% | 93% / 21.7% | 99% / 49.2% |

## 6. Would New York follow the Gulf?

Observed monthly averages, 243 months. New York over Gulf: mean 1.029, from 0.960 (2007-03) to 1.215 (2022-11). Bolivia's own reference is an Argus assessment that is not held.

| Months held | Correlation of changes | Variance removed | Worst shortfall, USD/L | Largest excess, USD/L |
|---|---:|---:|---:|---:|
| 1 | 0.938 | 87% | 0.168 | 0.165 |
| 3 | 0.975 | 95% | 0.174 | 0.174 |
| 6 | 0.991 | 98% | 0.178 | 0.170 |
| 12 | 0.994 | 99% | 0.176 | 0.174 |

## 7. Hypothetical quotes

Per litre, at today's price. The volatility is the one at which the Black formula gives the same price; it is only a way to compare with a real quote.

| Months | Strike above forward | Forward over spot | Price, USD/L | Volatility, fair | Volatility, quoted |
|---|---:|---:|---:|---:|---:|
| 1 | 0% | 1.033 | 0.0420 | 30% | 36% |
| 1 | 15% | 1.033 | 0.0058 | 36% | 38% |
| 2 | 0% | 1.040 | 0.0659 | 33% | 39% |
| 2 | 15% | 1.040 | 0.0171 | 35% | 38% |
| 3 | 0% | 1.047 | 0.0836 | 34% | 40% |
| 3 | 15% | 1.047 | 0.0306 | 36% | 39% |
| 4 | 0% | 1.053 | 0.0989 | 34% | 41% |
| 4 | 15% | 1.053 | 0.0414 | 36% | 39% |
| 5 | 0% | 1.059 | 0.1132 | 35% | 42% |
| 5 | 15% | 1.059 | 0.0520 | 36% | 39% |
| 6 | 0% | 1.066 | 0.1264 | 35% | 42% |
| 6 | 15% | 1.066 | 0.0626 | 36% | 40% |
| 7 | 0% | 1.072 | 0.1389 | 36% | 43% |
| 7 | 15% | 1.072 | 0.0730 | 36% | 40% |
| 8 | 0% | 1.078 | 0.1506 | 36% | 43% |
| 8 | 15% | 1.078 | 0.0830 | 36% | 40% |
| 9 | 0% | 1.084 | 0.1616 | 36% | 44% |
| 9 | 15% | 1.084 | 0.0928 | 36% | 40% |
| 10 | 0% | 1.090 | 0.1722 | 37% | 44% |
| 10 | 15% | 1.090 | 0.1023 | 36% | 41% |
| 11 | 0% | 1.096 | 0.1824 | 37% | 44% |
| 11 | 15% | 1.096 | 0.1114 | 36% | 41% |
| 12 | 0% | 1.102 | 0.1924 | 37% | 44% |
| 12 | 15% | 1.102 | 0.1205 | 36% | 41% |

## 8. Whose money (CHV-07)

BOB million, mean over paths, base condition. Lines before the last add up to it.

| Rule and programme | treasury seed | extra treasury bob | collected from consumers | usd account at starting rate | exchange rate gain on usd | claims paid | closing cash |
|---|---:|---:|---:|---:|---:|---:|---:|
| PASS_THROUGH NONE | 1,500 | 0 | 3,319 | 0 | 0 | -3,674 | 1,144 |
| PASS_THROUGH FUND_BOB | 1,500 | 1,504 | 3,348 | 0 | 0 | -4,107 | 2,245 |
| PASS_THROUGH USD_RESERVE | 1,500 | 0 | 3,350 | 1,137 | 33 | -4,119 | 1,900 |
| PASS_THROUGH CALL_6M | 1,500 | 0 | 3,362 | 864 | 59 | -4,226 | 1,559 |
| CAP_060 NONE | 1,500 | 0 | 3,685 | 0 | 0 | -2,911 | 2,274 |
| CAP_060 FUND_BOB | 1,500 | 1,504 | 3,900 | 0 | 0 | -3,837 | 3,067 |
| CAP_060 USD_RESERVE | 1,500 | 0 | 3,906 | 1,276 | 30 | -3,859 | 2,852 |
| CAP_060 CALL_6M | 1,500 | 0 | 3,982 | 1,135 | 44 | -4,092 | 2,568 |
| ADAPTIVE NONE | 1,500 | 0 | 4,962 | 0 | 0 | -3,616 | 2,846 |
| ADAPTIVE FUND_BOB | 1,500 | 1,504 | 4,646 | 0 | 0 | -4,455 | 3,195 |
| ADAPTIVE USD_RESERVE | 1,500 | 0 | 5,153 | 1,197 | 31 | -4,371 | 3,511 |
| ADAPTIVE CALL_6M | 1,500 | 0 | 5,503 | 1,051 | 51 | -4,628 | 3,477 |
| LAUNCH_EMPTY NONE | 0 | 0 | 4,548 | 0 | 0 | -2,834 | 1,714 |
| LAUNCH_EMPTY FUND_BOB | 0 | 1,504 | 4,548 | 0 | 0 | -3,748 | 2,304 |
| LAUNCH_EMPTY USD_RESERVE | 0 | 0 | 4,929 | 1,268 | 27 | -3,689 | 2,535 |
| LAUNCH_EMPTY CALL_6M | 0 | 0 | 5,326 | 1,104 | 44 | -3,837 | 2,637 |

The dollar reserve could be a credit line instead. Then it is debt, not income (7% a year, 0.5% on the undrawn part; hypothetical, no lender was asked). Raising the same amount from consumers over the 36 months would take a levy of BOB 0.23 per litre, and the money would arrive month by month.

| Pricing rule | Drawn, USD M | Interest | Commitment fee | Debt at the end | Paths that use it | Paths that use it all |
|---|---:|---:|---:|---:|---:|---:|
| PASS_THROUGH | 96.8 | 12.5 | 1.1 | 110.4 | 81% | 71% |
| CAP_060 | 108.6 | 15.5 | 0.9 | 125.0 | 88% | 82% |
| ADAPTIVE | 101.9 | 13.8 | 1.0 | 116.7 | 84% | 76% |
| LAUNCH_EMPTY | 107.9 | 16.0 | 0.9 | 124.8 | 100% | 78% |

## 9. Hedges in S08-GEO cases (GEO-08)

The month with the dearest imports, against the first month. BOB million. `audited` cases lose cargoes or demand: the payout is compared with the litres really served and does not feed back.

| Case | Hedge | Kind | Cost rise | of it diesel | local gap | logistics | exchange rate | Payout | Left | Covered that month, M litres | Months overhedged | Litres not served, M |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GS01_HIGH_6M | CALL_6M | integrated | 1,175 | 1,188 | -13 | 0 | 0 | 548 | 628 | 108 | 0 of 12 | 70 |
| GS01_HIGH_6M | CALL_6M_FAIR | integrated | 1,175 | 1,188 | -13 | 0 | 0 | 548 | 628 | 108 | 0 of 12 | 63 |
| GS01_HIGH_6M | COLLAR_6M | integrated | 1,175 | 1,188 | -13 | 0 | 0 | 548 | 628 | 108 | 0 of 20 | 112 |
| GS01_HIGH_6M | FUTURES_6M | integrated | 1,175 | 1,188 | -13 | 0 | 0 | 548 | 628 | 108 | 0 of 12 | 154 |
| GS01_HIGH_6M | FUTURES_6M_QUARTER | integrated | 1,175 | 1,188 | -13 | 0 | 0 | 274 | 902 | 54 | 0 of 14 | 140 |
| GS05_HIGH_6M | CALL_6M | integrated | 1,530 | 1,289 | 241 | 0 | 0 | 598 | 932 | 108 | 0 of 11 | 168 |
| GS05_HIGH_6M | CALL_6M_FAIR | integrated | 1,530 | 1,289 | 241 | 0 | 0 | 598 | 932 | 108 | 0 of 11 | 168 |
| GS05_HIGH_6M | COLLAR_6M | integrated | 1,530 | 1,289 | 241 | 0 | 0 | 598 | 932 | 108 | 0 of 11 | 224 |
| GS05_HIGH_6M | FUTURES_6M | integrated | 1,530 | 1,289 | 241 | 0 | 0 | 598 | 932 | 108 | 0 of 11 | 280 |
| GS05_HIGH_6M | FUTURES_6M_QUARTER | integrated | 1,530 | 1,289 | 241 | 0 | 0 | 299 | 1,231 | 54 | 0 of 14 | 273 |
| GS10_HIGH_90D | CALL_6M | integrated | 1,694 | 0 | 0 | 0 | 1,694 | 0 | 1,694 | 108 | 0 of 9 | 560 |
| GS10_HIGH_90D | CALL_6M_FAIR | integrated | 1,694 | 0 | 0 | 0 | 1,694 | 0 | 1,694 | 108 | 0 of 9 | 525 |
| GS10_HIGH_90D | COLLAR_6M | integrated | 1,694 | 0 | 0 | 0 | 1,694 | 0 | 1,694 | 108 | 0 of 20 | 560 |
| GS10_HIGH_90D | FUTURES_6M | integrated | 1,694 | 0 | 0 | 0 | 1,694 | -69 | 1,762 | 108 | 0 of 16 | 560 |
| GS10_HIGH_90D | FUTURES_6M_QUARTER | integrated | 1,694 | 0 | 0 | 0 | 1,694 | -34 | 1,728 | 54 | 0 of 20 | 560 |
| GS04_HIGH_180D | CALL_6M | audited | 89 | 0 | 0 | 89 | 0 | 0 | 89 | 108 | 4 of 12 | 1,134 |
| GS04_HIGH_180D | CALL_6M_FAIR | audited | 89 | 0 | 0 | 89 | 0 | 0 | 89 | 108 | 4 of 14 | 1,134 |
| GS04_HIGH_180D | COLLAR_6M | audited | 89 | 0 | 0 | 89 | 0 | 0 | 89 | 108 | 0 of 22 | 1,134 |
| GS04_HIGH_180D | FUTURES_6M | audited | 89 | 0 | 0 | 89 | 0 | -46 | 135 | 108 | 1 of 16 | 1,134 |
| GS04_HIGH_180D | FUTURES_6M_QUARTER | audited | 89 | 0 | 0 | 89 | 0 | -23 | 112 | 54 | 0 of 24 | 1,134 |
| GS09_HIGH_12M | CALL_6M | audited | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 of 20 | 0 |
| GS09_HIGH_12M | CALL_6M_FAIR | audited | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 of 24 | 0 |
| GS09_HIGH_12M | COLLAR_6M | audited | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 of 6 | 0 |
| GS09_HIGH_12M | FUTURES_6M | audited | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 of 6 | 0 |
| GS09_HIGH_12M | FUTURES_6M_QUARTER | audited | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 of 8 | 0 |
| GS11_MID_6M | CALL_6M | audited | 1,533 | 594 | -6 | 252 | 693 | 386 | 1,147 | 108 | 3 of 11 | 2,254 |
| GS11_MID_6M | CALL_6M_FAIR | audited | 1,533 | 594 | -6 | 252 | 693 | 386 | 1,147 | 108 | 3 of 11 | 2,254 |
| GS11_MID_6M | COLLAR_6M | audited | 1,533 | 594 | -6 | 252 | 693 | 0 | 1,533 | 0 | 1 of 21 | 2,254 |
| GS11_MID_6M | FUTURES_6M | audited | 1,533 | 594 | -6 | 252 | 693 | 0 | 1,533 | 0 | 1 of 11 | 2,254 |
| GS11_MID_6M | FUTURES_6M_QUARTER | audited | 1,533 | 594 | -6 | 252 | 693 | 193 | 1,340 | 54 | 0 of 14 | 2,254 |

## 10. Stress tapes

Single paths without a probability. `traces.csv` has them month by month.

| Tape | Rule | Extra money | Missed payment | Largest unpaid, BOB M | Litres not served | Premium, USD M | Payouts | Futures and puts | USD left |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DIESEL_JUMP_PERSISTENT | PASS_THROUGH | NONE | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_JUMP_PERSISTENT | PASS_THROUGH | FUND_BOB | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_JUMP_PERSISTENT | PASS_THROUGH | IMPORTER_BOB | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_JUMP_PERSISTENT | PASS_THROUGH | USD_RESERVE | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 128.0 |
| DIESEL_JUMP_PERSISTENT | PASS_THROUGH | CALL_6M | no | 0 | 0.0% | 351.7 | 224.0 | 0.0 | 0.0 |
| DIESEL_JUMP_PERSISTENT | PASS_THROUGH | CALL_6M_FAIR | no | 0 | 0.0% | 351.6 | 224.0 | 0.0 | 0.0 |
| DIESEL_JUMP_PERSISTENT | PASS_THROUGH | COLLAR_6M | no | 0 | 0.0% | 159.0 | 95.1 | 0.0 | 63.9 |
| DIESEL_JUMP_PERSISTENT | PASS_THROUGH | FUTURES_6M | no | 0 | 0.0% | 0.0 | 0.0 | -20.0 | 107.7 |
| DIESEL_JUMP_PERSISTENT | PASS_THROUGH | FUTURES_6M_QUARTER | no | 0 | 0.0% | 0.0 | 0.0 | -2.6 | 125.1 |
| DIESEL_JUMP_PERSISTENT | CAP_060 | NONE | yes | 3,071 | 36.6% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_JUMP_PERSISTENT | CAP_060 | FUND_BOB | yes | 1,950 | 6.1% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_JUMP_PERSISTENT | CAP_060 | IMPORTER_BOB | yes | 3,454 | 6.1% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_JUMP_PERSISTENT | CAP_060 | USD_RESERVE | yes | 1,950 | 6.1% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_JUMP_PERSISTENT | CAP_060 | CALL_6M | yes | 1,186 | 0.0% | 158.0 | 224.0 | 0.0 | 0.0 |
| DIESEL_JUMP_PERSISTENT | CAP_060 | CALL_6M_FAIR | yes | 1,022 | 0.0% | 144.0 | 224.0 | 0.0 | 0.0 |
| DIESEL_JUMP_PERSISTENT | CAP_060 | COLLAR_6M | yes | 2,383 | 16.1% | 105.0 | 95.1 | 0.0 | 0.0 |
| DIESEL_JUMP_PERSISTENT | CAP_060 | FUTURES_6M | yes | 2,883 | 25.0% | 0.0 | 0.0 | -5.1 | 0.0 |
| DIESEL_JUMP_PERSISTENT | CAP_060 | FUTURES_6M_QUARTER | yes | 2,271 | 14.6% | 0.0 | 0.0 | 29.9 | 0.0 |
| DIESEL_JUMP_TEMPORARY | PASS_THROUGH | NONE | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_JUMP_TEMPORARY | PASS_THROUGH | FUND_BOB | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_JUMP_TEMPORARY | PASS_THROUGH | IMPORTER_BOB | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_JUMP_TEMPORARY | PASS_THROUGH | USD_RESERVE | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 128.0 |
| DIESEL_JUMP_TEMPORARY | PASS_THROUGH | CALL_6M | no | 0 | 0.0% | 351.7 | 224.0 | 0.0 | 0.0 |
| DIESEL_JUMP_TEMPORARY | PASS_THROUGH | CALL_6M_FAIR | no | 0 | 0.0% | 351.6 | 224.0 | 0.0 | 0.0 |
| DIESEL_JUMP_TEMPORARY | PASS_THROUGH | COLLAR_6M | no | 0 | 0.0% | 119.9 | 95.1 | -67.0 | 36.0 |
| DIESEL_JUMP_TEMPORARY | PASS_THROUGH | FUTURES_6M | no | 0 | 0.0% | 0.0 | 0.0 | -125.0 | 2.8 |
| DIESEL_JUMP_TEMPORARY | PASS_THROUGH | FUTURES_6M_QUARTER | no | 0 | 0.0% | 0.0 | 0.0 | -83.8 | 44.0 |
| DIESEL_JUMP_TEMPORARY | CAP_060 | NONE | yes | 2,669 | 4.4% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_JUMP_TEMPORARY | CAP_060 | FUND_BOB | yes | 1,306 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_JUMP_TEMPORARY | CAP_060 | IMPORTER_BOB | yes | 2,810 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_JUMP_TEMPORARY | CAP_060 | USD_RESERVE | yes | 1,306 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_JUMP_TEMPORARY | CAP_060 | CALL_6M | yes | 532 | 0.0% | 158.0 | 224.0 | 0.0 | 0.0 |
| DIESEL_JUMP_TEMPORARY | CAP_060 | CALL_6M_FAIR | yes | 367 | 0.0% | 144.0 | 224.0 | 0.0 | 0.0 |
| DIESEL_JUMP_TEMPORARY | CAP_060 | COLLAR_6M | yes | 1,819 | 0.3% | 81.5 | 95.1 | -43.7 | 14.6 |
| DIESEL_JUMP_TEMPORARY | CAP_060 | FUTURES_6M | yes | 2,511 | 3.1% | 0.0 | 0.0 | -109.9 | 0.0 |
| DIESEL_JUMP_TEMPORARY | CAP_060 | FUTURES_6M_QUARTER | yes | 1,687 | 0.1% | 0.0 | 0.0 | -30.7 | 1.6 |
| HISTORY_2007_2010 | PASS_THROUGH | NONE | yes | 474 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2007_2010 | PASS_THROUGH | FUND_BOB | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2007_2010 | PASS_THROUGH | IMPORTER_BOB | yes | 474 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2007_2010 | PASS_THROUGH | USD_RESERVE | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 87.6 |
| HISTORY_2007_2010 | PASS_THROUGH | CALL_6M | no | 0 | 0.0% | 490.0 | 521.9 | 0.0 | 119.1 |
| HISTORY_2007_2010 | PASS_THROUGH | CALL_6M_FAIR | no | 0 | 0.0% | 408.3 | 521.9 | 0.0 | 200.8 |
| HISTORY_2007_2010 | PASS_THROUGH | COLLAR_6M | yes | 210 | 0.0% | 101.9 | 130.7 | -121.1 | 3.9 |
| HISTORY_2007_2010 | PASS_THROUGH | FUTURES_6M | no | 0 | 0.0% | 0.0 | 0.0 | -94.6 | -7.1 |
| HISTORY_2007_2010 | PASS_THROUGH | FUTURES_6M_QUARTER | no | 0 | 0.0% | 0.0 | 0.0 | -89.6 | -2.1 |
| HISTORY_2007_2010 | CAP_060 | NONE | yes | 3,667 | 59.6% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2007_2010 | CAP_060 | FUND_BOB | yes | 2,602 | 8.9% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2007_2010 | CAP_060 | IMPORTER_BOB | yes | 4,106 | 3.9% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2007_2010 | CAP_060 | USD_RESERVE | yes | 2,602 | 8.9% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2007_2010 | CAP_060 | CALL_6M | yes | 1,142 | 0.0% | 228.8 | 358.7 | 0.0 | 0.0 |
| HISTORY_2007_2010 | CAP_060 | CALL_6M_FAIR | yes | 827 | 0.0% | 202.0 | 358.7 | 0.0 | 0.0 |
| HISTORY_2007_2010 | CAP_060 | COLLAR_6M | yes | 3,020 | 52.1% | 89.5 | 130.8 | -80.2 | 5.4 |
| HISTORY_2007_2010 | CAP_060 | FUTURES_6M | yes | 2,110 | 1.2% | 0.0 | 0.0 | 11.5 | -34.6 |
| HISTORY_2007_2010 | CAP_060 | FUTURES_6M_QUARTER | yes | 2,074 | 1.1% | 0.0 | 0.0 | 29.7 | -19.4 |
| HISTORY_2014_2017 | PASS_THROUGH | NONE | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2014_2017 | PASS_THROUGH | FUND_BOB | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2014_2017 | PASS_THROUGH | IMPORTER_BOB | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2014_2017 | PASS_THROUGH | USD_RESERVE | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 128.0 |
| HISTORY_2014_2017 | PASS_THROUGH | CALL_6M | no | 0 | 0.0% | 128.5 | 0.6 | 0.0 | 0.0 |
| HISTORY_2014_2017 | PASS_THROUGH | CALL_6M_FAIR | no | 0 | 0.0% | 129.7 | 1.9 | 0.0 | 0.0 |
| HISTORY_2014_2017 | PASS_THROUGH | COLLAR_6M | no | 0 | 0.0% | 45.0 | 0.0 | -87.2 | -4.3 |
| HISTORY_2014_2017 | PASS_THROUGH | FUTURES_6M | no | 0 | 0.0% | 0.0 | 0.0 | -127.8 | 0.1 |
| HISTORY_2014_2017 | PASS_THROUGH | FUTURES_6M_QUARTER | no | 0 | 0.0% | 0.0 | 0.0 | -127.9 | 0.0 |
| HISTORY_2014_2017 | CAP_060 | NONE | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2014_2017 | CAP_060 | FUND_BOB | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2014_2017 | CAP_060 | IMPORTER_BOB | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2014_2017 | CAP_060 | USD_RESERVE | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 128.0 |
| HISTORY_2014_2017 | CAP_060 | CALL_6M | no | 0 | 0.0% | 128.5 | 0.6 | 0.0 | 0.0 |
| HISTORY_2014_2017 | CAP_060 | CALL_6M_FAIR | no | 0 | 0.0% | 129.7 | 1.9 | 0.0 | 0.0 |
| HISTORY_2014_2017 | CAP_060 | COLLAR_6M | no | 0 | 0.0% | 45.0 | 0.0 | -87.2 | -4.3 |
| HISTORY_2014_2017 | CAP_060 | FUTURES_6M | no | 0 | 0.0% | 0.0 | 0.0 | -127.8 | 0.1 |
| HISTORY_2014_2017 | CAP_060 | FUTURES_6M_QUARTER | no | 0 | 0.0% | 0.0 | 0.0 | -127.9 | 0.0 |
| HISTORY_2020_2023 | PASS_THROUGH | NONE | yes | 1,998 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2020_2023 | PASS_THROUGH | FUND_BOB | yes | 494 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2020_2023 | PASS_THROUGH | IMPORTER_BOB | yes | 1,998 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2020_2023 | PASS_THROUGH | USD_RESERVE | yes | 494 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2020_2023 | PASS_THROUGH | CALL_6M | no | 0 | 0.0% | 520.8 | 950.5 | 0.0 | 387.2 |
| HISTORY_2020_2023 | PASS_THROUGH | CALL_6M_FAIR | no | 0 | 0.0% | 437.7 | 971.7 | 0.0 | 491.6 |
| HISTORY_2020_2023 | PASS_THROUGH | COLLAR_6M | yes | 1,998 | 0.0% | 28.4 | 0.0 | -110.0 | -10.5 |
| HISTORY_2020_2023 | PASS_THROUGH | FUTURES_6M | yes | 1,998 | 0.0% | 0.0 | 0.0 | -128.2 | -0.3 |
| HISTORY_2020_2023 | PASS_THROUGH | FUTURES_6M_QUARTER | yes | 1,996 | 0.0% | 0.0 | 0.0 | -121.8 | 0.0 |
| HISTORY_2020_2023 | CAP_060 | NONE | yes | 6,352 | 22.4% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2020_2023 | CAP_060 | FUND_BOB | yes | 6,293 | 20.6% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2020_2023 | CAP_060 | IMPORTER_BOB | yes | 7,797 | 20.6% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2020_2023 | CAP_060 | USD_RESERVE | yes | 6,293 | 20.6% | 0.0 | 0.0 | 0.0 | 0.0 |
| HISTORY_2020_2023 | CAP_060 | CALL_6M | yes | 5,020 | 9.9% | 430.1 | 950.5 | 0.0 | 0.0 |
| HISTORY_2020_2023 | CAP_060 | CALL_6M_FAIR | yes | 4,612 | 7.3% | 362.1 | 971.7 | 0.0 | 0.0 |
| HISTORY_2020_2023 | CAP_060 | COLLAR_6M | yes | 6,352 | 22.4% | 28.4 | 0.0 | -110.0 | -10.5 |
| HISTORY_2020_2023 | CAP_060 | FUTURES_6M | yes | 6,352 | 22.4% | 0.0 | 0.0 | -128.2 | -0.3 |
| HISTORY_2020_2023 | CAP_060 | FUTURES_6M_QUARTER | yes | 6,349 | 22.4% | 0.0 | 0.0 | -121.8 | 0.0 |
| DIESEL_FALL | PASS_THROUGH | NONE | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_FALL | PASS_THROUGH | FUND_BOB | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_FALL | PASS_THROUGH | IMPORTER_BOB | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_FALL | PASS_THROUGH | USD_RESERVE | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 128.0 |
| DIESEL_FALL | PASS_THROUGH | CALL_6M | no | 0 | 0.0% | 127.8 | 0.0 | 0.0 | 0.0 |
| DIESEL_FALL | PASS_THROUGH | CALL_6M_FAIR | no | 0 | 0.0% | 127.8 | 0.0 | 0.0 | 0.0 |
| DIESEL_FALL | PASS_THROUGH | COLLAR_6M | no | 0 | 0.0% | 42.2 | 0.0 | -82.8 | 2.9 |
| DIESEL_FALL | PASS_THROUGH | FUTURES_6M | no | 0 | 0.0% | 0.0 | 0.0 | -170.2 | -42.2 |
| DIESEL_FALL | PASS_THROUGH | FUTURES_6M_QUARTER | no | 0 | 0.0% | 0.0 | 0.0 | -141.7 | -13.7 |
| DIESEL_FALL | CAP_060 | NONE | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_FALL | CAP_060 | FUND_BOB | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_FALL | CAP_060 | IMPORTER_BOB | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 0.0 |
| DIESEL_FALL | CAP_060 | USD_RESERVE | no | 0 | 0.0% | 0.0 | 0.0 | 0.0 | 128.0 |
| DIESEL_FALL | CAP_060 | CALL_6M | no | 0 | 0.0% | 127.8 | 0.0 | 0.0 | 0.0 |
| DIESEL_FALL | CAP_060 | CALL_6M_FAIR | no | 0 | 0.0% | 127.8 | 0.0 | 0.0 | 0.0 |
| DIESEL_FALL | CAP_060 | COLLAR_6M | no | 0 | 0.0% | 42.2 | 0.0 | -82.8 | 2.9 |
| DIESEL_FALL | CAP_060 | FUTURES_6M | no | 0 | 0.0% | 0.0 | 0.0 | -170.2 | -42.2 |
| DIESEL_FALL | CAP_060 | FUTURES_6M_QUARTER | no | 0 | 0.0% | 0.0 | 0.0 | -141.7 | -13.7 |

## 11. Hand tapes

| Tape | What it shows | Cash at the end, USD | Most collateral | Most unpaid | Most debt | Opening cash the transfers needed |
|---|---:|---:|---:|---:|---:|---:|
| E50_CALL | Ten calls: premium first, payout ten days after expiry | 801,875.86 | 0.00 | 0.00 | 0.00 | 0.00 |
| E50_COLLAR | Collar: the sold put is an obligation when diesel falls | 550,227.95 | 273,458.15 | 0.00 | 0.00 | 0.00 |
| E50_ROLL | Futures rolled from March to April | 1,169,678.40 | 178,065.77 | 0.00 | 0.00 | 0.00 |
| E52_MARGIN_MET | Falling diesel: futures lose cash first, and it does not come back | 582,025.41 | 158,987.29 | 0.00 | 0.00 | 0.00 |
| E52_MARGIN_UNMET | The same fall with less cash: the position is closed at the worst moment | 0.00 | 158,987.29 | 95,164.43 | 0.00 | 0.00 |
| E52_HAIRCUT | A tenth of what is posted does not count | 582,025.41 | 176,652.55 | 0.00 | 0.00 | 0.00 |
| E53_VOLUME_FALLS | Imports fall after the trade; more cover is refused | 1,201,875.86 | 0.00 | 0.00 | 0.00 | 0.00 |
| E54_SELLER_FAILS | The seller fails while it owes a payout | 867,802.54 | 0.00 | 0.00 | 0.00 | 0.00 |
| GEO09_FREEZE | Bolivianos on hand, a margin call due, and no dollars for sale | 127,417.79 | 158,987.29 | 0.00 | 0.00 | 0.00 |
| CHV06_PAY_LATE | Dollars come in before they go out | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| CHV06_PAY_EARLY | The same dollars, but they are needed first | 400,000.00 | 0.00 | 0.00 | 0.00 | 399,999.00 |
| CHV07_CREDIT | A credit line pays the premium and is owed back with interest | 298,640.47 | 0.00 | 0.00 | 95,592.38 | 0.00 |
| CHV07_NO_CREDIT | The same line was sought and not granted: no hedge | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
