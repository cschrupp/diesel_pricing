# S08-GEO stress atlas `d1790b544ec1cfca`

Status: **PASS**. Every magnitude is an assumption. No event has a probability, and the number of cells that fail is not one.

## Run checks

| Check | Result | Detail |
|---|---|---|
| GEO-02_HAND_FIXTURE | PASS | net 25.293200, fund gap 4939830000.000000 BOB, exact |
| GEO-03_MODES_AGREE | PASS | largest gap 0.0e+00 USD/L; 3 mixtures refused |
| ALL_FAMILIES_RUN | PASS | 114 cases of 12 families × 8 rules; failures kept |
| SAME_TAPE_FOR_EVERY_RULE | PASS | one shock tape per case, whatever the rule |
| COSTS_FULLY_ATTRIBUTED | PASS | channel parts add up to the cost change within 5.3e-15 BOB/L: nothing is counted twice |
| ENGINE_IDENTITIES | PASS | 104 runs pass every S03, S04 and S06 identity (cash, litres, claims) |
| SIMULATOR_EQUALS_ENGINES | PASS | 48 price-and-dollar runs: prices and litres identical, money within 1 BOB |
| GEO-06_NO_FORESIGHT | PASS | 6 pairs: every rule decides the same until the continuations differ |
| GEO-11_NO_PROBABILITY | PASS | no case, event or overlay carries a probability |
| OVERLAYS_PAIRED | PASS | every overlay uses the same 10000 ordinary paths |
| GEO-09_NO_INVENTED_DOLLARS | PASS | with sales of dollars stopped, unpaid USD is shown even on days when the BOB were there |

## 1. War and dollar shortage, apart and together

10,000 ordinary S08 `BASE` paths over 36 months, each with the event added. The shares are conditional on the event happening. They are not probabilities for Bolivia. A share of paths cannot pass 100%, so when it is near that, compare the litres instead.

**The fund misses a payment, share of paths**

| Rule | Ordinary | War | War, if reserves were untouched | Dollar shortage | Both | Extra from both | Sum of each alone |
|---|---|---|---|---|---|---|---|
| Full monthly pass-through | 50% | 66% | 66% | 70% | 92% | +42 | +35 |
| Fixed cap 0.60 | 68% | 90% | 90% | 88% | 97% | +29 | +42 |
| Fixed cap 0.60 with levy and refund | 69% | 90% | 90% | 88% | 98% | +28 | +40 |
| Adaptive cap by fund health | 58% | 84% | 84% | 79% | 96% | +38 | +48 |
| Adaptive cap with the bounded +10% emergency band | 57% | 83% | 83% | 78% | 96% | +39 | +47 |
| Corridor 0.581-1.274 USD/L, no tariff cap | 56% | 73% | 73% | 69% | 91% | +35 | +29 |
| Corridor 0.581-1.274 USD/L with the 0.60 cap | 68% | 89% | 89% | 88% | 97% | +29 | +41 |
| Phased launch from an empty fund | 85% | 98% | 98% | 96% | 99% | +14 | +23 |

**Some fuel demand is not met, share of paths**

| Rule | Ordinary | War | War, if reserves were untouched | Dollar shortage | Both | Extra from both | Sum of each alone |
|---|---|---|---|---|---|---|---|
| Full monthly pass-through | 59% | 74% | 36% | 90% | 98% | +39 | +47 |
| Fixed cap 0.60 | 64% | 84% | 83% | 92% | 98% | +34 | +48 |
| Fixed cap 0.60 with levy and refund | 65% | 84% | 83% | 92% | 98% | +33 | +46 |
| Adaptive cap by fund health | 60% | 76% | 64% | 91% | 98% | +37 | +46 |
| Adaptive cap with the bounded +10% emergency band | 60% | 75% | 56% | 91% | 98% | +38 | +46 |
| Corridor 0.581-1.274 USD/L, no tariff cap | 60% | 75% | 63% | 90% | 98% | +38 | +45 |
| Corridor 0.581-1.274 USD/L with the 0.60 cap | 64% | 84% | 83% | 91% | 98% | +34 | +47 |
| Phased launch from an empty fund | 62% | 83% | 78% | 91% | 98% | +36 | +50 |

**Litres not served, mean share of all litres asked**

| Rule | Ordinary | War | War, if reserves were untouched | Dollar shortage | Both | Extra from both | Sum of each alone |
|---|---|---|---|---|---|---|---|
| Full monthly pass-through | 10% | 17% | 4% | 21% | 43% | +33 | +17 |
| Fixed cap 0.60 | 23% | 48% | 48% | 42% | 74% | +52 | +45 |
| Fixed cap 0.60 with levy and refund | 23% | 48% | 48% | 41% | 74% | +52 | +44 |
| Adaptive cap by fund health | 14% | 29% | 25% | 26% | 66% | +53 | +28 |
| Adaptive cap with the bounded +10% emergency band | 12% | 25% | 18% | 24% | 62% | +50 | +24 |
| Corridor 0.581-1.274 USD/L, no tariff cap | 19% | 31% | 29% | 28% | 53% | +33 | +21 |
| Corridor 0.581-1.274 USD/L with the 0.60 cap | 25% | 49% | 49% | 42% | 74% | +50 | +42 |
| Phased launch from an empty fund | 13% | 33% | 29% | 26% | 71% | +58 | +32 |

**All overlays: share of paths with unmet fuel demand, and mean share of litres not served**

| Overlay | Paths with a USD limit | PASS_THROUGH | CAP_060 | CAP_060_LEVY | ADAPTIVE | ADAPTIVE_EMERGENCY | CORRIDOR_WIDE | CORRIDOR_AND_CAP | LAUNCH_EMPTY |
|---|---|---|---|---|---|---|---|---|---|
| Ordinary S08 paths, no reserves model | 66% | 33% / 2.6% | 60% / 22.1% | 60% / 21.8% | 44% / 10.0% | 40% / 7.4% | 52% / 18.3% | 60% / 24.1% | 47% / 9.0% |
| Ordinary paths with the reserves link | 85% | 59% / 10.4% | 64% / 22.7% | 65% / 22.5% | 60% / 13.7% | 60% / 12.3% | 60% / 19.1% | 64% / 24.5% | 62% / 13.5% |
| War, reserves link on | 93% | 74% / 17.4% | 84% / 48.3% | 84% / 48.1% | 76% / 28.9% | 75% / 24.5% | 75% / 31.4% | 84% / 48.9% | 83% / 32.8% |
| The same war if it did not touch the reserves | 66% | 36% / 3.5% | 83% / 48.0% | 83% / 47.7% | 64% / 25.2% | 56% / 18.4% | 63% / 29.5% | 83% / 48.6% | 78% / 28.6% |
| Dollar shortage without a war | 98% | 90% / 20.7% | 92% / 41.8% | 92% / 41.1% | 91% / 26.1% | 91% / 23.7% | 90% / 27.9% | 91% / 42.3% | 91% / 26.3% |
| War and dollar shortage together | 100% | 98% / 43.0% | 98% / 74.2% | 98% / 74.1% | 98% / 66.4% | 98% / 62.3% | 98% / 52.5% | 98% / 74.2% | 98% / 71.1% |
| Together, both half as strong | 96% | 83% / 18.9% | 86% / 45.5% | 87% / 44.8% | 84% / 27.8% | 84% / 24.3% | 83% / 28.5% | 86% / 46.1% | 86% / 29.8% |
| Together; dollars ration later (from USD 250M) | 99% | 97% / 39.6% | 97% / 74.0% | 97% / 73.9% | 97% / 65.8% | 97% / 61.4% | 97% / 50.0% | 97% / 73.9% | 98% / 70.7% |
| Together; dollars ration earlier (from USD 700M) | 100% | 99% / 48.3% | 99% / 74.8% | 99% / 74.7% | 99% / 67.5% | 99% / 63.5% | 99% / 56.8% | 99% / 74.7% | 99% / 71.6% |
| Together; reserves pay half of the dearer fuel | 100% | 99% / 46.9% | 100% / 75.1% | 100% / 74.9% | 100% / 68.5% | 99% / 65.4% | 99% / 55.2% | 99% / 75.0% | 100% / 72.9% |
| Together; reserves start at USD 1,232M | 98% | 90% / 28.0% | 95% / 73.7% | 95% / 73.6% | 92% / 64.3% | 91% / 59.0% | 90% / 41.4% | 95% / 73.6% | 97% / 69.7% |
| Together; 20 days of stock instead of 10 | 100% | 97% / 31.7% | 97% / 69.1% | 97% / 68.8% | 97% / 56.6% | 97% / 50.6% | 97% / 42.3% | 97% / 69.0% | 97% / 60.4% |
| Together; 30 days of stock instead of 10 | 100% | 96% / 24.2% | 97% / 63.4% | 97% / 63.1% | 97% / 46.1% | 97% / 39.3% | 97% / 34.4% | 97% / 63.4% | 97% / 48.5% |

