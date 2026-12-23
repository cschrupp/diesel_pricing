# S11 checkpoint

Updated 2026-12-23. The owner started S11 on 2026-12-23 and set its rule: a single fund with one starting contribution, whose amount
has to be found, no later loans or payment approvals, and an explanation of when it breaks and with what effects. The standing OK covers the
acceptance record and the Beads close after merge.

Merged by the owner in PR #28 and accepted with residuals: see [ACCEPTANCE.md](ACCEPTANCE.md).

## Done
- `bdpl.frontier`, `bdpl frontier run|story|challenge`, plan `experiments/s11/frontier.json`, trials in `experiments/s11/TUNING.md`.
- Tests with an independent oracle; workflow `s11.yml`. Evidence run `77ec183a326d4bcf`, on a plan committed before it (`8e1b227`).
- `ProjectStatus.authorized_slices` now includes `S11`. No S01 to S10 engine file changed, so earlier run IDs hold.

## Open (needs a person)
- An optimization and scientific reviewer who is not the author: secret seed, unseen crises, and the questions in README.md.
- The settings (need, price response, credit, limits) were proposed to the owner and not confirmed one by one.
- The size of the contribution between "enough to pay" (0.5 billion) and "enough to steady the price" is a choice, not a result.

## Known limits
- The dollar shortage is outside every rule here. It needs dollars, stock or credit, not a price rule.
- The valve assumes an automatic price with seven days of notice. Delay or refusal brings back the results without a valve.
- No interest on supplier credit, no smuggling, no wider inflation, no diesel contract seen.
- S09 hedges and S10 measures are not combined with the rules.

## Not authorized
S12 and later slices.

## Resume
`uv sync --locked`, `uv run pytest`, then `uv run python -m bdpl frontier run --out /tmp/s11` → expect run ID `77ec183a326d4bcf` while the
plan, its inputs and the code are unchanged. A change to S02 to S08-GEO or `frontier` code moves this ID.
