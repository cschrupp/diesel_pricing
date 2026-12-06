# Bolivia Diesel Pricing Lab — v0.1

**Experimental decision-support prototype, not a validated policy recommendation.**

## Run locally

Python 3.10+ recommended. Extract the archive, enter the `diesel_lab` directory, then:

```sh
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
python app.py
```

Open http://127.0.0.1:8050. Use `python app.py --port 8051` to select another port. The app is bound to localhost; do not expose its experimental HTTP server to the internet. The dashboard supports parameter changes and recomputation. `python app.py --export` regenerates the standalone default-result HTML (interactive chart navigation, fixed inputs) and CSVs. It requires no online API calls once dependencies are installed.

## Research question

Find a feasible frontier between consumer price predictability, long-run cost recovery, fiscal integrity and reserve risk, rather than a minimum pump price. Treat procurement efficiency, taxes, smoothing, hedging and targeted support as independent policy levers. Never silently rank policies with political weights.

## Data and units

* `diesel_monthly.csv`: 243 monthly observations, June 2006–August 2026, USD/US gallon, EIA Gulf Coast ULSD spot proxy via FRED MDFUELUSGULF, snapshot retrieved 2026-12-03 from https://fred.stlouisfed.org/data/MDFUELUSGULF (page reported last update September 2). Manually transcribed from the published table; not independently machine-reconciled. `make_data.py` recreates the snapshot. One US gallon = 3.785411784 L. Not the exact Argus contractual benchmark.
* Starting benchmark and FX: Bs 11.67/L divided by 11.75 Bs/USD, from the November 30 breakdown discussed in the conversation. Other default gross cost inputs are derived from that same breakdown. VAT 13% tax-inclusive convention. These are rounded, illustrative inputs, not independently audited contracts.
* FX drift 5%, volatility 15% annual log parameters, correlation coefficient 0.30 are scenario assumptions, not Bolivian estimates. The historical replay holds FX and other contemporary costs constant; it is not an actual Bolivian price history.
* Volume 7 million litres/day (illustrative historical demand baseline); all months use 30 days, balances in billions of Bs. Eligible sales may differ from national demand. Volume and local costs are constant in a run.
* Option premium and 15% strike increment are hypothetical, not market quotes; payoff uses realized same-month diesel proxy and FX, on eligible litres, not measured physical imports. No collateral, premium prepayment timing or contract basis model. Do not interpret as executable hedge orders.
* Token is a separate fiscal budget, not a blockchain implementation or a fund drawdown. No administrative leakage, demand feedback, indirect household incidence or welfare calculation yet.

## Model

`engine.py`: vectorized NumPy/Pandas core. Import parity net cost = (diesel + USD premium + USD freight + USD import costs) * FX + local costs. Gross reference = net cost/(1-VAT). Monthly cash flow in Bs bn = eligible billion litres * (pump price * (1-effective VAT) - realized net cost) + net option payoff. Negative balances represent unpaid obligations or the required outside funding, not actual loans. Monthly cash is netted; this is not an intramonth liquidity model. Tax gap = benchmark gross VAT minus simulated VAT, not national net VAT receipts. Levy is part of the gross pump price and inside ordinary cap. No interest or investment income assumed.

The simulation knows only previous monthly observations when setting the next month's pump price, except the deliberately infeasible same-month oracle benchmark. Actual current cost settles at month end. Previous cost is the short-run predictor; the anchor is the mean of up to twelve prior reference observations, blended with current estimate. During start-up the anchor uses the available history from the simulation start. Not a futures-based anchor yet. The adaptive rule increases the ordinary cap when reserves drop and adjusts the levy. A solvency floor can override the cap based on last observable cost. The stress-buffer variant uses 120% of last observable cost and 20% of initial capital as reserve floor; both are uncalibrated stress parameters. Neither assures solvency if realized costs surprise. Fund overshoot is not automatically refunded, and long-run reserve targeting needs improvement.

