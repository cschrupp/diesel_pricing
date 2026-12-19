# S03 ledger inputs

`ledger.json` is the evidence plan run by `bdpl ledger run`. Each tape is a validated `EventTape`
(decimals as strings): realized events for one settlement book, in date order, with an opening
marking rate. Seven tapes exercise one evaluation each (E15–E21) with round `SYNTHETIC` numbers that a
person can check by hand (the arithmetic is in each tape's `source_note` and in
`tests/qualification/s03_oracle.py`). `lifecycle.json` runs a reserve from inception through a finite
credit line, arrears beyond the limit, repayment and closure. `gov_dec_2026.json` settles the posted
Bs 18.86 against the government's reported 16.41 net cost, taken by reference from the S02 sheet
`../s02/sheets/gov_2026_11_30.json` (never retyped), with illustrative volumes (7 M L/day).

The opening marking rate 11.75 BOB/USD is the reported 30 Nov 2026 calibration rate
(`REPORTED_CLAIM`, S02 residual). No figure here is an observed transaction.

Changing any file here, the S02 sheet or `src/bdpl/ledger/` / `src/bdpl/pricing/` changes the evidence
run ID; commit a new run under `docs/slices/S03/evidence/`.
