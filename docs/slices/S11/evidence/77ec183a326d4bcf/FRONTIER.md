# S11 run `77ec183a326d4bcf`: PASS

One fund, one starting contribution, no later loan. Shares hold inside the assumed models, and for a crisis only if it happens. **They are not probabilities for Bolivia, and this is not a policy recommendation.**

Horizon 36 months after December 2026. Need 6.5M litres a day, 0.5M made at home, price response 0.1, supplier credit USD 500M (43% used), 10 days of stock. Money in BOB billions; BOB 1 billion is about USD 85M at the starting rate.

A rule **pays** when the upper 95% bound of the share of paths with a missed payment is under 1%. It **supplies** when it leaves at most 0.5 points more litres unserved than the best rule in the same case. A sharp jump is a rise above Bs 1 within a month.

## Smallest starting contribution that keeps the fund paying

| Rule | Ordinary | Ordinary, 5% accepted | Ordinary, 10% accepted | Every price model | Every crisis | Everything, with other settings |
|---|---|---|---|---|---|---|
| Full monthly pass-through, no charge | 8 | 6 | 4 | none tested | 12 | none tested |
| Pass-through with a charge or refund up to 0.25 | 8 | 6 | 4 | none tested | 12 | none tested |
| Price follows the four-month average cost, with the charge | none tested | 12 | 12 | none tested | none tested | none tested |
| Cap 0.60 a month, with the charge | none tested | none tested | none tested | none tested | none tested | none tested |
| Cap 1.00 a month, with the charge | none tested | none tested | 16 | none tested | none tested | none tested |
| Cap 2.00 a month, with the charge | none tested | 16 | 8 | none tested | none tested | none tested |
| Cap from 0.60 to 1.50 by the health of the fund | none tested | none tested | 16 | none tested | none tested | none tested |
| Phased launch: cap 2.00, then 1.20, then 0.60 | none tested | none tested | none tested | none tested | none tested | none tested |
| Chávez corridor 0.581-1.274 USD/L | none tested | none tested | none tested | none tested | none tested | none tested |
| Corridor 0.65-1.10 USD/L | none tested | none tested | none tested | none tested | none tested | none tested |
| Corridor 0.70-0.95 USD/L | none tested | none tested | none tested | none tested | none tested | none tested |
| Wide corridor on half of the litres | none tested | none tested | 16 | none tested | none tested | none tested |
| Wide corridor and cap 0.60 | none tested | none tested | none tested | none tested | none tested | none tested |
| Pass-through with the safety valve | 0.25 | 0.25 | 0.25 | 0.5 | 1 | 1 |
| Four-month average with the safety valve | 0.25 | 0.25 | 0.25 | 0.5 | 1 | 1 |
| Cap 0.60 with the safety valve | 0.25 | 0.25 | 0.25 | 0.5 | 0.5 | 0.5 |
| Cap 1.00 with the safety valve | 0.25 | 0.25 | 0.25 | 0.5 | 0.5 | 0.5 |
| Cap 1.50 with the safety valve | 0.25 | 0.25 | 0.25 | 0.5 | 0.5 | 0.5 |
| Cap 2.00 with the safety valve | 0.25 | 0.25 | 0.25 | 0.5 | 1 | 1 |
| Wide corridor with the charge and the safety valve | 0.25 | 0.25 | 0.25 | 0.5 | 1 | 1 |
| Cap 1.00, valve opens only on the monthly date | none tested | 12 | 4 | none tested | none tested | none tested |
| Cap 1.00, valve opens by 2.00 at most | none tested | none tested | 12 | none tested | none tested | none tested |
| Cap 1.00, valve opens by 4.00 at most | none tested | 6 | 0.25 | none tested | none tested | none tested |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 0.25 | 0.25 | 0.25 | none tested | 6 | none tested |
| Cap 1.00 with the valve and a charge up to 0.50 | 0.25 | 0.25 | 0.25 | 0.5 | 0.5 | 0.5 |

## Every rule on ordinary paths

### Contribution 1.5

| Rule | Fund misses a payment | Litres not served | Sharp jumps a year | Largest rise, median | Average price | End of fund, median | Passes |
|---|---|---|---|---|---|---|---|
| Full monthly pass-through, no charge | 45.7% | 5.28% | 2.86 | 3.34 | 21.31 | 0.89 | no: pay |
| Pass-through with a charge or refund up to 0.25 | 38.0% | 5.25% | 2.98 | 3.45 | 21.34 | 1.10 | no: pay |
| Price follows the four-month average cost, with the charge | 66.0% | 5.69% | 1.74 | 1.72 | 20.96 | 0.47 | no: pay, supply |
| Cap 0.60 a month, with the charge | 67.0% | 12.44% | 0.00 | 0.60 | 19.47 | -0.70 | no: pay, supply |
| Cap 1.00 a month, with the charge | 59.8% | 8.73% | 0.00 | 1.00 | 20.10 | 0.58 | no: pay, supply |
| Cap 2.00 a month, with the charge | 47.2% | 6.02% | 3.33 | 2.00 | 20.86 | 1.09 | no: pay, supply |
| Cap from 0.60 to 1.50 by the health of the fund | 55.3% | 6.92% | 2.27 | 1.50 | 20.78 | 1.10 | no: pay, supply |
| Phased launch: cap 2.00, then 1.20, then 0.60 | 61.0% | 6.33% | 2.56 | 2.00 | 20.90 | 0.62 | no: pay, supply |
| Chávez corridor 0.581-1.274 USD/L | 54.4% | 11.33% | 1.68 | 2.43 | 19.78 | -0.04 | no: pay, supply |
| Corridor 0.65-1.10 USD/L | 64.1% | 16.67% | 1.18 | 1.87 | 19.12 | -2.92 | no: pay, supply |
| Corridor 0.70-0.95 USD/L | 76.4% | 25.17% | 0.63 | 1.31 | 18.21 | -6.82 | no: pay, supply |
| Wide corridor on half of the litres | 52.6% | 7.58% | 2.39 | 2.79 | 20.40 | 0.31 | no: pay, supply |
| Wide corridor and cap 0.60 | 66.0% | 14.37% | 0.00 | 0.60 | 19.31 | -1.68 | no: pay, supply |
| Pass-through with the safety valve | 0.0% | 5.17% | 2.65 | 4.30 | 21.59 | 1.58 | yes |
| Four-month average with the safety valve | 0.0% | 5.17% | 1.85 | 4.25 | 21.77 | 2.18 | yes |
| Cap 0.60 with the safety valve | 0.0% | 5.13% | 1.42 | 3.96 | 22.29 | 3.48 | yes |
| Cap 1.00 with the safety valve | 0.0% | 5.14% | 1.56 | 4.04 | 21.98 | 2.44 | yes |
| Cap 1.50 with the safety valve | 0.0% | 5.16% | 2.49 | 4.10 | 21.81 | 1.94 | yes |
| Cap 2.00 with the safety valve | 0.0% | 5.16% | 2.56 | 4.17 | 21.72 | 1.75 | yes |
| Wide corridor with the charge and the safety valve | 0.0% | 5.18% | 2.63 | 4.27 | 21.82 | 1.56 | yes |
| Cap 1.00, valve opens only on the monthly date | 16.3% | 5.16% | 1.72 | 3.82 | 21.94 | 2.41 | no: pay |
| Cap 1.00, valve opens by 2.00 at most | 16.9% | 5.22% | 1.99 | 3.33 | 21.81 | 2.28 | no: pay |
| Cap 1.00, valve opens by 4.00 at most | 6.7% | 5.16% | 1.69 | 3.90 | 21.94 | 2.39 | no: pay |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 0.1% | 5.15% | 1.20 | 3.97 | 21.92 | 2.18 | yes |
| Cap 1.00 with the valve and a charge up to 0.50 | 0.0% | 5.15% | 1.66 | 4.16 | 21.94 | 2.08 | yes |

### Contribution 3

