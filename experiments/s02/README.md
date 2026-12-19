# S02 worksheet inputs

`worksheet.json` is the evidence plan run by `bdpl price worksheet`. Sheets and books are validated
`CostSheet` / `ActualCostBook` JSON (decimals as strings). Reported figures come from the
reconciliation table in `docs/design/R2/DESIGN_PROPOSAL_R2.md` §2.3 and keep their `REPORTED_CLAIM`
class; what-if values are `ASSUMPTION`; test values are `SYNTHETIC`. The import-parity proxy takes its
benchmark from the S01 fixture by reference (`observation`), never by retyping it.

Changing any file here changes the evidence run ID; commit a new run under `docs/slices/S02/evidence/`.