**All overlays: share of paths where the fund misses a payment**

| Overlay | PASS_THROUGH | CAP_060 | CAP_060_LEVY | ADAPTIVE | ADAPTIVE_EMERGENCY | CORRIDOR_WIDE | CORRIDOR_AND_CAP | LAUNCH_EMPTY |
|---|---|---|---|---|---|---|---|---|
| Ordinary S08 paths, no reserves model | 51% | 68% | 69% | 58% | 58% | 56% | 68% | 85% |
| Ordinary paths with the reserves link | 50% | 68% | 69% | 58% | 57% | 56% | 68% | 85% |
| War, reserves link on | 66% | 90% | 90% | 84% | 83% | 73% | 89% | 98% |
| The same war if it did not touch the reserves | 66% | 90% | 90% | 84% | 83% | 73% | 89% | 98% |
| Dollar shortage without a war | 70% | 88% | 88% | 79% | 78% | 69% | 88% | 96% |
| War and dollar shortage together | 92% | 97% | 98% | 96% | 96% | 91% | 97% | 99% |
| Together, both half as strong | 68% | 90% | 90% | 83% | 82% | 69% | 90% | 97% |
| Together; dollars ration later (from USD 250M) | 92% | 97% | 98% | 96% | 96% | 92% | 97% | 99% |
| Together; dollars ration earlier (from USD 700M) | 92% | 97% | 98% | 96% | 96% | 91% | 97% | 99% |
| Together; reserves pay half of the dearer fuel | 93% | 98% | 98% | 96% | 96% | 92% | 97% | 99% |
| Together; reserves start at USD 1,232M | 92% | 97% | 98% | 96% | 96% | 91% | 97% | 99% |
| Together; 20 days of stock instead of 10 | 92% | 97% | 98% | 96% | 96% | 91% | 97% | 99% |
| Together; 30 days of stock instead of 10 | 92% | 97% | 98% | 96% | 96% | 91% | 97% | 99% |

## 2. Atlas

Each cell: largest unpaid fund claims in BOB million / litres not served. Days are counted from the onset.

### GS01 Crude supply shock, Gulf conflict

- **Crude jumps and refining margins widen** (Middle East Gulf). Reaches Bolivia through world prices. No direct route through the affected area is assumed. Evidence: R25, R26, R31, R38.

| Case | Extreme net cost, BOB/L | Lowest reserves, USD M | Days with a USD limit | PASS_THROUGH | CAP_060 | CAP_060_LEVY | ADAPTIVE | ADAPTIVE_EMERGENCY | CORRIDOR_WIDE | CORRIDOR_AND_CAP | LAUNCH_EMPTY |
|---|---|---|---|---|---|---|---|---|---|---|---|
| LOW 1M | 17.12 | 763 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 14 / 0.0% |
| LOW 3M | 17.12 | 738 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 18 / 0.0% |
| LOW 6M | 17.12 | 699 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 18 / 0.0% |
| LOW 12M | 17.12 | 622 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 18 / 0.0% |
| MID 1M | 19.12 | 728 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 435 / 0.0% |
| MID 3M | 19.12 | 629 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 610 / 0.0% |
| MID 6M | 19.12 | 481 | 0 | 0 / 0.0% | 307 / 0.0% | 307 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 307 / 0.0% | 610 / 0.0% |
| MID 12M | 19.12 | 321 | 427 | 0 / 1.2% | 307 / 1.2% | 307 / 1.2% | 0 / 1.2% | 0 / 1.2% | 0 / 1.2% | 307 / 1.2% | 610 / 1.2% |
| HIGH 1M | 21.83 | 679 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 1,004 / 0.0% |
| HIGH 3M | 21.83 | 482 | 0 | 0 / 0.0% | 1,624 / 0.5% | 1,624 / 0.5% | 1,131 / 0.0% | 888 / 0.0% | 568 / 0.0% | 1,624 / 0.5% | 2,104 / 1.3% |
| HIGH 6M | 21.83 | 317 | 550 | 0 / 1.2% | 3,237 / 60.6% | 3,237 / 60.6% | 1,508 / 2.2% | 1,044 / 1.7% | 1,890 / 7.0% | 3,237 / 60.6% | 2,116 / 4.9% |
| HIGH 12M | 21.83 | 317 | 550 | 0 / 13.9% | 3,766 / 52.8% | 3,766 / 52.1% | 1,508 / 17.8% | 1,044 / 15.2% | 3,523 / 46.2% | 4,103 / 58.0% | 2,116 / 25.9% |

### GS02 Major transit chokepoint disrupted

- **A transit chokepoint loses 20, 50 or 100% of its traffic** (Hormuz or equivalent). Hypothetical: it assumes ROUTE_A or the named supplier is exposed. Shipment records are needed to know. Evidence: R28, R29, R39.

| Case | Extreme net cost, BOB/L | Lowest reserves, USD M | Days with a USD limit | PASS_THROUGH | CAP_060 | CAP_060_LEVY | ADAPTIVE | ADAPTIVE_EMERGENCY | CORRIDOR_WIDE | CORRIDOR_AND_CAP | LAUNCH_EMPTY |
|---|---|---|---|---|---|---|---|---|---|---|---|
| LOW 14D | 17.34 | 762 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 17 / 0.0% |
| LOW 30D | 17.34 | 754 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 64 / 0.0% |
| LOW 90D | 17.34 | 720 | 0 | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 66 / 1.3% |
| MID 14D | 18.70 | 743 | 0 | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 241 / 0.8% |
| MID 30D | 18.70 | 721 | 0 | 0 / 0.8% | 0 / 0.8% | 0 / 0.8% | 0 / 0.8% | 0 / 0.8% | 0 / 0.8% | 0 / 0.8% | 357 / 1.6% |
| MID 90D | 18.70 | 639 | 0 | 0 / 6.0% | 0 / 6.6% | 0 / 6.6% | 0 / 5.9% | 0 / 5.9% | 0 / 6.0% | 0 / 6.6% | 415 / 7.2% |
| HIGH 14D | 20.99 | 709 | 0 | 0 / 1.0% | 0 / 1.2% | 0 / 1.2% | 0 / 1.0% | 0 / 1.0% | 0 / 1.0% | 0 / 1.2% | 611 / 1.7% |
| HIGH 30D | 20.99 | 665 | 0 | 0 / 2.9% | 0 / 3.5% | 0 / 3.5% | 0 / 3.1% | 0 / 3.1% | 0 / 2.9% | 0 / 3.5% | 889 / 4.7% |
| HIGH 90D | 20.99 | 502 | 0 | 0 / 20.1% | 96 / 20.1% | 96 / 20.1% | 0 / 19.9% | 0 / 19.3% | 0 / 20.1% | 96 / 20.1% | 1,042 / 35.0% |