| Rule | Fund misses a payment | Litres not served | Sharp jumps a year | Largest rise, median | Average price | End of fund, median | Passes |
|---|---|---|---|---|---|---|---|
| Full monthly pass-through, no charge | 18.3% | 5.25% | 2.86 | 3.34 | 21.32 | 2.39 | no: pay |
| Pass-through with a charge or refund up to 0.25 | 12.2% | 5.22% | 2.94 | 3.46 | 21.36 | 2.61 | no: pay |
| Price follows the four-month average cost, with the charge | 45.2% | 5.48% | 1.74 | 1.72 | 21.03 | 1.99 | no: pay |
| Cap 0.60 a month, with the charge | 54.7% | 10.89% | 0.00 | 0.60 | 19.57 | 0.91 | no: pay, supply |
| Cap 1.00 a month, with the charge | 45.2% | 7.80% | 0.00 | 1.00 | 20.21 | 2.12 | no: pay, supply |
| Cap 2.00 a month, with the charge | 29.1% | 5.78% | 3.29 | 2.00 | 20.90 | 2.59 | no: pay, supply |
| Cap from 0.60 to 1.50 by the health of the fund | 41.7% | 6.59% | 1.91 | 1.50 | 20.76 | 2.32 | no: pay, supply |
| Phased launch: cap 2.00, then 1.20, then 0.60 | 50.2% | 6.35% | 2.10 | 2.00 | 20.75 | 1.54 | no: pay, supply |
| Chávez corridor 0.581-1.274 USD/L | 45.5% | 10.25% | 1.68 | 2.43 | 19.82 | 1.46 | no: pay, supply |
| Corridor 0.65-1.10 USD/L | 56.5% | 14.81% | 1.18 | 1.87 | 19.16 | -1.39 | no: pay, supply |
| Corridor 0.70-0.95 USD/L | 69.0% | 22.33% | 0.63 | 1.31 | 18.24 | -6.68 | no: pay, supply |
| Wide corridor on half of the litres | 41.0% | 6.88% | 2.39 | 2.79 | 20.46 | 1.81 | no: pay, supply |
| Wide corridor and cap 0.60 | 56.2% | 12.77% | 0.00 | 0.60 | 19.37 | -0.15 | no: pay, supply |
| Pass-through with the safety valve | 0.0% | 5.19% | 2.86 | 3.49 | 21.46 | 2.70 | yes |
| Four-month average with the safety valve | 0.0% | 5.19% | 1.50 | 3.51 | 21.58 | 2.92 | yes |
| Cap 0.60 with the safety valve | 0.0% | 5.16% | 0.97 | 3.71 | 22.08 | 4.03 | yes |
| Cap 1.00 with the safety valve | 0.0% | 5.17% | 0.89 | 3.04 | 21.80 | 3.27 | yes |
| Cap 1.50 with the safety valve | 0.0% | 5.18% | 2.81 | 1.60 | 21.65 | 2.99 | yes |
| Cap 2.00 with the safety valve | 0.0% | 5.18% | 2.84 | 2.00 | 21.57 | 2.88 | yes |
| Wide corridor with the charge and the safety valve | 0.0% | 5.21% | 2.65 | 3.68 | 21.66 | 2.51 | yes |
| Cap 1.00, valve opens only on the monthly date | 10.0% | 5.19% | 0.95 | 3.17 | 21.76 | 3.25 | no: pay |
| Cap 1.00, valve opens by 2.00 at most | 14.6% | 5.26% | 1.24 | 2.71 | 21.62 | 3.15 | no: pay |
| Cap 1.00, valve opens by 4.00 at most | 5.2% | 5.19% | 1.00 | 3.04 | 21.76 | 3.24 | no: pay |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 0.1% | 5.18% | 0.80 | 2.21 | 21.74 | 3.12 | yes |
| Cap 1.00 with the valve and a charge up to 0.50 | 0.0% | 5.17% | 0.85 | 3.09 | 21.78 | 3.07 | yes |

### Contribution 6

| Rule | Fund misses a payment | Litres not served | Sharp jumps a year | Largest rise, median | Average price | End of fund, median | Passes |
|---|---|---|---|---|---|---|---|
| Full monthly pass-through, no charge | 2.2% | 5.23% | 2.86 | 3.34 | 21.33 | 5.39 | no: pay |
| Pass-through with a charge or refund up to 0.25 | 1.5% | 5.21% | 2.90 | 3.44 | 21.36 | 5.59 | no: pay |
| Price follows the four-month average cost, with the charge | 18.9% | 5.35% | 1.75 | 1.72 | 21.08 | 4.97 | no: pay |
| Cap 0.60 a month, with the charge | 40.6% | 8.89% | 0.00 | 0.60 | 19.72 | 3.97 | no: pay, supply |
| Cap 1.00 a month, with the charge | 28.8% | 6.80% | 0.00 | 1.00 | 20.33 | 5.12 | no: pay, supply |
| Cap 2.00 a month, with the charge | 13.9% | 5.58% | 3.25 | 2.00 | 20.95 | 5.57 | no: pay |
| Cap from 0.60 to 1.50 by the health of the fund | 26.6% | 6.15% | 1.49 | 1.00 | 20.73 | 4.95 | no: pay, supply |
| Phased launch: cap 2.00, then 1.20, then 0.60 | 36.9% | 6.29% | 1.60 | 1.38 | 20.55 | 4.25 | no: pay, supply |
| Chávez corridor 0.581-1.274 USD/L | 36.1% | 8.71% | 1.68 | 2.43 | 19.87 | 4.46 | no: pay, supply |
| Corridor 0.65-1.10 USD/L | 47.9% | 12.06% | 1.18 | 1.87 | 19.21 | 1.66 | no: pay, supply |
| Corridor 0.70-0.95 USD/L | 60.5% | 18.04% | 0.63 | 1.31 | 18.28 | -4.84 | no: pay, supply |
| Wide corridor on half of the litres | 28.3% | 6.09% | 2.39 | 2.79 | 20.55 | 4.82 | no: pay, supply |
| Wide corridor and cap 0.60 | 44.9% | 10.55% | 0.00 | 0.60 | 19.46 | 2.94 | no: pay, supply |
| Pass-through with the safety valve | 0.0% | 5.21% | 2.89 | 3.44 | 21.38 | 5.59 | yes |
| Four-month average with the safety valve | 0.0% | 5.25% | 1.59 | 1.73 | 21.33 | 5.17 | yes |
| Cap 0.60 with the safety valve | 0.0% | 5.23% | 0.67 | 0.60 | 21.70 | 5.83 | yes |
| Cap 1.00 with the safety valve | 0.0% | 5.24% | 0.53 | 1.00 | 21.50 | 5.67 | yes |
| Cap 1.50 with the safety valve | 0.0% | 5.23% | 3.08 | 1.50 | 21.42 | 5.66 | yes |
| Cap 2.00 with the safety valve | 0.0% | 5.23% | 3.03 | 2.00 | 21.39 | 5.65 | yes |
| Wide corridor with the charge and the safety valve | 0.0% | 5.28% | 2.43 | 3.38 | 21.40 | 4.97 | yes |
| Cap 1.00, valve opens only on the monthly date | 6.0% | 5.24% | 0.56 | 1.00 | 21.47 | 5.67 | no: pay |
| Cap 1.00, valve opens by 2.00 at most | 12.2% | 5.33% | 0.80 | 1.00 | 21.31 | 5.56 | no: pay |
| Cap 1.00, valve opens by 4.00 at most | 4.5% | 5.25% | 0.63 | 1.00 | 21.46 | 5.65 | no: pay |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 0.1% | 5.24% | 0.49 | 1.00 | 21.46 | 5.62 | yes |
| Cap 1.00 with the valve and a charge up to 0.50 | 0.0% | 5.23% | 0.50 | 1.00 | 21.50 | 5.63 | yes |

## What a larger fund buys, for the rules that pay

Sharp jumps a year. In brackets: the amount is too small to keep this rule paying.

| Rule | 0.5 | 0.75 | 1 | 1.5 | 2 | 3 | 4 | 6 | 8 | 12 | 16 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Full monthly pass-through, no charge | (2.86) | (2.86) | (2.86) | (2.86) | (2.86) | (2.86) | (2.86) | (2.86) | 2.86 | 2.86 | 2.86 |
| Pass-through with a charge or refund up to 0.25 | (2.92) | (2.94) | (2.95) | (2.98) | (2.96) | (2.94) | (2.92) | (2.90) | 2.88 | 2.87 | 2.86 |
| Pass-through with the safety valve | 2.88 | 2.88 | 2.89 | 2.65 | 2.76 | 2.86 | 2.89 | 2.89 | 2.88 | 2.87 | 2.86 |
| Four-month average with the safety valve | 2.16 | 2.14 | 2.13 | 1.85 | 1.64 | 1.50 | 1.51 | 1.59 | 1.64 | 1.68 | 1.69 |
| Cap 0.60 with the safety valve | 1.66 | 1.65 | 1.65 | 1.42 | 1.19 | 0.97 | 0.84 | 0.67 | 0.55 | 0.39 | 0.29 |
| Cap 1.00 with the safety valve | 1.83 | 1.82 | 1.81 | 1.56 | 1.19 | 0.89 | 0.72 | 0.53 | 0.40 | 0.25 | 0.17 |
| Cap 1.50 with the safety valve | 2.70 | 2.71 | 2.71 | 2.49 | 2.62 | 2.81 | 2.93 | 3.08 | 3.18 | 3.29 | 3.34 |
| Cap 2.00 with the safety valve | 2.77 | 2.77 | 2.78 | 2.56 | 2.67 | 2.84 | 2.93 | 3.03 | 3.10 | 3.16 | 3.18 |
| Wide corridor with the charge and the safety valve | 2.86 | 2.86 | 2.87 | 2.63 | 2.70 | 2.65 | 2.57 | 2.43 | 2.32 | 2.17 | 2.06 |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 1.64 | 1.41 | 1.32 | 1.20 | 1.02 | 0.80 | 0.66 | 0.49 | 0.38 | 0.24 | 0.16 |
| Cap 1.00 with the valve and a charge up to 0.50 | 1.92 | 1.91 | 1.91 | 1.66 | 1.22 | 0.85 | 0.68 | 0.50 | 0.39 | 0.24 | 0.16 |

Share of paths where the valve never opens in the whole period:

