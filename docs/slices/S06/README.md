# S06 — Rule-based stabilization and phased launch

Status: **accepted with explicit residuals** (authorized 2026-12-22, "lets continue"; PR #15 merged by the owner
2026-12-22; see [ACCEPTANCE.md](ACCEPTANCE.md)).
Contract in [R2 SLICES.md §S06](../../design/R2/SLICES.md), R2 §4.3, §5, §6 and §6.1, and the
[R2-A1 amendment](../../design/R2-A1/AMENDMENT_EN.md); evaluations E32–E37, CHV-02 and CHV-03 in the
[consolidated matrix](../../design/R2-A1/EVALUATION_MATRIX.csv); decisions D04 and D10.

Story: a stakeholder compares a fixed cap, an adaptive cap, a corridor and a gradual launch, and sees what each one
does to the fund and to supply. Every scenario is synthetic and every parameter is a candidate. No arm is ranked,
recommended or an official price.

## Run it

```sh
uv sync --locked
uv run pytest tests/unit/test_stabilize.py tests/qualification/test_s06_control.py
uv run python -m bdpl control run                    # experiments/s06/control.json -> experiments/runs/s06/<run_id>/
uv run python -m bdpl control run --dry-run          # full report on stdout, nothing written
uv run python -m bdpl control tape experiments/s06/tapes/e35_empty_fund.json   # one tape, summary
uv run python experiments/s06/make_tapes.py          # regenerate the tapes (deterministic)
```

Exit codes: `0` ok, `1` an identity check failed, `2` invalid input, `3` run already recorded. Exit `0` means the
arithmetic holds. It does not mean a policy works: look for `INFEASIBLE`, arrears and stockouts.

## What it builds

Code is in `src/bdpl/policies/stabilize/`, a sub-package, so the S05 code digest and evidence run do not change.

| Piece | Where | Notes |
|---|---|---|
| Contracts | `contracts.py` | A `ControlTape` is one environment (declared cost path or an S05 replay tape), one demand plan, optional supply terms and the arms compared on it. An emergency band without a limit, a one-sided cap or a rule adopted after the start is rejected. |
| Decision rule | `controllers.py` `decide(state, information, fund, spec)` | Pure. Known cost → corridor → levy or refund → band → cap on the **total** tariff → funding test → bounded emergency → `INFEASIBLE` with the extra tariff or appropriation needed. Neither is ever assumed. |
| Controllers | `controllers.py` | **P02** pass-through comparator. **P04** fixed cap (absolute, relative or the tighter; separate up and down limits; monthly, bimonthly or quarterly). **P05** cap chosen by forward-looking reserve health, with hysteresis. **P06** USD corridor on the reference, alone or with a tariff cap (hybrid). **P11** launch phases entered only when the reserve allows and left when it falls. |
| Reserve rule | `controllers.py` | Levy below target, refund above it, with a dead band. Minimum and maximum levy, so recovery is finite. In wind-down the target is zero and the surplus goes to the treasury (default) or to consumers. |
| Closed loop | `engine.py` | A small planner tracks the fund to each cutoff. The result is settled again by the accepted **S03** ledger, and importer cash drives the accepted **S04** supply book: an unpaid claim leaves the importer short, a prepaid cargo does not sail, and fewer litres are sold and settled. The loop repeats until litres agree. |
| Corridor benchmark | `benchmark.py` | CHV-02: three fixed corridors at 100% and 50% coverage on 22 **synthetic** quotes. |
| Reports and checks | `reports.py` | 14 identity checks per arm, fund and supply consequences, closure report. |
| Run record | `runner.py`, `bdpl control` | `report.json`, `CONTROLLERS.md`, `decisions.csv`, `settlement.csv` and `SHA256SUMS` in a digest-named directory, never overwritten. |

Identity checks: `INFORMATION_BEFORE_CUTOFF`, `PRICE_CHAIN`, `CAP_RESPECTED`, `EMERGENCY_BOUNDED`,
`INFEASIBLE_DECLARED`, `LEVY_BOUNDED`, `PLANNER_EQUALS_S03`, `S03_IDENTITIES`, `S04_IDENTITIES`, `SETTLED_ONCE`,
`ONLY_DECLARED_FUNDING`, `SALES_MATCH_SUPPLY`, `IMPORTER_CASH_MATCHES`, `CLOSURE_HONEST`.

