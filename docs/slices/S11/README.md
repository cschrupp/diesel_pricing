# S11 — Pricing rules on one self-sustaining fund

Status: **accepted with residuals**, see [ACCEPTANCE.md](ACCEPTANCE.md) (started by the owner on 2026-12-23). Contract in [R2 SLICES.md §S11](../../design/R2/SLICES.md);
evaluations E61 to E65 and CHV-08 in the [consolidated matrix](../../design/R2-A1/EVALUATION_MATRIX.csv).

Story: a decision maker wants a rule for the pump price that works with **one fund and one starting contribution**: no later treasury
loan and no payment approved case by case. The slice finds the smallest contribution that keeps each rule paying its bills, shows
what a larger one buys, and says when and how the fund breaks if it is too small. Results hold inside the assumed models.
**They are not probabilities for Bolivia, and no rule is recommended as policy.**

## Run it

```sh
uv sync --locked
uv run pytest tests/qualification/test_s11_frontier.py       # a few seconds
uv run python -m bdpl frontier run                           # full plan, about 15 minutes on 4 cores
uv run python -m bdpl frontier story CAP_100_SAFE --contribution 3   # one crisis, month by month
uv run python -m bdpl frontier challenge                     # reviewer: make a secret seed and its public commitment
uv run python experiments/s11/make_inputs.py                 # regenerate the plan (deterministic)
```

Exit codes: `0` ok, `1` a run check failed, `2` invalid input, `3` custody (run already recorded).

## What it builds

No S01 to S10 engine file changes. Only the command line and the status record do, so earlier evidence runs keep their IDs.

| Piece | Where | Notes |
|---|---|---|
| Simulator | `frontier/kernel.py` | Day by day: demand that reacts to the price, stock, orders, 120-day supplier bills under a credit limit, a daily dollar limit, and one fund. Money enters on the first day only. |
| Safety valve | `frontier/contracts.py`, `kernel.py` | While the fund would end the month below BOB 1.25 billion, the price may pass its monthly cap, up to the known cost plus at most BOB 1.00. It may also act between monthly dates, with seven days of notice. |
| Cases | `frontier/worlds.py` | Ordinary years, four other price models, four crises, and eight other settings: 17 in all. |
| Selection | `frontier/select.py` | Smallest contribution that passes, the set nobody beats, and the order of criteria. No combined score. |
| Break study | `frontier/reports.py`, `experiment.py` | First missed payment, what had moved, how much stayed unpaid, and the extra shortage against the same rule with bills paid by somebody else. |

## Acceptance mapping

| Eval | Requirement | Result (see [EVIDENCE.md](EVIDENCE.md)) | Tests |
|---|---|---|---|
| E61 | Dominated, equal and invalid candidates handled | **PASS**, equal to a brute-force oracle | `test_e61_*` |
| E62 | No winner when every rule breaks a limit | **PASS**. It also happens in the run: no rule serves 99% of litres in any case | `test_e62_*` |
| E63 | No tuning on the evaluation paths; full results | **PASS for the split between tuning and evaluation paths**, with one declared exception. **Open:** a secret test set made by somebody else | `test_e63_*` |
| E64 | Limits, order of criteria and models can change; no hidden score | **PASS**; the survivor changes when the average price comes first | `test_e64_*` |
| E65 | Missed payments under 1% over 36 months, by the upper confidence bound | **Met by the rules with a full safety valve**, conditional on the models; unmet rules are not promoted | `test_e65_*` |
| CHV-08 | Corridor width, monthly cap and coverage | **No corridor passes without a valve** up to BOB 16 billion; with a valve the wide one passes | covered by the plan and `test_half_coverage_*` |

## Assumptions to know before reading a number

These settings were proposed to the owner and **not confirmed one by one**. Each is a line in `experiments/s11/make_inputs.py`.

- **Need** is 6.5 million litres a day, with 0.5 made at home and paid for outside the fund. Tested at 5.7 and 7.0.
- **Demand falls 0.1% when the price rises 1%.** Dispatch and prices since 2025 give about 0.09. The ministry spoke of falls of 30 to
  50% after December 2025, which include smuggling and stockpiling; 0.37 is the strong case, 0 the other end.
- **Supplier credit** is USD 500 million, 43% used, with 120-day bills. It comes from press and YPFB's 2025 accounts, not from a diesel
  contract. No new order is accepted while a bill is late; one setting drops that. Credit from suppliers is still credit, and this
  slice does not charge interest on it.
- **The valve must be automatic.** If someone can delay it, the result is the one without a valve.
- **Dollars are outside the fund's control.** Holding the fund in dollars does not add dollars to the country.
- "Pays" is a missed payment above BOB 10 million in less than 1% of paths, by the upper 95% bound. "Supplies" compares a rule with the best
  one in the same case, because no rule meets an absolute 99%.
- Smuggling, wider inflation, and political refusal to raise the price are not modelled.

## Questions for the reviewers (optimization and scientific reviewer)

1. Would you hold a secret seed (`bdpl frontier challenge`) and add crisis cases that nobody here has seen?
2. Is 1% over 36 months the right limit for one fund, or should the limit be on the size of the unpaid amount?
3. Is a price that can jump above the cap acceptable by law, and is seven days of notice enough?
4. Is there a diesel supply contract that shows the credit limit and what happens when a bill is late?