| Rule | 0.5 | 0.75 | 1 | 1.5 | 2 | 3 | 4 | 6 | 8 | 12 | 16 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Pass-through with the safety valve | 0% | 0% | 0% | 8% | 34% | 67% | 83% | 95% | 98% | 100% | 100% |
| Four-month average with the safety valve | 0% | 0% | 0% | 9% | 19% | 36% | 50% | 69% | 83% | 95% | 98% |
| Cap 0.60 with the safety valve | 0% | 0% | 0% | 13% | 23% | 34% | 42% | 53% | 61% | 72% | 79% |
| Cap 1.00 with the safety valve | 0% | 0% | 0% | 12% | 26% | 42% | 51% | 64% | 72% | 83% | 89% |
| Cap 1.50 with the safety valve | 0% | 0% | 0% | 11% | 29% | 50% | 60% | 73% | 81% | 90% | 94% |
| Cap 2.00 with the safety valve | 0% | 0% | 0% | 10% | 31% | 55% | 67% | 79% | 86% | 93% | 96% |
| Wide corridor with the charge and the safety valve | 0% | 0% | 0% | 13% | 34% | 48% | 54% | 61% | 66% | 73% | 79% |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 0% | 12% | 20% | 25% | 34% | 47% | 55% | 66% | 74% | 83% | 89% |
| Cap 1.00 with the valve and a charge up to 0.50 | 0% | 0% | 0% | 8% | 23% | 41% | 52% | 65% | 73% | 83% | 89% |

## When the fund breaks

First missed payment, on ordinary paths. The shortage columns compare with the same rule if somebody else had paid every claim on time.

### Ordinary years

| Rule | Fund | Breaks in | Month, median (10-90%) | Price below cost that day, Bs | Fuel / dollar since the start | Days from half empty to break | Peak unpaid | Months owing | Broken paths with extra shortage | Days to that shortage | Extra days without fuel, average |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Full monthly pass-through, no charge | 1.5 | 45.7% | 18 (8-32) | 2.3 | +52% / +6% | 144 | 1.2 | 12 | 1% | 110 | 1.1 |
| Full monthly pass-through, no charge | 3 | 18.3% | 25 (14-35) | 3.7 | +99% / +16% | 226 | 1.0 | 7 | 1% | 26 | 0.9 |
| Full monthly pass-through, no charge | 6 | 2.2% | 30 (19-35) | 6.6 | +129% / +77% | 300 | 1.3 | 5 | 2% | 4 | 0.1 |
| Pass-through with a charge or refund up to 0.25 | 1.5 | 38.0% | 19 (8-32) | 2.3 | +58% / +8% | 128 | 0.9 | 9 | 1% | 109 | 1.1 |
| Pass-through with a charge or refund up to 0.25 | 3 | 12.2% | 25 (14-35) | 4.0 | +110% / +22% | 209 | 0.9 | 7 | 2% | 10 | 1.0 |
| Pass-through with a charge or refund up to 0.25 | 6 | 1.5% | 30 (18-36) | 7.7 | +138% / +83% | 297 | 1.1 | 5 | 2% | 2 | 0.1 |
| Price follows the four-month average cost, with the charge | 1.5 | 66.0% | 13 (5-29) | 3.4 | +30% / +4% | 58 | 2.7 | 16 | 9% | 201 | 6.4 |
| Price follows the four-month average cost, with the charge | 3 | 45.2% | 18 (8-32) | 4.4 | +51% / +6% | 104 | 2.4 | 13 | 6% | 119 | 4.4 |
| Price follows the four-month average cost, with the charge | 6 | 18.9% | 24 (13-35) | 6.7 | +95% / +15% | 197 | 2.0 | 9 | 5% | 35 | 3.0 |
| Cap 0.60 a month, with the charge | 1.5 | 67.0% | 12 (5-29) | 4.3 | +28% / +3% | 48 | 6.6 | 20 | 51% | 179 | 111.8 |
| Cap 0.60 a month, with the charge | 3 | 54.7% | 16 (7-31) | 5.6 | +39% / +5% | 70 | 7.2 | 18 | 53% | 140 | 105.7 |
| Cap 0.60 a month, with the charge | 6 | 40.6% | 20 (9-33) | 7.7 | +54% / +7% | 99 | 7.7 | 16 | 53% | 74 | 88.8 |
| Cap 1.00 a month, with the charge | 1.5 | 59.8% | 14 (5-30) | 4.1 | +35% / +4% | 51 | 4.3 | 17 | 35% | 163 | 60.3 |
| Cap 1.00 a month, with the charge | 3 | 45.2% | 18 (7-32) | 5.9 | +49% / +6% | 70 | 4.8 | 16 | 37% | 122 | 57.3 |
| Cap 1.00 a month, with the charge | 6 | 28.8% | 21 (10-34) | 8.0 | +65% / +9% | 102 | 5.5 | 14 | 38% | 51 | 51.7 |
| Cap 2.00 a month, with the charge | 1.5 | 47.2% | 17 (6-32) | 4.0 | +48% / +6% | 65 | 2.3 | 13 | 15% | 138 | 16.9 |
| Cap 2.00 a month, with the charge | 3 | 29.1% | 20 (8-34) | 6.0 | +65% / +9% | 70 | 2.8 | 13 | 17% | 79 | 18.5 |
| Cap 2.00 a month, with the charge | 6 | 13.9% | 24 (12-34) | 8.9 | +93% / +17% | 122 | 3.5 | 10 | 21% | 10 | 22.6 |
| Cap from 0.60 to 1.50 by the health of the fund | 1.5 | 55.3% | 14 (5-30) | 3.7 | +38% / +4% | 56 | 3.0 | 16 | 22% | 163 | 31.2 |
| Cap from 0.60 to 1.50 by the health of the fund | 3 | 41.7% | 18 (7-32) | 5.5 | +52% / +7% | 79 | 3.4 | 15 | 25% | 116 | 32.3 |
| Cap from 0.60 to 1.50 by the health of the fund | 6 | 26.6% | 22 (10-34) | 7.4 | +71% / +10% | 118 | 3.8 | 12 | 26% | 44 | 31.5 |
| Phased launch: cap 2.00, then 1.20, then 0.60 | 1.5 | 61.0% | 15 (6-30) | 3.8 | +34% / +5% | 54 | 2.2 | 15 | 15% | 160 | 18.1 |
| Phased launch: cap 2.00, then 1.20, then 0.60 | 3 | 50.2% | 18 (9-32) | 5.6 | +45% / +6% | 68 | 2.8 | 15 | 19% | 117 | 22.0 |
| Phased launch: cap 2.00, then 1.20, then 0.60 | 6 | 36.9% | 21 (11-33) | 7.5 | +58% / +9% | 100 | 3.4 | 13 | 22% | 59 | 26.2 |
| Chávez corridor 0.581-1.274 USD/L | 1.5 | 54.4% | 15 (6-30) | 3.5 | +38% / +4% | 74 | 7.8 | 21 | 59% | 172 | 113.2 |
| Chávez corridor 0.581-1.274 USD/L | 3 | 45.5% | 18 (8-32) | 5.3 | +48% / +5% | 82 | 8.1 | 19 | 63% | 102 | 109.4 |
| Chávez corridor 0.581-1.274 USD/L | 6 | 36.1% | 21 (11-33) | 7.8 | +61% / +6% | 110 | 8.5 | 16 | 64% | 17 | 91.1 |
| Corridor 0.65-1.10 USD/L | 1.5 | 64.1% | 12 (5-27) | 3.9 | +28% / +3% | 55 | 7.7 | 24 | 71% | 204 | 183.5 |
| Corridor 0.65-1.10 USD/L | 3 | 56.5% | 14 (7-29) | 5.1 | +35% / +4% | 78 | 8.0 | 22 | 74% | 161 | 171.9 |
| Corridor 0.65-1.10 USD/L | 6 | 47.9% | 18 (10-32) | 7.1 | +45% / +5% | 107 | 8.3 | 19 | 73% | 75 | 139.9 |
| Corridor 0.70-0.95 USD/L | 1.5 | 76.4% | 8 (4-22) | 3.6 | +15% / +2% | 58 | 7.4 | 28 | 77% | 211 | 271.6 |
| Corridor 0.70-0.95 USD/L | 3 | 69.0% | 11 (6-25) | 4.9 | +23% / +3% | 78 | 7.7 | 26 | 81% | 179 | 255.7 |
| Corridor 0.70-0.95 USD/L | 6 | 60.5% | 15 (8-29) | 6.5 | +31% / +4% | 113 | 8.0 | 22 | 82% | 143 | 214.0 |
| Wide corridor on half of the litres | 1.5 | 52.6% | 16 (7-31) | 2.9 | +41% / +5% | 94 | 5.1 | 19 | 40% | 162 | 44.5 |
| Wide corridor on half of the litres | 3 | 41.0% | 19 (10-33) | 4.2 | +55% / +6% | 117 | 5.6 | 17 | 42% | 69 | 38.2 |
| Wide corridor on half of the litres | 6 | 28.3% | 24 (14-34) | 6.3 | +75% / +8% | 176 | 5.7 | 13 | 39% | 0 | 24.9 |
| Wide corridor and cap 0.60 | 1.5 | 66.0% | 12 (5-28) | 4.2 | +28% / +3% | 50 | 7.7 | 22 | 62% | 196 | 142.3 |
| Wide corridor and cap 0.60 | 3 | 56.2% | 16 (7-30) | 5.5 | +38% / +5% | 72 | 8.1 | 20 | 65% | 142 | 135.8 |
| Wide corridor and cap 0.60 | 6 | 44.9% | 19 (9-32) | 7.4 | +49% / +6% | 105 | 8.5 | 17 | 67% | 60 | 115.7 |
| Cap 1.00, valve opens only on the monthly date | 1.5 | 16.3% | 18 (7-33) | 2.8 | +70% / +11% | 54 | 0.5 | 4 | 1% | 59 | 1.0 |
| Cap 1.00, valve opens only on the monthly date | 3 | 10.0% | 22 (11-34) | 4.4 | +94% / +23% | 199 | 0.7 | 4 | 1% | 40 | 1.1 |
| Cap 1.00, valve opens only on the monthly date | 6 | 6.0% | 25 (14-34) | 4.9 | +109% / +40% | 239 | 0.7 | 5 | 2% | 1 | 0.6 |
| Cap 1.00, valve opens by 2.00 at most | 1.5 | 16.9% | 19 (6-33) | 6.2 | +66% / +10% | 30 | 1.2 | 6 | 5% | 68 | 3.9 |
| Cap 1.00, valve opens by 2.00 at most | 3 | 14.6% | 21 (9-34) | 6.2 | +74% / +14% | 107 | 1.3 | 6 | 5% | 56 | 4.3 |
| Cap 1.00, valve opens by 2.00 at most | 6 | 12.2% | 23 (11-34) | 7.9 | +89% / +20% | 108 | 1.6 | 7 | 8% | 29 | 6.3 |
| Cap 1.00, valve opens by 4.00 at most | 1.5 | 6.7% | 22 (9-34) | 6.5 | +97% / +18% | 28 | 0.7 | 4 | 2% | 17 | 1.3 |
| Cap 1.00, valve opens by 4.00 at most | 3 | 5.2% | 24 (11-34) | 8.4 | +112% / +27% | 271 | 0.8 | 4 | 2% | 0 | 1.7 |
| Cap 1.00, valve opens by 4.00 at most | 6 | 4.5% | 24 (12-34) | 9.6 | +121% / +39% | 198 | 1.0 | 5 | 3% | 7 | 2.2 |

