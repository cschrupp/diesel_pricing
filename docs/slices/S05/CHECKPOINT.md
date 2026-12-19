# S05 checkpoint

Updated 2026-12-19. Owner authorized S05 on 2026-12-19 ("proceed with S05", after the S04 merge). The standing OK
covers the acceptance record and the Beads close after merge; the merge needs the owner.

## Done
- `bdpl.policies`: contracts, calendar, information set, `decide(state, info, cfg)` for P01–P03, P00 oracle, S01
  legal gate, 10 identity checks, notices and explanations, E31 retroactive audit, run record, `bdpl replay tape|run`.
- 58 S05 tests (`tests/unit/test_policies.py`, `tests/qualification/test_s05_replay.py`) with an independent
  replay (`tests/qualification/s05_oracle.py`, no `bdpl` import); workflow `s05.yml`.
- Inputs in `experiments/s05/` (plan, 4 tapes, 3 invalid tapes, deterministic `make_tapes.py`). Evidence run
  `e38b67e6aec44111`.
- `ProjectStatus.authorized_slices` now `S00` to `S05`.

Accepted with explicit residuals after the owner merged PR #13 (2026-12-19 18:59 UTC); see ACCEPTANCE.md.

## Open (needs a person)
- Independent reviewers: regulatory specialist and temporal-integrity engineer (before G2).
- Reviewer questions in README.md (trigger basis and inclusion, ANH timing, roll direction, holidays, stale limits,
  FX averaging).

## Known limits (accepted residuals, see ACCEPTANCE.md)
- No exact ANH replay: `P01_ANH_REPLAY` is `BLOCKED` in S01, so P01 is `ANH_PROXY` and its trigger basis, threshold
  inclusion, timing and FX averaging are `ASSUMED` versions.
- All quotes are synthetic; holidays are an `ASSUMPTION` list (no decree archived; no regional days; US benchmark
  holidays ignored).
- Non-benchmark cost lines are the reported 30 Nov 2026 BOB/L figures held fixed; premium and freight do not move with
  FX or time. Tax and rounding stay the S02 `ASSUMED` rule.
- Decisions are not yet settled: the S03 ledger and S04 supply book are not driven by these prices. S06's input is
  "S05 decision interface and cash/supply"; the daily price schedule (`daily.csv`, `PolicyRun.daily`) is the hand-off.
  The S04 residual "join supply and settlement" moves with it.
- Rule changes are audited by comparing a recorded report with a re-run (`retroactive_changes`); there is no
  append-only decision store across runs yet.
- Emergency rules and caps are out of scope (S06).

## Not authorized
S06 and later slices.

## Resume
`uv sync --locked`, `uv run pytest`, `uv run python -m bdpl replay run --dry-run` → expect run ID `e38b67e6aec44111`
while `experiments/s05/`, `data/catalogue/catalogue.json`, `src/bdpl/policies/`, `src/bdpl/pricing/contracts.py`,
`src/bdpl/pricing/engine.py` and `src/bdpl/data/{contracts,legal,catalogue}.py` are unchanged. Any change to those
needs a new evidence run committed under `docs/slices/S05/evidence/`.