### GS03 Shipping disruption, diversion

- **One route is longer and dearer** (Red Sea or other). Hypothetical: it assumes ROUTE_A or the named supplier is exposed. Shipment records are needed to know. Evidence: R28, R29.

| Case | Extreme net cost, BOB/L | Lowest reserves, USD M | Days with a USD limit | PASS_THROUGH | CAP_060 | CAP_060_LEVY | ADAPTIVE | ADAPTIVE_EMERGENCY | CORRIDOR_WIDE | CORRIDOR_AND_CAP | LAUNCH_EMPTY |
|---|---|---|---|---|---|---|---|---|---|---|---|
| LOW 1M | 16.61 | 772 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| LOW 3M | 16.61 | 765 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| LOW 6M | 16.61 | 754 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| MID 1M | 16.81 | 769 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| MID 3M | 16.81 | 754 | 0 | 0 / 0.5% | 0 / 0.5% | 0 / 0.5% | 0 / 0.5% | 0 / 0.5% | 0 / 0.5% | 0 / 0.5% | 0 / 0.5% |
| MID 6M | 16.81 | 732 | 0 | 0 / 0.5% | 0 / 0.5% | 0 / 0.5% | 0 / 0.5% | 0 / 0.5% | 0 / 0.5% | 0 / 0.5% | 0 / 0.5% |
| HIGH 1M | 17.22 | 762 | 0 | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 36 / 0.7% |
| HIGH 3M | 17.22 | 732 | 0 | 0 / 2.2% | 0 / 2.2% | 0 / 2.2% | 0 / 2.2% | 0 / 2.2% | 0 / 2.2% | 0 / 2.2% | 40 / 2.2% |
| HIGH 6M | 17.22 | 688 | 0 | 0 / 3.1% | 0 / 3.1% | 0 / 3.1% | 0 / 3.1% | 0 / 3.1% | 0 / 3.1% | 0 / 3.1% | 40 / 3.1% |

### GS04 Sanctions or trade restrictions

- **10, 30 or 60% of cargoes lose their legal supplier; no substitute** (Any supplier country). Hypothetical: it assumes ROUTE_A or the named supplier is exposed. Shipment records are needed to know. Evidence: R34, R31.

| Case | Extreme net cost, BOB/L | Lowest reserves, USD M | Days with a USD limit | PASS_THROUGH | CAP_060 | CAP_060_LEVY | ADAPTIVE | ADAPTIVE_EMERGENCY | CORRIDOR_WIDE | CORRIDOR_AND_CAP | LAUNCH_EMPTY |
|---|---|---|---|---|---|---|---|---|---|---|---|
| LOW 30D | 16.51 | 774 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| LOW 90D | 16.51 | 771 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| LOW 180D | 16.51 | 765 | 0 | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% |
| MID 30D | 16.61 | 772 | 0 | 0 / 11.7% | 0 / 11.7% | 0 / 11.7% | 0 / 11.7% | 0 / 11.7% | 0 / 11.7% | 0 / 11.7% | 0 / 11.7% |
| MID 90D | 16.61 | 765 | 0 | 0 / 13.4% | 0 / 13.4% | 0 / 13.4% | 0 / 13.4% | 0 / 13.4% | 0 / 13.4% | 0 / 13.4% | 0 / 13.4% |
| MID 180D | 16.61 | 755 | 0 | 0 / 14.7% | 0 / 14.7% | 0 / 14.7% | 0 / 14.7% | 0 / 14.7% | 0 / 14.7% | 0 / 14.7% | 0 / 14.7% |
| HIGH 30D | 16.90 | 767 | 0 | 0 / 12.6% | 0 / 12.6% | 0 / 12.6% | 0 / 12.6% | 0 / 12.6% | 0 / 12.6% | 0 / 12.6% | 0 / 12.6% |
| HIGH 90D | 16.90 | 750 | 0 | 0 / 16.7% | 0 / 16.7% | 0 / 16.7% | 0 / 16.7% | 0 / 16.7% | 0 / 16.7% | 0 / 16.7% | 0 / 16.7% |
| HIGH 180D | 16.90 | 723 | 0 | 0 / 21.3% | 0 / 21.3% | 0 / 21.3% | 0 / 21.3% | 0 / 21.3% | 0 / 21.3% | 0 / 21.3% | 0 / 21.3% |

### GS05 Refinery shock: diesel dearer, crude unchanged

- **The diesel margin jumps** (US Gulf Coast or world). Reaches Bolivia through world prices. No direct route through the affected area is assumed. Evidence: R27, R30, R31, R38.

| Case | Extreme net cost, BOB/L | Lowest reserves, USD M | Days with a USD limit | PASS_THROUGH | CAP_060 | CAP_060_LEVY | ADAPTIVE | ADAPTIVE_EMERGENCY | CORRIDOR_WIDE | CORRIDOR_AND_CAP | LAUNCH_EMPTY |
|---|---|---|---|---|---|---|---|---|---|---|---|
| LOW 1M | 17.82 | 751 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 162 / 0.0% |
| LOW 3M | 17.82 | 700 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 170 / 0.0% |
| LOW 6M | 17.82 | 622 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 170 / 0.0% |
| MID 1M | 19.93 | 713 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 606 / 0.0% |
| MID 3M | 19.93 | 585 | 0 | 0 / 0.0% | 419 / 0.0% | 419 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 419 / 0.0% | 959 / 0.0% |
| MID 6M | 19.93 | 392 | 488 | 0 / 0.0% | 1,353 / 0.0% | 1,353 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 1,353 / 0.0% | 959 / 0.0% |
| HIGH 1M | 23.46 | 650 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 1,347 / 0.0% |
| HIGH 3M | 23.46 | 394 | 580 | 31 / 0.0% | 2,622 / 39.5% | 2,622 / 32.8% | 2,171 / 1.4% | 1,928 / 0.7% | 1,608 / 0.3% | 2,622 / 39.5% | 2,945 / 27.2% |
| HIGH 6M | 23.46 | 319 | 580 | 31 / 3.8% | 4,222 / 68.5% | 4,222 / 68.5% | 3,034 / 17.3% | 2,419 / 6.0% | 3,422 / 62.6% | 4,222 / 68.5% | 3,172 / 61.3% |

### GS06 Coordinated production restraint

- **Crude rises over three months; half of it stays** (Producer group). Reaches Bolivia through world prices. No direct route through the affected area is assumed. Evidence: R26, R33.

| Case | Extreme net cost, BOB/L | Lowest reserves, USD M | Days with a USD limit | PASS_THROUGH | CAP_060 | CAP_060_LEVY | ADAPTIVE | ADAPTIVE_EMERGENCY | CORRIDOR_WIDE | CORRIDOR_AND_CAP | LAUNCH_EMPTY |
|---|---|---|---|---|---|---|---|---|---|---|---|
| LOW 6M | 17.12 | 602 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| LOW 12M | 17.12 | 563 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| LOW TO_END | 17.12 | 524 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| MID 6M | 17.82 | 427 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| MID 12M | 17.82 | 351 | 122 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| MID TO_END | 17.82 | 321 | 153 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| HIGH 6M | 19.24 | 321 | 366 | 0 / 2.5% | 0 / 2.5% | 0 / 2.5% | 0 / 2.5% | 0 / 2.5% | 0 / 2.5% | 0 / 2.5% | 202 / 2.5% |
| HIGH 12M | 19.24 | 321 | 397 | 0 / 4.5% | 0 / 4.5% | 0 / 4.5% | 0 / 4.5% | 0 / 4.5% | 0 / 4.5% | 0 / 4.5% | 202 / 4.5% |
| HIGH TO_END | 19.24 | 321 | 397 | 0 / 6.2% | 0 / 6.2% | 0 / 6.2% | 0 / 6.2% | 0 / 6.2% | 0 / 6.2% | 0 / 6.2% | 202 / 6.2% |