### War and dollar shortage together

| Rule | Fund | Breaks in | Month, median (10-90%) | Price below cost that day, Bs | Fuel / dollar since the start | Days from half empty to break | Peak unpaid | Months owing | Broken paths with extra shortage | Days to that shortage | Extra days without fuel, average |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Full monthly pass-through, no charge | 1.5 | 81.0% | 10 (4-17) | 4.2 | +41% / +22% | 22 | 1.8 | 21 | 2% | 111 | 3.2 |
| Full monthly pass-through, no charge | 3 | 46.6% | 16 (7-32) | 3.4 | +70% / +27% | 139 | 1.3 | 14 | 1% | 52 | 1.4 |
| Full monthly pass-through, no charge | 6 | 8.0% | 28 (16-35) | 5.5 | +117% / +58% | 386 | 1.1 | 6 | 2% | 32 | 0.6 |
| Pass-through with a charge or refund up to 0.25 | 1.5 | 79.7% | 10 (4-16) | 5.8 | +42% / +22% | 22 | 1.4 | 18 | 2% | 97 | 2.4 |
| Pass-through with a charge or refund up to 0.25 | 3 | 37.0% | 16 (7-31) | 3.9 | +78% / +27% | 118 | 1.2 | 12 | 1% | 28 | 1.2 |
| Pass-through with a charge or refund up to 0.25 | 6 | 5.4% | 28 (16-35) | 7.2 | +133% / +63% | 370 | 1.1 | 6 | 3% | 16 | 0.9 |
| Price follows the four-month average cost, with the charge | 1.5 | 93.1% | 9 (4-16) | 7.6 | +32% / +21% | 26 | 4.4 | 25 | 23% | 152 | 49.7 |
| Price follows the four-month average cost, with the charge | 3 | 81.1% | 10 (5-18) | 7.7 | +41% / +22% | 44 | 3.5 | 21 | 14% | 91 | 24.5 |
| Price follows the four-month average cost, with the charge | 6 | 45.7% | 16 (7-30) | 7.9 | +69% / +26% | 87 | 2.7 | 14 | 5% | 14 | 6.3 |
| Cap 0.60 a month, with the charge | 1.5 | 94.3% | 9 (4-16) | 9.2 | +31% / +20% | 24 | 8.4 | 27 | 77% | 119 | 278.0 |
| Cap 0.60 a month, with the charge | 3 | 90.2% | 10 (5-17) | 10.1 | +36% / +21% | 38 | 8.0 | 26 | 70% | 92 | 230.4 |
| Cap 0.60 a month, with the charge | 6 | 80.4% | 12 (6-20) | 11.0 | +43% / +23% | 63 | 7.6 | 23 | 58% | 46 | 149.2 |
| Cap 1.00 a month, with the charge | 1.5 | 94.9% | 10 (4-16) | 9.3 | +34% / +21% | 23 | 7.4 | 27 | 63% | 115 | 202.1 |
| Cap 1.00 a month, with the charge | 3 | 89.6% | 11 (5-17) | 9.8 | +38% / +22% | 38 | 6.6 | 26 | 53% | 88 | 153.9 |
| Cap 1.00 a month, with the charge | 6 | 74.0% | 12 (6-20) | 10.4 | +47% / +23% | 65 | 5.6 | 21 | 40% | 43 | 88.1 |
| Cap 2.00 a month, with the charge | 1.5 | 94.2% | 10 (4-16) | 9.0 | +36% / +21% | 22 | 5.0 | 27 | 36% | 105 | 95.1 |
| Cap 2.00 a month, with the charge | 3 | 83.6% | 11 (5-17) | 8.9 | +41% / +22% | 38 | 4.2 | 22 | 26% | 81 | 61.0 |
| Cap 2.00 a month, with the charge | 6 | 53.9% | 13 (6-26) | 9.7 | +61% / +25% | 71 | 3.3 | 19 | 18% | 34 | 31.1 |
| Cap from 0.60 to 1.50 by the health of the fund | 1.5 | 90.6% | 9 (4-16) | 9.2 | +35% / +21% | 23 | 6.3 | 27 | 49% | 112 | 148.4 |
| Cap from 0.60 to 1.50 by the health of the fund | 3 | 83.1% | 10 (5-17) | 9.6 | +40% / +22% | 39 | 5.7 | 25 | 43% | 86 | 119.9 |
| Cap from 0.60 to 1.50 by the health of the fund | 6 | 65.3% | 12 (6-21) | 10.3 | +52% / +24% | 67 | 4.6 | 21 | 31% | 43 | 64.9 |
| Phased launch: cap 2.00, then 1.20, then 0.60 | 1.5 | 94.9% | 10 (4-16) | 9.1 | +34% / +21% | 23 | 5.4 | 27 | 40% | 110 | 111.9 |
| Phased launch: cap 2.00, then 1.20, then 0.60 | 3 | 90.2% | 11 (5-17) | 9.7 | +38% / +22% | 38 | 5.0 | 25 | 35% | 85 | 93.3 |
| Phased launch: cap 2.00, then 1.20, then 0.60 | 6 | 77.4% | 13 (6-21) | 10.4 | +45% / +23% | 65 | 4.0 | 21 | 26% | 46 | 56.9 |
| Chávez corridor 0.581-1.274 USD/L | 1.5 | 80.4% | 10 (4-16) | 4.4 | +39% / +21% | 22 | 5.7 | 26 | 47% | 114 | 111.7 |
| Chávez corridor 0.581-1.274 USD/L | 3 | 61.8% | 12 (5-26) | 5.8 | +53% / +23% | 70 | 7.0 | 24 | 54% | 66 | 114.5 |
| Chávez corridor 0.581-1.274 USD/L | 6 | 45.7% | 16 (8-31) | 9.1 | +65% / +25% | 106 | 8.3 | 20 | 58% | 12 | 96.2 |
| Corridor 0.65-1.10 USD/L | 1.5 | 82.6% | 8 (4-16) | 5.0 | +35% / +21% | 25 | 8.1 | 27 | 63% | 123 | 183.4 |
| Corridor 0.65-1.10 USD/L | 3 | 73.1% | 10 (5-19) | 6.4 | +43% / +22% | 60 | 8.4 | 26 | 64% | 83 | 171.7 |
| Corridor 0.65-1.10 USD/L | 6 | 58.6% | 14 (7-27) | 9.3 | +55% / +23% | 88 | 9.0 | 22 | 69% | 37 | 146.2 |
| Corridor 0.70-0.95 USD/L | 1.5 | 88.6% | 6 (4-15) | 5.7 | +25% / +19% | 32 | 8.6 | 30 | 74% | 140 | 267.7 |
| Corridor 0.70-0.95 USD/L | 3 | 82.8% | 8 (4-16) | 6.7 | +33% / +20% | 56 | 8.7 | 28 | 75% | 107 | 251.4 |
| Corridor 0.70-0.95 USD/L | 6 | 72.4% | 11 (6-21) | 8.9 | +43% / +22% | 85 | 9.1 | 25 | 76% | 62 | 209.9 |
| Wide corridor on half of the litres | 1.5 | 80.6% | 10 (4-16) | 3.9 | +40% / +22% | 22 | 3.9 | 25 | 32% | 115 | 53.3 |
| Wide corridor on half of the litres | 3 | 57.4% | 13 (6-28) | 4.6 | +58% / +24% | 88 | 4.9 | 21 | 37% | 59 | 48.1 |
| Wide corridor on half of the litres | 6 | 37.7% | 19 (11-33) | 6.7 | +71% / +27% | 215 | 5.5 | 17 | 37% | 1 | 28.7 |
| Wide corridor and cap 0.60 | 1.5 | 93.5% | 9 (4-16) | 9.2 | +31% / +20% | 24 | 8.5 | 27 | 78% | 119 | 282.3 |
| Wide corridor and cap 0.60 | 3 | 89.7% | 10 (5-17) | 10.1 | +36% / +21% | 38 | 8.2 | 26 | 72% | 92 | 237.4 |
| Wide corridor and cap 0.60 | 6 | 80.4% | 12 (6-20) | 11.0 | +43% / +23% | 63 | 7.9 | 24 | 62% | 45 | 156.5 |
| Cap 1.00, valve opens only on the monthly date | 1.5 | 62.3% | 10 (4-16) | 10.0 | +47% / +22% | 20 | 0.7 | 5 | 1% | 81 | 0.9 |
| Cap 1.00, valve opens only on the monthly date | 3 | 27.9% | 14 (5-22) | 11.3 | +79% / +25% | 82 | 0.9 | 6 | 1% | 58 | 0.5 |
| Cap 1.00, valve opens only on the monthly date | 6 | 13.8% | 16 (8-31) | 8.6 | +99% / +31% | 146 | 0.8 | 6 | 1% | 51 | 0.9 |
| Cap 1.00, valve opens by 2.00 at most | 1.5 | 72.2% | 10 (4-16) | 7.6 | +44% / +22% | 23 | 1.7 | 8 | 6% | 82 | 12.2 |
| Cap 1.00, valve opens by 2.00 at most | 3 | 57.5% | 11 (5-18) | 7.7 | +53% / +23% | 45 | 1.7 | 8 | 7% | 70 | 15.9 |
| Cap 1.00, valve opens by 2.00 at most | 6 | 44.3% | 12 (6-20) | 9.4 | +66% / +24% | 66 | 1.8 | 8 | 7% | 40 | 13.4 |
| Cap 1.00, valve opens by 4.00 at most | 1.5 | 41.0% | 10 (4-16) | 7.2 | +61% / +23% | 24 | 0.7 | 6 | 1% | 63 | 1.4 |
| Cap 1.00, valve opens by 4.00 at most | 3 | 25.1% | 12 (5-20) | 9.6 | +82% / +25% | 60 | 1.1 | 8 | 2% | 57 | 2.6 |
| Cap 1.00, valve opens by 4.00 at most | 6 | 19.0% | 14 (6-25) | 10.6 | +92% / +26% | 66 | 1.2 | 7 | 2% | 24 | 2.2 |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 1.5 | 1.3% | 15 (9-16) | -1.0 | +128% / +42% | 134 | 0.1 | 1 | 0% |  | 0.0 |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 3 | 0.8% | 15 (9-20) | -1.0 | +137% / +61% | 143 | 0.2 | 1 | 0% |  | 0.0 |

