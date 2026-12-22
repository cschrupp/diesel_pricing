# S08-GEO evidence

| Run | How produced | Contents |
|---|---|---|
| [`d1790b544ec1cfca`](evidence/d1790b544ec1cfca/ATLAS.md) | `uv run python -m bdpl geo run --out docs/slices/S08-GEO/evidence` on 2026-12-22, offline, tracked inputs only | 114 cases of 12 families × 8 arms; 13 overlays × 10,000 paths × 36 months; 3 reverse-stress grids; 104 full engine runs |

The run ID is a digest of the plan, the inputs and the code. CI (`.github/workflows/s08_geo.yml`) runs the full plan again and
compares the report field by field.

**What was seen before the plan was fixed.** Trial runs covered one case per family and one batch of 2,500 overlay paths. The
half-strength overlay and the litres in the linkage table were added after those trials. The plan was then committed, and the
first full run followed: `a6e87d37c8b10654`, not committed here. Only a renamed output column and an import changed after it. The
reverse-stress, month-by-month and shock-tape files are identical byte for byte.

## Are reserves a usable proxy for the dollar shortage?

Yes for the direction and the timing, not for the size. The liquid foreign-currency part of the reserves ("divisas") is used,
because the total is mostly gold.

| Month end | Liquid reserves, USD M |
|---|---:|
| December 2022 | 709 |
| January 2023 | 372 |
| December 2023 | 166 |
| December 2024 | 47 |
| December 2025 | 505 |
| March 2026 | 148 |
| May 2026 | 897 |
| November 2026 (start of every case) | 776 |

Source: Banco Central de Bolivia, monthly reserves spreadsheet by component, SHA-256
`d0a8da77dacaf7a6b0c9e1f7b10084f20e7f54d3d8bb639e0e1734122da41f78`. Figures from 2024 on are preliminary. The file stays out of
this repository because its reuse terms have not been reviewed. A press report of 21 December 2026 cites the bank at 1,232;
that start is run as a variant.

- The worst six-month average outflow was USD 157M a month since 2022 and 338M since 2014. The middle shortage case uses 150M.
- **Unmeasured:** how a level of reserves turns into dollars sold for diesel. That mapping is assumed, with variants.
- It is a strain, not a control. Every rule faces the same shortage. What can be controlled is exposure to it: stock of fuel,
  starting reserves, and how much fuel is asked for at the price charged.

## Headline results

**War and dollar shortage, apart and together.** War: diesel +30%, supplier premium +25% and freight +50% for six months.
Shortage: USD 150M a month leaves the reserves for six months and the exchange rate rises 20% for good. Over 10,000 ordinary
S08 `BASE` paths of 36 months. **These are results given the event, not probabilities for Bolivia.**

| Litres not served, mean | Ordinary | War | Shortage | Both |
|---|---:|---:|---:|---:|
| Full pass-through | 10% | 17% | 21% | 43% |
| Fixed cap 0.60 | 23% | 48% | 42% | 74% |
| Adaptive cap | 14% | 29% | 26% | 66% |

| Fund misses a payment, paths | Ordinary | War | Shortage | Both |
|---|---:|---:|---:|---:|
| Full pass-through | 50% | 66% | 70% | 92% |
| Fixed cap 0.60 | 68% | 90% | 88% | 97% |
| Adaptive cap | 58% | 84% | 79% | 96% |

What it shows, without ranking:

- **The two events are worse together than added up.** With pass-through they add 33 points of unserved litres together,
  against 17 for the sum of each alone. War makes fuel dearer, which drains the dollars that the shortage is already draining.
- **Linking war to the reserves matters for fuel, not for the fund.** With pass-through, demand goes unmet in 74% of paths with
  the link and in 36% without it. The fund misses a payment in 66% either way.
- **In the joint crisis every rule leaves some demand unmet in 98% of paths.** That share is saturated, so compare litres. At
  half the strength, pass-through leaves 19% of litres unserved and the 0.60 cap 46%.
- **Stock helps every rule.** With 30 days instead of 10, unserved litres fall from 43% to 24% with pass-through, from 66% to
  46% with the adaptive cap and from 74% to 63% with the 0.60 cap. The cost of that stock is not modelled. It does nothing for
  the fund.
- **More starting reserves help pass-through (43% to 28%) and barely help the cap** (74.2% to 73.7%), whose importer runs out of
  bolivianos first.
- Starting rationing at USD 250M or 700M instead of 400M moves pass-through between 40% and 48%, and the capped rules by about
  two points or less.

**Reverse stress, from flat costs.** The smallest tested shock that breaks each rule:

- A diesel rise lasting three months or more makes the fund miss a payment at +25% for the 0.60 cap, +35% for the adaptive cap,
  +60% for pass-through and +10% for the launch from an empty fund. The tested steps are five points wide.
- With diesel unchanged, fuel demand goes unmet under every rule once USD 175M a month leaves for three months, 100M for six,
  or 50M for twelve. No tested drain alone, up to USD 500M a month, makes any fund miss a payment.

**What past crises looked like (GEO-01).** US Gulf diesel moved +80% (to 2008), −67% (2014–16), −58% (2020), +95% (2022) and
+103% (December 2025 to August 2026). These are observed moves, not the effect of one event.

**Outside indicators (GEO-10).** Neither the change in Brent nor the ratio of diesel to crude improved the diesel forecast. The
no-change forecast stays.

## Inputs

| Input | Source | Terms |
|---|---|---|
| Diesel, monthly | Tracked S01 file (US EIA through FRED) | US public domain |
| Brent, monthly | `experiments/s08_geo/data/brent_monthly.csv` (US EIA through FRED, `MCOILBRENTEU`) | US public domain |
| Liquid reserves | BCB, figures quoted above; one opening value in the plan | Reuse terms unreviewed; file not redistributed |
| Severities, routes, shares, thresholds | Catalogue ranges and assumptions, each labelled in `geo.json` | Not data |

## Tests

33 tests in `tests/qualification/test_s08_geo.py`. The oracle `tests/qualification/s08_geo_oracle.py` recomputes the reserves
path, the shock tapes and the hand fixtures without importing `bdpl`. With the events and the link switched off, the overlay
matches the accepted S08 `BASE` run.