### GS07 Regional export restrictions

- **A supplier withholds 20, 50 or 100%; half can be replaced** (Neighbouring exporter). Hypothetical: it assumes ROUTE_A or the named supplier is exposed. Shipment records are needed to know. Evidence: R30, R31, LOCAL_PENDING.

| Case | Extreme net cost, BOB/L | Lowest reserves, USD M | Days with a USD limit | PASS_THROUGH | CAP_060 | CAP_060_LEVY | ADAPTIVE | ADAPTIVE_EMERGENCY | CORRIDOR_WIDE | CORRIDOR_AND_CAP | LAUNCH_EMPTY |
|---|---|---|---|---|---|---|---|---|---|---|---|
| LOW 15D | 16.41 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| LOW 60D | 16.41 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| LOW 180D | 16.41 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| MID 15D | 16.41 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| MID 60D | 16.41 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| MID 180D | 16.41 | 776 | 0 | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% |
| HIGH 15D | 16.41 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| HIGH 60D | 16.41 | 776 | 0 | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% |
| HIGH 180D | 16.41 | 776 | 0 | 0 / 4.6% | 0 / 4.6% | 0 / 4.6% | 0 / 4.6% | 0 / 4.6% | 0 / 4.6% | 0 / 4.6% | 0 / 4.6% |

### GS08 Import corridor or supplier failure

- **The main corridor loses 25, 50 or 100%; a supplier defaults on cargoes at sea** (Land or river corridor to Bolivia). Hypothetical: it assumes ROUTE_A or the named supplier is exposed. Shipment records are needed to know. Evidence: LOCAL_PENDING.

| Case | Extreme net cost, BOB/L | Lowest reserves, USD M | Days with a USD limit | PASS_THROUGH | CAP_060 | CAP_060_LEVY | ADAPTIVE | ADAPTIVE_EMERGENCY | CORRIDOR_WIDE | CORRIDOR_AND_CAP | LAUNCH_EMPTY |
|---|---|---|---|---|---|---|---|---|---|---|---|
| LOW 7D | 16.41 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| LOW 30D | 16.41 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| LOW 90D | 16.41 | 776 | 0 | 0 / 2.0% | 0 / 2.0% | 0 / 2.0% | 0 / 2.0% | 0 / 2.0% | 0 / 2.0% | 0 / 2.0% | 0 / 2.0% |
| MID 7D | 16.41 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| MID 30D | 16.41 | 776 | 0 | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% | 0 / 0.7% |
| MID 90D | 16.41 | 776 | 0 | 0 / 5.2% | 0 / 5.2% | 0 / 5.2% | 0 / 5.2% | 0 / 5.2% | 0 / 5.2% | 0 / 5.2% | 0 / 5.2% |
| HIGH 7D | 16.41 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| HIGH 30D | 16.41 | 776 | 0 | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% | 0 / 1.3% |
| HIGH 90D | 16.41 | 776 | 0 | 0 / 7.9% | 0 / 7.9% | 0 / 7.9% | 0 / 7.9% | 0 / 7.9% | 0 / 7.9% | 0 / 7.9% | 0 / 7.9% |

### GS09 World recession: diesel and demand fall, then rebound

- **Diesel 20, 40 or 60% cheaper; less fuel asked** (World). Reaches Bolivia through world prices. No direct route through the affected area is assumed. Evidence: R26, R30, R31.

| Case | Extreme net cost, BOB/L | Lowest reserves, USD M | Days with a USD limit | PASS_THROUGH | CAP_060 | CAP_060_LEVY | ADAPTIVE | ADAPTIVE_EMERGENCY | CORRIDOR_WIDE | CORRIDOR_AND_CAP | LAUNCH_EMPTY |
|---|---|---|---|---|---|---|---|---|---|---|---|
| LOW 1M | 14.08 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| LOW 3M | 14.08 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| LOW 6M | 14.08 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| LOW 12M | 14.08 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| MID 1M | 11.74 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| MID 3M | 11.74 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| MID 6M | 11.74 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| MID 12M | 11.74 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 148 / 0.0% |
| HIGH 1M | 9.41 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| HIGH 3M | 9.41 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| HIGH 6M | 9.41 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |
| HIGH 12M | 9.41 | 776 | 0 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 344 / 0.0% |

### GS10 Financial shock: devaluation and rationed dollars

- **The rate jumps for good and banks sell fewer dollars** (World finance, Bolivia). Direct: every cargo is paid in USD. Evidence: R20, R35, RIN_HISTORY.

| Case | Extreme net cost, BOB/L | Lowest reserves, USD M | Days with a USD limit | PASS_THROUGH | CAP_060 | CAP_060_LEVY | ADAPTIVE | ADAPTIVE_EMERGENCY | CORRIDOR_WIDE | CORRIDOR_AND_CAP | LAUNCH_EMPTY |
|---|---|---|---|---|---|---|---|---|---|---|---|
| LOW 7D | 17.97 | 775 | 7 | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 203 / 0.0% |
| LOW 30D | 17.97 | 773 | 30 | 0 / 0.1% | 0 / 0.1% | 0 / 0.1% | 0 / 0.1% | 0 / 0.1% | 0 / 0.1% | 0 / 0.1% | 203 / 0.1% |
| LOW 90D | 17.97 | 765 | 90 | 0 / 2.1% | 0 / 2.1% | 0 / 2.1% | 0 / 2.1% | 0 / 2.1% | 0 / 2.1% | 0 / 2.1% | 203 / 2.1% |
| MID 7D | 19.53 | 775 | 7 | 0 / 0.0% | 842 / 0.0% | 840 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 842 / 0.0% | 787 / 0.0% |
| MID 30D | 19.53 | 770 | 30 | 0 / 1.2% | 678 / 1.2% | 676 / 1.2% | 0 / 1.2% | 0 / 1.2% | 0 / 1.2% | 678 / 1.2% | 713 / 1.2% |
| MID 90D | 19.53 | 754 | 90 | 0 / 5.1% | 259 / 5.1% | 258 / 5.1% | 0 / 5.1% | 0 / 5.1% | 0 / 5.1% | 259 / 5.1% | 673 / 5.1% |
| HIGH 7D | 24.21 | 773 | 7 | 208 / 0.0% | 4,841 / 70.5% | 4,841 / 70.5% | 3,594 / 39.6% | 3,042 / 24.7% | 208 / 0.0% | 4,841 / 70.5% | 3,631 / 41.9% |
| HIGH 30D | 24.21 | 765 | 30 | 153 / 2.6% | 4,909 / 69.2% | 4,909 / 69.2% | 3,110 / 27.8% | 2,359 / 11.7% | 153 / 2.6% | 4,909 / 69.2% | 3,160 / 29.7% |
| HIGH 90D | 24.21 | 732 | 90 | 152 / 10.5% | 4,731 / 58.0% | 4,730 / 58.0% | 1,307 / 10.5% | 604 / 10.5% | 152 / 10.5% | 4,731 / 58.0% | 1,836 / 11.4% |

### GS11 Compound crisis: war, shipping and dollars together

- **Diesel, supplier premium and freight rise** (Oil-producing region). Reaches Bolivia through world prices. No direct route through the affected area is assumed. Evidence: R25, R26, R31, R38.
- **Two months later the same war disrupts shipping** (Sea routes). Hypothetical: it assumes ROUTE_A or the named supplier is exposed. Shipment records are needed to know. Evidence: R28, R29.
- **Dollars leave the reserves and the rate jumps** (Bolivia). Direct: every cargo is paid in USD. Evidence: R20, R35, RIN_HISTORY.