## How large a shock breaks it

Everything else flat; the shock starts in month 3. The dollar does not come back down. Largest tested: 120%.

| Rule | Fund | Fuel, lasting | Diesel alone | Dollar alone | Both by the same share |
|---|---|---|---|---|---|
| Full monthly pass-through, no charge | 1.5 | 6 months | +70% | +60% | +30% |
| Full monthly pass-through, no charge | 1.5 | 33 months | +70% | +60% | +30% |
| Full monthly pass-through, no charge | 3 | 6 months | not reached | +110% | +50% |
| Full monthly pass-through, no charge | 3 | 33 months | not reached | +110% | +50% |
| Full monthly pass-through, no charge | 6 | 6 months | not reached | not reached | +90% |
| Full monthly pass-through, no charge | 6 | 33 months | not reached | not reached | +90% |
| Pass-through with a charge or refund up to 0.25 | 1.5 | 6 months | +70% | +60% | +30% |
| Pass-through with a charge or refund up to 0.25 | 1.5 | 33 months | +70% | +60% | +30% |
| Pass-through with a charge or refund up to 0.25 | 3 | 6 months | not reached | +110% | +50% |
| Pass-through with a charge or refund up to 0.25 | 3 | 33 months | not reached | +110% | +50% |
| Pass-through with a charge or refund up to 0.25 | 6 | 6 months | not reached | not reached | +90% |
| Pass-through with a charge or refund up to 0.25 | 6 | 33 months | not reached | not reached | +90% |
| Price follows the four-month average cost, with the charge | 1.5 | 6 months | +40% | +30% | +20% |
| Price follows the four-month average cost, with the charge | 1.5 | 33 months | +40% | +30% | +20% |
| Price follows the four-month average cost, with the charge | 3 | 6 months | +60% | +50% | +30% |
| Price follows the four-month average cost, with the charge | 3 | 33 months | +60% | +50% | +30% |
| Price follows the four-month average cost, with the charge | 6 | 6 months | +120% | +90% | +50% |
| Price follows the four-month average cost, with the charge | 6 | 33 months | +120% | +90% | +50% |
| Cap 0.60 a month, with the charge | 1.5 | 6 months | +30% | +20% | +10% |
| Cap 0.60 a month, with the charge | 1.5 | 33 months | +30% | +20% | +10% |
| Cap 0.60 a month, with the charge | 3 | 6 months | +40% | +30% | +20% |
| Cap 0.60 a month, with the charge | 3 | 33 months | +40% | +30% | +20% |
| Cap 0.60 a month, with the charge | 6 | 6 months | +60% | +40% | +30% |
| Cap 0.60 a month, with the charge | 6 | 33 months | +50% | +40% | +20% |
| Cap 1.00 a month, with the charge | 1.5 | 6 months | +30% | +30% | +20% |
| Cap 1.00 a month, with the charge | 1.5 | 33 months | +30% | +30% | +20% |
| Cap 1.00 a month, with the charge | 3 | 6 months | +50% | +40% | +20% |
| Cap 1.00 a month, with the charge | 3 | 33 months | +50% | +40% | +20% |
| Cap 1.00 a month, with the charge | 6 | 6 months | +70% | +50% | +30% |
| Cap 1.00 a month, with the charge | 6 | 33 months | +70% | +50% | +30% |
| Cap 2.00 a month, with the charge | 1.5 | 6 months | +40% | +30% | +20% |
| Cap 2.00 a month, with the charge | 1.5 | 33 months | +40% | +30% | +20% |
| Cap 2.00 a month, with the charge | 3 | 6 months | +60% | +50% | +30% |
| Cap 2.00 a month, with the charge | 3 | 33 months | +60% | +50% | +30% |
| Cap 2.00 a month, with the charge | 6 | 6 months | +90% | +70% | +40% |
| Cap 2.00 a month, with the charge | 6 | 33 months | +90% | +70% | +40% |
| Cap from 0.60 to 1.50 by the health of the fund | 1.5 | 6 months | +40% | +30% | +20% |
| Cap from 0.60 to 1.50 by the health of the fund | 1.5 | 33 months | +40% | +30% | +20% |
| Cap from 0.60 to 1.50 by the health of the fund | 3 | 6 months | +60% | +40% | +20% |
| Cap from 0.60 to 1.50 by the health of the fund | 3 | 33 months | +60% | +40% | +20% |
| Cap from 0.60 to 1.50 by the health of the fund | 6 | 6 months | +80% | +60% | +30% |
| Cap from 0.60 to 1.50 by the health of the fund | 6 | 33 months | +80% | +60% | +30% |
| Phased launch: cap 2.00, then 1.20, then 0.60 | 1.5 | 6 months | +40% | +30% | +20% |
| Phased launch: cap 2.00, then 1.20, then 0.60 | 1.5 | 33 months | +40% | +30% | +20% |
| Phased launch: cap 2.00, then 1.20, then 0.60 | 3 | 6 months | +50% | +40% | +20% |
| Phased launch: cap 2.00, then 1.20, then 0.60 | 3 | 33 months | +50% | +40% | +20% |
| Phased launch: cap 2.00, then 1.20, then 0.60 | 6 | 6 months | +70% | +50% | +30% |
| Phased launch: cap 2.00, then 1.20, then 0.60 | 6 | 33 months | +70% | +50% | +30% |
| Chávez corridor 0.581-1.274 USD/L | 1.5 | 6 months | +40% | +60% | +30% |
| Chávez corridor 0.581-1.274 USD/L | 1.5 | 33 months | +30% | +60% | +30% |
| Chávez corridor 0.581-1.274 USD/L | 3 | 6 months | +50% | +110% | +40% |
| Chávez corridor 0.581-1.274 USD/L | 3 | 33 months | +40% | +110% | +30% |
| Chávez corridor 0.581-1.274 USD/L | 6 | 6 months | +80% | not reached | +50% |
| Chávez corridor 0.581-1.274 USD/L | 6 | 33 months | +40% | not reached | +40% |
| Corridor 0.65-1.10 USD/L | 1.5 | 6 months | +30% | +60% | +20% |
| Corridor 0.65-1.10 USD/L | 1.5 | 33 months | +20% | +60% | +20% |
| Corridor 0.65-1.10 USD/L | 3 | 6 months | +40% | +110% | +30% |
| Corridor 0.65-1.10 USD/L | 3 | 33 months | +20% | +110% | +20% |
| Corridor 0.65-1.10 USD/L | 6 | 6 months | +60% | not reached | +40% |
| Corridor 0.65-1.10 USD/L | 6 | 33 months | +20% | not reached | +20% |
| Corridor 0.70-0.95 USD/L | 1.5 | 6 months | +0% | +0% | +0% |
| Corridor 0.70-0.95 USD/L | 1.5 | 33 months | +0% | +0% | +0% |
| Corridor 0.70-0.95 USD/L | 3 | 6 months | +0% | +0% | +0% |
| Corridor 0.70-0.95 USD/L | 3 | 33 months | +0% | +0% | +0% |
| Corridor 0.70-0.95 USD/L | 6 | 6 months | +30% | +50% | +20% |
| Corridor 0.70-0.95 USD/L | 6 | 33 months | +10% | +50% | +10% |
| Wide corridor on half of the litres | 1.5 | 6 months | +50% | +60% | +30% |
| Wide corridor on half of the litres | 1.5 | 33 months | +40% | +60% | +30% |
| Wide corridor on half of the litres | 3 | 6 months | +70% | +110% | +40% |
| Wide corridor on half of the litres | 3 | 33 months | +40% | +110% | +40% |
| Wide corridor on half of the litres | 6 | 6 months | +110% | not reached | +60% |
| Wide corridor on half of the litres | 6 | 33 months | +50% | not reached | +40% |
| Wide corridor and cap 0.60 | 1.5 | 6 months | +30% | +20% | +10% |
| Wide corridor and cap 0.60 | 1.5 | 33 months | +30% | +20% | +10% |
| Wide corridor and cap 0.60 | 3 | 6 months | +40% | +30% | +20% |
| Wide corridor and cap 0.60 | 3 | 33 months | +30% | +30% | +20% |
| Wide corridor and cap 0.60 | 6 | 6 months | +60% | +40% | +30% |
| Wide corridor and cap 0.60 | 6 | 33 months | +40% | +40% | +20% |
| Pass-through with the safety valve | 1.5 | 6 months | not reached | not reached | +100% |
| Pass-through with the safety valve | 1.5 | 33 months | not reached | not reached | +100% |
| Pass-through with the safety valve | 3 | 6 months | not reached | not reached | not reached |
| Pass-through with the safety valve | 3 | 33 months | not reached | not reached | not reached |
| Pass-through with the safety valve | 6 | 6 months | not reached | not reached | not reached |
| Pass-through with the safety valve | 6 | 33 months | not reached | not reached | not reached |
| Four-month average with the safety valve | 1.5 | 6 months | not reached | not reached | +100% |
| Four-month average with the safety valve | 1.5 | 33 months | not reached | not reached | +100% |
| Four-month average with the safety valve | 3 | 6 months | not reached | not reached | not reached |
| Four-month average with the safety valve | 3 | 33 months | not reached | not reached | not reached |
| Four-month average with the safety valve | 6 | 6 months | not reached | not reached | not reached |
| Four-month average with the safety valve | 6 | 33 months | not reached | not reached | not reached |
| Cap 0.60 with the safety valve | 1.5 | 6 months | not reached | not reached | +100% |
| Cap 0.60 with the safety valve | 1.5 | 33 months | not reached | not reached | +100% |
| Cap 0.60 with the safety valve | 3 | 6 months | not reached | not reached | not reached |
| Cap 0.60 with the safety valve | 3 | 33 months | not reached | not reached | not reached |
| Cap 0.60 with the safety valve | 6 | 6 months | not reached | not reached | not reached |
| Cap 0.60 with the safety valve | 6 | 33 months | not reached | not reached | not reached |
| Cap 1.00 with the safety valve | 1.5 | 6 months | not reached | not reached | +100% |
| Cap 1.00 with the safety valve | 1.5 | 33 months | not reached | not reached | +100% |
| Cap 1.00 with the safety valve | 3 | 6 months | not reached | not reached | not reached |
| Cap 1.00 with the safety valve | 3 | 33 months | not reached | not reached | not reached |
| Cap 1.00 with the safety valve | 6 | 6 months | not reached | not reached | not reached |
| Cap 1.00 with the safety valve | 6 | 33 months | not reached | not reached | not reached |
| Cap 1.50 with the safety valve | 1.5 | 6 months | not reached | not reached | +100% |
| Cap 1.50 with the safety valve | 1.5 | 33 months | not reached | not reached | +100% |
| Cap 1.50 with the safety valve | 3 | 6 months | not reached | not reached | not reached |
| Cap 1.50 with the safety valve | 3 | 33 months | not reached | not reached | not reached |
| Cap 1.50 with the safety valve | 6 | 6 months | not reached | not reached | not reached |
| Cap 1.50 with the safety valve | 6 | 33 months | not reached | not reached | not reached |
| Cap 2.00 with the safety valve | 1.5 | 6 months | not reached | not reached | +100% |
| Cap 2.00 with the safety valve | 1.5 | 33 months | not reached | not reached | +100% |
| Cap 2.00 with the safety valve | 3 | 6 months | not reached | not reached | not reached |
| Cap 2.00 with the safety valve | 3 | 33 months | not reached | not reached | not reached |
| Cap 2.00 with the safety valve | 6 | 6 months | not reached | not reached | not reached |
| Cap 2.00 with the safety valve | 6 | 33 months | not reached | not reached | not reached |
| Wide corridor with the charge and the safety valve | 1.5 | 6 months | not reached | not reached | +100% |
| Wide corridor with the charge and the safety valve | 1.5 | 33 months | not reached | not reached | +100% |
| Wide corridor with the charge and the safety valve | 3 | 6 months | not reached | not reached | not reached |
| Wide corridor with the charge and the safety valve | 3 | 33 months | not reached | not reached | not reached |
| Wide corridor with the charge and the safety valve | 6 | 6 months | not reached | not reached | not reached |
| Wide corridor with the charge and the safety valve | 6 | 33 months | not reached | not reached | not reached |
| Cap 1.00, valve opens only on the monthly date | 1.5 | 6 months | +70% | +60% | +30% |
| Cap 1.00, valve opens only on the monthly date | 1.5 | 33 months | +70% | +60% | +30% |
| Cap 1.00, valve opens only on the monthly date | 3 | 6 months | not reached | +110% | +50% |
| Cap 1.00, valve opens only on the monthly date | 3 | 33 months | not reached | +110% | +50% |
| Cap 1.00, valve opens only on the monthly date | 6 | 6 months | not reached | not reached | +90% |
| Cap 1.00, valve opens only on the monthly date | 6 | 33 months | not reached | not reached | +90% |
| Cap 1.00, valve opens by 2.00 at most | 1.5 | 6 months | +70% | +50% | +30% |
| Cap 1.00, valve opens by 2.00 at most | 1.5 | 33 months | +70% | +50% | +30% |
| Cap 1.00, valve opens by 2.00 at most | 3 | 6 months | +80% | +60% | +30% |
| Cap 1.00, valve opens by 2.00 at most | 3 | 33 months | +80% | +60% | +30% |
| Cap 1.00, valve opens by 2.00 at most | 6 | 6 months | +100% | +80% | +40% |
| Cap 1.00, valve opens by 2.00 at most | 6 | 33 months | +100% | +80% | +40% |
| Cap 1.00, valve opens by 4.00 at most | 1.5 | 6 months | +90% | +70% | +40% |
| Cap 1.00, valve opens by 4.00 at most | 1.5 | 33 months | +90% | +70% | +40% |
| Cap 1.00, valve opens by 4.00 at most | 3 | 6 months | not reached | +100% | +50% |
| Cap 1.00, valve opens by 4.00 at most | 3 | 33 months | not reached | +100% | +50% |
| Cap 1.00, valve opens by 4.00 at most | 6 | 6 months | not reached | +120% | +60% |
| Cap 1.00, valve opens by 4.00 at most | 6 | 33 months | not reached | +120% | +60% |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 1.5 | 6 months | not reached | not reached | +100% |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 1.5 | 33 months | not reached | not reached | +100% |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 3 | 6 months | not reached | not reached | not reached |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 3 | 33 months | not reached | not reached | not reached |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 6 | 6 months | not reached | not reached | not reached |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 6 | 33 months | not reached | not reached | not reached |
| Cap 1.00 with the valve and a charge up to 0.50 | 1.5 | 6 months | not reached | not reached | +100% |
| Cap 1.00 with the valve and a charge up to 0.50 | 1.5 | 33 months | not reached | not reached | +100% |
| Cap 1.00 with the valve and a charge up to 0.50 | 3 | 6 months | not reached | not reached | not reached |
| Cap 1.00 with the valve and a charge up to 0.50 | 3 | 33 months | not reached | not reached | not reached |
| Cap 1.00 with the valve and a charge up to 0.50 | 6 | 6 months | not reached | not reached | not reached |
| Cap 1.00 with the valve and a charge up to 0.50 | 6 | 33 months | not reached | not reached | not reached |

