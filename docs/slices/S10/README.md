# S10 — Taxes, fuel purchasing and targeted support

Status: **accepted with residuals**, see [ACCEPTANCE.md](ACCEPTANCE.md) (authorized 2026-12-22, "yes, proceed with the next step", together with S09).
Contract in [R2 SLICES.md §S10](../../design/R2/SLICES.md); evaluations E55 to E60 in the
[consolidated matrix](../../design/R2-A1/EVALUATION_MATRIX.csv).

Story: a policymaker compares ways to lower the cost of diesel, or its effect on people, without mixing up three things: a real
saving, money moved from one pocket to another, and a price that is only smoothed. **Supplier offers, group shares and delivery
rates are invented. No measure is ranked or recommended.**

## Run it

```sh
uv sync --locked
uv run pytest tests/qualification/test_s10_measures.py       # about half a minute, reduced plan
uv run python -m bdpl measures run                           # full plan, about 5 minutes on 4 cores
uv run python -m bdpl measures bridge                        # E55 only
uv run python -m bdpl measures tax                           # E56 and E57
uv run python -m bdpl measures support                       # E58 and E59
uv run python experiments/s10/make_inputs.py                 # regenerate the plan (deterministic)
```

Exit codes: `0` ok, `1` a run check failed, `2` invalid input, `3` run already recorded.

## What it builds

No S01 to S08-GEO file changes except the command line and the status record, so earlier evidence runs keep their IDs.

| Piece | Where | Notes |
|---|---|---|
| Cost bridge | `measures/bridge.py` | Splits a stated gap into benchmark (never a saving), cost lines (a claim), margin (a transfer from sellers) and tax. Refuses different grades, different taxes, missing lines and margins counted twice. |
| VAT holiday | `measures/tax.py` | Largest cut under three treatments of VAT already paid, who keeps the cut, and the return of the tax on the S08 paths under three price rules. |
| Purchasing | `measures/sourcing.py`, `purchasing.py` | Exhaustive search over supplier and route shares in tenths. Seven options through the S08-GEO events. Every option faces the same daily dollar limit. |
| Voucher ledger | `social/ledger.py` | One outcome for every claim: paid, part paid, unmet, not issued, duplicate, wrong month or over the limit. Payments can never pass the appropriation. |
| Who gets the money | `social/incidence.py` | Four instruments with the same budget. Low, middle and high for every invented share. |

## Acceptance mapping

| Eval | Requirement | Result (see [EVIDENCE.md](EVIDENCE.md)) | Tests |
|---|---|---|---|
| E55 | Same benchmark, exchange rate and grade; no tax or benchmark effect called a saving; no double margin | **PASS** | `test_e55_*` |
| E56 | 12 months without VAT, then +14.9425% with net cost unchanged; credits shown separately | **PASS**, equal to independent fractions | `test_e56_*` |
| E57 | 0, 50 and 100% passed to the price; public and private variants | **PASS** as a sensitivity table; the real share is unknown | `test_e57_*` |
| E58 | Oversubscription and duplicates; finite money; unmet claims recorded | **PASS** | `test_e58_*` |
| E59 | Equal budgets, unequal uptake and leakage, no invented household data presented as real | **PASS** as arithmetic on synthetic groups; not a welfare estimate | `test_e59_*` |
| E60 | Feasible volumes, service and cost matched, savings that cannot be checked are labelled | **PASS** for the method; **no real offer, contract or capacity is held** | `test_e60_*` |

## Assumptions to know before reading a number

- **VAT is taken as 13% inside the price** (`G/(1-t)`), as in S02. IEHD is unknown and left out. Whether importers would recover VAT
  already paid under a zero rate is a legal question; all three answers are shown.
- **Governor costs are as stated.** Nobody has shown that they can be obtained. His lower benchmark may be a different date, grade
  or exchange rate, and the documents do not say which.
- **The offer book is invented.** It is built so that today's shares give today's reported premium and freight. It shows the
  method, not what Bolivia could save.
- **Extra stock is bought before the first month.** Its yearly cost is in the price, but the money to buy it comes from outside
  the model, and so do the dollars.
- **Extra demand caused by a lower price is not modelled** beyond one 10% overrun case. Smuggling is not modelled either.
- The tax paths assume every litre is served, so that tax effects are not mixed with shortages.
- Groups, uptake, leakage and administration shares are round numbers with wide ranges, not survey results.

## Questions for the reviewers (tax economist, procurement specialist, social protection specialist)

1. Would a VAT holiday be a zero rate with refunds or an exemption without them? This changes the largest possible price cut from
   BOB 2.45 to 0.12 a litre.
2. Who are the importer's suppliers, what capacity do they have, and can premium and freight be bought separately, as here?
3. What does it cost to finance and store 20 more days of diesel, and is there tank space for it?
4. Is there survey data on diesel use and on how much of transport cost reaches fares and food prices?
5. Are uptake of 50 to 95% and leakage of 10 to 40% sensible for a cash programme in Bolivia?