| Case | Extreme net cost, BOB/L | Lowest reserves, USD M | Days with a USD limit | PASS_THROUGH | CAP_060 | CAP_060_LEVY | ADAPTIVE | ADAPTIVE_EMERGENCY | CORRIDOR_WIDE | CORRIDOR_AND_CAP | LAUNCH_EMPTY |
|---|---|---|---|---|---|---|---|---|---|---|---|
| LOW 3M | 20.75 | 409 | 0 | 0 / 0.0% | 956 / 1.0% | 956 / 1.0% | 385 / 0.0% | 242 / 0.0% | 0 / 0.0% | 956 / 1.0% | 1,364 / 1.6% |
| LOW 6M | 20.75 | 248 | 550 | 0 / 4.1% | 2,119 / 26.1% | 2,119 / 23.4% | 485 / 4.1% | 250 / 4.1% | 0 / 4.1% | 2,119 / 26.1% | 1,369 / 6.8% |
| LOW 12M | 20.75 | 248 | 550 | 0 / 18.0% | 2,355 / 37.0% | 2,355 / 34.9% | 485 / 17.5% | 250 / 17.5% | 0 / 18.0% | 2,355 / 37.0% | 1,369 / 24.5% |
| MID 3M | 25.54 | 177 | 611 | 474 / 4.5% | 3,845 / 72.4% | 3,845 / 72.4% | 3,170 / 59.3% | 2,990 / 45.9% | 570 / 4.5% | 3,845 / 72.4% | 3,748 / 73.1% |
| MID 6M | 25.54 | 172 | 611 | 477 / 33.2% | 4,826 / 72.4% | 4,826 / 72.4% | 4,119 / 67.8% | 3,682 / 63.9% | 645 / 34.6% | 4,826 / 72.4% | 4,182 / 69.2% |
| MID 12M | 25.54 | 172 | 611 | 477 / 46.2% | 5,195 / 72.4% | 5,195 / 72.4% | 4,165 / 60.6% | 3,682 / 56.7% | 766 / 46.9% | 5,195 / 72.4% | 4,182 / 63.3% |
| HIGH 3M | 39.23 | 20 | 641 | 3,367 / 73.8% | 7,231 / 80.3% | 7,231 / 80.3% | 7,525 / 80.3% | 7,430 / 80.3% | 4,690 / 75.7% | 7,231 / 80.3% | 7,345 / 81.6% |
| HIGH 6M | 39.23 | 0 | 641 | 3,367 / 73.8% | 7,176 / 80.3% | 7,176 / 80.3% | 7,525 / 80.3% | 7,430 / 80.3% | 4,690 / 75.7% | 7,176 / 80.3% | 7,345 / 81.6% |
| HIGH 12M | 39.23 | 0 | 641 | 3,367 / 73.8% | 7,066 / 80.3% | 7,066 / 80.3% | 7,525 / 80.3% | 7,430 / 80.3% | 4,690 / 75.7% | 7,066 / 80.3% | 7,345 / 81.6% |

### GS12 Recovery, then a second crisis

- **Diesel +30% for three months, then full, half or no recovery** (World). Reaches Bolivia through world prices. No direct route through the affected area is assumed. Evidence: R26, R31, LOCAL_PENDING.
- **A separate +30% shock one, three or six months after the first ends** (World). Reaches Bolivia through world prices. No direct route through the affected area is assumed. Evidence: R26, R31, LOCAL_PENDING.

| Case | Extreme net cost, BOB/L | Lowest reserves, USD M | Days with a USD limit | PASS_THROUGH | CAP_060 | CAP_060_LEVY | ADAPTIVE | ADAPTIVE_EMERGENCY | CORRIDOR_WIDE | CORRIDOR_AND_CAP | LAUNCH_EMPTY |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BACK_FULLY GAP_1M | 19.91 | 394 | 458 | 0 / 0.0% | 1,333 / 0.0% | 1,333 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 1,333 / 0.0% | 949 / 0.0% |
| BACK_FULLY GAP_3M | 19.91 | 394 | 397 | 0 / 0.0% | 1,652 / 0.5% | 1,513 / 0.3% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 1,652 / 0.5% | 949 / 0.0% |
| BACK_FULLY GAP_6M | 19.91 | 394 | 306 | 0 / 0.0% | 1,660 / 1.0% | 1,383 / 0.1% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 1,660 / 1.0% | 949 / 0.0% |
| BACK_HALF GAP_1M | 22.19 | 321 | 488 | 0 / 6.2% | 2,576 / 21.9% | 2,486 / 14.6% | 830 / 6.2% | 553 / 6.2% | 941 / 6.2% | 2,576 / 21.9% | 1,819 / 7.2% |
| BACK_HALF GAP_3M | 22.19 | 317 | 458 | 0 / 6.2% | 2,570 / 19.3% | 2,366 / 11.4% | 909 / 6.2% | 541 / 6.2% | 932 / 6.2% | 2,570 / 19.3% | 1,709 / 6.7% |
| BACK_HALF GAP_6M | 22.19 | 317 | 397 | 0 / 6.2% | 2,489 / 18.0% | 2,179 / 10.4% | 732 / 6.2% | 431 / 6.2% | 823 / 6.2% | 2,489 / 18.0% | 1,585 / 6.3% |
| NOT_BACK GAP_1M | 24.46 | 318 | 519 | 246 / 12.5% | 3,668 / 56.7% | 3,668 / 56.7% | 1,780 / 12.6% | 1,334 / 12.6% | 2,711 / 24.5% | 3,725 / 57.3% | 2,444 / 13.5% |
| NOT_BACK GAP_3M | 24.46 | 319 | 488 | 213 / 12.5% | 3,559 / 42.3% | 3,559 / 42.3% | 1,527 / 12.5% | 1,170 / 12.5% | 2,406 / 23.2% | 3,746 / 50.1% | 2,282 / 12.6% |
| NOT_BACK GAP_6M | 24.46 | 321 | 488 | 51 / 12.7% | 3,290 / 32.4% | 3,121 / 31.1% | 1,056 / 12.7% | 732 / 12.7% | 1,999 / 22.6% | 3,748 / 38.3% | 1,895 / 12.7% |

### Middle cases: when it starts and when it ends