## Do the same rules pass in every case?

17 cases: 9 price models and crises, and 8 other settings.

| Rule | Fund | Pays in | Supplies in | Passes in | Worst share with a missed payment | Most jumps a year above the best passing rule |
|---|---|---|---|---|---|---|
| Full monthly pass-through, no charge | 12 | 15 | 17 | 15 of 17 | 1.4% | 2.99 |
| Pass-through with a charge or refund up to 0.25 | 12 | 16 | 17 | 16 of 17 | 1.3% | 3.00 |
| Pass-through with the safety valve | 0.5 | 16 | 17 | 16 of 17 | 0.8% | 1.65 |
| Pass-through with the safety valve | 1 | 17 | 17 | 17 of 17 | 0.6% | 1.89 |
| Pass-through with the safety valve | 1.5 | 17 | 17 | 17 of 17 | 0.6% | 1.76 |
| Pass-through with the safety valve | 3 | 17 | 17 | 17 of 17 | 0.4% | 2.16 |
| Pass-through with the safety valve | 6 | 17 | 17 | 17 of 17 | 0.4% | 2.64 |
| Pass-through with the safety valve | 12 | 17 | 17 | 17 of 17 | 0.1% | 3.00 |
| Four-month average with the safety valve | 0.5 | 16 | 17 | 16 of 17 | 0.8% | 0.77 |
| Four-month average with the safety valve | 1 | 17 | 17 | 17 of 17 | 0.6% | 1.00 |
| Four-month average with the safety valve | 1.5 | 17 | 17 | 17 of 17 | 0.6% | 0.89 |
| Four-month average with the safety valve | 3 | 17 | 17 | 17 of 17 | 0.5% | 0.99 |
| Four-month average with the safety valve | 6 | 17 | 17 | 17 of 17 | 0.5% | 1.62 |
| Four-month average with the safety valve | 12 | 17 | 15 | 15 of 17 | 0.3% | 2.03 |
| Cap 0.60 with the safety valve | 0.5 | 17 | 17 | 17 of 17 | 0.7% | 0.05 |
| Cap 0.60 with the safety valve | 1 | 17 | 17 | 17 of 17 | 0.4% | 0.37 |
| Cap 0.60 with the safety valve | 1.5 | 17 | 17 | 17 of 17 | 0.4% | 0.25 |
| Cap 0.60 with the safety valve | 3 | 17 | 17 | 17 of 17 | 0.4% | 0.19 |
| Cap 0.60 with the safety valve | 6 | 17 | 17 | 17 of 17 | 0.4% | 0.23 |
| Cap 0.60 with the safety valve | 12 | 17 | 15 | 15 of 17 | 0.4% | 0.24 |
| Cap 1.00 with the safety valve | 0.5 | 17 | 17 | 17 of 17 | 0.7% | 0.21 |
| Cap 1.00 with the safety valve | 1 | 17 | 17 | 17 of 17 | 0.4% | 0.51 |
| Cap 1.00 with the safety valve | 1.5 | 17 | 17 | 17 of 17 | 0.5% | 0.38 |
| Cap 1.00 with the safety valve | 3 | 17 | 17 | 17 of 17 | 0.4% | 0.11 |
| Cap 1.00 with the safety valve | 6 | 17 | 17 | 17 of 17 | 0.3% | 0.06 |
| Cap 1.00 with the safety valve | 12 | 17 | 15 | 15 of 17 | 0.3% | 0.02 |
| Cap 1.50 with the safety valve | 0.5 | 17 | 17 | 17 of 17 | 0.7% | 1.39 |
| Cap 1.50 with the safety valve | 1 | 17 | 17 | 17 of 17 | 0.5% | 1.64 |
| Cap 1.50 with the safety valve | 1.5 | 17 | 17 | 17 of 17 | 0.5% | 1.51 |
| Cap 1.50 with the safety valve | 3 | 17 | 17 | 17 of 17 | 0.5% | 2.09 |
| Cap 1.50 with the safety valve | 6 | 17 | 17 | 17 of 17 | 0.4% | 2.96 |
| Cap 1.50 with the safety valve | 12 | 17 | 15 | 15 of 17 | 0.4% | 3.75 |
| Cap 2.00 with the safety valve | 0.5 | 16 | 17 | 16 of 17 | 0.7% | 1.45 |
| Cap 2.00 with the safety valve | 1 | 17 | 17 | 17 of 17 | 0.5% | 1.70 |
| Cap 2.00 with the safety valve | 1.5 | 17 | 17 | 17 of 17 | 0.5% | 1.57 |
| Cap 2.00 with the safety valve | 3 | 17 | 17 | 17 of 17 | 0.5% | 2.12 |
| Cap 2.00 with the safety valve | 6 | 17 | 17 | 17 of 17 | 0.4% | 2.89 |
| Cap 2.00 with the safety valve | 12 | 17 | 16 | 16 of 17 | 0.3% | 3.53 |
| Wide corridor with the charge and the safety valve | 0.5 | 16 | 17 | 16 of 17 | 0.8% | 1.61 |
| Wide corridor with the charge and the safety valve | 1 | 17 | 17 | 17 of 17 | 0.6% | 1.86 |
| Wide corridor with the charge and the safety valve | 1.5 | 17 | 17 | 17 of 17 | 0.6% | 1.72 |
| Wide corridor with the charge and the safety valve | 3 | 17 | 17 | 17 of 17 | 0.6% | 1.97 |
| Wide corridor with the charge and the safety valve | 6 | 17 | 16 | 16 of 17 | 0.5% | 2.24 |
| Wide corridor with the charge and the safety valve | 12 | 17 | 15 | 15 of 17 | 0.3% | 2.37 |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 0.5 | 14 | 17 | 14 of 17 | 2.0% | 0.07 |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 1 | 14 | 17 | 14 of 17 | 1.9% | 0.00 |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 1.5 | 14 | 17 | 14 of 17 | 1.9% | 0.00 |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 3 | 14 | 17 | 14 of 17 | 1.9% | 0.00 |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 6 | 15 | 17 | 15 of 17 | 1.7% | 0.00 |
| Cap 1.00 with the valve, keeping 0.75 billion for bills | 12 | 15 | 15 | 13 of 17 | 1.4% | 0.00 |
| Cap 1.00 with the valve and a charge up to 0.50 | 0.5 | 17 | 17 | 17 of 17 | 0.7% | 0.32 |
| Cap 1.00 with the valve and a charge up to 0.50 | 1 | 17 | 17 | 17 of 17 | 0.4% | 0.61 |
| Cap 1.00 with the valve and a charge up to 0.50 | 1.5 | 17 | 17 | 17 of 17 | 0.5% | 0.48 |
| Cap 1.00 with the valve and a charge up to 0.50 | 3 | 17 | 17 | 17 of 17 | 0.4% | 0.07 |
| Cap 1.00 with the valve and a charge up to 0.50 | 6 | 17 | 17 | 17 of 17 | 0.3% | 0.02 |
| Cap 1.00 with the valve and a charge up to 0.50 | 12 | 17 | 15 | 15 of 17 | 0.3% | 0.01 |

