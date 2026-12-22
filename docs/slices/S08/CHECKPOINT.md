# S08 checkpoint

Updated 2026-12-22. Owner authorized S08 on 2026-12-22 ("ok, merge done, proceed with the next step", after merging S07). The
standing OK covers the acceptance record and the Beads close after merge; the merge needs the owner.

## Done
- `bdpl.scenarios`: contracts, seed namespaces and challenge custody, joint samplers, 22 known-distribution tests.
- `bdpl.risk`: vectorized S06 controllers with fund, importer cash and supply; exact replay through S03, S04 and S06;
  metrics; paired experiment; stress atlas; `bdpl risk run|path|challenge`.
- 60 S08 tests (`tests/unit/test_risk.py`, `tests/qualification/test_s08_risk.py`) with an independent oracle
  (`tests/qualification/s08_oracle.py`, no `bdpl` import); workflow `s08.yml`.
- Inputs in `experiments/s08/` (plan and deterministic `make_inputs.py`). Evidence run `607308893d6bc770`.
- `ProjectStatus.authorized_slices` now `S00` to `S08`. NumPy is now a runtime dependency (same locked version).
- Addresses the S06 residual "5–10 year drift is not tested".

## Open (needs a person)
- Owner review and merge.
- Independent reviewer: statistician (before G3). Questions in README.md.
- **Challenge seed**: a reviewer, not the author, runs `bdpl risk challenge`, keeps the secret and hands over the commitment.
  It should happen before S11 selects anything.

## Known limits
- Exchange rate, quotas, logistics, demand and dependence are invented. No calibrated claim is possible.
- Not built: joint inflation, seasonality in the blocks, supplier or route outages (S08-GEO), random or price-sensitive
  demand, mid-month shocks, importer credit, a fund in USD (S09).
- Demand is known in advance because S06 decisions read the demand plan; a random demand would leak the future.
- Exact replays cover 37 months. The ten-year results use the same simulator without an exact replay beyond that.
- One-time use of the challenge set is enforced inside a run. Across runs it depends on the reviewer releasing it once and on
  committed evidence.
- Nothing was tuned or selected. The S06 candidate parameters were used as they were.
- The S06 residual on calibrating importer cash, lead time and buffer stays open, as does the holiday calendar, now extended
  to 2037 by the same assumed rules.

## Not authorized
S08-GEO and later slices.

## Resume
`uv sync --locked`, `uv run pytest`, then `uv run python -m bdpl risk run --out /tmp/s08` → expect run ID `607308893d6bc770`
while `experiments/s08/risk.json`, the S01 catalogue, the tracked price file and the code listed in `runner.code_digests` are
unchanged. A change to S02–S06 code moves this ID too and needs a new S08 evidence run.