Eight alternatives: oracle, lagged monthly pass-through, lagged three-month moving average, fixed cap, adaptive cap, anchored adaptive cap, anchored stress-buffer rule, 12-month VAT holiday. Tax holiday uses the same costs and volume as the other policies to isolate tax effect; change procurement controls to test cost assumptions independently. It is not an exact reproduction of Velasco's full policy or current ANH daily adjustment methodology.

Monte Carlo: moving-block bootstrap (six months) of monthly commodity log returns, compounded from starting benchmark. Synthetic FX uses drift plus scaled standardized diesel shocks and independent Gaussian innovations. Paths are not calibrated future distributions; log random walk can generate extremely large prices over multi-year horizons. Reported percentages are conditional sample frequencies, not real-world insolvency probabilities. Grid search uses common paths for all policies, 90 combinations across two adaptive rules, five caps, three levies and three capital levels. Pareto dimensions: shortfall frequency, 95th percentile maximum upward monthly change, capital, levy, mean absolute price gap. No final feasibility thresholds selected. Grid uses same scenarios for evaluation and ranking; no out-of-sample optimization certification.

Forecast: expanding-window one-step commodity predictions after 60 observations, no-change, trailing 12-month average and log AR(1). MAE and RMSE in USD/L; vintage history may include revised observations and actual publication lag is not modeled. Forecasts are not used to optimize policy yet. Forecast vintage is August 2026; not current predictions.

## Files

- `app.py`: local browser dashboard with controls, deterministic shocks, Monte Carlo fan charts, historical replay, Pareto scatter, forecast scores.
- `engine.py`: model and experiment functions.
- `test_engine.py`: unit checks for cost reconstruction, data range, flat ledger, no-lookahead, tax expiry, cap, reproducibility and oracle.
- `baseline_metrics.csv`, `policy_grid.csv`, `forecast_scores.csv`: default run (3,000 paths, 36 months, seed 42).
- `demo_report.html`: standalone default results, bundled Plotly JS.

## Next steps before policy use

1. Retrieve BCB transaction-level rates and exchange regime changes (https://www.bcb.gob.bo/grafico_evolutivo/), exact Argus prices if licensed, ANH price and volumes, YPFB contracts and inventory, actual importer FX cost, local production/import shares and tax treatment. Preserve dates of availability, source hashes and provenance.
2. Build daily acquisition and inventory/FX liquidity ledgers, monthly public price fixing, independent forecast vintages. Add 7/30/60-day windows, procurement competition scenarios and separately funded token targeting/cash transfer policy.
3. Compare futures curve anchors and risk-adjusted forecasts against naive and AR baselines; use dated curves, bid/ask, basis and actual options costs. Test correlated FX/commodity/freight regimes, structural breaks and extreme shocks.
4. Build robust stochastic control/MPC with explicit capital and liquidity floors, caps, reserve replenishment/refund rules, bounded price gaps and government intervention audit. Optimize on training scenarios; evaluate on locked historical episodes and unseen simulation seeds. Include 2008, 2020, 2022 and 2026 crisis replays.
5. Obtain independent economic, tax and engineering review. Publish versioned configuration, source data and decision logs. Consider inflation/input-output, transport and agricultural distributional effects. No winner until feasible under agreed constraints.

## Reference literature

- IMF, Automatic Fuel Pricing Mechanisms with Price Smoothing (2012): https://www.elibrary.imf.org/view/journals/005/2012/003/article-A001-en.xml
- IMF, Bolivia 2025 Article IV: https://www.elibrary.imf.org/view/journals/002/2025/116/article-A001-en.xml
- Baumeister and Kilian, futures risk premium: https://www.bankofcanada.ca/2016/04/staff-working-paper-2016-18/
- Federal Reserve, futures prices forecasting (2026): https://www.federalreserve.gov/econres/notes/feds-notes/revisiting-the-forecasting-potential-of-futures-prices-20260903.html
- CME ULSD options: https://www.cmegroup.com/markets/energy/refined-products/heating-oil.contractSpecs.options.html
- World Bank, targeted transfers: https://blogs.worldbank.org/en/energy/how-can-cash-transfers-support-energy-subsidy-reforms