## Cases side by side

Best value reached by any rule that passes, for a contribution of 3.

| Case | Rule and amount pairs that pass | Also serve 99% of litres | Least litres not served | Fewest sharp jumps a year | Lowest average price |
|---|---|---|---|---|---|
| Ordinary years | 114 of 325 | 0 | 5.16% | 0.80 | 21.46 |
| Sudden large moves in diesel and the dollar | 56 of 150 | 0 | 4.48% | 0.73 | 21.26 |
| Diesel returns to its past level | 61 of 150 | 0 | 1.04% | 0.30 | 18.21 |
| The exchange rate stays fixed | 62 of 150 | 0 | 4.73% | 0.52 | 19.85 |
| More frequent and longer dollar crises | 49 of 150 | 0 | 8.91% | 1.28 | 23.54 |
| The exchange rate moves as the parallel rate did since 2024 | 48 of 150 | 0 | 4.67% | 1.09 | 22.01 |
| War: diesel +30% for six months | 56 of 150 | 0 | 6.27% | 0.93 | 22.28 |
| Dollar shortage: reserves drain, rate +20% for good | 56 of 150 | 0 | 8.31% | 1.22 | 24.26 |
| War and dollar shortage together | 40 of 150 | 0 | 10.11% | 1.21 | 25.37 |
| Demand ignores the price | 56 of 150 | 0 | 6.20% | 0.78 | 21.35 |
| Demand reacts strongly (0.37) | 48 of 150 | 0 | 2.17% | 0.77 | 21.24 |
| Need 5.7M litres a day | 56 of 150 | 0 | 4.44% | 0.72 | 21.35 |
| Need 7.0M litres a day | 56 of 150 | 0 | 5.34% | 0.81 | 21.31 |
| Supplier credit 95% used | 56 of 150 | 0 | 7.53% | 0.77 | 21.25 |
| Suppliers accept new orders while a bill is late | 56 of 150 | 0 | 4.82% | 0.78 | 21.35 |
| 20 days of stock instead of 10 | 56 of 150 | 0 | 4.57% | 0.78 | 21.36 |
| Half of the fund held in dollars | 56 of 150 | 0 | 5.02% | 0.77 | 21.32 |