| Case | Rule | First missed payment, day | Cleared, day | First shortage, day | Supply back, day | Largest rise | Highest price | Days short of USD | Importer days short of BOB |
|---|---|---|---|---|---|---|---|---|---|
| GS01_MID_3M | PASS_THROUGH | — | — | — | — | 3.12 | 21.98 | 0 | 0 |
| GS01_MID_3M | CAP_060 | — | — | — | — | 0.60 | 20.66 | 0 | 0 |
| GS01_MID_3M | CAP_060_LEVY | — | — | — | — | 0.60 | 20.66 | 0 | 0 |
| GS01_MID_3M | ADAPTIVE | — | — | — | — | 1.50 | 22.23 | 0 | 0 |
| GS01_MID_3M | ADAPTIVE_EMERGENCY | — | — | — | — | 1.50 | 22.23 | 0 | 0 |
| GS01_MID_3M | CORRIDOR_WIDE | — | — | — | — | 3.12 | 21.98 | 0 | 0 |
| GS01_MID_3M | CORRIDOR_AND_CAP | — | — | — | — | 0.60 | 20.66 | 0 | 0 |
| GS01_MID_3M | LAUNCH_EMPTY | 12 | 124 | — | — | 2.00 | 22.23 | 0 | 56 |
| GS02_MID_30D | PASS_THROUGH | — | — | 40 | 66 | 2.63 | 21.49 | 0 | 599 |
| GS02_MID_30D | CAP_060 | — | — | 40 | 66 | 0.60 | 19.46 | 0 | 602 |
| GS02_MID_30D | CAP_060_LEVY | — | — | 40 | 66 | 0.60 | 19.46 | 0 | 602 |
| GS02_MID_30D | ADAPTIVE | — | — | 40 | 66 | 1.50 | 20.36 | 0 | 594 |
| GS02_MID_30D | ADAPTIVE_EMERGENCY | — | — | 40 | 66 | 1.50 | 20.36 | 0 | 594 |
| GS02_MID_30D | CORRIDOR_WIDE | — | — | 40 | 66 | 2.63 | 21.49 | 0 | 599 |
| GS02_MID_30D | CORRIDOR_AND_CAP | — | — | 40 | 66 | 0.60 | 19.46 | 0 | 602 |
| GS02_MID_30D | LAUNCH_EMPTY | 13 | 171 | 40 | 67 | 2.00 | 21.11 | 0 | 624 |
| GS03_MID_3M | PASS_THROUGH | — | — | 80 | 84 | 0.47 | 19.33 | 0 | 226 |
| GS03_MID_3M | CAP_060 | — | — | 80 | 84 | 0.47 | 19.33 | 0 | 226 |
| GS03_MID_3M | CAP_060_LEVY | — | — | 80 | 84 | 0.47 | 19.33 | 0 | 226 |
| GS03_MID_3M | ADAPTIVE | — | — | 80 | 84 | 0.47 | 19.33 | 0 | 226 |
| GS03_MID_3M | ADAPTIVE_EMERGENCY | — | — | 80 | 84 | 0.47 | 19.33 | 0 | 226 |
| GS03_MID_3M | CORRIDOR_WIDE | — | — | 80 | 84 | 0.47 | 19.33 | 0 | 226 |
| GS03_MID_3M | CORRIDOR_AND_CAP | — | — | 80 | 84 | 0.47 | 19.33 | 0 | 226 |
| GS03_MID_3M | LAUNCH_EMPTY | — | — | 80 | 84 | 0.47 | 19.58 | 0 | 226 |
| GS04_MID_90D | PASS_THROUGH | — | — | 15 | 657 | 0.23 | 19.09 | 0 | 571 |
| GS04_MID_90D | CAP_060 | — | — | 15 | 657 | 0.23 | 19.09 | 0 | 571 |
| GS04_MID_90D | CAP_060_LEVY | — | — | 15 | 657 | 0.23 | 19.09 | 0 | 571 |
| GS04_MID_90D | ADAPTIVE | — | — | 15 | 657 | 0.23 | 19.09 | 0 | 571 |
| GS04_MID_90D | ADAPTIVE_EMERGENCY | — | — | 15 | 657 | 0.23 | 19.09 | 0 | 571 |
| GS04_MID_90D | CORRIDOR_WIDE | — | — | 15 | 657 | 0.23 | 19.09 | 0 | 571 |
| GS04_MID_90D | CORRIDOR_AND_CAP | — | — | 15 | 657 | 0.23 | 19.09 | 0 | 571 |
| GS04_MID_90D | LAUNCH_EMPTY | — | — | 15 | 657 | 0.25 | 19.34 | 0 | 571 |
| GS05_MID_3M | PASS_THROUGH | — | — | — | — | 4.05 | 22.91 | 0 | 5 |
| GS05_MID_3M | CAP_060 | 74 | 139 | — | — | 0.60 | 20.66 | 0 | 17 |
| GS05_MID_3M | CAP_060_LEVY | 74 | 139 | — | — | 0.60 | 20.66 | 0 | 17 |
| GS05_MID_3M | ADAPTIVE | — | — | — | — | 1.50 | 23.16 | 0 | 5 |
| GS05_MID_3M | ADAPTIVE_EMERGENCY | — | — | — | — | 1.50 | 23.16 | 0 | 5 |
| GS05_MID_3M | CORRIDOR_WIDE | — | — | — | — | 3.79 | 22.65 | 0 | 5 |
| GS05_MID_3M | CORRIDOR_AND_CAP | 74 | 139 | — | — | 0.60 | 20.66 | 0 | 17 |
| GS05_MID_3M | LAUNCH_EMPTY | 11 | 136 | — | — | 2.00 | 23.16 | 0 | 89 |
| GS06_MID_12M | PASS_THROUGH | — | — | — | — | 0.63 | 20.49 | 81 | 0 |
| GS06_MID_12M | CAP_060 | — | — | — | — | 0.60 | 20.49 | 81 | 0 |
| GS06_MID_12M | CAP_060_LEVY | — | — | — | — | 0.60 | 20.59 | 81 | 0 |
| GS06_MID_12M | ADAPTIVE | — | — | — | — | 0.60 | 20.59 | 81 | 0 |
| GS06_MID_12M | ADAPTIVE_EMERGENCY | — | — | — | — | 0.60 | 20.59 | 81 | 0 |
| GS06_MID_12M | CORRIDOR_WIDE | — | — | — | — | 0.63 | 20.49 | 81 | 0 |
| GS06_MID_12M | CORRIDOR_AND_CAP | — | — | — | — | 0.60 | 20.49 | 81 | 0 |
| GS06_MID_12M | LAUNCH_EMPTY | — | — | — | — | 0.63 | 20.74 | 81 | 0 |
| GS07_MID_60D | PASS_THROUGH | — | — | — | — | 0.00 | 18.86 | 0 | 0 |
| GS07_MID_60D | CAP_060 | — | — | — | — | 0.00 | 18.86 | 0 | 0 |
| GS07_MID_60D | CAP_060_LEVY | — | — | — | — | 0.00 | 18.86 | 0 | 0 |
| GS07_MID_60D | ADAPTIVE | — | — | — | — | 0.00 | 18.86 | 0 | 0 |
| GS07_MID_60D | ADAPTIVE_EMERGENCY | — | — | — | — | 0.00 | 18.86 | 0 | 0 |
| GS07_MID_60D | CORRIDOR_WIDE | — | — | — | — | 0.00 | 18.86 | 0 | 0 |
| GS07_MID_60D | CORRIDOR_AND_CAP | — | — | — | — | 0.00 | 18.86 | 0 | 0 |
| GS07_MID_60D | LAUNCH_EMPTY | — | — | — | — | 0.25 | 19.11 | 0 | 0 |
| GS08_MID_30D | PASS_THROUGH | — | — | 35 | 40 | 0.00 | 18.86 | 0 | 366 |
| GS08_MID_30D | CAP_060 | — | — | 35 | 40 | 0.00 | 18.86 | 0 | 366 |
| GS08_MID_30D | CAP_060_LEVY | — | — | 35 | 40 | 0.00 | 18.86 | 0 | 366 |
| GS08_MID_30D | ADAPTIVE | — | — | 35 | 40 | 0.00 | 18.86 | 0 | 366 |
| GS08_MID_30D | ADAPTIVE_EMERGENCY | — | — | 35 | 40 | 0.00 | 18.86 | 0 | 366 |
| GS08_MID_30D | CORRIDOR_WIDE | — | — | 35 | 40 | 0.00 | 18.86 | 0 | 366 |
| GS08_MID_30D | CORRIDOR_AND_CAP | — | — | 35 | 40 | 0.00 | 18.86 | 0 | 366 |
| GS08_MID_30D | LAUNCH_EMPTY | — | — | 35 | 40 | 0.25 | 19.11 | 0 | 366 |
| GS09_MID_3M | PASS_THROUGH | — | — | — | — | 2.06 | 18.86 | 0 | 0 |
| GS09_MID_3M | CAP_060 | — | — | — | — | 0.60 | 18.86 | 0 | 0 |
| GS09_MID_3M | CAP_060_LEVY | — | — | — | — | 0.60 | 18.86 | 0 | 0 |
| GS09_MID_3M | ADAPTIVE | — | — | — | — | 0.60 | 18.86 | 0 | 0 |
| GS09_MID_3M | ADAPTIVE_EMERGENCY | — | — | — | — | 0.60 | 18.86 | 0 | 0 |
| GS09_MID_3M | CORRIDOR_WIDE | — | — | — | — | 2.06 | 18.86 | 0 | 0 |
| GS09_MID_3M | CORRIDOR_AND_CAP | — | — | — | — | 0.60 | 18.86 | 0 | 0 |
| GS09_MID_3M | LAUNCH_EMPTY | — | — | — | — | 1.20 | 19.11 | 0 | 0 |
| GS10_MID_30D | PASS_THROUGH | — | — | 35 | 49 | 3.59 | 22.45 | 30 | 617 |
| GS10_MID_30D | CAP_060 | 98 | still owing | 35 | 49 | 0.60 | 22.45 | 30 | 624 |
| GS10_MID_30D | CAP_060_LEVY | 98 | 658 | 35 | 49 | 0.60 | 22.70 | 30 | 619 |
| GS10_MID_30D | ADAPTIVE | — | — | 35 | 49 | 1.50 | 22.70 | 30 | 619 |
| GS10_MID_30D | ADAPTIVE_EMERGENCY | — | — | 35 | 49 | 1.50 | 22.70 | 30 | 619 |
| GS10_MID_30D | CORRIDOR_WIDE | — | — | 35 | 49 | 3.59 | 22.45 | 30 | 617 |
| GS10_MID_30D | CORRIDOR_AND_CAP | 98 | still owing | 35 | 49 | 0.60 | 22.45 | 30 | 624 |
| GS10_MID_30D | LAUNCH_EMPTY | 11 | 531 | 35 | 49 | 2.00 | 22.70 | 30 | 623 |
| GS11_MID_6M | PASS_THROUGH | 31 | 263 | 80 | 663 | 10.21 | 29.35 | 259 | 386 |
| GS11_MID_6M | CAP_060 | 31 | still owing | 75 | still short | 0.60 | 23.29 | 65 | 592 |
| GS11_MID_6M | CAP_060_LEVY | 31 | still owing | 75 | still short | 0.60 | 23.54 | 65 | 592 |
| GS11_MID_6M | ADAPTIVE | 31 | still owing | 75 | still short | 1.50 | 27.86 | 145 | 512 |
| GS11_MID_6M | ADAPTIVE_EMERGENCY | 31 | still owing | 80 | still short | 2.43 | 29.60 | 185 | 472 |
| GS11_MID_6M | CORRIDOR_WIDE | 31 | still owing | 80 | 659 | 9.93 | 29.07 | 214 | 431 |
| GS11_MID_6M | CORRIDOR_AND_CAP | 31 | still owing | 75 | still short | 0.60 | 23.29 | 65 | 592 |
| GS11_MID_6M | LAUNCH_EMPTY | 8 | still owing | 50 | still short | 2.00 | 29.60 | 142 | 524 |
| GS12_BACK_HALF_GAP_3M | PASS_THROUGH | — | — | 275 | still short | 4.63 | 25.50 | 457 | 10 |
| GS12_BACK_HALF_GAP_3M | CAP_060 | 75 | still owing | 245 | still short | 0.60 | 22.67 | 284 | 267 |
| GS12_BACK_HALF_GAP_3M | CAP_060_LEVY | 75 | still owing | 255 | still short | 0.60 | 22.92 | 361 | 181 |
| GS12_BACK_HALF_GAP_3M | ADAPTIVE | 217 | 327 | 275 | still short | 1.50 | 25.62 | 457 | 10 |
| GS12_BACK_HALF_GAP_3M | ADAPTIVE_EMERGENCY | 217 | 305 | 275 | still short | 2.32 | 25.75 | 457 | 10 |
| GS12_BACK_HALF_GAP_3M | CORRIDOR_WIDE | 228 | still owing | 275 | still short | 3.79 | 22.65 | 457 | 10 |
| GS12_BACK_HALF_GAP_3M | CORRIDOR_AND_CAP | 75 | still owing | 245 | still short | 0.60 | 22.65 | 284 | 267 |
| GS12_BACK_HALF_GAP_3M | LAUNCH_EMPTY | 11 | still owing | 260 | 671 | 2.00 | 25.75 | 458 | 155 |