## Acceptance mapping

| Eval | Requirement | Result (see [EVIDENCE.md](EVIDENCE.md)) | Tests |
|---|---|---|---|
| E32 | Persistent +4 gross, 0.60 cap, 210M L/month: 2.394B gross, 2.08278B net | **PASS**: exactly BOB 2,082,780,000 needed. That seed ends at zero with no arrears; one centavo less shows BOB 0.01 of arrears. Caps 0.30 and 1.00 also match. A mid-month surprise adds BOB 377M | `test_e32_*` |
| E33 | Three-month +4: 1.764B gross, 1.53468B net; recovery tracked | **PASS**: exactly BOB 1,534,680,000. The symmetric cap recovers only BOB 328.9M net (378M gross). With a 0.25 levy, price is back at cost and the fund at its seed by September 2029 | `test_e33_*` |
| E34 | Total tariff inside the ordinary cap, or an explicit exception | **PASS**: 3,000 random cases and five cap designs over a rise and a fall; band edges round inward | `test_e34_*` |
| E35 | Start zero, no facility: no hidden bailout, shortage explicit, emergency bounded | **PASS**: outside money is zero. Every month is `INFEASIBLE`, arrears reach BOB 2,045M and 30 stockout days follow. The emergency band is used twice, never above +10% nor above cost plus levy | `test_e35_*`, `test_emergency_*` |
| E36 | Symmetric collection, finite recovery, surplus treatment | **PASS**: over three years and six cost changes, both reserve arms return to within 10% of target; levy only below it, refund only above it | `test_e36_*`, `test_reserve_hysteresis` |
| E37 | Wind-down: liabilities settled or unmet, no silent write-off | **PASS** (research): three arms close with nothing owed. The empty fund is `BLOCKED` with BOB 2,088.9M unmet, the oldest 731 days late, nothing written off | `test_e37_*` |
| CHV-02 | Tail means, settlement identities, reported totals with rounding | **PASS** as `CHV_PROXY`; exact replay `BLOCKED`. Published wide flows (28 − 10.5 = 17.5) agree with 17.4 only within rounding. Published totals are not reproduced: the quotes were never supplied | `test_chv02_*` |
| CHV-03 | Corridor versus corridor plus cap, no double compensation | **PASS**: the corridor alone moved the tariff +4.83 and −6.21 BOB/L; with the cap ±0.60. One claim per litre in both | `test_chv03_*` |

Independent oracle: `tests/qualification/s06_oracle.py` imports nothing from `bdpl`. It recomputes every price of the
arms without levy or emergency, and rebuilds the fund's daily cash and arrears for **every** arm from raw costs.
Prices of the levy, adaptive and launch arms, and the coupling to supply, rest on unit tests, the identity checks and
the S04 oracle; they have no second full implementation.

## Assumptions to know before reading a number

- The fund compensates every litre at the realized cost of the day it is **sold** (replacement cost), to six decimals.
- The levy is inside the VAT base (S03 leaves this open). IEHD stays unavailable and excluded.
- Demand does not react to price. All arms see the same requested litres.
- Imports are 100% of supply in the coupled scenarios: prepaid cargoes, 20 days' lead, 10 days' buffer and BOB 700M of
  importer cash. How long arrears take to become a shortage depends directly on those last two numbers.
- An emergency restores cost recovery. It may not go above cost plus the published levy to collect old debts at once.

## Questions for the reviewers (control engineer, fiscal economist)

1. **Emergency ceiling**: is cost plus levy the right limit, or may an emergency also collect past arrears?
2. **Emergency size**: +10%, at most twice in a row and three times in twelve months, is a placeholder. D04 needs a value.
3. **Weakest adaptive band**: the brief says "≥ 1.50" when fund health is below 25%. A published cap needs a number, so 1.50.
4. **Surplus at wind-down**: treasury or consumers? In E37 the choice moves BOB 597M.
5. **Launch phases** look at the reserve, not at a loss already known. In P11 the phase tightened in the month the shock
   arrived. Should a known loss block tightening, as in P05?
6. **Pass-through needs working capital too**: 7 days' notice leaves the fund exposed to surprises. Who carries it?