## Nobody does better on everything

Passing rules on ordinary paths that no other passing rule and amount beats on shortages, jumps, average price and contribution together:

`PASS@8`, `PASS@12`, `PASS@16`, `PASS_LEVY@8`, `PASS_LEVY@12`, `PASS_LEVY@16`, `PASS_SAFE@0.25`, `PASS_SAFE@0.5`, `PASS_SAFE@0.75`, `PASS_SAFE@1`, `PASS_SAFE@1.5`, `PASS_SAFE@2`, `PASS_SAFE@3`, `PASS_SAFE@4`, `PASS_SAFE@6`, `PASS_SAFE@8`, `PASS_SAFE@12`, `PASS_SAFE@16`, `AVERAGE_4M_SAFE@0.25`, `AVERAGE_4M_SAFE@0.5`, `AVERAGE_4M_SAFE@0.75`, `AVERAGE_4M_SAFE@1`, `AVERAGE_4M_SAFE@1.5`, `AVERAGE_4M_SAFE@2`, `AVERAGE_4M_SAFE@3`, `AVERAGE_4M_SAFE@4`, `AVERAGE_4M_SAFE@6`, `AVERAGE_4M_SAFE@8`, `AVERAGE_4M_SAFE@12`, `AVERAGE_4M_SAFE@16`, `CAP_060_SAFE@0.25`, `CAP_060_SAFE@0.5`, `CAP_060_SAFE@0.75`, `CAP_060_SAFE@1`, `CAP_060_SAFE@1.5`, `CAP_060_SAFE@2`, `CAP_060_SAFE@3`, `CAP_060_SAFE@16`, `CAP_100_SAFE@0.25`, `CAP_100_SAFE@0.5`, `CAP_100_SAFE@0.75`, `CAP_100_SAFE@1`, `CAP_100_SAFE@1.5`, `CAP_100_SAFE@2`, `CAP_100_SAFE@3`, `CAP_100_SAFE@4`, `CAP_100_SAFE@6`, `CAP_100_SAFE@8`, `CAP_100_SAFE@12`, `CAP_100_SAFE@16`, `CAP_150_SAFE@0.25`, `CAP_150_SAFE@0.5`, `CAP_150_SAFE@0.75`, `CAP_150_SAFE@1`, `CAP_150_SAFE@1.5`, `CAP_150_SAFE@2`, `CAP_150_SAFE@3`, `CAP_150_SAFE@4`, `CAP_150_SAFE@6`, `CAP_150_SAFE@8`, `CAP_150_SAFE@16`, `CAP_200_SAFE@0.25`, `CAP_200_SAFE@0.5`, `CAP_200_SAFE@0.75`, `CAP_200_SAFE@1`, `CAP_200_SAFE@1.5`, `CAP_200_SAFE@2`, `CAP_200_SAFE@3`, `CAP_200_SAFE@4`, `CAP_200_SAFE@6`, `CAP_200_SAFE@8`, `CAP_200_SAFE@12`, `CAP_200_SAFE@16`, `CORRIDOR_SAFE@12`, `CORRIDOR_SAFE@16`, `CAP_100_SAFE_KEEP075@0.25`, `CAP_100_SAFE_KEEP075@0.5`, `CAP_100_SAFE_KEEP075@0.75`, `CAP_100_SAFE_KEEP075@1`, `CAP_100_SAFE_KEEP075@1.5`, `CAP_100_SAFE_KEEP075@2`, `CAP_100_SAFE_KEEP075@3`, `CAP_100_SAFE_KEEP075@4`, `CAP_100_SAFE_KEEP075@6`, `CAP_100_SAFE_KEEP075@8`, `CAP_100_SAFE_KEEP075@12`, `CAP_100_SAFE_KEEP075@16`, `CAP_100_SAFE_LEVY50@0.25`, `CAP_100_SAFE_LEVY50@0.5`, `CAP_100_SAFE_LEVY50@0.75`, `CAP_100_SAFE_LEVY50@1`, `CAP_100_SAFE_LEVY50@1.5`, `CAP_100_SAFE_LEVY50@2`, `CAP_100_SAFE_LEVY50@3`, `CAP_100_SAFE_LEVY50@4`, `CAP_100_SAFE_LEVY50@6`, `CAP_100_SAFE_LEVY50@8`, `CAP_100_SAFE_LEVY50@12`, `CAP_100_SAFE_LEVY50@16`

If one criterion had to come first (survivors, for each amount):

| Fund | Shortages, then jumps | Jumps, then shortages | Average price first |
|---|---|---|---|
| 0 | none passes | none passes | none passes |
| 0.25 | CAP_100_SAFE_KEEP075 | CAP_100_SAFE_KEEP075 | PASS_SAFE |
| 0.5 | CAP_100_SAFE_KEEP075 | CAP_100_SAFE_KEEP075 | PASS_SAFE |
| 0.75 | CAP_100_SAFE_KEEP075 | CAP_100_SAFE_KEEP075 | PASS_SAFE |
| 1 | CAP_100_SAFE_KEEP075 | CAP_100_SAFE_KEEP075 | PASS_SAFE |
| 1.5 | CAP_100_SAFE_KEEP075 | CAP_100_SAFE_KEEP075 | PASS_SAFE |
| 2 | CAP_100_SAFE_KEEP075 | CAP_100_SAFE_KEEP075 | PASS_SAFE |
| 3 | CAP_100_SAFE, CAP_100_SAFE_KEEP075, CAP_100_SAFE_LEVY50 | CAP_100_SAFE, CAP_100_SAFE_KEEP075, CAP_100_SAFE_LEVY50 | PASS_SAFE |
| 4 | CAP_100_SAFE, CAP_100_SAFE_KEEP075, CAP_100_SAFE_LEVY50 | CAP_100_SAFE, CAP_100_SAFE_KEEP075, CAP_100_SAFE_LEVY50 | AVERAGE_4M_SAFE |
| 6 | CAP_100_SAFE, CAP_100_SAFE_KEEP075, CAP_100_SAFE_LEVY50 | CAP_100_SAFE, CAP_100_SAFE_KEEP075, CAP_100_SAFE_LEVY50 | AVERAGE_4M_SAFE |
| 8 | CAP_100_SAFE, CAP_100_SAFE_KEEP075, CAP_100_SAFE_LEVY50 | CAP_100_SAFE, CAP_100_SAFE_KEEP075, CAP_100_SAFE_LEVY50 | CAP_100_SAFE_KEEP075 |
| 12 | CAP_100_SAFE, CAP_100_SAFE_KEEP075, CAP_100_SAFE_LEVY50 | CAP_100_SAFE, CAP_100_SAFE_KEEP075, CAP_100_SAFE_LEVY50 | CORRIDOR_SAFE |
| 16 | CAP_100_SAFE, CAP_100_SAFE_KEEP075, CAP_100_SAFE_LEVY50 | CAP_100_SAFE, CAP_100_SAFE_KEEP075, CAP_100_SAFE_LEVY50 | CORRIDOR_SAFE |

## Checks

- PASS `DOMINANCE_FIXTURE` {'nondominated': True, 'duplicate': True, 'invalid_left_out': True, 'no_winner_when_all_fail': True}
- PASS `MONEY_AND_LITRES` {'unpaid_claims_bob': 0.000408172607422, 'litres': 0.00013542175293, 'stock_below_zero_l': 0.0, 'fund_cash_below_zero_bob': 0.0, 'fund_usd_below_zero': 0.0, 'sold_above_asked_l': 0.0, 'fund_cash_bob': 0.000259399414062, 'usd_above_daily_limit': 0.0, 'debt_above_line_usd': 0.0}
- PASS `AGREES_WITH_S08` {'PASS': 171, 'PASS_LEVY': 180, 'CAP_060': 99, 'CAP_100': 116, 'CAP_200': 147, 'ADAPTIVE': 130, 'LAUNCH': 131, 'CORRIDOR_WIDE': 116, 'CORRIDOR_MIDDLE': 89, 'CORRIDOR_NARROW': 55, 'CORRIDOR_CAP_060': 97}
- PASS `EVERY_CASE_RAN` 17
- PASS `NO_RULE_DROPPED` 2725 of 2725
- PASS `NO_FAILED_RULE_PROMOTED` 0
- PASS `FRONTIER_ONLY_FROM_PASSING_RULES` 873
- PASS `COUNTERFACTUAL_PRESENT` 
