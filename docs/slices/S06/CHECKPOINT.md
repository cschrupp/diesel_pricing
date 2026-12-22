# S06 checkpoint

Updated 2026-12-22. Owner authorized S06 on 2026-12-22 ("lets continue", after the S05 close-out asked for the S06
go-ahead). The standing OK covers the acceptance record and the Beads close after merge; the merge needs the owner.

## Done
- `bdpl.policies.stabilize`: contracts, pure decision rule for P02, P04, P05, P06 and P11, reserve rule, bounded
  emergency, closed loop with S03 and S04, CHV-02 benchmark, 14 identity checks, closure report, `bdpl control tape|run`.
- 84 S06 tests (`tests/unit/test_stabilize.py`, `tests/qualification/test_s06_control.py`) with an independent oracle
  (`tests/qualification/s06_oracle.py`, no `bdpl` import); workflow `s06.yml`.
- Inputs in `experiments/s06/` (plan, 10 tapes, benchmark, 3 invalid tapes, deterministic `make_tapes.py`). Evidence run
  `12284bebadfccfcc`.
- `ProjectStatus.authorized_slices` now `S00` to `S06`.
- Closes the S05 residual "decisions are not settled through S03 or driven into S04".

Accepted with explicit residuals after the owner merged PR #15 (2026-12-22 07:03 UTC); see ACCEPTANCE.md.

## Open (needs a person)
- Independent reviewers: control engineer and fiscal economist (before G2).
- Reviewer questions in README.md. D04 (emergency size and ceiling) and D10 (seed, surplus) still need values.

## Known limits (accepted residuals, see ACCEPTANCE.md)
- Synthetic paths and candidate parameters. No probabilities: how often a shock happens is S08.
- Demand has no price elasticity. S04's residual asked for this before the S06 comparison; it is carried forward, and all
  arms share the same demand so that comparisons stay paired.
- Fund in BOB only. The corridor is defined in USD but settles in BOB at the reference rate; no USD reserve, hedge or
  credit line (S09).
- Supply coupling is a national aggregate with one importer, 100% imports and prepaid cargoes. VAT is accrued in S03 but
  not declared or paid within these runs.
- P07 long-term anchor, P08 MPC, P09, P10 and P12 are other slices. R2 §10.2 also lists 5–10 year drift: the longest path
  here is 37 months.
- Emergency decisions keep the monthly calendar and notice; there is no mid-month emergency.
- P11 phases do not look ahead to a known loss (reviewer question 5).

## Not authorized
S07 and later slices.

## Resume
`uv sync --locked`, `uv run pytest`, `uv run python -m bdpl control run --dry-run` → expect run ID `12284bebadfccfcc` while
`experiments/s06/`, `experiments/s05/tapes/baseline.json`, the S01 catalogue and the code listed in
`runner.code_digests` are unchanged. A change to S02–S05 code moves this ID too and needs a new S06 evidence run.