## 3. Same shock, different continuation (GEO-06)

Diesel +30% on 1 March 2027. Rules see costs as they come, never how long the shock will last.

| Continuation | PASS_THROUGH | CAP_060 | CAP_060_LEVY | ADAPTIVE | ADAPTIVE_EMERGENCY | CORRIDOR_WIDE | CORRIDOR_AND_CAP | LAUNCH_EMPTY |
|---|---|---|---|---|---|---|---|---|
| Back to normal after three months | 0 / 0.0% | 421 / 0.0% | 421 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 421 / 0.0% | 949 / 0.0% |
| Fades over six months after the third | 0 / 0.0% | 855 / 0.0% | 855 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 855 / 0.0% | 949 / 0.0% |
| Never comes back | 0 / 9.6% | 1,406 / 10.4% | 1,406 / 10.4% | 0 / 9.6% | 0 / 9.6% | 70 / 9.6% | 1,943 / 10.4% | 949 / 9.7% |
| Doubles after three months and stays | 0 / 19.3% | 4,462 / 49.5% | 4,461 / 49.5% | 1,179 / 19.6% | 881 / 19.4% | 4,746 / 48.8% | 4,739 / 58.0% | 1,930 / 20.5% |

## 4. Reverse stress: the smallest tested shock that breaks each rule (GEO-11)

Flat costs before the shock. “—”: nothing tested breaks it. An asterisk: some larger tested shock passes, so the limit is not a clean line.

**How large a diesel rise, for how long: fund misses a payment**

| Rule | 1 mo | 2 mo | 3 mo | 6 mo | 9 mo | 12 mo | 21 mo |
|---|---|---|---|---|---|---|---|
| PASS_THROUGH | 60% | 60% | 60% | 60% | 60% | 60% | 60% |
| CAP_060 | 60% | 35% | 25% | 25% | 25% | 25% | 25% |
| CAP_060_LEVY | 60% | 35% | 25% | 25% | 25% | 25% | 25% |
| ADAPTIVE | 60% | 40% | 35% | 35% | 35% | 35% | 35% |
| ADAPTIVE_EMERGENCY | 60% | 40% | 35% | 35% | 35% | 35% | 35% |
| CORRIDOR_WIDE | 60% | 45% | 40% | 35% | 35% | 35% | 30% |
| CORRIDOR_AND_CAP | 60% | 35% | 25% | 25% | 25% | 25% | 25% |
| LAUNCH_EMPTY | 10% | 10% | 10% | 10% | 10% | 10% | 10% |

**How large a diesel rise, for how long: fuel demand not met**

| Rule | 1 mo | 2 mo | 3 mo | 6 mo | 9 mo | 12 mo | 21 mo |
|---|---|---|---|---|---|---|---|
| PASS_THROUGH | — | — | 80% | 40% | 30% | 20% | 15% |
| CAP_060 | — | 60% | 45% | 35% | 30% | 20% | 15% |
| CAP_060_LEVY | — | 60% | 45% | 35% | 30% | 20% | 15% |
| ADAPTIVE | — | 65% | 55% | 40% | 30% | 20% | 15% |
| ADAPTIVE_EMERGENCY | — | 65% | 55% | 40% | 30% | 20% | 15% |
| CORRIDOR_WIDE | — | 75% | 60% | 40% | 30% | 20% | 15% |
| CORRIDOR_AND_CAP | — | 60% | 45% | 35% | 30% | 20% | 15% |
| LAUNCH_EMPTY | 60% | 45% | 40% | 40% | 30% | 20% | 15% |

**The same, while USD 150M a month leaves the reserves: fund misses a payment**

| Rule | 1 mo | 2 mo | 3 mo | 6 mo | 9 mo | 12 mo | 21 mo |
|---|---|---|---|---|---|---|---|
| PASS_THROUGH | 60% | 60% | 60% | 60% | 60% | 60% | 60% |
| CAP_060 | 60% | 35% | 25% | 25% | 25% | 25% | 25% |
| CAP_060_LEVY | 60% | 35% | 25% | 25% | 25% | 25% | 25% |
| ADAPTIVE | 60% | 40% | 35% | 35% | 35% | 35% | 35% |
| ADAPTIVE_EMERGENCY | 60% | 40% | 35% | 35% | 35% | 35% | 35% |
| CORRIDOR_WIDE | 60% | 45% | 40% | 40% | 35% | 35% | 35% |
| CORRIDOR_AND_CAP | 60% | 35% | 25% | 25% | 25% | 25% | 25% |
| LAUNCH_EMPTY | 10% | 10% | 10% | 10% | 10% | 10% | 10% |

**The same, while USD 150M a month leaves the reserves: fuel demand not met**

| Rule | 1 mo | 2 mo | 3 mo | 6 mo | 9 mo | 12 mo | 21 mo |
|---|---|---|---|---|---|---|---|
| PASS_THROUGH | — | 55% | 15% | 0% | 0% | 0% | 0% |
| CAP_060 | — | 50% | 15% | 0% | 0% | 0% | 0% |
| CAP_060_LEVY | — | 50% | 15% | 0% | 0% | 0% | 0% |
| ADAPTIVE | — | 50% | 15% | 0% | 0% | 0% | 0% |
| ADAPTIVE_EMERGENCY | — | 50% | 15% | 0% | 0% | 0% | 0% |
| CORRIDOR_WIDE | — | 55% | 15% | 0% | 0% | 0% | 0% |
| CORRIDOR_AND_CAP | — | 50% | 15% | 0% | 0% | 0% | 0% |
| LAUNCH_EMPTY | 60% | 40% | 15% | 0% | 0% | 0% | 0% |

**How large a drain of dollars, with diesel unchanged: fund misses a payment**

| Rule | 1 mo | 2 mo | 3 mo | 6 mo | 9 mo | 12 mo | 21 mo |
|---|---|---|---|---|---|---|---|
| PASS_THROUGH | — | — | — | — | — | — | — |
| CAP_060 | — | — | — | — | — | — | — |
| CAP_060_LEVY | — | — | — | — | — | — | — |
| ADAPTIVE | — | — | — | — | — | — | — |
| ADAPTIVE_EMERGENCY | — | — | — | — | — | — | — |
| CORRIDOR_WIDE | — | — | — | — | — | — | — |
| CORRIDOR_AND_CAP | — | — | — | — | — | — | — |
| LAUNCH_EMPTY | — | — | — | — | — | — | — |

**How large a drain of dollars, with diesel unchanged: fuel demand not met**

| Rule | 1 mo | 2 mo | 3 mo | 6 mo | 9 mo | 12 mo | 21 mo |
|---|---|---|---|---|---|---|---|
| PASS_THROUGH | — | 275M | 175M | 100M | 75M | 50M | 50M |
| CAP_060 | — | 275M | 175M | 100M | 75M | 50M | 50M |
| CAP_060_LEVY | — | 275M | 175M | 100M | 75M | 50M | 50M |
| ADAPTIVE | — | 275M | 175M | 100M | 75M | 50M | 50M |
| ADAPTIVE_EMERGENCY | — | 275M | 175M | 100M | 75M | 50M | 50M |
| CORRIDOR_WIDE | — | 275M | 175M | 100M | 75M | 50M | 50M |
| CORRIDOR_AND_CAP | — | 275M | 175M | 100M | 75M | 50M | 50M |
| LAUNCH_EMPTY | — | 275M | 175M | 100M | 75M | 50M | 50M |

## 5. What past crises looked like (GEO-01)

Observed Gulf Coast diesel and Brent. Not the effect of any one event.

| Window | Diesel | Crude, same month | Largest rise of the diesel margin, USD/L | Months to extreme | Months back to the start | Missing |
|---|---|---|---|---|---|---|
| Commodity peak and financial crisis (2007-07 to 2010-06) | +80% | +72% | 0.13 | 11 | 5 | freight, supplier premium, import volumes, route used, unserved demand |
| Shale and OPEC price war (2014-06 to 2017-06) | -67% | -73% | 0.05 | 19 | not within the window | freight, supplier premium, import volumes, route used, unserved demand |
| Pandemic (2019-12 to 2021-06) | -58% | -73% | 0.02 | 4 | 13 | freight, supplier premium, import volumes, route used, unserved demand |
| War in Ukraine (2021-12 to 2023-12) | +95% | +65% | 0.35 | 6 | not within the window | freight, supplier premium, import volumes, route used, unserved demand |
| 2026 (2025-12 to 2026-08) | +103% | +46% | 0.38 | 8 | not within the window | freight, supplier premium, import volumes, route used, unserved demand |

## 6. Do outside indicators improve the diesel forecast? (GEO-10)

| Indicator | CRPS change at 1, 3, 6 months | t at 3 months | 80% coverage | Verdict |
|---|---|---|---|---|
| NO_CHANGE | +0.0%, +0.0%, +0.0% | — | 76%, 81%, 76% | baseline |
| BRENT_CHANGE_1M | -0.6%, +3.1%, -0.7% | 1.36 | 79%, 78%, 77% | NOT_KEPT |
| BRENT_CHANGE_3M | +2.7%, +4.5%, +1.2% | 2.61 | 74%, 78%, 77% | NOT_KEPT |
| DIESEL_CRUDE_RATIO | +3.4%, +3.5%, +1.5% | 1.49 | 76%, 78%, 78% | NOT_KEPT |

| Source | Status | Vintage | Reason |
|---|---|---|---|
| Brent crude: 1- and 3-month change, and diesel over crude | HELD | Latest vintage, retrieved 2026-12-22; released with the diesel average | — |
| Geopolitical Risk index (Caldara and Iacoviello) | MISSING | Dated vintages are published under CC BY | www.matteoiacoviello.com is not reachable from the build environment |
| PortWatch, JODI, ACLED, OPEC and IEA indicators [R28-R33] | MISSING | Not checked | Not acquired; access, licence and vintages unreviewed |

## 7. For later slices

`channel_tapes.csv` holds the middle case of each family, segment by segment, with the price a hedge would settle on. For GS05, a call bought at the starting price on half of a month's litres, in whole contracts, paid 30 days later (arithmetic only, no premium or quote):

| Case | Extra fuel cost, USD M | Payout, USD M | Lost to the basis, USD M | Not covered at the end, USD M |
|---|---|---|---|---|
| GS05_LOW_1M | 25.2 | 10.5 | 2.1 | 14.7 |
| GS05_LOW_3M | 25.2 | 10.5 | 2.1 | 14.7 |
| GS05_LOW_6M | 25.2 | 10.5 | 2.1 | 14.7 |
| GS05_MID_1M | 63.0 | 26.2 | 5.2 | 36.8 |
| GS05_MID_3M | 63.0 | 26.2 | 5.2 | 36.8 |
| GS05_MID_6M | 63.0 | 26.2 | 5.2 | 36.8 |
| GS05_HIGH_1M | 126.0 | 52.5 | 10.5 | 73.5 |
| GS05_HIGH_3M | 126.0 | 52.5 | 10.5 | 73.5 |
| GS05_HIGH_6M | 126.0 | 52.5 | 10.5 | 73.5 |

Unseen cases (GEO-12): **NOT_COMMITTED**. A reviewer writes them; `bdpl geo commit FILE` gives the digest that goes in the plan.
